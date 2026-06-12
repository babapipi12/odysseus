# ODYSSEUS COMPUTER USE — MASTER EXECUTION GUIDE
**Version:** 1.0  
**Purpose:** Tell you exactly what to do, in what order  
**Time to read:** 5 minutes  
**Time to implement:** 2 weeks (MVP)

---

## THREE DOCUMENTS. ONE MISSION.

You now have three companion documents. They work together.

### Document 1: ODYSSEUS_AI_BRIEFING.md
**What:** The complete blueprint for building the feature  
**Who:** Read this first. Feed it to any AI helping you.  
**Contains:** Architecture, working code for every module, build order  
**Length:** ~3,500 lines of code + explanation  
**Read time:** 1-2 hours (skim the code, read the prose)

### Document 2: CRITICAL_DEPENDENCIES_SKILLS_AGENTS.md
**What:** Everything you need to install and know  
**Who:** Read this to set up your environment  
**Contains:** Packages, repos, system dependencies, skills, checklists  
**Length:** ~500 lines of checklists and tables  
**Read time:** 30 minutes

### Document 3: This File
**What:** How to use documents 1 & 2 and execute the project  
**Who:** You, right now  
**Contains:** Reading order, what to do when, what each document is for  
**Length:** This file (quick reference)

---

## EXECUTION PATH (DO THIS, IN THIS ORDER)

### PHASE 0: Setup (Today) — 2 hours

**Goal:** Get your machine ready to code.

