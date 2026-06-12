"""
Comprehensive unit tests for the Computer Use module.

Covers:
  - src/computer_use/models.py       — SessionStore CRUD
  - src/computer_use/input_controller.py — Action, ActionResult, is_destructive, execute_action
  - src/computer_use/screenshot.py   — take_screenshot (mocked mss + PIL)
  - routes/computer_use.py           — route handlers (no TestClient, direct endpoint calls)
  - src/computer_use/computer_use_agent.py — run_computer_use_step async generator

NOTE: pytest-asyncio is configured with asyncio_mode="auto" in pyproject.toml,
so async tests run directly without asyncio.run().
"""

import json
import sys
import types
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

# ---------------------------------------------------------------------------
# Path helpers — project root is already on sys.path via conftest.py
# ---------------------------------------------------------------------------

from src.computer_use.models import SessionStore, ComputerUseSession, ApprovalRequest


# ===========================================================================
# Shared fixture: clear SessionStore between every test
# ===========================================================================

@pytest.fixture(autouse=True)
def _clear_session_store():
    """Ensure SessionStore._sessions is empty before and after each test."""
    SessionStore._sessions.clear()
    yield
    SessionStore._sessions.clear()


# ===========================================================================
# 1. SessionStore
# ===========================================================================

class TestSessionStoreCreate:
    def test_create_returns_dict_with_task(self):
        session = SessionStore.create("abc", "Open a browser")
        assert session["task"] == "Open a browser"

    def test_create_initial_status_is_running(self):
        session = SessionStore.create("abc", "some task")
        assert session["status"] == "running"

    def test_create_initial_history_is_empty_list(self):
        session = SessionStore.create("abc", "some task")
        assert session["history"] == []

    def test_create_initial_pending_action_is_none(self):
        session = SessionStore.create("abc", "some task")
        assert session["pending_action"] is None

    def test_create_stores_session_by_id(self):
        SessionStore.create("my-id", "task")
        assert "my-id" in SessionStore._sessions

    def test_create_records_created_at_timestamp(self):
        import time
        before = time.time()
        session = SessionStore.create("ts-id", "task")
        after = time.time()
        assert "created_at" in session
        assert before <= session["created_at"] <= after


class TestSessionStoreGet:
    def test_get_returns_session_for_known_id(self):
        SessionStore.create("x", "do something")
        session = SessionStore.get("x")
        assert session is not None
        assert session["task"] == "do something"

    def test_get_returns_none_for_unknown_id(self):
        result = SessionStore.get("nonexistent-id")
        assert result is None

    def test_get_returns_none_when_store_is_empty(self):
        assert SessionStore.get("anything") is None


class TestSessionStoreDelete:
    def test_delete_removes_existing_session(self):
        SessionStore.create("del-me", "task")
        SessionStore.delete("del-me")
        assert SessionStore.get("del-me") is None

    def test_delete_is_idempotent_for_missing_id(self):
        # Should not raise
        SessionStore.delete("ghost-id")

    def test_delete_only_removes_target_session(self):
        SessionStore.create("keep", "stay")
        SessionStore.create("drop", "go")
        SessionStore.delete("drop")
        assert SessionStore.get("keep") is not None
        assert SessionStore.get("drop") is None


class TestSessionStoreAll:
    def test_all_returns_empty_dict_when_no_sessions(self):
        result = SessionStore.all()
        assert result == {}

    def test_all_returns_all_created_sessions(self):
        SessionStore.create("s1", "task one")
        SessionStore.create("s2", "task two")
        result = SessionStore.all()
        assert "s1" in result
        assert "s2" in result
        assert len(result) == 2

    def test_all_returns_live_reference(self):
        """Mutations to the returned dict are reflected in the store."""
        SessionStore.create("live", "task")
        result = SessionStore.all()
        result["live"]["status"] = "complete"
        assert SessionStore.get("live")["status"] == "complete"


