"""
High-level memory API — inject context into prompts and record outcomes.
Used by the agent loop for per-user persistent memory.
"""
import logging
from typing import Optional

from src.memory.memory_storage import add_entry, get_entries, delete_entry
from src.memory.memory_models import MemoryEntry

logger = logging.getLogger(__name__)

_MAX_INJECT_ENTRIES = 10
_MAX_INJECT_CHARS = 2000


class MemoryManager:
    """
    Facade over memory_storage for use inside the agent loop.

    inject(owner, query) → returns a formatted context block to prepend to the prompt
    record(owner, text)  → stores a new memory entry
    """

    def inject(self, owner: str, query: str = "") -> str:
        """Return recent memories as a formatted prompt injection block."""
        entries = get_entries(owner, limit=_MAX_INJECT_ENTRIES)
        if not entries:
            return ""

        parts = ["### Relevant memories"]
        total = 0
        for e in entries:
            line = f"- [{e.category}] {e.text}"
            if total + len(line) > _MAX_INJECT_CHARS:
                break
            parts.append(line)
            total += len(line)

        return "\n".join(parts)

    def record(self, owner: str, text: str, category: str = "general") -> MemoryEntry:
        """Persist a new memory entry."""
        return add_entry(owner=owner, text=text, category=category)

    def list(self, owner: str, category: Optional[str] = None) -> list[MemoryEntry]:
        return get_entries(owner, category=category)

    def delete(self, entry_id: str, owner: str) -> bool:
        return delete_entry(entry_id, owner)