1. **Read this file** (you're doing it now) — 5 min
2. **Read CRITICAL_DEPENDENCIES_SKILLS_AGENTS.md** — 20 min
3. **Run the installation checklist from CRITICAL_DEPENDENCIES_SKILLS_AGENTS.md**
   - Install Python 3.11+
   - Install mss, pyautogui, Pillow
   - Verify all imports work
   - Grant OS permissions (macOS/Linux)
4. **Verify Odysseus runs** — 30 min
   ```bash
   cd odysseus
   python -m uvicorn app:app --reload --host 127.0.0.1 --port 7000
   # Open http://localhost:7000 in browser
   ```
5. **Set up code editor** (VS Code recommended) — 30 min
6. **Bookmark GitHub repos** from CRITICAL_DEPENDENCIES_SKILLS_AGENTS.md

**Exit Criteria:** 
- Python 3.11+ works
- `import mss; import pyautogui` works
- Odysseus loads in browser at localhost:7000
- VS Code or editor open with Odysseus code

---

### PHASE 1: Understanding (Tomorrow) — 3 hours

**Goal:** Know exactly what you're building before you build it.

1. **Read ODYSSEUS_AI_BRIEFING.md in full** — 2 hours
   - Read the intro sections (WHAT THIS PROJECT IS, WHAT ODYSSEUS ALREADY IS, WHAT IS MISSING)
   - Don't try to memorize the code, just understand the concepts
   - Read the architecture section carefully
   - Read FILES TO CREATE / MODIFY
   
2. **Skim the code sections** — 30 min
   - Don't copy-paste yet
   - Just see what's there and where it goes
   - Note: These are templates, not final code
   
3. **Read SAFETY RULES and HOW TO TEST sections** — 30 min
   - Understand what you cannot do
   - Understand success criteria

**Exit Criteria:**
- You can explain the architecture in one sentence
- You understand what screenshot → Claude → approve → execute means
- You know what files you need to create
- You know where those files go in Odysseus

---

### PHASE 2: Environment Setup (Day 3) — 4 hours

**Goal:** Create the file structure and get the scaffolding in place.

1. **Create directory structure** (from ODYSSEUS_AI_BRIEFING.md section "FILES TO CREATE")
   ```bash
   cd odysseus
   mkdir -p src/computer_use
   mkdir -p routes  # might already exist
   # Should already have static/js/
   ```

2. **Create stub Python files** with docstrings only:
   ```bash
   touch src/computer_use/__init__.py
   touch src/computer_use/screenshot.py
   touch src/computer_use/input_controller.py
   touch src/computer_use/computer_use_agent.py
   touch src/computer_use/models.py
   touch routes/computer_use.py
   ```

3. **Create stub JavaScript file**:
   ```bash
   touch static/js/computer-use.js
   ```

4. **Commit to Git** (if using version control)
   ```bash
   git add .
   git commit -m "feat: scaffold computer use module"
   ```

**Exit Criteria:**
- File structure matches the briefing
- All stub files created
- Odysseus still runs without errors

---

### PHASE 3: Implementation (Days 4-10) — 40 hours

**Goal:** Build the feature, step by step.

**Read the "IMPLEMENTATION — START HERE, DO THIS IN ORDER" section in ODYSSEUS_AI_BRIEFING.md**

Implement in this exact order:

#### Step 1: Screenshot Module (Day 4)
- Copy the code from briefing section "STEP 2: Screenshot module"
- Paste into `src/computer_use/screenshot.py`
- Test:
  ```python
  from src.computer_use.screenshot import take_screenshot
  s = take_screenshot()
  print(f"{s.width}x{s.height} pixels")
  ```

#### Step 2: Input Controller (Day 5)
- Copy the code from briefing section "STEP 3: Input controller"
- Paste into `src/computer_use/input_controller.py`
- Test (carefully):
  ```python
  from src.computer_use.input_controller import Action, execute_action
  action = Action(type="move", x=500, y=500, description="Move mouse to center")
  result = execute_action(action)
  print(result)
  ```

#### Step 3: Computer Use Agent (Days 6-7)
- Copy the code from briefing section "STEP 4: The Computer Use Agent"
- Paste into `src/computer_use/computer_use_agent.py`
- This is the brain. Read it carefully before pasting.
- Test:
  ```python
  # Run in async context
  import asyncio
  from src.computer_use.computer_use_agent import run_computer_use_step
  
  async def test():
      async for event in run_computer_use_step("Move mouse to center", [], "test"):
          print(event["event"])
  
  asyncio.run(test())
  ```

#### Step 4: FastAPI Routes (Day 8)
- Copy the code from briefing section "STEP 5: FastAPI routes"
- Paste into `routes/computer_use.py`
- Test endpoints with curl or Postman:
  ```bash
  curl -X POST http://localhost:7000/api/computer-use/start \
    -H "Content-Type: application/json" \
    -d '{"task":"Test task"}'
  ```

#### Step 5: Modify Core Files (Day 9)
- Edit `app.py`:
  ```python
  # Add near top
  from routes.computer_use import router as computer_use_router
  
  # Add near app definition
  app.include_router(computer_use_router)
  ```

- Edit `requirements.txt` (add):
  ```
  mss>=9.0.1
  pyautogui>=0.9.54
  ```

#### Step 6: Frontend UI (Day 10)
- Copy the HTML code from briefing section "STEP 6: Frontend approval UI"
- Paste the `<div id="computer-use-panel">` section into `static/index.html`
- Copy the JavaScript from the same section
- Paste into `static/js/computer-use.js`
- Add to index.html nav:
  ```html
  <button id="computer-use-btn" onclick="openComputerUse()">🖥️ Computer Use</button>
  ```

- Add to index.html before closing body:
  ```html
  <script src="js/computer-use.js"></script>
  ```

**Exit Criteria:**
- All code pasted in correct files
- Odysseus still runs: `python -m uvicorn app:app --reload`
- No import errors
- Endpoints respond to curl requests
- Frontend loads without JavaScript errors (check browser console)

---

### PHASE 4: Testing (Days 11-14) — 16 hours

**Goal:** Verify everything works with real tasks.

**Read the "HOW TO TEST THAT IT'S WORKING" section in ODYSSEUS_AI_BRIEFING.md**

Test in this order of complexity:

#### Test 1: Screenshot Works
```python
from src.computer_use.screenshot import take_screenshot
s = take_screenshot()
assert s.width > 0
assert s.height > 0
assert len(s.base64_image) > 1000
print("✓ Screenshots work")
```

#### Test 2: Input Control Works (CAREFULLY!)
```python
from src.computer_use.input_controller import Action, execute_action

# Test move (safe)
action = Action(type="move", x=100, y=100, description="Test move")
result = execute_action(action)
assert result.success
print("✓ Mouse move works")

# Test type (do this with Notepad open)
action = Action(type="type", text="hello", description="Type hello")
result = execute_action(action)
assert result.success
print("✓ Typing works")
```

#### Test 3: API Endpoints Work
```bash
# Start Odysseus
python -m uvicorn app:app --reload

# In another terminal:
curl -X POST http://localhost:7000/api/computer-use/start \
  -H "Content-Type: application/json" \
  -d '{"task":"Test"}'
# Should get back a session ID

curl http://localhost:7000/api/computer-use/stream/{SESSION_ID}
# Should get SSE stream (Ctrl+C to stop)
```

#### Test 4: Full End-to-End Test
1. Open Odysseus in browser at http://localhost:7000
2. Click "🖥️ Computer Use" button
3. Type task: "Move mouse to the center of the screen"
4. Click "Start"
5. Should see:
   - Screenshot taken
   - "Waiting for approval: Move mouse to center"
   - Allow/Deny buttons
6. Click "Allow"
7. Should see:
   - "Executed: Move mouse to center"
   - Action log updated
   - Ready for next action

#### Test 5: Real Tasks (The Five Test Tasks)

From ODYSSEUS_AI_BRIEFING.md "HOW TO TEST THAT IT'S WORKING":

```
Task 1: "Open Notepad and type Hello World"
  Expected: Notepad opens, text appears
  
Task 2: "Open a browser and go to google.com"
  Expected: Browser opens, navigates to Google
  
Task 3: "Search for the weather in Athens on Google and tell me what it says"
  Expected: Search executed, result visible
  
Task 4: "Open the calculator and compute 347 × 28"
  Expected: Calculator opens, result shown
  
Task 5: "Find all .txt files on the Desktop and list their names"
  Expected: Files found and listed
```

**Success Criteria:** All 5 tasks complete with >80% success rate

---

## QUICK REFERENCE: WHAT EACH DOCUMENT IS FOR

### When You Need to...

**"I'm building computer use. Where's the code?"**  
→ ODYSSEUS_AI_BRIEFING.md, section "IMPLEMENTATION"

**"I'm stuck. What should I install?"**  
→ CRITICAL_DEPENDENCIES_SKILLS_AGENTS.md, section "QUICK REFERENCE — WHAT TO INSTALL RIGHT NOW"

**"What am I even building?"**  
→ ODYSSEUS_AI_BRIEFING.md, sections "WHAT THIS PROJECT ACTUALLY IS" and "ARCHITECTURE"

**"My code crashed. Did I do something wrong?"**  
→ ODYSSEUS_AI_BRIEFING.md, section "QUESTIONS TO ASK IF YOU GET STUCK"

**"What Python packages do I need?"**  
→ CRITICAL_DEPENDENCIES_SKILLS_AGENTS.md, section "PART 1: PYTHON PACKAGES"

**"What files do I need to create?"**  
→ ODYSSEUS_AI_BRIEFING.md, section "FILES TO CREATE / MODIFY"

**"What do I test first?"**  
→ ODYSSEUS_AI_BRIEFING.md, section "HOW TO TEST THAT IT'S WORKING"

**"I need to learn FastAPI/Python async/etc."**  
→ CRITICAL_DEPENDENCIES_SKILLS_AGENTS.md, section "PART 5: SKILLS & KNOWLEDGE REQUIRED"

---

## FEEDING THESE DOCUMENTS TO AN AI

If you're asking Claude / GPT-4o / another AI for help:

1. **First message:** Attach ODYSSEUS_AI_BRIEFING.md and say:
   ```
   "Here's my project blueprint. I need your help implementing this.
   First, acknowledge you understand the architecture and the build order.
   Then ask clarifying questions."
   ```

2. **Follow-up:** If the AI gets confused:
   ```
   "Refer to ODYSSEUS_AI_BRIEFING.md. It is the source of truth.
   If the docs say to do X and you suggested Y, follow the docs."
   ```

3. **For specifics:** Quote the exact section you're confused about:
   ```
   "Help me implement STEP 2 from ODYSSEUS_AI_BRIEFING.md.
   Here's the code template: [paste code]
   I'm stuck at [specific line]. How do I fix it?"
   ```

---

## TIMELINE SUMMARY

| Phase | What | Days | Cumulative | Status |
|-------|------|------|-----------|--------|
| **0** | Setup & install | 1 | 1 day | ☐ |
| **1** | Read & understand | 1 | 2 days | ☐ |
| **2** | File structure | 1 | 3 days | ☐ |
| **3** | Implement code | 7 | 10 days | ☐ |
| **4** | Test & verify | 4 | 14 days | ☐ |
| **Buffer** | Fix bugs, optimize | 3 | 17 days | ☐ |
| **MVP READY** | — | — | **~2 weeks** | — |

---

## SUCCESS CRITERIA (FINAL CHECKLIST)

When all of these are ✓, you're done:

```
CODE IMPLEMENTATION:
  [ ] All 6 modules created (screenshot, input_controller, agent, models, routes, frontend)
  [ ] Code pasted from ODYSSEUS_AI_BRIEFING.md
  [ ] No syntax errors (Python test: python -m py_compile src/computer_use/*.py)
  [ ] No import errors (Python test: python -c "from routes.computer_use import router")
  [ ] Odysseus still runs: python -m uvicorn app:app --reload

FUNCTIONALITY:
  [ ] Screenshots work (test with take_screenshot())
  [ ] Input control works (mouse move, type, click)
  [ ] API endpoints respond (/api/computer-use/start works with curl)
  [ ] SSE stream works (can subscribe and receive events)
  [ ] Approval gate works (can approve/deny actions)
  [ ] Frontend UI renders (buttons appear, screenshots show)

TESTS:
  [ ] Test 1: "Open Notepad and type Hello World" — PASS
  [ ] Test 2: "Open a browser and go to google.com" — PASS
  [ ] Test 3: "Search for weather in Athens on Google" — PASS
  [ ] Test 4: "Open calculator and compute 347 × 28" — PASS
  [ ] Test 5: "Find all .txt files on Desktop and list them" — PASS

SAFETY:
  [ ] pyautogui.FAILSAFE = True in code
  [ ] pyautogui.PAUSE = 0.3 in code
  [ ] Every action requires approval before execution
  [ ] Destructive actions flagged in UI
  [ ] Session timeout implemented

DOCUMENTATION:
  [ ] Code has comments explaining key functions
  [ ] README updated with Computer Use feature
  [ ] Developer knows how to run the system
  [ ] All issues logged and tracked

PRODUCTION READY:
  [ ] Error handling for all edge cases
  [ ] No hardcoded values (all in config)
  [ ] Logging works
  [ ] Can run for hours without crashing
  [ ] User can stop a session at any time
```

---

## WHAT HAPPENS NEXT (v2+)

Once the MVP is working:

1. **Rollback log** — Record what changed, allow undo
2. **Session history** — Save to SQLite, replay workflows
3. **Multi-monitor** — Support multiple displays
4. **Supervised mode** — Auto-approve low-risk actions
5. **Accessibility tree** — More precise element targeting
6. **MCP agents** — Wrap computer use as an MCP server
7. **Advanced agents** — Specialized agents for specific domains
8. **Mobile support** — Control PC from phone

But that's after the MVP works. Focus on MVP first.

---

## COMMON PITFALLS (AVOID THESE)

```
DON'T:
  ❌ Try to build rollback before the basic loop works
  ❌ Use accessibility tree before you've verified vision works
  ❌ Build MCP agents before core functionality is solid
  ❌ Over-engineer the approval UI
  ❌ Skip testing on actual hardware
  ❌ Ignore pyautogui.FAILSAFE
  ❌ Let screenshots be larger than 1MB
  ❌ Skip error handling
  ❌ Test on production data (emails, banking)

DO:
  ✅ Follow the briefing exactly
  ✅ Test each step before moving to the next
  ✅ Use simple, explicit code
  ✅ Keep the approval gate mandatory
  ✅ Log everything
  ✅ Use version control (Git)
  ✅ Read all error messages carefully
  ✅ Ask for help when stuck (give full error trace)
  ✅ Take breaks (this is a marathon, not a sprint)
```

---

## GETTING UNSTUCK

### If You're Confused

1. Re-read the relevant section in ODYSSEUS_AI_BRIEFING.md
2. Check CRITICAL_DEPENDENCIES_SKILLS_AGENTS.md for the "QUESTIONS TO ASK" section
3. Run the test code from the briefing (copy-paste exact)
4. If still stuck, ask an AI with the briefing document attached

### If Code Doesn't Work

1. Check the error message carefully
2. Search for that error in ODYSSEUS_AI_BRIEFING.md section "QUESTIONS TO ASK IF YOU GET STUCK"
3. If not there, try:
   - `python -m py_compile src/computer_use/screenshot.py` (syntax errors)
   - `python -c "from src.computer_use.screenshot import take_screenshot"` (import errors)
   - Check that all dependencies are installed: `pip list | grep -E "mss|pyautogui|Pillow|anthropic"`

### If Tests Fail

1. Run tests one at a time, starting with the simplest
2. Add print statements to see what's happening
3. Check that Odysseus is running: `python -m uvicorn app:app --reload`
4. Check browser console for JavaScript errors (F12)
5. Check server logs for Python errors

---

## YOU'RE READY

You have:
- ✅ A complete blueprint (ODYSSEUS_AI_BRIEFING.md)
- ✅ A complete checklist (CRITICAL_DEPENDENCIES_SKILLS_AGENTS.md)
- ✅ A step-by-step path (this file)
- ✅ Everything you need to succeed

**Next step:** Open CRITICAL_DEPENDENCIES_SKILLS_AGENTS.md and run the installation checklist.

**Then:** Open ODYSSEUS_AI_BRIEFING.md and start reading.

**Then:** Start PHASE 2 of this guide.

**Questions?** Reference the documents. They have answers.

**Let's build.** 🚀

---

**Last updated:** Based on ODYSSEUS_AI_BRIEFING.md v1.0  
**For help:** See ODYSSEUS_AI_BRIEFING.md section "QUESTIONS TO ASK IF YOU GET STUCK"  
**Ready to start?** Go to Phase 0 of the EXECUTION PATH above.
