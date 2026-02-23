"""Tests for URL validation (SSRF prevention)."""

from core.url_validation import (
    validate_manifest_url,
    is_blocked_hostname,
    is_private_or_reserved,
)


def test_validate_manifest_url_https_allowed():
    assert validate_manifest_url("https://example.com/.well-known/fairad.json") is True
    assert validate_manifest_url("https://shop.example.com/path") is True


def test_validate_manifest_url_http_blocked_by_default():
    assert validate_manifest_url("http://example.com/.well-known/fairad.json") is False
    assert (
        validate_manifest_url("http://example.com/.well-known/fairad.json", allow_http=True) is True
    )


def test_validate_manifest_url_private_ip_blocked():
    assert validate_manifest_url("https://127.0.0.1/.well-known/fairad.json") is False
    assert validate_manifest_url("https://192.168.1.1/.well-known/fairad.json") is False
    assert validate_manifest_url("https://10.0.0.1/.well-known/fairad.json") is False
    assert validate_manifest_url("https://169.254.169.254/") is False


def test_validate_manifest_url_invalid_scheme_blocked():
    assert validate_manifest_url("file:///etc/passwd") is False
    assert validate_manifest_url("ftp://example.com") is False


def test_is_blocked_hostname():
    assert is_blocked_hostname("localhost") is True
    assert is_blocked_hostname("metadata") is True
    assert is_blocked_hostname("example.com") is False


def test_is_private_or_reserved():
    assert is_private_or_reserved("127.0.0.1") is True
    assert is_private_or_reserved("10.0.0.1") is True
    assert is_private_or_reserved("8.8.8.8") is False
