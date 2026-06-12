"""
Browser automation — two backends, best available is used:

1. browser-use (preferred, 50k⭐): LLM-driven, multi-tab, auth-aware Chrome.
   Install: pip install browser-use[core]   https://github.com/browser-use/browser-use

2. Playwright (fallback): raw browser control.
   Install: pip install playwright && playwright install chromium
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


async def browser_agent_task(task: str, model_api_key: str = "") -> dict:
    """
    Run an open-ended browser task via browser-use (if installed).
    Falls back to a plain 'not available' message if browser-use is missing.

    Example: browser_agent_task("Find the latest Python release notes")
    """
    try:
        import os
        from browser_use import Agent
        from langchain_anthropic import ChatAnthropic

        api_key = model_api_key or os.getenv("ANTHROPIC_API_KEY", "")
        llm = ChatAnthropic(model="claude-sonnet-4-6", api_key=api_key)
        agent = Agent(task=task, llm=llm)
        result = await agent.run()
        return {"output": str(result), "exit_code": 0}
    except ImportError:
        return {
            "output": (
                "browser-use not installed. "
                "Run: pip install browser-use[core]  (https://github.com/browser-use/browser-use)"
            ),
            "exit_code": 1,
        }
    except Exception as exc:
        logger.exception("browser-use task failed")
        return {"error": str(exc), "exit_code": 1}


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
