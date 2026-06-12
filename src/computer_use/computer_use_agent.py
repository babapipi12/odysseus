"""
Computer Use Agent — perception → plan → approve → act loop.

Each call to run_computer_use_step:
  1. Takes a screenshot
  2. Asks a vision LLM what the next action should be
  3. Yields an approval_required event — the frontend handles the gate
  4. After the user approves via POST /api/computer-use/approve/{id},
     the caller calls execute_approved_action() and then loops back here.

Provider selection (first match wins):
  1. ANTHROPIC_API_KEY set and non-empty → api.anthropic.com (claude-sonnet-4-6)
  2. OPENROUTER_API_KEY set             → openrouter.ai  (COMPUTER_USE_MODEL, default below)
"""
import json
import logging
import os
from typing import AsyncGenerator

import httpx

logger = logging.getLogger(__name__)

# Fallback vision model when routing through OpenRouter
_DEFAULT_OPENROUTER_VISION_MODEL = "nvidia/nemotron-nano-12b-v2-vl:free"
_OPENROUTER_ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
_ANTHROPIC_ENDPOINT = "https://api.anthropic.com/v1/messages"

SYSTEM_PROMPT = """You are controlling a computer on behalf of the user.
You see screenshots of the screen and must determine what actions to take.

For each step:
1. Look at the screenshot carefully
2. Determine the single next action needed
3. Return ONLY a JSON object — no explanation text outside the JSON

Action format:
{
  "type": "click" | "double_click" | "right_click" | "type" | "key" | "scroll" | "move" | "wait" | "done",
  "x": <integer screen x coordinate>,
  "y": <integer screen y coordinate>,
  "text": <string to type>,
  "key": <key combo like "ctrl+c" or "enter">,
  "scroll_direction": "up" | "down",
  "scroll_amount": <integer 1-10>,
  "wait_seconds": <float>,
  "description": "<plain English: what you are doing and why>",
  "done": <true if task is complete>
}

Rules:
- Return ONLY valid JSON. No text outside the JSON object.
- If the task is complete, return {"type": "done", "description": "Task complete: <what was accomplished>"}
- Be precise with coordinates. Click the centre of buttons/links.
- If you cannot see clearly, use type "wait" to get a fresh screenshot.
- Never take destructive actions (delete files, send emails, make purchases) unless the task explicitly requires it.
"""


def _detect_provider() -> tuple[str, str]:
    """
    Returns (provider, api_key). Provider is 'anthropic' or 'openrouter'.
    Raises RuntimeError if no usable key is available.
    """
    anthropic_key = (os.getenv("ANTHROPIC_API_KEY") or "").strip()
    if anthropic_key:
        return "anthropic", anthropic_key

    openrouter_key = (os.getenv("OPENROUTER_API_KEY") or "").strip()
    if openrouter_key:
        return "openrouter", openrouter_key

    raise RuntimeError(
        "No vision API key configured. "
        "Set ANTHROPIC_API_KEY (preferred) or OPENROUTER_API_KEY in your .env file."
    )


async def _ask_vision_model(
    task: str,
    screenshot_b64: str,
    conversation_history: list,
    provider: str,
    api_key: str,
) -> str:
    """
    Call the vision LLM and return the raw text response.
    Conversation history is in OpenAI-compatible format (role/content dicts).
    The screenshot is injected as the final user turn.
    """
    vision_turn = {
        "role": "user",
        "content": [
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{screenshot_b64}"},
            },
            {
                "type": "text",
                "text": f"Current task: {task}\n\nWhat is the next single action? Return JSON only.",
            },
        ],
    }
    messages = conversation_history + [vision_turn]

    if provider == "anthropic":
        return await _call_anthropic(messages, api_key)
    return await _call_openrouter(messages, api_key)


async def _call_anthropic(messages: list, api_key: str) -> str:
    """Call api.anthropic.com using the Anthropic SDK."""
    try:
        import anthropic
    except ImportError:
        raise RuntimeError("anthropic package not installed. Run: pip install anthropic")

    # Convert OpenAI image_url blocks → Anthropic image blocks for user turns
    def _convert(content):
        if isinstance(content, str):
            return content
        converted = []
        for block in content:
            if block.get("type") == "image_url":
                url = (block.get("image_url") or {}).get("url", "")
                if url.startswith("data:image/"):
                    media_type, b64 = url.split(";base64,", 1)
                    media_type = media_type.split("data:")[1]
                    converted.append({
                        "type": "image",
                        "source": {"type": "base64", "media_type": media_type, "data": b64},
                    })
                else:
                    converted.append({"type": "image", "source": {"type": "url", "url": url}})
            else:
                converted.append(block)
        return converted

    anthropic_messages = [
        {"role": m["role"], "content": _convert(m["content"])}
        for m in messages
        if m.get("role") != "system"
    ]

    client = anthropic.AsyncAnthropic(api_key=api_key)
    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=anthropic_messages,
    )
    return response.content[0].text.strip()


