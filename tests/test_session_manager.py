from core.models import Session
from core.session_manager import SessionManager


class _FakeQuery:
    def __init__(self, row):
        self.row = row

    def filter(self, *_args, **_kwargs):
        return self

    def first(self):
        return self.row


class _FakeDb:
    def __init__(self, row):
        self.row = row
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def query(self, *_args, **_kwargs):
        return _FakeQuery(self.row)

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True


class _FakeDbSession:
    def __init__(self):
        self.id = "session-1"
        self.name = "old"
        self.endpoint_url = ""
        self.model = ""
        self.rag = False
        self.headers = {}
        self.archived = False
        self.owner = None
        self.is_important = False
        self.message_count = 0
        self.updated_at = None


def test_save_sessions_persists_auth_headers(monkeypatch):
    row = _FakeDbSession()
    db = _FakeDb(row)
    monkeypatch.setattr("core.session_manager.SessionLocal", lambda: db)

    manager = SessionManager.__new__(SessionManager)
    manager.sessions = {
        "session-1": Session(
            id="session-1",
            name="Anthropic",
            endpoint_url="https://api.anthropic.com",
            model="claude-haiku-3-5",
            headers={"x-api-key": "secret", "anthropic-version": "2023-06-01"},
            owner="admin",
        )
    }

    manager.save_sessions()

    assert db.committed is True
    assert db.rolled_back is False
    assert db.closed is True
    assert row.name == "Anthropic"
    assert row.endpoint_url == "https://api.anthropic.com"
    assert row.model == "claude-haiku-3-5"
    assert row.headers == {"x-api-key": "secret", "anthropic-version": "2023-06-01"}
    assert row.owner == "admin"
    assert row.updated_at is not None
