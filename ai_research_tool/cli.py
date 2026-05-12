"""Command line interface for the AI research tool."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .config import Settings
from .models import ResearchMode
from .runner import run_research, to_json, to_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-research",
        description="Create stock, marketing, or social media research briefs from Google, YouTube, Reddit, and OpenAI.",
    )
    parser.add_argument("query", help="Company, ticker, market, audience, product, or campaign to research.")
    parser.add_argument(
        "--mode",
        choices=["stock", "marketing", "social"],
        default="marketing",
        help="Research lens to use for the analysis.",
    )
    parser.add_argument(
        "--per-source",
        type=int,
        default=5,
        help="Maximum evidence items to request from each source.",
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format.",
    )
    parser.add_argument("--output", type=Path, help="Optional file path for the generated report.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.per_source < 1:
        parser.error("--per-source must be at least 1")
    report = run_research(
        mode=args.mode,
        query=args.query,
        per_source=args.per_source,
        settings=Settings.from_env(),
    )
    rendered = to_json(report) if args.format == "json" else to_markdown(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
