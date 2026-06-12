# ODYSSEUS COMPUTER USE — CRITICAL DEPENDENCIES & RESOURCES
**Status:** For production implementation  
**Level:** Critical path items ONLY (no nice-to-haves)  
**Updated:** Based on ODYSSEUS_AI_BRIEFING.md

---

## PART 1: PYTHON PACKAGES (CRITICAL PATH)

These are the packages you MUST have for the code in the briefing to work. Install all of them.

### Core — Already in Odysseus

```bash
pip install anthropic>=0.7.0              # Claude API (you have this)
pip install fastapi>=0.104.0              # Web framework (you have this)
pip install uvicorn>=0.24.0               # ASGI server (you have this)
pip install pydantic>=2.0.0               # Data validation (you have this)
pip install sqlalchemy>=2.0.0             # Database ORM (you have this)
pip install python-socketio>=5.9.0        # WebSocket/SSE (you have this)
```

### NEW — Computer Use Requirements

**Must install these exactly as listed:**

```bash
# Screenshots (fast, cross-platform, no dependencies)
pip install mss>=9.0.1

# Input control (mouse, keyboard, human-safe)
pip install pyautogui>=0.9.54

# Image processing (resize screenshots, format conversion)
pip install Pillow>=10.0.0

# Async HTTP (if not already installed)
pip install aiohttp>=3.9.0

# Async helpers
pip install asyncio                      # Built-in, no pip needed
```

**Windows post-install (REQUIRED on Windows):**
```bash
python -m pip install pywin32
python -m pywin32_postinstall -install
```

**macOS (REQUIRED on macOS):**
```bash
# Grant accessibility permissions (one-time, done via GUI):
# System Settings → Privacy & Security → Accessibility
# Add Terminal / Python / IDE to the list

# If using Homebrew Python:
brew install python-tk
```

**Linux (REQUIRED on Linux):**
```bash
sudo apt-get install python3-tk python3-xlib
# OR on Fedora:
sudo dnf install python3-tkinter python3-xlib
```

### Summary Table

| Package | Version | Why | Critical | Installed? |
|---------|---------|-----|----------|-----------|
| mss | >=9.0.1 | Fast cross-platform screenshots | YES | ☐ |
| pyautogui | >=0.9.54 | Safe mouse/keyboard control with failsafe | YES | ☐ |
| Pillow | >=10.0.0 | Image resize, format conversion | YES | ☐ |
| anthropic | >=0.7.0 | Claude API (already have) | YES | ✓ |
| fastapi | >=0.104.0 | Web framework (already have) | YES | ✓ |
| pydantic | >=2.0.0 | Data validation (already have) | YES | ✓ |

---

## PART 2: GITHUB REPOSITORIES (TO MONITOR & LEARN FROM)

These are the actual source repositories you should understand and keep an eye on.

### 1. **Anthropic SDK Python**
**URL:** https://github.com/anthropic-ai/anthropic-sdk-python  
**Why critical:** You're using Claude's vision API + tool use. This SDK is the interface.  
**What to watch:** Updates to vision model support, new features in tool_use  
**Reference:** Read the vision examples in the cookbook  
**Action:** Star it. Monitor releases. Read examples folder.

### 2. **Anthropic Cookbook (Vision + Computer Use Examples)**
**URL:** https://github.com/anthropic-ai/anthropic-cookbook  
**Why critical:** Contains actual working examples of using Claude's vision to see screens  
**What's useful:** Look for `computer_use_examples/` folder. Study how they:
- Format screenshots for the API
- Parse Claude's JSON responses
- Handle multi-step tasks
**Action:** Clone it. Read through vision examples. Reference the patterns.

### 3. **mss — Fast Screenshots**
**URL:** https://github.com/BoboTiG/mss  
**Why critical:** The library you're using to take screenshots  
**What to watch:** OS compatibility, performance updates  
**Reference:** Read the README for multi-monitor handling  
**Action:** Understand cross-monitor behavior. Test on your actual hardware setup.

### 4. **pyautogui — Input Control**
**URL:** https://github.com/asweigart/pyautogui  
**Why critical:** The library for mouse/keyboard control  
**What to watch:** Safety features, DPI handling, platform-specific fixes  
**Reference:** Read documentation on FAILSAFE and coordinate systems  
**Action:** Study the failsafe mode. Understand your monitor's DPI scaling.

