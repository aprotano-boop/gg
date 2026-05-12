"""Small stdlib HTTP helpers to keep the project dependency-free."""

from __future__ import annotations

import base64
import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class ApiError(RuntimeError):
    """Raised when an upstream API call fails."""


def get_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 20.0,
) -> dict[str, Any]:
    if params:
        separator = "&" if "?" in url else "?"
        url = f"{url}{separator}{urlencode(params)}"
    request = Request(url, headers=headers or {})
    return _open_json(request, timeout)


def post_form_json(
    url: str,
    *,
    data: dict[str, Any],
    headers: dict[str, str] | None = None,
    basic_auth: tuple[str, str] | None = None,
    timeout: float = 20.0,
) -> dict[str, Any]:
    encoded = urlencode(data).encode("utf-8")
    request_headers = {"Content-Type": "application/x-www-form-urlencoded", **(headers or {})}
    if basic_auth:
        token = base64.b64encode(f"{basic_auth[0]}:{basic_auth[1]}".encode("utf-8")).decode("ascii")
        request_headers["Authorization"] = f"Basic {token}"
    request = Request(url, data=encoded, headers=request_headers, method="POST")
    return _open_json(request, timeout)


def post_json(
    url: str,
    *,
    payload: dict[str, Any],
    headers: dict[str, str] | None = None,
    timeout: float = 20.0,
) -> dict[str, Any]:
    request_headers = {"Content-Type": "application/json", **(headers or {})}
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=request_headers,
        method="POST",
    )
    return _open_json(request, timeout)


def _open_json(request: Request, timeout: float) -> dict[str, Any]:
    try:
        with urlopen(request, timeout=timeout) as response:  # noqa: S310 - user-supplied research APIs are expected.
            body = response.read().decode("utf-8")
    except HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")[:500]
        raise ApiError(f"{exc.code} {exc.reason}: {details}") from exc
    except URLError as exc:
        raise ApiError(str(exc.reason)) from exc

    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ApiError("Upstream returned invalid JSON") from exc
    if not isinstance(parsed, dict):
        raise ApiError("Upstream returned JSON that was not an object")
    return parsed
