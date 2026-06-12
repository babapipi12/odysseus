"""
Playwright browser automation — navigate, click, fill, read DOM structure.
Requires: pip install playwright && playwright install chromium
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


async def browser_navigate(url: str, headless: bool = False) -> dict:
    """Navigate to a URL and return the page title + basic DOM info."""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return {"error": "playwright not installed. Run: pip install playwright && playwright install chromium"}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        page = await browser.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)
            title = await page.title()
            text = await page.inner_text("body")
            return {"title": title, "url": page.url, "text": text[:3000]}
        finally:
            await browser.close()


async def browser_click(url: str, selector: str) -> dict:
    """Click an element by CSS selector."""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return {"error": "playwright not installed"}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)
            await page.click(selector)
            return {"clicked": selector, "url": page.url}
        except Exception as exc:
            return {"error": str(exc)}
        finally:
            await browser.close()


async def browser_fill(url: str, selector: str, value: str) -> dict:
    """Fill an input field by CSS selector."""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return {"error": "playwright not installed"}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)
            await page.fill(selector, value)
            return {"filled": selector, "value": value}
        except Exception as exc:
            return {"error": str(exc)}
        finally:
            await browser.close()


async def browser_snapshot(url: str) -> dict:
    """Return simplified DOM structure of a page."""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return {"error": "playwright not installed"}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)
            # Collect interactive elements
            elements = await page.evaluate("""() => {
                const els = document.querySelectorAll('a, button, input, select, textarea, [role="button"]');
                return Array.from(els).slice(0, 50).map(el => ({
                    tag: el.tagName.toLowerCase(),
                    text: (el.textContent || el.value || el.placeholder || '').trim().slice(0, 80),
                    href: el.href || null,
                    type: el.type || null,
                    id: el.id || null,
                    class: el.className || null,
                }));
            }""")
            return {"url": page.url, "title": await page.title(), "elements": elements}
        finally:
            await browser.close()