# ===========================================================================
# 2. input_controller — Action, ActionResult, is_destructive, execute_action
# ===========================================================================

from src.computer_use.input_controller import (
    Action,
    ActionResult,
    is_destructive,
)


class TestIsDestructive:
    def _action(self, description: str) -> Action:
        return Action(type="click", description=description)

    def test_returns_true_for_delete_keyword(self):
        assert is_destructive(self._action("delete the file")) is True

    def test_returns_true_for_send_keyword(self):
        assert is_destructive(self._action("send the email now")) is True

    def test_returns_true_for_remove_keyword(self):
        assert is_destructive(self._action("remove all items")) is True

    def test_returns_true_for_purchase_keyword(self):
        assert is_destructive(self._action("confirm purchase")) is True

    def test_returns_true_case_insensitive(self):
        assert is_destructive(self._action("DELETE the record")) is True
        assert is_destructive(self._action("SEND message")) is True

    def test_returns_false_for_benign_description(self):
        assert is_destructive(self._action("click the OK button")) is False

    def test_returns_false_for_empty_description(self):
        assert is_destructive(self._action("")) is False

    def test_returns_false_for_screenshot_action(self):
        assert is_destructive(self._action("take a screenshot of the screen")) is False

    def test_returns_false_for_scroll_action(self):
        assert is_destructive(self._action("scroll down to see more content")) is False


class TestExecuteActionPyautogui:
    """Test execute_action with pyautogui mocked."""

    def _make_mock_pyautogui(self):
        mock_pg = MagicMock()
        mock_pg.FAILSAFE = True
        mock_pg.PAUSE = 0.3
        return mock_pg

    def test_execute_action_returns_failure_when_pyautogui_unavailable(self, monkeypatch):
        import src.computer_use.input_controller as ic_mod
        monkeypatch.setattr(ic_mod, "_PYAUTOGUI_AVAILABLE", False)

        action = Action(type="click", x=100, y=200, description="click button")
        result = ic_mod.execute_action(action)

        assert result.success is False
        assert result.error is not None
        assert "pyautogui" in result.error.lower()

    def test_execute_action_click_calls_pyautogui_click(self, monkeypatch):
        mock_pg = self._make_mock_pyautogui()
        import src.computer_use.input_controller as ic_mod
        monkeypatch.setattr(ic_mod, "_PYAUTOGUI_AVAILABLE", True)
        monkeypatch.setattr(ic_mod, "pyautogui", mock_pg)

        action = Action(type="click", x=150, y=250, description="click OK")
        result = ic_mod.execute_action(action)

        mock_pg.click.assert_called_once_with(150, 250)
        assert result.success is True
        assert result.error is None

    def test_execute_action_type_calls_pyautogui_typewrite(self, monkeypatch):
        mock_pg = self._make_mock_pyautogui()
        import src.computer_use.input_controller as ic_mod
        monkeypatch.setattr(ic_mod, "_PYAUTOGUI_AVAILABLE", True)
        monkeypatch.setattr(ic_mod, "pyautogui", mock_pg)

        action = Action(type="type", text="hello world", description="type greeting")
        result = ic_mod.execute_action(action)

        mock_pg.typewrite.assert_called_once_with("hello world", interval=0.05)
        assert result.success is True

    def test_execute_action_key_calls_pyautogui_hotkey(self, monkeypatch):
        mock_pg = self._make_mock_pyautogui()
        import src.computer_use.input_controller as ic_mod
        monkeypatch.setattr(ic_mod, "_PYAUTOGUI_AVAILABLE", True)
        monkeypatch.setattr(ic_mod, "pyautogui", mock_pg)

        action = Action(type="key", key="ctrl+c", description="copy")
        result = ic_mod.execute_action(action)

        mock_pg.hotkey.assert_called_once_with("ctrl", "c")
        assert result.success is True

    def test_execute_action_double_click_calls_doubleClick(self, monkeypatch):
        mock_pg = self._make_mock_pyautogui()
        import src.computer_use.input_controller as ic_mod
        monkeypatch.setattr(ic_mod, "_PYAUTOGUI_AVAILABLE", True)
        monkeypatch.setattr(ic_mod, "pyautogui", mock_pg)

        action = Action(type="double_click", x=10, y=20, description="double click")
        result = ic_mod.execute_action(action)

        mock_pg.doubleClick.assert_called_once_with(10, 20)
        assert result.success is True

    def test_execute_action_returns_failure_when_pyautogui_raises(self, monkeypatch):
        mock_pg = self._make_mock_pyautogui()
        mock_pg.click.side_effect = RuntimeError("display not found")
        import src.computer_use.input_controller as ic_mod
        monkeypatch.setattr(ic_mod, "_PYAUTOGUI_AVAILABLE", True)
        monkeypatch.setattr(ic_mod, "pyautogui", mock_pg)

        action = Action(type="click", x=0, y=0, description="click somewhere")
        result = ic_mod.execute_action(action)

        assert result.success is False
        assert "display not found" in result.error

    def test_execute_action_screenshot_type_is_noop_and_succeeds(self, monkeypatch):
        mock_pg = self._make_mock_pyautogui()
        import src.computer_use.input_controller as ic_mod
        monkeypatch.setattr(ic_mod, "_PYAUTOGUI_AVAILABLE", True)
        monkeypatch.setattr(ic_mod, "pyautogui", mock_pg)

        action = Action(type="screenshot", description="capture screen")
        result = ic_mod.execute_action(action)

        # No pyautogui calls for screenshot — it's handled by the agent loop
        mock_pg.click.assert_not_called()
        assert result.success is True

    def test_execute_action_type_with_none_text_uses_empty_string(self, monkeypatch):
        mock_pg = self._make_mock_pyautogui()
        import src.computer_use.input_controller as ic_mod
        monkeypatch.setattr(ic_mod, "_PYAUTOGUI_AVAILABLE", True)
        monkeypatch.setattr(ic_mod, "pyautogui", mock_pg)

        action = Action(type="type", text=None, description="type nothing")
        result = ic_mod.execute_action(action)

        mock_pg.typewrite.assert_called_once_with("", interval=0.05)
        assert result.success is True


