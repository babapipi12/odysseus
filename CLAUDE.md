# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Purpose

Odysseus is an **AI shell** — a self-hosted runtime that gives any AI agent eyes and hands on the machine it runs on. An AI connected to Odysseus can see the screen, control the mouse and keyboard, run shell commands, read and write files, and operate browsers. It works from the Odysseus web UI, from a terminal, from VS Code, or from any HTTP/MCP client.

The core is not a chat app. The chat UI is just one way to interact with the agent loop. The real product is the **tool surface + agentic loop** that any AI can plug into.

---

## Development Commands

### Running the Application
- **Windows (Native)**: `powershell -ExecutionPolicy Bypass -File .\launch-windows.ps1` (creates venv, installs deps, runs setup, starts server — safe to re-run)
- **Manual Start (Windows)**:
  ```powershell
  venv\Scripts\Activate.ps1
  python -m uvicorn app:app --host 127.0.0.1 --port 7000
  ```
- **Must run from the `odysseus/` directory** — uvicorn needs `app:app` to resolve.
- **Docker**: `docker compose up -d --build`

### Testing
- Run all tests: `pytest`
- Run a specific test: `pytest tests/test_file.py`

### Health Check
```bash
curl http://localhost:7000/api/health           # subsystem status
curl http://localhost:7000/api/health/degraded-services  # what's down
```

---

## Architecture

```
app.py                       FastAPI entry — CORS, auth middleware, route registration, startup/shutdown
core/                        auth, database, middleware, constants
src/
  agent_loop.py              The shell heart: multi-round LLM ↔ tool execution loop
  agent_tools.py             Facade: re-exports tool parsing, schemas, execution
  tool_implementations.py    All do_* functions — every tool the agent can call
  tool_execution.py          Routes parsed tool blocks to do_* implementations
  tool_parsing.py            Regex/XML/function-call parsers for LLM output
  tool_schemas.py            FUNCTION_TOOL_SCHEMAS for function-calling APIs
  tool_security.py           Per-owner tool blocklist enforcement
  safety.py                  SafetyController — PC control requires explicit unlock
  ui_intelligence/           Eyes: how the AI perceives the screen and UI
    accessibility_tree.py    Windows UI Automation tree (pywinauto)
    browser_agent.py         Playwright browser: navigate, click, fill, read DOM
    ocr.py                   OCR from image files
    service.py               Coordinator: picks best strategy, fallback chain
  memory/                    Four-layer persistent memory
    memory_manager.py        High-level API: inject + record
    memory_storage.py        SQLite persistence
    memory_models.py         Preference and workflow execution data models
  planning/                  Multi-step plan generation, execution, verification
  computer_use/              Computer Use: screenshot → Claude vision → approve/deny → execute loop
    screenshot.py            mss screen capture → base64 PNG (monitor-aware)
    input_controller.py      pyautogui: click/type/key/drag/scroll/move — sync, run_in_executor in routes
    computer_use_agent.py    One-step loop: screenshot → Claude vision → yield approval_required
    models.py                SessionStore (in-memory, TTL cleanup), ApprovalRequest, ActionResult
  embeddings.py              Embedding provider abstraction (HTTP API or FastEmbed fallback)
  rag_singleton.py           Lazy ChromaDB init with throttled retry
  rate_limiter.py            Sliding-window per-key rate limiter (used by auth + chat)
routes/
  health_routes.py           /api/health, /api/health/degraded-services
  chat_routes.py             /api/chat, /api/chat_stream (rate-limited, 30/min per user)
  session_routes.py          Session CRUD, ownership verification
  model_routes.py            Model discovery, endpoint management
  auth_routes.py             Login, logout, signup, 2FA, API tokens
  diagnostics_routes.py      /api/db/stats, /api/rag/stats, test endpoints (admin only)
  … (one file per feature domain)
services/                    Business logic: docs, memory, search, hwfit (Cookbook)
mcp_servers/                 Built-in MCP servers: memory, RAG, image gen, email
static/                      Web UI — plain HTML/JS/CSS, no build step
```

---

## Core Patterns

### The Agent Loop (`src/agent_loop.py`)
```
User message
  → assemble system prompt (tools + memory injection)
    → stream LLM
      → parse tool blocks from response
        → execute_tool_block() → do_*() implementation
          → format result, append to messages
            → next LLM round (up to MAX_AGENT_ROUNDS=20)
              → yield DONE
```
The loop yields SSE events consumed by `/api/chat_stream`. Memory injection (`MemoryManager`) and workflow recording happen at the start and end of each successful run.

### Tool Execution (`src/tool_execution.py` + `src/tool_implementations.py`)
Each tool is a `do_*` async function. `execute_tool_block()` dispatches by tool name. Tools are declared in `TOOL_TAGS` (fenced-block style) and `FUNCTION_TOOL_SCHEMAS` (function-calling style). Both styles parse to the same `ToolBlock` namedtuple.

### Eyes (`src/ui_intelligence/service.py`)
`run_ui_intelligence(content)` dispatches to:
- `accessibility_tree` / `snapshot` → Windows UI Automation (pywinauto)
- `browser_snapshot` / `browser_navigate` / `browser_click` / `browser_fill` → Playwright
- `ocr` → image → text
- `best_effort` → tries accessibility first, falls back to OCR

