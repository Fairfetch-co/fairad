"""Tests for discovery crawler."""

import json
from unittest.mock import MagicMock

import httpx
from discovery.crawler import (
    manifest_url,
    crawl_domain,
    load_directory,
    save_directory,
    DiscoveryCrawler,
)


def test_manifest_url():
    assert ".well-known/fairad.json" in manifest_url("example.com")
    assert "https://" in manifest_url("example.com")
    assert ".well-known/fairad.json" in manifest_url("https://shop.example.com")


def test_crawl_domain_ssrf_blocked():
    # Private IP / SSRF targets must be blocked before any HTTP call
    assert crawl_domain("127.0.0.1") is None
    assert crawl_domain("169.254.169.254") is None


def test_load_directory_missing(tmp_path):
    assert load_directory(tmp_path / "nonexistent.json") == []


def test_save_and_load_directory(tmp_path):
    path = tmp_path / "dir.json"
    merchants = [{"domain": "a.com", "mcp_endpoint": "https://a.com/mcp"}]
    save_directory(merchants, path)
    assert path.exists()
    assert load_directory(path) == merchants


def test_crawl_domain_success():
    manifest_data = {
        "mcp_endpoint": "https://shop.example.com/mcp",
        "public_key": "dGVzdA==",
        "bidding_categories": ["electronics"],
        "currency": "USD",
        "min_bid": "100",
    }
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = manifest_data
    mock_resp.raise_for_status = MagicMock()
    mock_client = MagicMock()
    mock_client.get.return_value = mock_resp

    result = crawl_domain("example.com", client=mock_client)
    assert result is not None
    assert result.min_bid == "100"
    assert result.bidding_categories == ["electronics"]


def test_crawl_domain_http_error():
    mock_client = MagicMock()
    mock_client.get.return_value.raise_for_status.side_effect = httpx.HTTPStatusError(
        "404", request=MagicMock(), response=MagicMock(status_code=404)
    )
    result = crawl_domain("example.com", client=mock_client)
    assert result is None


def test_crawl_domain_invalid_json():
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.side_effect = json.JSONDecodeError("err", "", 0)
    mock_client = MagicMock()
    mock_client.get.return_value = mock_resp
    assert crawl_domain("example.com", client=mock_client) is None


def test_discovery_crawler_discover(tmp_path):
    manifest_data = {
        "mcp_endpoint": "https://shop.example.com/mcp",
        "public_key": "pk",
        "bidding_categories": ["electronics"],
        "currency": "USD",
        "min_bid": "100",
    }
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = manifest_data
    mock_resp.raise_for_status = MagicMock()
    mock_client = MagicMock()
    mock_client.get.return_value = mock_resp

    ledger_path = tmp_path / "merchant_directory.json"
    crawler = DiscoveryCrawler(directory_path=ledger_path, client=mock_client)
    assert crawler.discover("shop.example.com") is True
    merchants = crawler.list_merchants()
    assert len(merchants) == 1
    assert merchants[0]["domain"] == "shop.example.com"
    assert merchants[0]["min_bid"] == "100"


def test_discovery_crawler_discover_fail(tmp_path):
    mock_client = MagicMock()
    mock_client.get.return_value.raise_for_status.side_effect = httpx.HTTPStatusError(
        "500", request=MagicMock(), response=MagicMock(status_code=500)
    )
    crawler = DiscoveryCrawler(directory_path=tmp_path / "dir.json", client=mock_client)
    assert crawler.discover("bad.example.com") is False
    assert crawler.list_merchants() == []


def test_discovery_crawler_discover_many(tmp_path):
    manifest_data = {
        "mcp_endpoint": "https://a.com/mcp",
        "public_key": "pk",
        "bidding_categories": ["e"],
        "currency": "USD",
        "min_bid": "100",
    }
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = manifest_data
    mock_resp.raise_for_status = MagicMock()
    mock_client = MagicMock()

    def get_side_effect(url):
        if "bad.com" in url:
            raise httpx.HTTPStatusError(
                "500", request=MagicMock(), response=MagicMock(status_code=500)
            )
        return mock_resp

    mock_client.get.side_effect = get_side_effect
    crawler = DiscoveryCrawler(directory_path=tmp_path / "d.json", client=mock_client)
    results = crawler.discover_many(["good.com", "bad.com"])
    assert results["good.com"] is True
    assert results["bad.com"] is False