# ===========================================================================
# 3. screenshot.py — take_screenshot (mocked mss + PIL)
# ===========================================================================

def _build_mss_stub(width: int = 800, height: int = 600) -> types.ModuleType:
    """Return a sys.modules-compatible mss stub that never touches the real display."""
    mss_mod = types.ModuleType("mss")

    bgra_bytes = b"\x00\x00\x00\xff" * (width * height)

    class _FakeGrab:
        size = (width, height)
        bgra = bgra_bytes

    class _FakeMssContext:
        monitors = [
            {"top": 0, "left": 0, "width": width * 2, "height": height},  # idx 0: all
            {"top": 0, "left": 0, "width": width, "height": height},       # idx 1: primary
        ]

        def grab(self, region):
            return _FakeGrab()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    mss_mod.mss = lambda: _FakeMssContext()
    return mss_mod


def _build_pil_stub(width: int = 800, height: int = 600) -> tuple:
    """Return (PIL module stub, PIL.Image module stub)."""
    pil_image_mod = types.ModuleType("PIL.Image")
    pil_mod = types.ModuleType("PIL")

    class _FakeImage:
        def __init__(self, w=width, h=height):
            self.width = w
            self.height = h

        def thumbnail(self, size, resample=None):
            pass

        def save(self, fp, format=None):
            fp.write(b"\x89PNG\r\n\x1a\n" + b"\x00" * 20)

    def frombytes(mode, size, data, decoder_name=None, *args):
        return _FakeImage(size[0], size[1])

    pil_image_mod.LANCZOS = 1
    pil_image_mod.frombytes = frombytes
    pil_mod.Image = pil_image_mod

    return pil_mod, pil_image_mod


