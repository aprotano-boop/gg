"""Configuration helpers for API-backed research sources."""

from __future__ import annotations

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    """Environment-driven settings for all optional integrations."""

    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    google_api_key: str | None = None
    google_cse_id: str | None = None
    youtube_api_key: str | None = None
    reddit_client_id: str | None = None
    reddit_client_secret: str | None = None
    reddit_user_agent: str = "ai-research-tool/0.1"
    request_timeout: float = 20.0

    @classmethod
    def from_env(cls) -> "Settings":
        """Create settings from process environment variables."""

        return cls(
            openai_api_key=_clean(os.getenv("OPENAI_API_KEY")),
            openai_model=os.getenv("OPENAI_MODEL", cls.openai_model),
            google_api_key=_clean(os.getenv("GOOGLE_API_KEY")),
            google_cse_id=_clean(os.getenv("GOOGLE_CSE_ID")),
            youtube_api_key=_clean(os.getenv("YOUTUBE_API_KEY")),
            reddit_client_id=_clean(os.getenv("REDDIT_CLIENT_ID")),
            reddit_client_secret=_clean(os.getenv("REDDIT_CLIENT_SECRET")),
            reddit_user_agent=os.getenv("REDDIT_USER_AGENT", cls.reddit_user_agent),
            request_timeout=float(os.getenv("RESEARCH_REQUEST_TIMEOUT", "20")),
        )


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None
