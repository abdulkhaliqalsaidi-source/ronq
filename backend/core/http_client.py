"""Shared standard-library HTTP JSON helpers for external API integrations."""
from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class HttpClientError(RuntimeError):
    """Raised when an upstream HTTP integration request fails."""


def request_json(
    *,
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 10,
) -> tuple[int, dict[str, Any]]:
    """Send an HTTP JSON request and return (status_code, decoded_json)."""
    req_headers = {"Accept": "application/json"}
    if headers:
        req_headers.update(headers)

    data_bytes = None
    if payload is not None:
        req_headers.setdefault("Content-Type", "application/json")
        data_bytes = json.dumps(payload).encode("utf-8")

    req = Request(url, data=data_bytes, headers=req_headers, method=method.upper())
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8") or "{}"
            try:
                decoded = json.loads(raw)
            except json.JSONDecodeError:
                decoded = {"raw": raw}
            return resp.status, decoded if isinstance(decoded, dict) else {"data": decoded}
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise HttpClientError(f"HTTP {exc.code}: {body[:200]}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise HttpClientError(f"تعذر الاتصال بالخدمة الخارجية: {exc}") from exc


def get_json(url: str, *, headers: dict[str, str] | None = None, timeout: int = 10) -> tuple[int, dict[str, Any]]:
    return request_json(method="GET", url=url, headers=headers, timeout=timeout)


def post_json(
    url: str,
    payload: dict[str, Any],
    *,
    headers: dict[str, str] | None = None,
    timeout: int = 10,
) -> tuple[int, dict[str, Any]]:
    return request_json(method="POST", url=url, payload=payload, headers=headers, timeout=timeout)
