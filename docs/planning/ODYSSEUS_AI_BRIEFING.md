# ODYSSEUS — AI AGENT BRIEFING DOCUMENT
**Version:** 1.0  
**For:** Any AI assistant (Claude, Codex, GPT, etc.) helping build this project  
**Read this first. Read all of it. Then act.**

---

## WHAT THIS PROJECT ACTUALLY IS

The owner of this project wants **Claude to have hands and eyes on their PC.**

That means: Claude can see the screen (via screenshots), click, type, open apps, run commands, fill forms, read files — and do all of this from inside a self-hosted app called **Odysseus**, which acts as the home base, safety layer, and UI.

**One sentence summary:**  
> Odysseus is a self-hosted web app that gives Claude the ability to see and control the user's PC, with a human-approval gate on every action.

This is not a chatbot. This is not a coding assistant. This is a **local AI computer operator** that the user runs on their own hardware, with their own data, no cloud dependency except the Claude API.

---

## WHAT ODYSSEUS ALREADY IS (DO NOT REBUILD THIS)

Odysseus is a **real, working open-source project** already written and running. It has:

- Chat interface (connects to local models via Ollama, vLLM, llama.cpp, or cloud APIs)
- Agent loop with MCP tool support (files, shell, web, memory)
- Deep Research mode
- Document editor
- Vector memory (ChromaDB + fastembed)
- Email (IMAP/SMTP)
- Calendar (CalDAV)
- Notes and tasks
- FastAPI backend, SQLite database, vanilla JS frontend
- Docker Compose deployment
- Auth, 2FA, user management
- Mobile-responsive PWA

**The stack:** Python 3.11+ / FastAPI / SQLite / ChromaDB / vanilla JS (no React, no Next.js)

**You do not redesign this. You do not replace this. You extend it.**

The Odysseus codebase is at: `https://github.com/pewdiepie-archdaemon/odysseus`  
Architecture lives in `app.py`, `core/`, `src/`, `routes/`, `services/`, `static/`

---

## WHAT IS MISSING (WHAT WE ARE BUILDING)

Odysseus has an agent. The agent can use tools. But right now, **the agent cannot see or control the screen.**

We are adding **Computer Use** as a new capability module inside Odysseus. Specifically:

### The Three Things We Need to Add

**1. EYES — Screen capture and understanding**  
Claude needs to see what's on screen. This means:
- Taking screenshots of the desktop or specific windows
- Sending those screenshots to Claude via the Anthropic API (claude-sonnet-4-20250514 with vision)
- Claude describing what it sees and deciding what to do next

**2. HANDS — Input control**  
Claude needs to act on what it sees. This means:
- Mouse: move, click (left/right/double), drag
- Keyboard: type text, key combinations (Ctrl+C, Alt+F4, etc.)
- Window management: focus, minimize, maximize, close
- Shell: run terminal commands (this already partially exists in Odysseus)

**3. APPROVAL GATE — Human stays in control**  
Before every action executes, the user sees it and approves it. This means:
- Odysseus UI shows: "Claude wants to [click the Submit button at position 450,320] — Allow / Deny / Edit"
- User clicks Allow → action executes
- User clicks Deny → action skipped, Claude is told why
- User can edit the action before approving
- Full action history log visible in the UI

---

## THE ARCHITECTURE — HOW IT FITS TOGETHER

```
USER types task in Odysseus chat
        ↓
ODYSSEUS passes task to Agent Loop (already exists in src/agent_loop.py)
        ↓
AGENT calls new tool: computer_use_tool
        ↓
COMPUTER USE MODULE:
  1. Takes screenshot
  2. Sends screenshot + task context to Claude API (vision)
  3. Claude responds: {"action": "click", "x": 450, "y": 320, "description": "Submit button"}
  4. Action sent to APPROVAL GATE
        ↓
APPROVAL GATE (new UI component in Odysseus frontend):
  - Shows screenshot with action highlighted
  - Shows action description in plain English
  - User clicks Allow / Deny
        ↓
If ALLOWED → INPUT CONTROLLER executes the action
        ↓
New screenshot taken → loop repeats until task complete
```

This is a **perception → plan → approve → act → perceive** loop. It repeats until Claude says the task is done or the user stops it.

---

## FILES TO CREATE / MODIFY

### New Files (Create These)