### 5. **Pillow — Image Processing**
**URL:** https://github.com/python-pillow/Pillow  
**Why critical:** Resize/format screenshots for API limits  
**What to watch:** Performance, format support  
**Reference:** Use only basic operations: resize, convert to PNG, encode to base64  
**Action:** Test image resize on your screenshots. Verify base64 encoding.

### 6. **FastAPI**
**URL:** https://github.com/fastapi/fastapi  
**Why critical:** You're building routes in FastAPI. Odysseus uses it.  
**What to watch:** SSE/streaming endpoint best practices  
**Reference:** Read docs on StreamingResponse for the event stream  
**Action:** Study how to properly stream events. Test CORS settings.

### 7. **Pydantic**
**URL:** https://github.com/pydantic/pydantic  
**Why critical:** Data validation for actions, approvals, results  
**What to watch:** V2 features, JSON schema generation  
**Reference:** Use BaseModel for all data classes (already in briefing code)  
**Action:** Run `pydantic.Field` validation on coordinates to ensure they're within screen bounds.

### Repository Monitoring Checklist

```
DAILY:
  [ ] Check Anthropic Discord for vision API updates
  [ ] Monitor anthropic-sdk-python releases

WEEKLY:
  [ ] Check Anthropic Cookbook for new examples
  [ ] Review mss/pyautogui issues (if any are open about your OS)

MONTHLY:
  [ ] Update all packages: pip install --upgrade mss pyautogui Pillow anthropic
  [ ] Review any security advisories for dependencies
```

---

## PART 3: MCP AGENTS (TO BUILD LATER, OPTIONAL FOR V1)

The briefing does NOT require MCP agents for the first working version. However, for **v2 and beyond**, these agents would be useful to add.

### Optional MCP Agents (Not Needed for MVP, But Plan For Later)

| Agent | Purpose | Tools | Priority | When to Add |
|-------|---------|-------|----------|-----------|
| **Computer Use Agent** | Wraps screenshot + input as MCP | screenshot, click, type, key_press | MEDIUM | v2 |
| **File Manager Agent** | File read/write/list | read, write, delete, list, search | MEDIUM | v2 |
| **Shell Agent** | Terminal execution | execute, stream_output, get_cwd | MEDIUM | v2 (Odysseus may have) |
| **Window Manager Agent** | Window focus/minimize/maximize | focus, minimize, maximize, close, get_info | LOW | v3 |
| **Browser Agent** | Browser automation fallback | navigate, click, fill, get_content | LOW | v3 |
| **Clipboard Agent** | Copy/paste operations | get, set, monitor | LOW | v3 |

### For V1: Skip MCP Entirely

In v1, **integrate computer use directly into the agent loop**, not as a separate MCP server. This is what the briefing shows: direct calls from `agent_loop.py` to `computer_use_tool`.

```python
# V1 (what you're building):
agent_loop.py → computer_use_tool (direct)

# V2+ (optional, if you want to be fancy):
agent_loop.py → MCP Server wrapper → computer_use_agent
```

For MVP, v1 is simpler and sufficient.

---

## PART 4: SYSTEM DEPENDENCIES (OS-LEVEL, MUST INSTALL)

Your code won't work without these system packages installed.

### Windows

```bash
# Python 3.11+ with pip (required)
# Get from https://python.org or Windows Store

# PyWin32 post-install (required, run after pip install pywin32)
python -m pywin32_postinstall -install

# Optional but recommended:
# - Git for Windows (https://git-scm.com/download/win)
```

**Test it works:**
```powershell
python -c "import mss; import pyautogui; print('OK')"
```

### macOS

```bash
# Python 3.11+ (use Homebrew)
brew install python@3.11

# Accessibility permissions (one-time GUI step)
# System Settings → Privacy & Security → Accessibility
# Add your Terminal / IDE / Python to the list
# Restart the app after adding

# For GUI apps on Apple Silicon
brew install python-tk

# Test it works:
python3 -c "import mss; import pyautogui; print('OK')"
```

### Linux (Ubuntu/Debian)

