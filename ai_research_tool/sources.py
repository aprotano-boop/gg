"""API source adapters for web, YouTube, and Reddit evidence collection."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .config import Settings
from .http import ApiError, get_json, post_form_json
from .models import Evidence


class Source(Protocol):
    name: str

    def search(self, query: str, *, limit: int) -> list[Evidence]:
        """Return evidence items for a query."""


@dataclass(frozen=True)
class GoogleSearchSource:
    """Google Custom Search JSON API adapter."""

    settings: Settings
    name: str = "google"

    def search(self, query: str, *, limit: int) -> list[Evidence]:
        if not self.settings.google_api_key or not self.settings.google_cse_id:
            raise ApiError("GOOGLE_API_KEY and GOOGLE_CSE_ID are required for Google search")
        data = get_json(
            "https://www.googleapis.com/customsearch/v1",
            params={
                "key": self.settings.google_api_key,
                "cx": self.settings.google_cse_id,
                "q": query,
                "num": min(limit, 10),
            },
            timeout=self.settings.request_timeout,
        )
        evidence: list[Evidence] = []
        for item in data.get("items", [])[:limit]:
            evidence.append(
                Evidence(
                    source=self.name,
                    title=str(item.get("title", "Untitled")),
                    url=str(item.get("link", "")),
                    snippet=str(item.get("snippet", "")),
                )
            )
        return evidence


@dataclass(frozen=True)
class YouTubeSource:
    """YouTube Data API v3 search adapter."""

    settings: Settings
    name: str = "youtube"

    def search(self, query: str, *, limit: int) -> list[Evidence]:
        if not self.settings.youtube_api_key:
            raise ApiError("YOUTUBE_API_KEY is required for YouTube search")
        data = get_json(
            "https://www.googleapis.com/youtube/v3/search",
            params={
                "key": self.settings.youtube_api_key,
                "part": "snippet",
                "q": query,
                "type": "video",
                "maxResults": min(limit, 50),
                "order": "relevance",
            },
            timeout=self.settings.request_timeout,
        )
        evidence: list[Evidence] = []
        for item in data.get("items", [])[:limit]:
            snippet = item.get("snippet", {})
            video_id = item.get("id", {}).get("videoId", "")
            evidence.append(
                Evidence(
                    source=self.name,
                    title=str(snippet.get("title", "Untitled video")),
                    url=f"https://www.youtube.com/watch?v={video_id}" if video_id else "",
                    snippet=str(snippet.get("description", "")),
                    published_at=snippet.get("publishedAt"),
                    metrics={"channel": snippet.get("channelTitle")},
                )
            )
        return evidence


@dataclass(frozen=True)
class RedditSource:
    """Reddit OAuth search adapter using client credentials."""

    settings: Settings
    name: str = "reddit"

    def search(self, query: str, *, limit: int) -> list[Evidence]:
        if not self.settings.reddit_client_id or not self.settings.reddit_client_secret:
            raise ApiError("REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET are required for Reddit search")
        token = self._access_token()
        data = get_json(
            "https://oauth.reddit.com/search",
            params={"q": query, "limit": min(limit, 100), "sort": "relevance", "t": "month"},
            headers={
                "Authorization": f"Bearer {token}",
                "User-Agent": self.settings.reddit_user_agent,
            },
            timeout=self.settings.request_timeout,
        )
        posts = data.get("data", {}).get("children", [])
        evidence: list[Evidence] = []
        for post in posts[:limit]:
            payload = post.get("data", {})
            permalink = payload.get("permalink", "")
            evidence.append(
                Evidence(
                    source=self.name,
                    title=str(payload.get("title", "Untitled Reddit post")),
                    url=f"https://www.reddit.com{permalink}" if permalink else str(payload.get("url", "")),
                    snippet=str(payload.get("selftext", ""))[:500],
                    published_at=str(payload.get("created_utc", "")) or None,
                    metrics={
                        "subreddit": payload.get("subreddit"),
                        "score": payload.get("score"),
                        "comments": payload.get("num_comments"),
                    },
                )
            )
        return evidence

    def _access_token(self) -> str:
        data = post_form_json(
            "https://www.reddit.com/api/v1/access_token",
            data={"grant_type": "client_credentials"},
            basic_auth=(self.settings.reddit_client_id or "", self.settings.reddit_client_secret or ""),
            headers={"User-Agent": self.settings.reddit_user_agent},
            timeout=self.settings.request_timeout,
        )
        token = data.get("access_token")
        if not isinstance(token, str) or not token:
            raise ApiError("Reddit token response did not include access_token")
        return token


def configured_sources(settings: Settings) -> list[Source]:
    """Return all source adapters; each handles its own missing-key warning."""

    return [GoogleSearchSource(settings), YouTubeSource(settings), RedditSource(settings)]