### Computer Use (`src/computer_use/`)
```
POST /api/computer-use/start → stream → approve → execute loop

Each call to GET /api/computer-use/stream/{id}:
  1. Takes a screenshot (mss, scaled to ≤1280px wide)
  2. Sends screenshot + task to Claude vision (claude-sonnet-4-6)
  3. Claude returns JSON action: {type, x, y, text, key, description, ...}
  4. Yields approval_required SSE event — frontend shows screenshot + action
  5. User calls POST /api/computer-use/approve/{id} with {approved: true/false}
  6. On approve: execute_action() runs via run_in_executor (non-blocking)
  7. Conversation history grows; caller loops back to /stream for next step
```

SessionStore is in-memory (resets on restart). Sessions expire after 1 hour via
`cleanup_expired_sessions()` called on `/start` and `/sessions`.

Safety: `pyautogui.FAILSAFE = True`, `PAUSE = 0.3`. Destructive actions (description
contains delete/send/remove/purchase) are flagged with `destructive_warning: true`.

### Hands (`do_desktop_control` in `src/tool_implementations.py`)
Full PC control: `screenshot`, `click`, `move`, `drag`, `type`, `press`, `hotkey`, `shell`, `read_file`, `write_file`, `list_dir`, `focus_window`, `launch_app`, `clipboard_get/set`. Requires `pyautogui`, `Pillow`, `pygetwindow`.

Safety gate: `SafetyController` in `src/safety.py`. PC control tools are blocked by default — the AI must call `activate_pc_control()` (or the user enables it in Settings) before `do_desktop_control` executes.

### Auth & Bypass
- **Normal**: session cookie (`odysseus_session`) or Bearer token (`ody_…`)
- **Dev**: `LOCALHOST_BYPASS=true` in `.env` — loopback requests skip auth and are treated as `admin`. Sets `request.state.current_user = "admin"` so downstream route-level checks pass.
- Auth-exempt paths: `/api/health`, `/api/auth/login`, `/api/auth/status`, `/static/…`

### Health (`routes/health_routes.py`)
`GET /api/health` — public, no auth. Checks database, ChromaDB, Ollama, embeddings, SearXNG. Returns `{"status": "healthy|degraded|unhealthy", "uptime_seconds": …, "subsystems": {…}}`.

### Rate Limiting (`src/rate_limiter.py`)
`RateLimiter(max_requests, window_seconds)` — sliding window, keyed by string (IP or username). Auth endpoints: 15 req/min (login), 3 req/5min (signup). Chat endpoints: 30 req/min per user.

---

## Key Files to Know When Fixing Bugs

| Symptom | Look here |
|---|---|
| Tool not executing | `src/tool_parsing.py`, `src/tool_execution.py` |
| Agent loop stuck or not repeating | `src/agent_loop.py` — check `MAX_AGENT_ROUNDS`, `DONE` detection |
| PC control blocked | `src/safety.py` — `SafetyController.is_unlocked()` |
| Screenshot / click not working | `src/tool_implementations.py` — `do_desktop_control` |
| Browser action failing | `src/ui_intelligence/browser_agent.py` — Playwright setup |
| Auth 401 on API call | `app.py` — `AUTH_EXEMPT_EXACT`, `LOCALHOST_BYPASS` logic |
| ChromaDB not connecting | `src/rag_singleton.py` — lazy init, `_RETRY_INTERVAL` |
| Memory not persisting | `src/memory/memory_storage.py`, `src/memory_vector.py` |
| Startup slow (~25s) | Normal — FastEmbed model load + ChromaDB connection attempts |
| Chat 429 errors | `routes/chat_routes.py` — `_chat_limiter` |
| Computer Use not starting | `routes/computer_use.py` — auth check, `SessionStore.create` |
| Screenshot black/fails | `src/computer_use/screenshot.py` — mss monitor index, ANTHROPIC_API_KEY set |
| Action approved but nothing happens | `src/computer_use/input_controller.py` — pyautogui installed? FAILSAFE triggered? |

---

## Deployment Contexts

The agent shell is designed to be embedded anywhere:

- **Odysseus web UI** — the reference implementation. Chat, agent, memory, tools, all wired up.
- **Terminal / CLI** — call `/api/chat` or `/api/chat_stream` directly. Session is a UUID you manage.
- **VS Code** — point a VS Code extension or GitHub Copilot agent at `localhost:7000`. MCP protocol also works.
- **Local website** — embed the frontend via iframe or script, or call the API from JS.
- **Live / hosted site** — use API tokens (scoped), webhooks for async results, or MCP.

---

## Data Layout

All user data is in `data/` (gitignored):

```
data/
  app.db              SQLite — sessions, messages, documents, API tokens, MCP config
  auth.json           Users and password hashes
  sessions.json       In-memory session token persistence
  uploads/            User file uploads
  personal_docs/      Personal document library
  chroma/             ChromaDB vector data
  rag/                RAG collection data
  memory_vectors/     Memory vector store
  screenshots/        last_screen.png from desktop_control screenshot action
  generated_images/   AI image outputs
  deep_research/      Research run artifacts
```

---

## Adding a New Tool

1. Add a `do_mytool(content, owner, session_id)` async function in `src/tool_implementations.py`
2. Register it in `TOOL_TAGS` in `src/constants.py` (fenced-block style) **and/or** in `FUNCTION_TOOL_SCHEMAS` in `src/tool_schemas.py` (function-calling style)
3. Add dispatch in `src/tool_execution.py` — match the tag name to your function
4. If it touches PC resources, check `SafetyController` before executing