```bash
# Python 3.11+
sudo apt-get update
sudo apt-get install python3.11 python3.11-venv python3.11-dev

# Display server (required for screenshots)
# Should already be installed if you have a GUI
# If running headless, computer use will NOT work

# TK and Xlib (required for pyautogui)
sudo apt-get install python3-tk python3-xlib

# X11 libs (if using X11, not Wayland)
sudo apt-get install libx11-dev

# Test it works:
python3 -c "import mss; import pyautogui; print('OK')"
```

### Checklist: System Dependencies

```
WINDOWS:
  [ ] Python 3.11+ installed
  [ ] pip works (python -m pip --version)
  [ ] PyWin32 post-install ran successfully
  [ ] mss + pyautogui import without errors

MACOS:
  [ ] Python 3.11+ installed (Homebrew recommended)
  [ ] Accessibility permissions granted for Terminal/IDE
  [ ] python3-tk installed (if on M1/M2)
  [ ] mss + pyautogui import without errors

LINUX:
  [ ] Python 3.11+ installed
  [ ] Display server running (not headless)
  [ ] python3-tk + python3-xlib installed
  [ ] mss + pyautogui import without errors
  [ ] (Optional) Wayland vs X11 determined
```

---

## PART 5: SKILLS & KNOWLEDGE REQUIRED (HUMAN)

These are the skills needed from the developer(s) building this.

### Critical Skills (Must Have)

1. **Python 3.10+**
   - Async/await (asyncio)
   - Decorators
   - Context managers
   - Type hints (Pydantic)
   - Virtual environments
   - Pip/requirements.txt
   
2. **FastAPI**
   - Route decorators (@router.get, @router.post)
   - StreamingResponse (for SSE)
   - Pydantic models for request/response
   - CORS handling
   
3. **JSON**
   - Parsing and validation
   - Handling JSON from Claude API
   - Serialization (base64 encoding)
   
4. **JavaScript (Vanilla)**
   - Event listeners (onclick, onchange)
   - EventSource for SSE
   - Fetch API
   - DOM manipulation (getElementById, innerHTML, style)
   - Canvas or image overlays (optional, for marking click positions)

5. **HTTP & APIs**
   - REST endpoints (GET, POST, DELETE)
   - Request/response bodies
   - Status codes
   - Async operations

### Nice-to-Have Skills

- OS-level APIs (pyautogui abstracts most of this)
- Image processing (Pillow basics only)
- WebSockets vs SSE (choose SSE, simpler)
- Browser DevTools (for debugging frontend)

### Learning Resources

| Topic | Resource | Time | Critical |
|-------|----------|------|----------|
| Python async | https://docs.python.org/3/library/asyncio.html | 2 hrs | YES |
| FastAPI streaming | https://fastapi.tiangolo.com/advanced/streaming-response/ | 1 hr | YES |
| Pydantic models | https://docs.pydantic.dev/ | 2 hrs | YES |
| EventSource (SSE) | https://developer.mozilla.org/en-US/docs/Web/API/EventSource | 1 hr | YES |
| Claude API vision | https://docs.anthropic.com/en/docs/vision/vision-overview | 2 hrs | YES |
| pyautogui docs | https://pyautogui.readthedocs.io/ | 1 hr | YES |

**Total learning time:** ~9 hours (can be done in parallel with building)

---

## PART 6: DEVELOPMENT TOOLS (RECOMMENDED)

These are tools that make development easier. Not strictly necessary but highly recommended.

### Code Editor

- **VS Code** (recommended, free)
  - Install: Python extension
  - Install: REST Client (for testing endpoints)
  - Install: Thunder Client or Postman (for API testing)

