"""
Windows UI Automation tree.

Two backends — best available is used:
1. windows-use (preferred): LLM-driven Windows GUI agent with 13 tools.
   Install: pip install windows-use   https://github.com/CursorTouch/Windows-Use
2. pywinauto (fallback): raw UI Automation tree traversal.
   Install: pip install pywinauto
"""
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)


async def windows_use_task(task: str, model_api_key: str = "") -> dict:
    """
    Run a Windows GUI task via the windows-use agent (https://github.com/CursorTouch/Windows-Use).
    No screenshot vision required — uses UI Automation API directly.
    Falls back to a 'not available' message if windows-use is not installed.
    """
    try:
        from windows_use import Agent
        from langchain_anthropic import ChatAnthropic

        api_key = model_api_key or os.getenv("ANTHROPIC_API_KEY", "")
        agent = Agent(
            task=task,
            llm=ChatAnthropic(model="claude-sonnet-4-6", api_key=api_key),
        )
        result = await agent.run()
        return {"output": str(result), "exit_code": 0}
    except ImportError:
        return {
            "output": (
                "windows-use not installed. "
                "Run: pip install windows-use  (https://github.com/CursorTouch/Windows-Use)"
            ),
            "exit_code": 1,
        }
    except Exception as exc:
        logger.exception("windows-use task failed")
        return {"error": str(exc), "exit_code": 1}


def get_accessibility_tree(window_title: Optional[str] = None) -> dict:
    """
    Capture the UI Automation tree for the focused window (or a named one).
    Returns a dict with 'elements' list on success, 'error' on failure.
    """
    try:
        from pywinauto import Desktop
    except ImportError:
        return {
            "error": "pywinauto not installed. Run: pip install pywinauto",
            "elements": [],
        }

    try:
        desktop = Desktop(backend="uia")

        if window_title:
            windows = [w for w in desktop.windows() if window_title.lower() in w.window_text().lower()]
            if not windows:
                return {"error": f"Window '{window_title}' not found", "elements": []}
            target = windows[0]
        else:
            target = desktop.top_window()

        elements = []
        for ctrl in target.descendants():
            try:
                rect = ctrl.rectangle()
                elements.append({
                    "name": ctrl.window_text(),
                    "control_type": ctrl.friendly_class_name(),
                    "x": rect.left,
                    "y": rect.top,
                    "width": rect.width(),
                    "height": rect.height(),
                    "center_x": rect.left + rect.width() // 2,
                    "center_y": rect.top + rect.height() // 2,
                    "enabled": ctrl.is_enabled(),
                    "visible": ctrl.is_visible(),
                })
            except Exception:
                continue

        return {"elements": elements, "window": target.window_text()}

    except Exception as exc:
        logger.exception("Accessibility tree capture failed")
        return {"error": str(exc), "elements": []}
