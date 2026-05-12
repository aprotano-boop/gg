from __future__ import annotations

import unittest

from ai_research_tool.config import Settings
from ai_research_tool.models import Evidence
from ai_research_tool.runner import run_research, to_json, to_markdown


class FakeSource:
    name = "fake"

    def search(self, query: str, *, limit: int) -> list[Evidence]:
        return [
            Evidence(
                source=self.name,
                title=f"{query} customer demand grows",
                url="https://example.com/research",
                snippet="Customers discuss pricing, integrations, and product quality in multiple channels.",
                metrics={"score": 10},
            )
        ][:limit]


class RunnerTests(unittest.TestCase):
    def test_run_research_uses_local_fallback_without_openai_key(self) -> None:
        report = run_research(
            mode="marketing",
            query="test market",
            per_source=1,
            settings=Settings(openai_api_key=None),
            sources=[FakeSource()],
        )

        self.assertEqual(report.mode, "marketing")
        self.assertEqual(report.evidence[0].source, "fake")
        self.assertIn("OPENAI_API_KEY was not set", " ".join(report.warnings))
        self.assertIn("Executive takeaways", report.analysis)

    def test_markdown_contains_warnings_and_evidence(self) -> None:
        report = run_research(
            mode="social",
            query="test product",
            per_source=1,
            settings=Settings(openai_api_key=None),
            sources=[FakeSource()],
        )

        markdown = to_markdown(report)

        self.assertIn("# Social Research: test product", markdown)
        self.assertIn("## Warnings", markdown)
        self.assertIn("https://example.com/research", markdown)

    def test_json_contains_query_and_evidence(self) -> None:
        report = run_research(
            mode="stock",
            query="TEST stock",
            per_source=1,
            settings=Settings(openai_api_key=None),
            sources=[FakeSource()],
        )

        rendered = to_json(report)

        self.assertIn('"query": "TEST stock"', rendered)
        self.assertIn('"source": "fake"', rendered)


if __name__ == "__main__":
    unittest.main()