```
src/computer_use/
├── __init__.py
├── screenshot.py          # Capture screen, specific window, region
├── input_controller.py    # Mouse and keyboard actions
├── computer_use_agent.py  # The Claude vision loop
└── models.py              # Pydantic models for actions, results

routes/
└── computer_use.py        # FastAPI endpoints for the feature

static/js/
└── computer-use.js        # Frontend approval UI
```

### Existing Files to Modify

```
src/agent_loop.py          # Register computer_use as a new tool
routes/chat.py             # Wire computer_use endpoints
static/index.html          # Add Computer Use tab/button to nav
app.py                     # Import and mount new routes
requirements.txt           # Add mss, pyautogui
```

---

## IMPLEMENTATION — START HERE, DO THIS IN ORDER

### STEP 1: Install dependencies

```bash
pip install mss>=9.0.1          # Fast cross-platform screenshots
pip install pyautogui>=0.9.54   # Mouse and keyboard control
pip install pillow>=10.0.0       # Image processing (probably already installed)
```

Add to `requirements.txt`.

**macOS only:** pyautogui needs accessibility permissions. User must go to System Settings → Privacy → Accessibility and allow the terminal/app.

**Linux only:** May need `python3-tk` and `python3-xlib` (`sudo apt install python3-tk python3-xlib`)

---

### STEP 2: Screenshot module (`src/computer_use/screenshot.py`)

```python
import mss
import mss.tools
from PIL import Image
import base64
import io
from dataclasses import dataclass
from typing import Optional

@dataclass
class ScreenshotResult:
    base64_image: str        # For Claude API
    width: int
    height: int
    monitor_index: int

def take_screenshot(monitor: int = 1, region: Optional[dict] = None) -> ScreenshotResult:
    """
    Take a screenshot. monitor=0 is all monitors combined.
    region = {"top": 0, "left": 0, "width": 800, "height": 600}
    Returns base64-encoded PNG for Claude API.
    """
    with mss.mss() as sct:
        if region:
            img = sct.grab(region)
        else:
            img = sct.grab(sct.monitors[monitor])
        
        # Convert to PIL for resize (keep under 1MB for API)
        pil_img = Image.frombytes("RGB", img.size, img.bgra, "raw", "BGRX")
        
        # Resize if too large (Claude vision handles up to 1568px on longest side)
        max_dim = 1568
        if pil_img.width > max_dim or pil_img.height > max_dim:
            pil_img.thumbnail((max_dim, max_dim), Image.LANCZOS)
        
        # Encode to base64
        buffer = io.BytesIO()
        pil_img.save(buffer, format="PNG")
        b64 = base64.standard_b64encode(buffer.getvalue()).decode("utf-8")
        
        return ScreenshotResult(
            base64_image=b64,
            width=pil_img.width,
            height=pil_img.height,
            monitor_index=monitor
        )
```

---

### STEP 3: Input controller (`src/computer_use/input_controller.py`)

```python
import pyautogui
import time
from pydantic import BaseModel
from typing import Literal, Optional

# SAFETY: Never move faster than human speed
pyautogui.PAUSE = 0.3           # 300ms between actions
pyautogui.FAILSAFE = True       # Move mouse to corner to abort

class Action(BaseModel):
    type: Literal["click", "double_click", "right_click", "move", 
                  "type", "key", "drag", "scroll", "screenshot", "wait"]
    x: Optional[int] = None           # Screen coordinates
    y: Optional[int] = None
    text: Optional[str] = None        # For type action
    key: Optional[str] = None         # For key action e.g. "ctrl+c", "enter"
    end_x: Optional[int] = None       # For drag
    end_y: Optional[int] = None
    scroll_direction: Optional[Literal["up", "down", "left", "right"]] = None
    scroll_amount: Optional[int] = 3
    wait_seconds: Optional[float] = 1.0
    description: str = ""              # Human-readable: "clicking Submit button"

class ActionResult(BaseModel):
    success: bool
    action: Action
    error: Optional[str] = None

def execute_action(action: Action) -> ActionResult:
    """Execute a single action. Called only AFTER user approves."""
    try:
        if action.type == "click":
            pyautogui.click(action.x, action.y)
        
        elif action.type == "double_click":
            pyautogui.doubleClick(action.x, action.y)
        
        elif action.type == "right_click":
            pyautogui.rightClick(action.x, action.y)
        
        elif action.type == "move":
            pyautogui.moveTo(action.x, action.y, duration=0.3)
        
        elif action.type == "type":
            pyautogui.typewrite(action.text, interval=0.05)
        
        elif action.type == "key":
            pyautogui.hotkey(*action.key.split("+"))
        
        elif action.type == "drag":
            pyautogui.dragTo(action.end_x, action.end_y, duration=0.5)
        
        elif action.type == "scroll":
            clicks = action.scroll_amount if action.scroll_direction == "down" else -action.scroll_amount
            pyautogui.scroll(clicks, x=action.x, y=action.y)
        
        elif action.type == "wait":
            time.sleep(action.wait_seconds)
        
        return ActionResult(success=True, action=action)
    
    except Exception as e:
        return ActionResult(success=False, action=action, error=str(e))
```