class TestTakeScreenshot:
    """
    take_screenshot() imports mss and PIL lazily inside the function body
    (``import mss`` / ``from PIL import Image``).  We inject fakes into
    sys.modules so neither real library nor any real display is needed.
    """

    def test_returns_screenshot_result_with_width_height_base64(self, monkeypatch):
        mss_stub = _build_mss_stub(640, 480)
        pil_mod, pil_image_mod = _build_pil_stub(640, 480)

        monkeypatch.setitem(sys.modules, "mss", mss_stub)
        monkeypatch.setitem(sys.modules, "PIL", pil_mod)
        monkeypatch.setitem(sys.modules, "PIL.Image", pil_image_mod)

        import src.computer_use.screenshot as ss_mod
        result = ss_mod.take_screenshot()

        assert hasattr(result, "width")
        assert hasattr(result, "height")
        assert hasattr(result, "base64_image")
        assert isinstance(result.base64_image, str)
        assert len(result.base64_image) > 0
        assert result.width == 640
        assert result.height == 480

    def test_screenshot_result_has_correct_monitor_index(self, monkeypatch):
        mss_stub = _build_mss_stub()
        pil_mod, pil_image_mod = _build_pil_stub()

        monkeypatch.setitem(sys.modules, "mss", mss_stub)
        monkeypatch.setitem(sys.modules, "PIL", pil_mod)
        monkeypatch.setitem(sys.modules, "PIL.Image", pil_image_mod)

        import src.computer_use.screenshot as ss_mod
        result = ss_mod.take_screenshot(monitor=1)
        assert result.monitor_index == 1

    def test_raises_runtime_error_when_mss_not_installed(self, monkeypatch):
        """If mss is absent, take_screenshot must raise RuntimeError with an install hint."""
        import builtins
        real_import = builtins.__import__

        def _block_mss(name, *args, **kwargs):
            if name == "mss":
                raise ImportError("No module named 'mss'")
            return real_import(name, *args, **kwargs)

        # Remove any pre-cached mss stub so the import actually runs
        monkeypatch.delitem(sys.modules, "mss", raising=False)
        monkeypatch.delitem(sys.modules, "PIL", raising=False)
        monkeypatch.delitem(sys.modules, "PIL.Image", raising=False)
        monkeypatch.setattr(builtins, "__import__", _block_mss)

        import src.computer_use.screenshot as ss_mod
        with pytest.raises(RuntimeError, match="mss and Pillow"):
            ss_mod.take_screenshot()


# ===========================================================================
# 4. routes/computer_use.py — route handlers (direct extraction, no TestClient)
# ===========================================================================

def _get_route_handler(router, method: str, path_fragment: str):
    """Extract an endpoint from an APIRouter by HTTP method and path fragment."""
    for route in router.routes:
        path = getattr(route, "path", "")
        methods = getattr(route, "methods", None) or set()
        if path_fragment in path and method.upper() in methods:
            return route.endpoint
    raise KeyError(f"No {method.upper()} route matching '{path_fragment}'")


def _make_request(current_user=None):
    """Construct a minimal fake Request object."""
    state = SimpleNamespace(current_user=current_user)
    return SimpleNamespace(state=state)


@pytest.fixture
def cu_router():
    """Import and return the computer-use APIRouter (uses the module-level singleton)."""
    import routes.computer_use as cu_mod
    return cu_mod.router


