"""AWS What's New feed access and input validation."""

from __future__ import annotations

import re
from collections.abc import Callable
from html import unescape
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import feedparser

AWS_WHATS_NEW_FEED = "https://aws.amazon.com/about-aws/whats-new/recent/feed/"
DEFAULT_TIMEOUT_SECONDS = 10
MAX_FEED_BYTES = 2 * 1024 * 1024
MAX_RESULTS = 3
MAX_SERVICE_NAME_LENGTH = 80


class FeedFetchError(RuntimeError):
    """Raised when the AWS feed cannot be fetched or parsed safely."""


def normalize_service_name(value: str) -> str:
    """Validate and normalize a user-supplied AWS service name."""
    normalized = " ".join(value.split())
    if not normalized:
        raise ValueError("AWSサービス名を入力してください。")
    if len(normalized) > MAX_SERVICE_NAME_LENGTH:
        raise ValueError(f"AWSサービス名は{MAX_SERVICE_NAME_LENGTH}文字以内で入力してください。")
    if any(ord(character) < 32 for character in normalized):
        raise ValueError("AWSサービス名に制御文字は使用できません。")
    return normalized


def _plain_text(value: Any) -> str:
    """Convert a feed value to compact plain text for the model and UI."""
    text = unescape(str(value or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    return " ".join(text.split())


def _safe_source_url(value: Any) -> str:
    """Allow only HTTPS links hosted by AWS."""
    url = str(value or "")
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        return ""
    if parsed.hostname != "aws.amazon.com" and not parsed.hostname.endswith(".aws.amazon.com"):
        return ""
    return url


def download_feed(
    *,
    opener: Callable[..., Any] = urlopen,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> bytes:
    """Download the fixed AWS feed with time and size limits."""
    request = Request(
        AWS_WHATS_NEW_FEED,
        headers={"User-Agent": "strands-handson/1.0 (+public portfolio demo)"},
    )
    try:
        with opener(request, timeout=timeout) as response:
            content_length = response.headers.get("Content-Length")
            if content_length and int(content_length) > MAX_FEED_BYTES:
                raise FeedFetchError("AWSフィードのサイズが上限を超えています。")
            payload = response.read(MAX_FEED_BYTES + 1)
    except FeedFetchError:
        raise
    except (OSError, ValueError) as error:
        raise FeedFetchError("AWSフィードを取得できませんでした。") from error

    if len(payload) > MAX_FEED_BYTES:
        raise FeedFetchError("AWSフィードのサイズが上限を超えています。")
    return payload


def get_aws_updates(
    service_name: str,
    *,
    feed_data: bytes | None = None,
) -> list[dict[str, str]]:
    """Return up to three matching AWS What's New entries with source links."""
    normalized_name = normalize_service_name(service_name)
    parsed = feedparser.parse(feed_data if feed_data is not None else download_feed())
    if getattr(parsed, "bozo", False) and not parsed.entries:
        raise FeedFetchError("AWSフィードを解析できませんでした。")

    results: list[dict[str, str]] = []
    for entry in parsed.entries:
        title = _plain_text(entry.get("title"))
        if normalized_name.casefold() not in title.casefold():
            continue
        results.append(
            {
                "title": title,
                "published": _plain_text(entry.get("published")) or "日時不明",
                "summary": _plain_text(entry.get("summary")),
                "source_url": _safe_source_url(entry.get("link")),
            }
        )
        if len(results) == MAX_RESULTS:
            break
    return results
