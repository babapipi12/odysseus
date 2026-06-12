"""Screen capture module — takes screenshots and encodes them for Claude API."""
import base64
import io
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class ScreenshotResult:
    base64_image: str
    width: int
    height: int
    monitor_index: int


def take_screenshot(monitor: int = 1, region: Optional[dict] = None) -> ScreenshotResult:
    """
    Capture the screen and return a base64-encoded PNG for the Claude vision API.

    monitor=0 captures all monitors combined.
    region = {"top": 0, "left": 0, "width": 800, "height": 600}
    """
    try:
        import mss
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(
            "mss and Pillow are required for screenshots. "
            "Run: pip install mss pillow"
        ) from exc

    with mss.mss() as sct:
        if region:
            raw = sct.grab(region)
        else:
            monitors = sct.monitors
            idx = min(monitor, len(monitors) - 1)
            raw = sct.grab(monitors[idx])

        pil_img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

        # Keep under Claude's vision limit (1568px longest side)
        max_dim = 1568
        if pil_img.width > max_dim or pil_img.height > max_dim:
            pil_img.thumbnail((max_dim, max_dim), Image.LANCZOS)

        buf = io.BytesIO()
        pil_img.save(buf, format="PNG")
        b64 = base64.standard_b64encode(buf.getvalue()).decode("utf-8")

        return ScreenshotResult(
            base64_image=b64,
            width=pil_img.width,
            height=pil_img.height,
            monitor_index=monitor,
        )
