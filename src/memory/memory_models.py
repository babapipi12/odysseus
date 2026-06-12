"""Data models for the structured memory layer."""
import time
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class MemoryEntry:
    id: str
    owner: str
    text: str
    category: str = "general"
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    metadata: dict = field(default_factory=dict)


@dataclass
class WorkflowExecution:
    id: str
    owner: str
    task: str
    steps: list[dict] = field(default_factory=list)
    outcome: Optional[str] = None
    started_at: float = field(default_factory=time.time)
    finished_at: Optional[float] = None
