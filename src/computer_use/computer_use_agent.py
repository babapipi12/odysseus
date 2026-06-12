"""
Computer Use Agent — perception → plan → approve → act loop.

Each call to run_computer_use_step:
  1. Takes a screenshot
  2. Asks Claude (vision) what the next action should be
  3. Yields an approval_required event — the frontend handles the gate
  4. After the user approves via POST /api/computer-use/approve/{id},
     the caller calls execute_approved_action() and then loops back here.
"""
import json
import logging
import os
from typing import AsyncGenerator

logger = logging.getLogger(__name__)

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

    # 1. Capture screen
    try:
        screenshot = take_screenshot()
    except Exception as exc:
        yield {"event": "error", "message": f"Screenshot failed: {exc}"}
        return

    yield {"event": "screenshot_taken", "session_id": session_id}

    # 2. Build message for Claude vision
    messages = conversation_history + [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": screenshot.base64_image,
                    },
                },
                {
                    "type": "text",
                    "text": f"Current task: {task}\n\nWhat is the next single action? Return JSON only.",
                },
            ],
        }
    ]

    # 3. Ask Claude what to do
    try:
        import anthropic
        client = anthropic.AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        response = await client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=messages,
        )
        raw = response.content[0].text.strip()
    except Exception as exc:
        yield {"event": "error", "message": f"Claude API error: {exc}"}
        return

    # 4. Parse Claude's action JSON
    try:
        if raw.startswith("```"):
            # Strip markdown fences if present
            parts = raw.split("```")
            raw = parts[1] if len(parts) > 1 else raw
            if raw.startswith("json"):
                raw = raw[4:]
        action_data = json.loads(raw.strip())
    except json.JSONDecodeError:
        yield {"event": "error", "message": f"Claude returned invalid JSON: {raw[:200]}"}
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