- **PyCharm Community** (alternative, free)
- **Vim/Neovim** (if you're hardcore)

### Testing & Debugging

```bash
# HTTP client for testing endpoints (instead of curl)
pip install httpx  # or use curl/Postman

# Python REPL for quick tests
python3 -i -c "import mss; import pyautogui"

# Browser DevTools (F12 in Chrome/Firefox)
# For debugging frontend SSE connection

# Simple HTTP server for testing frontend
python3 -m http.server 8000
```

### Monitoring

During development, keep these terminals open:

```bash
# Terminal 1: Run Odysseus backend
cd odysseus
python -m uvicorn app:app --reload

# Terminal 2: Watch logs
tail -f logs/app.log

# Terminal 3: Test frontend
cd odysseus/static
# Open index.html in browser at http://localhost:7000

# Terminal 4: Python REPL for quick testing
python3
>>> from src.computer_use.screenshot import take_screenshot
>>> screenshot = take_screenshot()
>>> print(screenshot.width, screenshot.height)  # Should show your screen resolution
```

---

## PART 7: COMPLETE INSTALLATION CHECKLIST

Run this checklist before starting development. Check off each item.

### Pre-Installation

```
WINDOWS:
  [ ] Windows 10 or 11
  [ ] Administrator access
  [ ] Git installed (optional, for version control)
  [ ] VS Code or IDE installed

MACOS:
  [ ] macOS 12+
  [ ] Administrator access
  [ ] Xcode Command Line Tools (xcode-select --install)
  [ ] Homebrew installed (for package management)

LINUX:
  [ ] Ubuntu 20.04 LTS or newer (or Debian equivalent)
  [ ] Administrator/sudo access
  [ ] Display server running (run `echo $DISPLAY`)
  [ ] Python development headers
```

### Python Setup

```
[ ] Python 3.11 or 3.12 installed
[ ] python --version returns 3.11+ (not 2.x)
[ ] pip --version works
[ ] Navigate to Odysseus project directory
[ ] Create venv: python -m venv venv
[ ] Activate venv:
    - Windows: venv\Scripts\activate
    - macOS/Linux: source venv/bin/activate
```

### Install Core Odysseus (Already Done)

```
[ ] pip install -r requirements.txt  (should already work)
[ ] Test: python -c "import fastapi; import sqlalchemy; import anthropic"
```

### Install Computer Use Dependencies (NEW)

```
[ ] pip install mss>=9.0.1
[ ] pip install pyautogui>=0.9.54
[ ] pip install Pillow>=10.0.0

[ ] (Windows only) python -m pywin32_postinstall -install
[ ] (macOS only) Accessibility permissions granted
[ ] (Linux only) python3-tk + python3-xlib installed

[ ] Test: python -c "import mss; import pyautogui; from PIL import Image; print('OK')"
```

### Add to requirements.txt

```
[ ] Edit requirements.txt, add:
    mss>=9.0.1
    pyautogui>=0.9.54
    Pillow>=10.0.0

[ ] Save and commit to Git
```

### Test Screenshots Work

```python
# Run this in Python REPL:
from src.computer_use.screenshot import take_screenshot
screenshot = take_screenshot()
print(f"Screenshot: {screenshot.width}x{screenshot.height} pixels")
print(f"Base64 length: {len(screenshot.base64_image)}")
# Should print resolution and image size
```

### Test Input Control Works

```python
# Run this in Python REPL (DO THIS SLOWLY, you can interrupt with Ctrl+C):
import pyautogui
import time

print("Moving mouse in 3 seconds... MOVE TO CORNER NOW TO ABORT")
time.sleep(3)

# Move to top-left corner (should not crash)
pyautogui.moveTo(100, 100, duration=1)
print("Move successful")

# Type "hello world" to whatever window has focus (maybe don't do this!)
# pyautogui.typewrite("hello")  # UNCOMMENT ONLY IF YOU'RE READY
```

### Verify Odysseus Runs

```bash
cd odysseus
python -m uvicorn app:app --reload --host 127.0.0.1 --port 7000
# Open http://localhost:7000 in browser
# Should see Odysseus login screen
```

### Final Check

```
[ ] Python 3.11+ works
[ ] mss + pyautogui + Pillow import without errors
[ ] Odysseus backend runs without errors
[ ] Odysseus frontend loads in browser
[ ] All system dependencies installed
[ ] Ready to start coding!
```

---

## PART 8: QUICK REFERENCE — WHAT TO INSTALL RIGHT NOW

If you just want to copy-paste and go:

### Windows (PowerShell)
```powershell
# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install Odysseus deps (should already be done)
pip install -r requirements.txt

# Install computer use deps
pip install mss>=9.0.1 pyautogui>=0.9.54 Pillow>=10.0.0

# Post-install for Windows
python -m pywin32_postinstall -install

# Verify
python -c "import mss; import pyautogui; from PIL import Image; print('All good!')"
```

### macOS (Terminal)
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Odysseus deps
pip install -r requirements.txt

# Install computer use deps
pip install mss>=9.0.1 pyautogui>=0.9.54 Pillow>=10.0.0

# Grant accessibility (you'll do this in GUI)
echo "Go to System Settings → Privacy & Security → Accessibility"
echo "Add Terminal / Python / IDE to the list"

# Verify
python3 -c "import mss; import pyautogui; from PIL import Image; print('All good!')"
```

### Linux (Terminal)
```bash
# System packages
sudo apt-get install python3.11-dev python3-tk python3-xlib

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Odysseus deps
pip install -r requirements.txt

# Install computer use deps
pip install mss>=9.0.1 pyautogui>=0.9.54 Pillow>=10.0.0

# Verify
python3 -c "import mss; import pyautogui; from PIL import Image; print('All good!')"
```

---

## PART 9: SUMMARY TABLE — EVERYTHING YOU NEED

Print this and check it off:

| Item | Type | What | Install? | Status |
|------|------|------|----------|--------|
| Python 3.11+ | System | Language runtime | ☐ | ☐ |
| mss | Package | Screenshots | pip install | ☐ |
| pyautogui | Package | Input control | pip install | ☐ |
| Pillow | Package | Image processing | pip install | ☐ |
| anthropic SDK | Package | Claude API (should have) | pip install | ✓ |
| FastAPI | Package | Web framework (should have) | pip install | ✓ |
| Pydantic | Package | Validation (should have) | pip install | ✓ |
| Git | System | Version control (optional) | ☐ | ☐ |
| VS Code | Tool | Code editor (optional) | ☐ | ☐ |
| Browser | Tool | Testing frontend | ☐ | ✓ |
| **Total items** | — | — | **12 items** | — |
| **Critical** | — | — | **9 items** | — |
| **Optional** | — | — | **3 items** | — |

---

## PART 10: WHAT NOT TO INSTALL (COMMON MISTAKES)

**Do NOT install these.** They will cause confusion or conflicts:

- ❌ `selenium` — You have Playwright already (if needed later)
- ❌ `opencv-python` — Use Pillow only, it's simpler
- ❌ `numpy` — Not needed for computer use
- ❌ `tensorflow` or `torch` — Not needed (Claude handles vision)
- ❌ `langchain` — Odysseus doesn't use it, would add bloat
- ❌ `requests` — Use `aiohttp` already in Odysseus
- ❌ `accessibility` / `pyaccessibility` — Not needed, screenshots work fine
- ❌ `image-recognition` libraries — Claude's vision is better

Keep your dependency list **lean and focused** on just what's needed.

---

## FINAL CHECKLIST BEFORE CODING

```
BEFORE YOU WRITE A SINGLE LINE OF CODE:

Computer Use MVP Readiness Checklist
[ ] Read ODYSSEUS_AI_BRIEFING.md (start to finish)
[ ] Understand the architecture (screenshot → Claude → approve → execute)
[ ] Have Python 3.11+ installed and tested
[ ] Installed: mss, pyautogui, Pillow
[ ] Verified all imports work: python -c "import mss; import pyautogui"
[ ] Odysseus backend runs without errors
[ ] Odysseus frontend loads in browser
[ ] Understand the code structure (where files go)
[ ] Have VS Code or editor ready
[ ] Have Terminal/PowerShell open
[ ] Ready to start STEP 1 from the briefing

GitHub Repos Bookmarked
[ ] https://github.com/anthropic-ai/anthropic-sdk-python
[ ] https://github.com/anthropic-ai/anthropic-cookbook
[ ] https://github.com/asweigart/pyautogui

Team & Skills Ready
[ ] Developer understands Python async/await
[ ] Developer understands FastAPI basics
[ ] Developer understands JavaScript fetch API
[ ] Willing to read docs when stuck

GO SIGNAL:
If all items are checked ✓, you are ready to build.
Start with ODYSSEUS_AI_BRIEFING.md STEP 1 and follow the build order.
```

---

**You now have everything you need. No more research. Start building.** 🚀
