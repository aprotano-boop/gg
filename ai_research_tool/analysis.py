"""AI and fallback analysis generation for research reports."""

from __future__ import annotations

from collections import Counter
import json
import re

from .config import Settings
from .http import ApiError, post_json
from .models import Evidence, ResearchMode


MODE_INSTRUCTIONS: dict[ResearchMode, str] = {
    "stock": (
        "Focus on investor-relevant catalysts, risks, sentiment, competitive position, "
        "and follow-up diligence questions. Do not provide financial advice."
    ),
    "marketing": (
        "Focus on customer segments, positioning, channel opportunities, messaging themes, "
        "competitors, objections, and experiment ideas."
    ),
    "social": (
        "Focus on audience conversation themes, creator/video angles, Reddit community signals, "
        "content opportunities, and reputation risks."
    ),
}


def analyze(
    *,
    mode: ResearchMode,
    query: str,
    evidence: list[Evidence],
    settings: Settings,
) -> tuple[str, list[str]]:
    """Generate report analysis using OpenAI when configured, else local heuristics."""

    warnings: list[str] = []
    if settings.openai_api_key:
        try:
            return _openai_analysis(mode=mode, query=query, evidence=evidence, settings=settings), warnings
        except ApiError as exc:
            warnings.append(f"OpenAI analysis failed; used local fallback instead: {exc}")
    else:
        warnings.append("OPENAI_API_KEY was not set; used local heuristic analysis instead of AI synthesis.")
    return _local_analysis(mode=mode, query=query, evidence=evidence), warnings


def _openai_analysis(*, mode: ResearchMode, query: str, evidence: list[Evidence], settings: Settings) -> str:
    payload = {
        "model": settings.openai_model,
        "input": [
            {
                "role": "system",
                "content": [
                    {
                        "type": "input_text",
                        "text": (
                            "You are a careful open-source research analyst. Ground every claim in the supplied "
                            "evidence. If evidence is thin, say so. " + MODE_INSTRUCTIONS[mode]
                        ),
                    }
                ],
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": json.dumps(
                            {
                                "research_mode": mode,
                                "query": query,
                                "evidence": [item.__dict__ for item in evidence],
                                "requested_sections": [
                                    "Executive takeaways",
                                    "Evidence-backed findings",
                                    "Opportunities",
                                    "Risks and caveats",
                                    "Recommended next research steps",
                                ],
                            },
                            ensure_ascii=False,
                        ),
                    }
                ],
            },
        ],
    }
    data = post_json(
        "https://api.openai.com/v1/responses",
        payload=payload,
        headers={"Authorization": f"Bearer {settings.openai_api_key}"},
        timeout=settings.request_timeout,
    )
    output = data.get("output", [])
    text_parts: list[str] = []
    for item in output:
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"} and content.get("text"):
                text_parts.append(str(content["text"]))
    if not text_parts and data.get("output_text"):
        text_parts.append(str(data["output_text"]))
    if not text_parts:
        raise ApiError("OpenAI response did not contain output text")
    return "\n\n".join(text_parts)


def _local_analysis(*, mode: ResearchMode, query: str, evidence: list[Evidence]) -> str:
    source_counts = Counter(item.source for item in evidence)
    frequent_terms = _frequent_terms(evidence)
    top_evidence = evidence[:5]
    if evidence:
        coverage = ", ".join(f"{source}: {count}" for source, count in sorted(source_counts.items()))
    else:
        coverage = "No API evidence collected. Add API keys or broaden the query."

    lines = [
        f"## Executive takeaways for {query}",
        f"- Research mode: **{mode}**.",
        f"- Evidence coverage: {coverage}",
        f"- Repeated terms across titles/snippets: {', '.join(frequent_terms) if frequent_terms else 'not enough text'}.",
        "- Treat this as a starting brief; enable OPENAI_API_KEY for deeper narrative synthesis.",
        "",
        "## Evidence-backed findings",
    ]
    if top_evidence:
        for item in top_evidence:
            lines.append(f"- [{item.source}] {item.title}: {item.snippet[:220] or 'No snippet available.'}")
    else:
        lines.append("- No findings yet because no source returned evidence.")

    mode_specific = {
        "stock": [
            "Compare source claims with filings, earnings calls, balance-sheet data, and valuation multiples.",
            "Separate short-term sentiment from durable business fundamentals before making decisions.",
        ],
        "marketing": [
            "Turn repeated customer language into message tests and landing-page hypotheses.",
            "Map sources to funnel stages: awareness from web/video, objections from Reddit/community posts.",
        ],
        "social": [
            "Prioritize content ideas that appear in both search demand and community discussion.",
            "Watch for negative sentiment clusters before amplifying a campaign theme.",
        ],
    }[mode]
    lines.extend(["", "## Opportunities"])
    lines.extend(f"- {item}" for item in mode_specific)
    lines.extend(
        [
            "",
            "## Risks and caveats",
            "- API search results are sampled and may be personalized, quota-limited, delayed, or incomplete.",
            "- This tool does not replace legal, financial, or compliance review.",
            "",
            "## Recommended next research steps",
            "- Export JSON, review source URLs manually, and rerun with narrower queries for each hypothesis.",
            "- Add proprietary data such as CRM notes, survey results, or ticker fundamentals for richer analysis.",
        ]
    )
    return "\n".join(lines)


def _frequent_terms(evidence: list[Evidence], *, limit: int = 8) -> list[str]:
    stopwords = {
        "about",
        "after",
        "from",
        "have",
        "into",
        "that",
        "their",
        "this",
        "with",
        "your",
        "video",
        "reddit",
        "youtube",
    }
    words: list[str] = []
    for item in evidence:
        words.extend(re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{3,}", f"{item.title} {item.snippet}".lower()))
    counts = Counter(word for word in words if word not in stopwords)
    return [word for word, _ in counts.most_common(limit)]
