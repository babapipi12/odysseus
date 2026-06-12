"""
SafetyController — PC control is off by default.
The AI must explicitly unlock it (or the user enables it in Settings)
before desktop_control actions execute.
"""
import logging

logger = logging.getLogger(__name__)

_pc_control_unlocked: bool = False


class SafetyController:
    @staticmethod
    def is_unlocked() -> bool:
        return _pc_control_unlocked

    @staticmethod
    def unlock(reason: str = "") -> None:
        global _pc_control_unlocked
        _pc_control_unlocked = True
        logger.info("PC control UNLOCKED. Reason: %s", reason or "(none given)")

    @staticmethod
    def lock() -> None:
        global _pc_control_unlocked
        _pc_control_unlocked = False
        logger.info("PC control locked.")


def activate_pc_control(reason: str = "") -> str:
    """Tool-callable wrapper — returns a human-readable confirmation."""
    SafetyController.unlock(reason)
    return (
        "PC control has been enabled for this session. "
        "Every action will require your approval before it executes. "
        "Move the mouse to the top-left corner at any time to emergency-stop."
    )
