"""
Windows UI Automation tree via pywinauto.
Returns a simplified dict tree of focusable elements for precise targeting.
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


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