async def _call_openrouter(messages: list, api_key: str) -> str:
    """Call OpenRouter with a vision-capable model using OpenAI-compatible format."""
    model = os.getenv("COMPUTER_USE_MODEL", _DEFAULT_OPENROUTER_VISION_MODEL)
    # Prepend system prompt as a system message
    full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/odysseus-ai/odysseus",
        "X-OpenRouter-Title": "Odysseus Computer Use",
    }
    payload = {"model": model, "max_tokens": 1024, "messages": full_messages}

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(_OPENROUTER_ENDPOINT, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    return data["choices"][0]["message"]["content"].strip()


def _strip_fences(raw: str) -> str:
    """Strip markdown code fences if the model wrapped the JSON."""
    if raw.startswith("```"):
        parts = raw.split("```")
        raw = parts[1] if len(parts) > 1 else raw
        if raw.startswith("json"):
            raw = raw[4:]
    return raw.strip()


async def run_computer_use_step(
    task: str,
    conversation_history: list,
    session_id: str,
) -> AsyncGenerator[dict, None]:
    """
    One step of the computer use loop. Yields SSE-friendly dicts.
    The approval gate pauses execution — see routes/computer_use.py.
    """
    from src.computer_use.screenshot import take_screenshot

    # 1. Detect provider
    try:
        provider, api_key = _detect_provider()
    except RuntimeError as exc:
        yield {"event": "error", "message": str(exc)}
        return

    # 2. Capture screen
    try:
        screenshot = take_screenshot()
    except Exception as exc:
        yield {"event": "error", "message": f"Screenshot failed: {exc}"}
        return

    yield {"event": "screenshot_taken", "session_id": session_id}

    # 3. Ask vision model (with automatic OpenRouter fallback on auth failure)
    try:
        raw = await _ask_vision_model(
            task=task,
            screenshot_b64=screenshot.base64_image,
            conversation_history=conversation_history,
            provider=provider,
            api_key=api_key,
        )
    except Exception as exc:
        # If Anthropic auth fails and we have an OpenRouter key, fall back automatically
        if provider == "anthropic" and ("401" in str(exc) or "authentication" in str(exc).lower() or "invalid" in str(exc).lower()):
            openrouter_key = (os.getenv("OPENROUTER_API_KEY") or "").strip()
            if openrouter_key:
                logger.warning("Anthropic auth failed, falling back to OpenRouter")
                provider, api_key = "openrouter", openrouter_key
                try:
                    raw = await _ask_vision_model(
                        task=task,
                        screenshot_b64=screenshot.base64_image,
                        conversation_history=conversation_history,
                        provider=provider,
                        api_key=api_key,
                    )
                except Exception as exc2:
                    yield {"event": "error", "message": f"Vision model error: {exc2}"}
                    return
            else:
                yield {"event": "error", "message": f"Vision model error: {exc}"}
                return
        else:
            yield {"event": "error", "message": f"Vision model error: {exc}"}
            return

    # 4. Parse action JSON
    try:
        action_data = json.loads(_strip_fences(raw))
    except json.JSONDecodeError:
        yield {"event": "error", "message": f"Model returned invalid JSON: {raw[:200]}"}
        return

    # 5. Task complete?
    if action_data.get("type") == "done":
        yield {
            "event": "task_complete",
            "session_id": session_id,
            "description": action_data.get("description", "Task complete"),
        }
        return

    # 6. Yield approval request — frontend shows screenshot + action to user
    from src.computer_use.input_controller import Action, is_destructive
    try:
        action = Action(**{k: v for k, v in action_data.items() if k in Action.model_fields})
    except Exception as exc:
        yield {"event": "error", "message": f"Bad action data: {exc}"}
        return

    yield {
        "event": "approval_required",
        "session_id": session_id,
        "action": action.model_dump(),
        "screenshot_b64": screenshot.base64_image,
        "screenshot_width": screenshot.width,
        "screenshot_height": screenshot.height,
        "description": action.description,
        "destructive_warning": is_destructive(action),
    }
