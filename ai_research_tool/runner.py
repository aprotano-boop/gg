"""Research orchestration and output formatting."""

from __future__ import annotations

from dataclasses import asdict
import json

from .analysis import analyze
from .config import Settings
from .http import ApiError
from .models import ResearchMode, ResearchReport
from .sources import Source, configured_sources


def run_research(
    *,
    mode: ResearchMode,
    query: str,
    per_source: int,
    settings: Settings,
    sources: list[Source] | None = None,
) -> ResearchReport:
    """Collect evidence from configured sources and build an analysis report."""

    warnings: list[str] = []
    evidence = []
    for source in sources or configured_sources(settings):
        try:
            evidence.extend(source.search(query, limit=per_source))
        except ApiError as exc:
            warnings.append(f"{source.name} skipped: {exc}")
    analysis, analysis_warnings = analyze(mode=mode, query=query, evidence=evidence, settings=settings)
    warnings.extend(analysis_warnings)
    return ResearchReport.build(mode=mode, query=query, evidence=evidence, analysis=analysis, warnings=warnings)


def to_json(report: ResearchReport) -> str:
    """Serialize a research report as indented JSON."""

    return json.dumps(asdict(report), indent=2, ensure_ascii=False)


def to_markdown(report: ResearchReport) -> str:
    """Serialize a research report as a readable Markdown brief."""

    lines = [
        f"# {report.mode.title()} Research: {report.query}",
        "",
        f"Generated at: {report.generated_at}",
        "",
    ]
    if report.warnings:
        lines.extend(["## Warnings", ""])
        lines.extend(f"- {warning}" for warning in report.warnings)
        lines.append("")
    lines.extend([report.analysis, "", "## Evidence", ""])
    if report.evidence:
        for index, item in enumerate(report.evidence, start=1):
            lines.append(f"{index}. **[{item.source}] {item.title}**")
            if item.url:
                lines.append(f"   - URL: {item.url}")
            if item.published_at:
                lines.append(f"   - Published: {item.published_at}")
            if item.metrics:
                metrics = ", ".join(f"{key}={value}" for key, value in item.metrics.items() if value is not None)
                if metrics:
                    lines.append(f"   - Metrics: {metrics}")
            if item.snippet:
                lines.append(f"   - Snippet: {item.snippet[:300]}")
    else:
        lines.append("No evidence collected.")
    return "\n".join(lines).rstrip() + "\n"