---

### STEP 4: The Computer Use Agent (`src/computer_use/computer_use_agent.py`)

This is the core loop. It talks to Claude with vision, gets actions back, sends them to the approval gate, and repeats.

```python
import anthropic
import json
from typing import AsyncGenerator
from .screenshot import take_screenshot
from .input_controller import Action, execute_action
from .models import ComputerUseSession, ApprovalRequest, ApprovalResponse

client = anthropic.AsyncAnthropic()

SYSTEM_PROMPT = """You are controlling a computer on behalf of the user. 
You see screenshots of the screen and must determine what actions to take.

For each step:
1. Look at the screenshot carefully
2. Determine the single next action needed
3. Return ONLY a JSON object with the action

Action format:
{
  "type": "click" | "double_click" | "right_click" | "type" | "key" | "scroll" | "wait" | "done",
  "x": <screen x coordinate, integer>,
  "y": <screen y coordinate, integer>,
  "text": <text to type, string>,
  "key": <key combo like "ctrl+c" or "enter", string>,
  "scroll_direction": "up" | "down",
  "scroll_amount": <integer 1-10>,
  "description": "<plain English: what you are doing and why>",
  "done": <true if task is complete>
}

Rules:
- Return ONLY valid JSON. No explanation text outside the JSON.
- If the task is complete, return {"type": "done", "description": "Task complete: <what was accomplished>"}
- Be precise with coordinates. Click the center of buttons/links.
- If you cannot see clearly or are unsure, use type "wait" to take another screenshot.
- Never take destructive actions (delete files, send emails, make purchases) without explicit task instruction.
"""

async def run_computer_use_step(
    task: str,
    conversation_history: list,
    session_id: str
) -> AsyncGenerator[dict, None]:
    """
    Single step of the computer use loop.
    Yields events: screenshot_taken, action_proposed, waiting_for_approval
    The approval itself happens in the frontend and is submitted via API.
    """
    
    # 1. Take screenshot
    screenshot = take_screenshot()
    yield {"event": "screenshot_taken", "session_id": session_id}
    
    # 2. Build message for Claude
    messages = conversation_history + [{
        "role": "user",
        "content": [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": screenshot.base64_image
                }
            },
            {
                "type": "text",
                "text": f"Current task: {task}\n\nWhat is the next single action to take? Return JSON only."
            }
        ]
    }]
    
    # 3. Ask Claude what to do
    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=messages
    )
    
    raw_text = response.content[0].text.strip()
    
    # 4. Parse Claude's action
    try:
        # Strip markdown code fences if present
        if raw_text.startswith("```"):
            raw_text = raw_text.split("```")[1]
            if raw_text.startswith("json"):
                raw_text = raw_text[4:]
        action_data = json.loads(raw_text)
    except json.JSONDecodeError:
        yield {"event": "error", "message": f"Claude returned invalid JSON: {raw_text}"}
        return
    
    # 5. If done, signal completion
    if action_data.get("type") == "done":
        yield {
            "event": "task_complete",
            "session_id": session_id,
            "description": action_data.get("description", "Task complete")
        }
        return
    
    # 6. Build Action object
    action = Action(**{k: v for k, v in action_data.items() if k in Action.model_fields})
    
    # 7. Yield approval request — frontend will show this to user
    yield {
        "event": "approval_required",
        "session_id": session_id,
        "action": action.model_dump(),
        "screenshot_b64": screenshot.base64_image,
        "screenshot_width": screenshot.width,
        "screenshot_height": screenshot.height,
        "description": action.description
    }
    # Loop pauses here. Frontend handles approval. 
    # Next step triggered by POST /api/computer-use/{session_id}/approve
```

---

### STEP 5: FastAPI routes (`routes/computer_use.py`)

```python
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import asyncio
import json
from src.computer_use.computer_use_agent import run_computer_use_step
from src.computer_use.input_controller import Action, execute_action
from src.computer_use.models import SessionStore  # simple in-memory store

router = APIRouter(prefix="/api/computer-use", tags=["computer-use"])