class TestStartTaskRoute:
    pytestmark = pytest.mark.asyncio

    async def test_start_returns_session_id_and_task(self, cu_router):
        from routes.computer_use import StartTaskRequest

        handler = _get_route_handler(cu_router, "POST", "/start")
        req_body = StartTaskRequest(task="Open Notepad")
        request = _make_request(current_user="admin")

        result = await handler(req=req_body, request=request)

        assert "session_id" in result
        assert result["task"] == "Open Notepad"
        assert isinstance(result["session_id"], str)
        assert len(result["session_id"]) > 0

    async def test_start_uses_provided_session_id(self, cu_router):
        from routes.computer_use import StartTaskRequest
        from fastapi import HTTPException

        handler = _get_route_handler(cu_router, "POST", "/start")
        req_body = StartTaskRequest(task="Take screenshot", session_id="fixed-id-123")
        request = _make_request(current_user="admin")

        result = await handler(req=req_body, request=request)
        assert result["session_id"] == "fixed-id-123"

    async def test_start_without_auth_raises_401(self, cu_router):
        from routes.computer_use import StartTaskRequest
        from fastapi import HTTPException

        handler = _get_route_handler(cu_router, "POST", "/start")
        req_body = StartTaskRequest(task="Do something")
        request = _make_request(current_user=None)

        with pytest.raises(HTTPException) as exc:
            await handler(req=req_body, request=request)
        assert exc.value.status_code == 401

    async def test_start_creates_session_in_store(self, cu_router):
        from routes.computer_use import StartTaskRequest

        handler = _get_route_handler(cu_router, "POST", "/start")
        req_body = StartTaskRequest(task="Click a button", session_id="store-test-id")
        request = _make_request(current_user="user1")

        await handler(req=req_body, request=request)
        session = SessionStore.get("store-test-id")
        assert session is not None
        assert session["task"] == "Click a button"


class TestListSessionsRoute:
    pytestmark = pytest.mark.asyncio

    async def test_list_sessions_returns_dict(self, cu_router):
        handler = _get_route_handler(cu_router, "GET", "/sessions")
        request = _make_request(current_user="admin")

        SessionStore.create("s1", "task one")
        SessionStore.create("s2", "task two")

        result = await handler(request=request)
        assert isinstance(result, dict)
        assert "s1" in result
        assert "s2" in result

    async def test_list_sessions_returns_task_and_status(self, cu_router):
        handler = _get_route_handler(cu_router, "GET", "/sessions")
        request = _make_request(current_user="admin")

        SessionStore.create("abc", "browse the web")
        result = await handler(request=request)

        assert result["abc"]["task"] == "browse the web"
        assert result["abc"]["status"] == "running"

    async def test_list_sessions_returns_empty_when_no_sessions(self, cu_router):
        handler = _get_route_handler(cu_router, "GET", "/sessions")
        request = _make_request(current_user="admin")

        result = await handler(request=request)
        assert result == {}


class TestStopSessionRoute:
    pytestmark = pytest.mark.asyncio

    async def test_stop_removes_session_and_returns_stopped_true(self, cu_router):
        handler = _get_route_handler(cu_router, "DELETE", "/stop")
        request = _make_request(current_user="admin")

        SessionStore.create("to-stop", "task")
        result = await handler(session_id="to-stop", request=request)

        assert result == {"stopped": True}
        assert SessionStore.get("to-stop") is None

    async def test_stop_nonexistent_session_still_returns_stopped_true(self, cu_router):
        handler = _get_route_handler(cu_router, "DELETE", "/stop")
        request = _make_request(current_user="admin")

        result = await handler(session_id="ghost", request=request)
        assert result == {"stopped": True}


# ===========================================================================
# 5. computer_use_agent.py — run_computer_use_step
# ===========================================================================

async def _collect_events(gen) -> list:
    """Drain an async generator into a list."""
    return [event async for event in gen]


def _make_claude_response(text: str):
    """Build a fake Anthropic messages.create() response with a single text block."""
    content_block = SimpleNamespace(text=text)
    return SimpleNamespace(content=[content_block])


