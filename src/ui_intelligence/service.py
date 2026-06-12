"""
UI Intelligence service — coordinator that picks the best perception strategy.

run_ui_intelligence(content) dispatches based on action keyword:
  accessibility_tree / snapshot  → Windows UI Automation (pywinauto)
  browser_snapshot / browser_*   → Playwright
  ocr                            → image → text
  best_effort                    → tries accessibility first, falls back to screenshot+OCR
"""
import logging
from typing import Any

logger = logging.getLogger(__name__)


async def run_ui_intelligence(content: str, owner: str = "") -> dict:
    """
    Dispatch a UI intelligence request based on the first-line action keyword.

    content format:
        <action>
        [optional args on subsequent lines]
    """
    lines = content.strip().splitlines()
    action = lines[0].strip().lower() if lines else ""
    args = "\n".join(lines[1:]).strip()

    if action == "browser_task":
        from src.ui_intelligence.browser_agent import browser_agent_task
        return await browser_agent_task(args)

    elif action == "windows_task":
        from src.ui_intelligence.accessibility_tree import windows_use_task
        return await windows_use_task(args)

    elif action in ("accessibility_tree", "snapshot"):
        from src.ui_intelligence.accessibility_tree import get_accessibility_tree
        window = args or None
        result = get_accessibility_tree(window_title=window)
        return {"output": _format_tree(result), "exit_code": 0 if "error" not in result else 1}

    elif action == "ocr":
        from src.ui_intelligence.ocr import ocr_image
        image_path = args.splitlines()[0] if args else ""
        if not image_path:
            return {"error": "ocr requires an image path on the second line", "exit_code": 1}
        text = ocr_image(image_path)
        return {"output": text, "exit_code": 0}

    elif action in ("browser_snapshot", "browser_navigate", "browser_click", "browser_fill"):
        from src.ui_intelligence import browser_agent
        arg_lines = args.splitlines()
        url = arg_lines[0] if arg_lines else ""
        if not url:
            return {"error": f"{action} requires a URL", "exit_code": 1}

        if action in ("browser_snapshot", "browser_navigate"):
            result = await browser_agent.browser_navigate(url)
        elif action == "browser_click":
            selector = arg_lines[1] if len(arg_lines) > 1 else "body"
            result = await browser_agent.browser_click(url, selector)
        elif action == "browser_fill":
            selector = arg_lines[1] if len(arg_lines) > 1 else "input"
            value = arg_lines[2] if len(arg_lines) > 2 else ""
            result = await browser_agent.browser_fill(url, selector, value)
        else:
            result = {"error": "unknown browser action"}

        err = result.get("error")
        return {"output": str(result), "exit_code": 1 if err else 0}

    elif action == "best_effort":
        # Try accessibility tree, fall back to a note about screenshot
        from src.ui_intelligence.accessibility_tree import get_accessibility_tree
        result = get_accessibility_tree()
        if "error" not in result and result.get("elements"):
            return {"output": _format_tree(result), "exit_code": 0}
        return {
            "output": (
                "Accessibility tree unavailable. "
                "Use the desktop_control screenshot action to see the screen visually."
            ),
            "exit_code": 0,
        }

    else:
        return {
            "error": (
                f"Unknown ui_intelligence action: '{action}'. "
                "Valid actions: browser_task, windows_task, accessibility_tree, ocr, "
                "browser_navigate, browser_snapshot, browser_click, browser_fill, best_effort"
            ),
            "exit_code": 1,
        }


def _format_tree(result: dict) -> str:
    if "error" in result:
        return f"[UI tree error: {result['error']}]"
    elements = result.get("elements", [])
    window = result.get("window", "")
    lines = [f"Window: {window}", f"Elements: {len(elements)}"]
    for el in elements[:50]:
        if el.get("visible") and el.get("enabled"):
            lines.append(
                f"  [{el['control_type']}] '{el['name']}' at ({el['center_x']},{el['center_y']})"
            )
    return "\n".join(lines)