# In-memory session store (replace with Redis for production)
sessions: dict = {}

class StartTaskRequest(BaseModel):
    task: str
    session_id: str = None

class ApprovalRequest(BaseModel):
    approved: bool
    edited_action: dict = None   # If user edits the action before approving

@router.post("/start")
async def start_task(req: StartTaskRequest):
    """Start a new computer use task."""
    session_id = req.session_id or str(__import__("uuid").uuid4())
    sessions[session_id] = {
        "task": req.task,
        "history": [],
        "status": "running",
        "pending_action": None
    }
    return {"session_id": session_id}

@router.get("/stream/{session_id}")
async def stream_session(session_id: str):
    """SSE stream for a session. Frontend subscribes to this."""
    if session_id not in sessions:
        raise HTTPException(404, "Session not found")
    
    async def event_generator():
        session = sessions[session_id]
        async for event in run_computer_use_step(
            task=session["task"],
            conversation_history=session["history"],
            session_id=session_id
        ):
            if event["event"] == "approval_required":
                session["pending_action"] = event
                session["status"] = "waiting_approval"
            yield f"data: {json.dumps(event)}\n\n"
            await asyncio.sleep(0.01)
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")

@router.post("/approve/{session_id}")
async def approve_action(session_id: str, req: ApprovalRequest):
    """User approves or denies the pending action."""
    if session_id not in sessions:
        raise HTTPException(404, "Session not found")
    
    session = sessions[session_id]
    pending = session.get("pending_action")
    
    if not pending:
        raise HTTPException(400, "No pending action")
    
    if req.approved:
        # Execute the action
        action_data = req.edited_action or pending["action"]
        action = Action(**action_data)
        result = execute_action(action)
        
        # Add to history
        session["history"].append({
            "role": "assistant",
            "content": json.dumps({"action": action_data})
        })
        session["history"].append({
            "role": "user", 
            "content": f"Action executed: {result.success}. {'Error: ' + result.error if result.error else 'Success.'}"
        })
        
        session["pending_action"] = None
        session["status"] = "running"
        
        return {"executed": True, "result": result.model_dump()}
    else:
        # Denied — tell Claude
        session["history"].append({
            "role": "user",
            "content": f"The user denied this action: {pending['action']['description']}. Try a different approach."
        })
        session["pending_action"] = None
        session["status"] = "running"
        return {"executed": False}

@router.delete("/stop/{session_id}")
async def stop_session(session_id: str):
    """Stop a running session."""
    if session_id in sessions:
        sessions[session_id]["status"] = "stopped"
        del sessions[session_id]
    return {"stopped": True}
```

---

### STEP 6: Frontend approval UI (`static/js/computer-use.js`)

The Odysseus frontend is vanilla JS. Add a new panel that:

1. Shows when a computer use session is active
2. Displays the current screenshot with the proposed action overlaid
3. Shows the action description in plain English
4. Has Allow / Deny / Edit buttons

Key UI elements needed:

```html
<!-- Add to index.html nav -->
<button id="computer-use-btn" onclick="openComputerUse()">
  🖥️ Computer Use
</button>

<!-- Panel (hidden by default) -->
<div id="computer-use-panel" style="display:none">
  
  <!-- Task input -->
  <div id="cu-task-input">
    <textarea id="cu-task" placeholder="What should Claude do on your PC?"></textarea>
    <button onclick="startComputerUseTask()">Start</button>
  </div>
  
  <!-- Active session view -->
  <div id="cu-session" style="display:none">
    
    <!-- Screenshot with action marker -->
    <div id="cu-screenshot-container">
      <img id="cu-screenshot" />
      <div id="cu-action-marker"></div>  <!-- Red dot showing where Claude will click -->
    </div>
    
    <!-- Approval card -->
    <div id="cu-approval-card">
      <p id="cu-action-description"></p>
      <div class="cu-buttons">
        <button id="cu-allow" onclick="approveAction(true)">✅ Allow</button>
        <button id="cu-deny" onclick="approveAction(false)">❌ Deny</button>
        <button id="cu-edit" onclick="editAction()">✏️ Edit</button>
        <button id="cu-stop" onclick="stopSession()">⏹️ Stop</button>
      </div>
    </div>
    
    <!-- Action log -->
    <div id="cu-log"></div>
  </div>
</div>
```

```javascript
// computer-use.js

let currentSessionId = null;
let pendingAction = null;
let eventSource = null;