class TestRunComputerUseStep:
    """
    All tests mock:
      - src.computer_use.screenshot.take_screenshot  (no real screen capture)
      - anthropic module injected via sys.modules    (no real API calls)
    """
    pytestmark = pytest.mark.asyncio

    def _mock_screenshot(self):
        return SimpleNamespace(
            base64_image="FAKEB64==",
            width=800,
            height=600,
            monitor_index=1,
        )

    def _build_anthropic_stub(self, response_text: str) -> types.ModuleType:
        """Return a minimal anthropic module stub whose AsyncAnthropic.messages.create
        returns a resolved coroutine with the given text."""
        anthropic_mod = types.ModuleType("anthropic")

        async def _create(**kwargs):
            return _make_claude_response(response_text)

        messages_ns = SimpleNamespace(create=_create)

        class _FakeAsyncAnthropic:
            def __init__(self, api_key=None):
                self.messages = messages_ns

        anthropic_mod.AsyncAnthropic = _FakeAsyncAnthropic
        return anthropic_mod

    async def test_valid_action_json_yields_approval_required(self, monkeypatch):
        action_json = json.dumps({
            "type": "click",
            "x": 100,
            "y": 200,
            "description": "click the Start button",
        })
        anthropic_stub = self._build_anthropic_stub(action_json)
        monkeypatch.setitem(sys.modules, "anthropic", anthropic_stub)

        import src.computer_use.screenshot as ss_mod
        monkeypatch.setattr(ss_mod, "take_screenshot", lambda **kw: self._mock_screenshot())

        from src.computer_use.computer_use_agent import run_computer_use_step
        events = await _collect_events(
            run_computer_use_step("click Start", [], "sess-1")
        )

        event_names = [e["event"] for e in events]
        assert "approval_required" in event_names

        approval = next(e for e in events if e["event"] == "approval_required")
        assert approval["session_id"] == "sess-1"
        assert approval["action"]["type"] == "click"
        assert "screenshot_b64" in approval
        assert "screenshot_width" in approval
        assert "screenshot_height" in approval

    async def test_done_action_yields_task_complete(self, monkeypatch):
        done_json = json.dumps({
            "type": "done",
            "description": "Task complete: opened the browser",
        })
        anthropic_stub = self._build_anthropic_stub(done_json)
        monkeypatch.setitem(sys.modules, "anthropic", anthropic_stub)

        import src.computer_use.screenshot as ss_mod
        monkeypatch.setattr(ss_mod, "take_screenshot", lambda **kw: self._mock_screenshot())

        from src.computer_use.computer_use_agent import run_computer_use_step
        events = await _collect_events(
            run_computer_use_step("open browser", [], "sess-done")
        )

        event_names = [e["event"] for e in events]
        assert "task_complete" in event_names

        complete = next(e for e in events if e["event"] == "task_complete")
        assert complete["session_id"] == "sess-done"
        assert "browser" in complete["description"].lower()

    async def test_screenshot_failure_yields_error(self, monkeypatch):
        def _raise_on_screenshot(**kw):
            raise RuntimeError("no display")

        import src.computer_use.screenshot as ss_mod
        monkeypatch.setattr(ss_mod, "take_screenshot", _raise_on_screenshot)

        from src.computer_use.computer_use_agent import run_computer_use_step
        events = await _collect_events(
            run_computer_use_step("do something", [], "sess-err")
        )

        assert any(e["event"] == "error" for e in events)
        error_event = next(e for e in events if e["event"] == "error")
        assert "screenshot" in error_event["message"].lower()

    async def test_claude_api_exception_yields_error(self, monkeypatch):
        anthropic_mod = types.ModuleType("anthropic")

        async def _failing_create(**kwargs):
            raise ConnectionError("network timeout")

        messages_ns = SimpleNamespace(create=_failing_create)

        class _FakeAsyncAnthropic:
            def __init__(self, api_key=None):
                self.messages = messages_ns

        anthropic_mod.AsyncAnthropic = _FakeAsyncAnthropic
        monkeypatch.setitem(sys.modules, "anthropic", anthropic_mod)

        import src.computer_use.screenshot as ss_mod
        monkeypatch.setattr(ss_mod, "take_screenshot", lambda **kw: self._mock_screenshot())

        from src.computer_use.computer_use_agent import run_computer_use_step
        events = await _collect_events(
            run_computer_use_step("click button", [], "sess-api-err")
        )

        assert any(e["event"] == "error" for e in events)
        error_event = next(e for e in events if e["event"] == "error")
        assert "vision model error" in error_event["message"].lower()
        assert "network timeout" in error_event["message"]

    async def test_invalid_json_from_claude_yields_error(self, monkeypatch):
        anthropic_stub = self._build_anthropic_stub("this is not json at all {{{")
        monkeypatch.setitem(sys.modules, "anthropic", anthropic_stub)

        import src.computer_use.screenshot as ss_mod
        monkeypatch.setattr(ss_mod, "take_screenshot", lambda **kw: self._mock_screenshot())

        from src.computer_use.computer_use_agent import run_computer_use_step
        events = await _collect_events(
            run_computer_use_step("type text", [], "sess-bad-json")
        )

        assert any(e["event"] == "error" for e in events)
        error_event = next(e for e in events if e["event"] == "error")
        assert "json" in error_event["message"].lower()

    async def test_markdown_fenced_json_is_parsed_correctly(self, monkeypatch):
        """Claude sometimes wraps JSON in ```json ... ``` fences — the agent should strip them."""
        raw = "```json\n" + json.dumps({
            "type": "type",
            "text": "hello",
            "description": "type greeting",
        }) + "\n```"
        anthropic_stub = self._build_anthropic_stub(raw)
        monkeypatch.setitem(sys.modules, "anthropic", anthropic_stub)

        import src.computer_use.screenshot as ss_mod
        monkeypatch.setattr(ss_mod, "take_screenshot", lambda **kw: self._mock_screenshot())

        from src.computer_use.computer_use_agent import run_computer_use_step
        events = await _collect_events(
            run_computer_use_step("type greeting", [], "sess-fence")
        )

        event_names = [e["event"] for e in events]
        assert "approval_required" in event_names

    async def test_approval_required_event_includes_destructive_warning(self, monkeypatch):
        action_json = json.dumps({
            "type": "key",
            "key": "ctrl+a",
            "description": "delete all selected files",
        })
        anthropic_stub = self._build_anthropic_stub(action_json)
        monkeypatch.setitem(sys.modules, "anthropic", anthropic_stub)

        import src.computer_use.screenshot as ss_mod
        monkeypatch.setattr(ss_mod, "take_screenshot", lambda **kw: self._mock_screenshot())

        from src.computer_use.computer_use_agent import run_computer_use_step
        events = await _collect_events(
            run_computer_use_step("delete files", [], "sess-destr")
        )

        approval = next((e for e in events if e["event"] == "approval_required"), None)
        assert approval is not None
        assert approval["destructive_warning"] is True

    async def test_screenshot_event_emitted_before_approval(self, monkeypatch):
        action_json = json.dumps({
            "type": "move",
            "x": 50,
            "y": 50,
            "description": "move mouse",
        })
        anthropic_stub = self._build_anthropic_stub(action_json)
        monkeypatch.setitem(sys.modules, "anthropic", anthropic_stub)

        import src.computer_use.screenshot as ss_mod
        monkeypatch.setattr(ss_mod, "take_screenshot", lambda **kw: self._mock_screenshot())

        from src.computer_use.computer_use_agent import run_computer_use_step
        events = await _collect_events(
            run_computer_use_step("move mouse", [], "sess-order")
        )

        event_names = [e["event"] for e in events]
        assert "screenshot_taken" in event_names
        screenshot_idx = event_names.index("screenshot_taken")
        approval_idx = event_names.index("approval_required")
        assert screenshot_idx < approval_idx
