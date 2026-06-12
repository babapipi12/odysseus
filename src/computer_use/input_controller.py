"""
Mouse and keyboard control — executes approved actions only.

Safety rules (hard-coded, not configurable):
  - pyautogui.FAILSAFE = True  — move mouse to top-left corner to abort
  - pyautogui.PAUSE   = 0.3   — 300 ms between actions, never faster than human speed
"""
import logging
import time
from typing import Literal, Optional

from pydantic import BaseModel

logger = logging.getLogger(__name__)

# Applied at import time so every pyautogui call inherits these settings
try:
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.3
    _PYAUTOGUI_AVAILABLE = True
except ImportError:
    _PYAUTOGUI_AVAILABLE = False


class Action(BaseModel):
    type: Literal[
        "click", "double_click", "right_click", "move",
        "type", "key", "drag", "scroll", "screenshot", "wait",
    ]
    x: Optional[int] = None
    y: Optional[int] = None
    text: Optional[str] = None
    key: Optional[str] = None          # e.g. "ctrl+c", "enter", "alt+f4"
    end_x: Optional[int] = None        # drag destination
    end_y: Optional[int] = None
    scroll_direction: Optional[Literal["up", "down", "left", "right"]] = None
    scroll_amount: Optional[int] = 3
    wait_seconds: Optional[float] = 1.0
    description: str = ""


class ActionResult(BaseModel):
    success: bool
    action: Action
    error: Optional[str] = None


_DESTRUCTIVE_KEYWORDS = {"delete", "remove", "format", "send", "purchase", "confirm", "submit payment"}


def is_destructive(action: Action) -> bool:
    desc = action.description.lower()
    return any(kw in desc for kw in _DESTRUCTIVE_KEYWORDS)


def execute_action(action: Action) -> ActionResult:
    """Execute a single approved action via pyautogui."""
    if not _PYAUTOGUI_AVAILABLE:
        return ActionResult(
            success=False,
            action=action,
            error="pyautogui not installed. Run: pip install pyautogui",
        )

    try:
        t = action.type

        if t == "click":
            pyautogui.click(action.x, action.y)

        elif t == "double_click":
            pyautogui.doubleClick(action.x, action.y)

        elif t == "right_click":
            pyautogui.rightClick(action.x, action.y)

        elif t == "move":
            pyautogui.moveTo(action.x, action.y, duration=0.3)

        elif t == "type":
            pyautogui.typewrite(action.text or "", interval=0.05)

        elif t == "key":
            if action.key:
                pyautogui.hotkey(*action.key.split("+"))

        elif t == "drag":
            pyautogui.dragTo(action.end_x, action.end_y, duration=0.5)

        elif t == "scroll":
            clicks = action.scroll_amount or 3
            if action.scroll_direction in ("up", "left"):
                clicks = -clicks
            pyautogui.scroll(clicks, x=action.x, y=action.y)

        elif t == "wait":
            time.sleep(action.wait_seconds or 1.0)

        elif t == "screenshot":
            pass  # handled by the agent loop

        logger.info("Action executed: %s", action.description or t)
        return ActionResult(success=True, action=action)

    except Exception as exc:
        logger.exception("Action failed: %s", exc)
        return ActionResult(success=False, action=action, error=str(exc))
