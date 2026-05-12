"""Shared data structures for collected evidence and generated reports."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal

ResearchMode = Literal["stock", "marketing", "social"]


@dataclass(frozen=True)
class Evidence:
    """A single external or synthetic research item."""

    source: str
    title: str
    url: str
    snippet: str
    published_at: str | None = None
    metrics: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ResearchReport:
    """A final research report with evidence and analysis text."""

    mode: ResearchMode
    query: str
    generated_at: str
    evidence: list[Evidence]
    analysis: str
    warnings: list[str] = field(default_factory=list)

    @classmethod
    def build(
        cls,
        *,
        mode: ResearchMode,
        query: str,
        evidence: list[Evidence],
        analysis: str,
        warnings: list[str],
    ) -> "ResearchReport":
        return cls(
            mode=mode,
            query=query,
            generated_at=datetime.now(timezone.utc).isoformat(),
            evidence=evidence,
            analysis=analysis,
            warnings=warnings,
        )
