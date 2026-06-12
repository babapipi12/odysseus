# External Agent Integrations

Odysseus can be enhanced with these open-source agents and tools. All are optional.

## Browser Automation

### browser-use (50k+ ⭐ — recommended)
LLM-driven browser automation with multi-tab memory, real Chrome profiles, auth-aware.
- Repo: https://github.com/browser-use/browser-use
- Install: `pip install browser-use[core]`
- Usage in agent: `ui_intelligence` tool with action `browser_task`
  ```
  ui_intelligence
  browser_task
  Find the latest Python 3.13 release notes
  ```

### Chrome MCP (browser extension → MCP server)
Use your real Chrome session (auth tokens preserved). 20+ tools: screenshots, form filling, network monitoring.
- Repo: https://github.com/hangwin/mcp-chrome
- Setup: Install Chrome extension → bridge runs on localhost:12306
- Add to Odysseus MCP config:
  ```json
  {
    "id": "chrome-mcp",
    "name": "Chrome Browser",
    "url": "http://127.0.0.1:12306/mcp",
    "transport": "streamable_http"
  }
  ```

### Playwright MCP (Microsoft)
Headless/headed browser automation via MCP.
- Repo: https://github.com/microsoft/playwright-mcp
- Install: `npx @playwright/mcp@latest`
- Add as MCP server pointing to the npx process

## Windows Desktop Automation

### windows-use
Windows GUI automation via UI Automation API — faster than screenshot-based, no vision required.
- Repo: https://github.com/CursorTouch/Windows-Use
- Install: `pip install windows-use`
- Usage in agent: `ui_intelligence` tool with action `windows_task`
  ```
  ui_intelligence
  windows_task
  Open Notepad and type Hello World
  ```

### Agent-S (GUI-Agents — 72.6% OSWorld)
Cross-platform desktop agent with grounding model for precise click coordinates.
- Repo: https://github.com/simular-ai/Agent-S
- Install: `pip install gui-agents`

## Agent Frameworks

### smolagents (Hugging Face)
Minimal Python agent framework. CodeAgent generates Python code (30% fewer LLM calls). Compose Odysseus tools as `Tool` classes for better orchestration.
- Repo: https://github.com/huggingface/smolagents
- Install: `pip install smolagents`

## OCR & Input

### pynput (keyboard/mouse listener)
Low-level cross-platform input control and monitoring.
- Repo: https://github.com/moses-palmer/pynput
- Install: `pip install pynput`

### pytesseract / easyocr
Text extraction from screenshots (used by `src/ui_intelligence/ocr.py`).
- Install: `pip install pytesseract easyocr` (tesseract binary required separately on Windows)

## All optional deps in one command
```bash
pip install browser-use[core] windows-use pynput pywinauto pytesseract easyocr playwright
playwright install chromium
```
