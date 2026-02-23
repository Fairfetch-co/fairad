"""Tests for transparency disclosure and hash."""

from core.transparency import (
    disclosure_text,
    agent_disclosure_hash,
    validate_disclosure_in_content,
    DISCLOSURE_PREFIX,
)


def test_disclosure_text():
    assert "Sponsored Recommendation from [Acme]" == disclosure_text("Acme")
    assert DISCLOSURE_PREFIX in disclosure_text("Acme")


def test_disclosure_hash():
    h = agent_disclosure_hash("Acme", "snippet")
    assert h.startswith("sha256:")
    assert len(h) == 7 + 64  # "sha256:" + hex digest


def test_validate_disclosure():
    assert (
        validate_disclosure_in_content(
            "Here are some products. Sponsored Recommendation from [Acme]. Great deals.",
            "Acme",
        )
        is True
    )
    assert validate_disclosure_in_content("Just some text", "Acme") is False
