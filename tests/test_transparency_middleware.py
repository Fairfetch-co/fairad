"""Tests for transparency middleware."""

from core.transparency_middleware import (
    transparency_headers,
    enforce_disclosure_in_body,
    TRANSPARENCY_HEADER,
    SPONSOR_HEADER,
)


def test_transparency_headers():
    h = transparency_headers("Acme Store")
    assert TRANSPARENCY_HEADER in h
    assert SPONSOR_HEADER in h
    assert h[SPONSOR_HEADER] == "Acme Store"
    assert "Sponsored Recommendation from [Acme Store]" == h[TRANSPARENCY_HEADER]


def test_enforce_disclosure_append():
    body = "Here are some products."
    out = enforce_disclosure_in_body(body, "Merchant X")
    assert "Sponsored Recommendation from [Merchant X]" in out
    assert out.endswith("\n\nSponsored Recommendation from [Merchant X]")


def test_enforce_disclosure_already_present():
    body = "Products. Sponsored Recommendation from [Merchant X]. Done."
    out = enforce_disclosure_in_body(body, "Merchant X")
    assert out == body


def test_enforce_disclosure_malformed_append():
    body = "Sponsored Recommendation from [Wrong]"
    out = enforce_disclosure_in_body(body, "Right")
    assert "Sponsored Recommendation from [Right]" in out
    assert out != body