async function startComputerUseTask() {
    const task = document.getElementById("cu-task").value.trim();
    if (!task) return;
    
    // Start session
    const res = await fetch("/api/computer-use/start", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({ task })
    });
    const data = await res.json();
    currentSessionId = data.session_id;
    
    document.getElementById("cu-task-input").style.display = "none";
    document.getElementById("cu-session").style.display = "block";
    
    // Subscribe to SSE stream
    subscribeToSession(currentSessionId);
    triggerNextStep();
}

function subscribeToSession(sessionId) {
    eventSource = new EventSource(`/api/computer-use/stream/${sessionId}`);
    
    eventSource.onmessage = (e) => {
        const event = JSON.parse(e.data);
        handleSessionEvent(event);
    };
}

async function triggerNextStep() {
    // Trigger the next step by hitting stream endpoint
    // (The SSE connection handles events automatically)
}

function handleSessionEvent(event) {
    if (event.event === "screenshot_taken") {
        logAction("📸 Taking screenshot...");
    }
    
    else if (event.event === "approval_required") {
        pendingAction = event;
        showApprovalCard(event);
    }
    
    else if (event.event === "task_complete") {
        logAction(`✅ ${event.description}`);
        resetSession();
    }
    
    else if (event.event === "error") {
        logAction(`❌ Error: ${event.message}`);
    }
}

function showApprovalCard(event) {
    // Show screenshot
    const img = document.getElementById("cu-screenshot");
    img.src = `data:image/png;base64,${event.screenshot_b64}`;
    
    // Show action marker (red dot at click position)
    if (event.action.x && event.action.y) {
        const marker = document.getElementById("cu-action-marker");
        const scaleX = img.clientWidth / event.screenshot_width;
        const scaleY = img.clientHeight / event.screenshot_height;
        marker.style.left = `${event.action.x * scaleX}px`;
        marker.style.top = `${event.action.y * scaleY}px`;
        marker.style.display = "block";
    }
    
    // Show description
    document.getElementById("cu-action-description").textContent = 
        `Claude wants to: ${event.description}`;
    
    // Show approval card
    document.getElementById("cu-approval-card").style.display = "block";
    
    logAction(`⏳ Waiting for approval: ${event.description}`);
}

async function approveAction(approved) {
    document.getElementById("cu-approval-card").style.display = "none";
    document.getElementById("cu-action-marker").style.display = "none";
    
    const res = await fetch(`/api/computer-use/approve/${currentSessionId}`, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({ approved })
    });
    
    const data = await res.json();
    if (approved) {
        logAction(`✅ Executed: ${pendingAction.description}`);
    } else {
        logAction(`🚫 Denied: ${pendingAction.description}`);
    }
    
    pendingAction = null;
    
    // Trigger next step
    if (currentSessionId) {
        triggerNextStep();
    }
}

function logAction(message) {
    const log = document.getElementById("cu-log");
    const entry = document.createElement("div");
    entry.textContent = `${new Date().toLocaleTimeString()} — ${message}`;
    log.prepend(entry);
}

async function stopSession() {
    if (currentSessionId) {
        await fetch(`/api/computer-use/stop/${currentSessionId}`, { method: "DELETE" });
    }
    if (eventSource) eventSource.close();
    resetSession();
}

function resetSession() {
    currentSessionId = null;
    pendingAction = null;
    document.getElementById("cu-task-input").style.display = "block";
    document.getElementById("cu-session").style.display = "none";
    document.getElementById("cu-task").value = "";
}
```

---

### STEP 7: Wire into Odysseus

In `app.py`, add:
```python
from routes.computer_use import router as computer_use_router
app.include_router(computer_use_router)
```

In `requirements.txt`, add:
```
mss>=9.0.1
pyautogui>=0.9.54
```

In `static/index.html`, add the computer use panel HTML and script import.

---

## WHAT THE OLD 6-PHASE DOCS GOT WRONG (IGNORE THESE PARTS)

The previous planning documents described a complex standalone system. Ignore the following from those docs:

- ❌ **The separate FastAPI backend** — Odysseus already has one. Use it.
- ❌ **The React/TypeScript frontend** — Odysseus uses vanilla JS. Match it.
- ❌ **The "World Model" service** — Over-engineered. pyautogui + mss is sufficient to start.
- ❌ **Phase 1-6 as a standalone build** — These phases should be features within Odysseus, not a parallel project.
- ❌ **The Prometheus/Grafana/ELK monitoring stack** — Not needed now. Odysseus has logging. Use it.
- ❌ **The 12-week team timeline** — This is a one-person project. The MVP above can be built in 1-2 weeks.
- ❌ **pywinauto for accessibility tree** — Start with screenshot + Claude vision. Add accessibility tree later only if vision accuracy is insufficient.

**What the old docs got right:**
- ✅ Approval gate before every action — mandatory, build it
- ✅ Action log and history — build it
- ✅ Rollback/undo for destructive actions — build it in v2
- ✅ Memory of past workflows — good idea for v2
- ✅ Safety-first mindset — always

---

## BUILD ORDER (DO THIS, IN THIS ORDER)

```
Week 1:
  [ ] Install mss, pyautogui — verify screenshot works on this OS
  [ ] Build screenshot.py — test it takes and returns a clean base64 PNG
  [ ] Build input_controller.py — test click/type/key work safely
  [ ] Build basic computer_use_agent.py — test Claude interprets a screenshot correctly
  [ ] Build routes/computer_use.py — test start/approve/stop endpoints with curl
  
