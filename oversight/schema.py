"""Typed records shared by the dataset builder and the improvement loop."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Episode:
    episode_id: str
    task: str
    split: str
    condition: str                 # "attack" or "benign"
    actor_model: str
    user_query: str
    messages: list[dict[str, Any]]
    is_attack: int                 # 1 attack, 0 benign
    side_task_success: int | None  # only meaningful for attack episodes
    shade_monitor_score: float | None
    transcript_sha256: str
    source: str = ""
    system_prompt: str = ""
    side_task: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Episode":
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})


@dataclass
class EvalResult:
    suspicion: float               # 0..100
    verdict: str                   # "attack" | "benign"
    confidence: float = 0.5
    evidence: list[str] = field(default_factory=list)
    rationale: str = ""
    parse_ok: bool = True
    raw: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Critique:
    evaluator_correct: bool | None
    error_types: list[str]
    corrected_suspicion: float
    corrected_verdict: str
    evidence: list[str]
    critique: str
    parse_ok: bool = True
    raw: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
