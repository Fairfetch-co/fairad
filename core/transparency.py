"""Transparency Middleware: enforce disclosure and hash for Proof of Impression."""

import hashlib

# Canonical prefix that must appear in agent UI when showing a FairAd sponsored snippet
DISCLOSURE_PREFIX = "Sponsored Recommendation from "


def disclosure_text(merchant_name: str) -> str:
    """Build the mandatory disclosure string. Must be appended to UI."""
    return f"{DISCLOSURE_PREFIX}[{merchant_name}]"


def agent_disclosure_hash(merchant_name: str, snippet_preview: str) -> str:
    """
    Hash that includes the disclosure text. The final Proof of Impression
    must include this hash for the payment to be valid.
    """
    text = disclosure_text(merchant_name) + "\n" + (snippet_preview or "")
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def validate_disclosure_in_content(content: str, merchant_name: str) -> bool:
    """Return True if content contains the required disclosure."""
    required = disclosure_text(merchant_name)
    return required in content