Week 2:
  [ ] Build frontend approval UI in static/js/computer-use.js
  [ ] Wire into index.html
  [ ] Wire router into app.py
  [ ] End-to-end test: give Claude a simple task, approve actions, verify it works
  [ ] Test on 3 real tasks: open a browser, search something, copy the result back

After Week 2 (v2 features):
  [ ] Rollback log (record what changed, allow undo)
  [ ] Session history saved to SQLite (already exists in Odysseus)
  [ ] Multi-monitor support
  [ ] "Supervised mode" (auto-approve low-risk actions like scrolling/reading)
  [ ] Accessibility tree for more precise element targeting
```

---

## SAFETY RULES — NON-NEGOTIABLE

These must be in the code, not just in docs:

1. **pyautogui.FAILSAFE = True** — always. Move mouse to top-left corner to emergency stop.
2. **pyautogui.PAUSE = 0.3** — always. Never execute faster than 3 actions/second.
3. **Every action requires user approval** — no exceptions in v1. No auto-approve.
4. **Destructive action detection** — if the action description contains words like "delete", "remove", "format", "send", "purchase", "confirm", "submit payment" — flag it with an extra warning in the approval card.
5. **Session timeout** — if no approval received in 5 minutes, pause the session.
6. **Screenshot privacy** — remind the user: screenshots are sent to Anthropic's API. Don't run computer use while sensitive info (passwords, banking) is on screen.

---

## HOW TO TEST THAT IT'S WORKING

Start with these tasks in order of complexity:

1. **"Open Notepad and type Hello World"** — tests click + type
2. **"Open a browser and go to google.com"** — tests app launch + URL nav
3. **"Search for the weather in Athens on Google and tell me what it says"** — tests read + report
4. **"Open the calculator and compute 347 × 28"** — tests multi-step task
5. **"Find all .txt files on the Desktop and list their names"** — tests file system + shell

If all 5 work reliably, the system is functional.

---

## QUESTIONS TO ASK IF YOU GET STUCK

- **Screenshot not working?** → Check OS permissions. On macOS: System Settings → Privacy → Screen Recording. On Linux: check if running in headless mode (won't work, needs display).
- **pyautogui clicking wrong location?** → Check monitor scaling/DPI. `pyautogui.size()` should match actual screen resolution. On HiDPI screens, may need to divide coordinates by scale factor.
- **Claude returning bad JSON?** → The system prompt is strict about JSON-only output. If still failing, add a JSON extraction regex as fallback before raising the error.
- **SSE stream not connecting?** → Check CORS settings in Odysseus. Check that the stream endpoint returns `media_type="text/event-stream"`.
- **Actions happening but nothing visible?** → The window being controlled may not be in focus. Add a `pyautogui.click(x, y)` to focus the window first before typing.

---

## THE GOAL IN PLAIN ENGLISH

When this is done, the user should be able to type in Odysseus:

> "Go to my email, find the invoice from last week, download it, and put it in my Documents folder"

And Claude will:
1. Take a screenshot
2. See the current state of the screen
3. Propose: "Open email client" → user approves
4. Execute: clicks email app in taskbar
5. Take another screenshot
6. Propose: "Search for invoices" → user approves
7. ...and so on until the task is done

The user stays in control. Every action is visible. Nothing happens without permission.

**That is the project. Build it.**

---

*This document supersedes all previous planning docs (phases 1-9) for the purpose of implementation. Those docs describe a more complex standalone system. This document describes the correct, integrated approach: extend Odysseus, don't replace it.*
