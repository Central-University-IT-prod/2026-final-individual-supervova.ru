from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SubjectContext:
    subject_id: str
    attributes: dict[str, Any]
