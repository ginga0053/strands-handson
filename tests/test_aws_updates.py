from __future__ import annotations

from io import BytesIO

import pytest

from aws_updates import (
    MAX_FEED_BYTES,
    FeedFetchError,
    download_feed,
    get_aws_updates,
    normalize_service_name,
)

RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>AWS What's New</title>
  <item><title>Amazon Bedrock feature A</title><link>https://aws.amazon.com/a</link>
    <pubDate>Mon, 01 Dec 2026 00:00:00 GMT</pubDate>
    <description>&lt;b&gt;First&lt;/b&gt; update</description></item>
  <item><title>Amazon S3 feature</title><link>https://aws.amazon.com/s3</link>
    <pubDate>Tue, 02 Dec 2026 00:00:00 GMT</pubDate><description>S3 update</description></item>
  <item><title>AMAZON BEDROCK feature B</title><link>https://aws.amazon.com/b</link>
    <pubDate>Wed, 03 Dec 2026 00:00:00 GMT</pubDate><description>Second update</description></item>
</channel></rss>"""


def test_normalize_service_name() -> None:
    assert normalize_service_name("  Amazon   Bedrock ") == "Amazon Bedrock"


@pytest.mark.parametrize("value", ["", "   ", "x" * 81, "Bedrock\x00"])
def test_normalize_service_name_rejects_invalid_input(value: str) -> None:
    with pytest.raises(ValueError):
        normalize_service_name(value)


def test_get_aws_updates_matches_case_insensitively_and_preserves_sources() -> None:
    results = get_aws_updates("amazon bedrock", feed_data=RSS)
    assert [result["title"] for result in results] == [
        "Amazon Bedrock feature A",
        "AMAZON BEDROCK feature B",
    ]
    assert results[0]["source_url"] == "https://aws.amazon.com/a"
    assert results[0]["summary"] == "First update"


def test_get_aws_updates_returns_empty_list_for_no_match() -> None:
    assert get_aws_updates("AWS Lambda", feed_data=RSS) == []


class FakeResponse(BytesIO):
    def __init__(self, payload: bytes, content_length: str | None = None) -> None:
        super().__init__(payload)
        self.headers = {"Content-Length": content_length} if content_length else {}

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()


def test_download_feed_rejects_oversized_content_length() -> None:
    def opener(*_args: object, **_kwargs: object) -> FakeResponse:
        return FakeResponse(b"", str(MAX_FEED_BYTES + 1))

    with pytest.raises(FeedFetchError):
        download_feed(opener=opener)


def test_download_feed_wraps_network_errors() -> None:
    def opener(*_args: object, **_kwargs: object) -> FakeResponse:
        raise OSError("network details must not reach the UI")

    with pytest.raises(FeedFetchError, match="取得できません"):
        download_feed(opener=opener)
