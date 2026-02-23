"""Tests for MCP server logic (shared with API)."""

import base64
import json
import os
from datetime import datetime, timedelta
from unittest.mock import patch

from mcp_server.logic import (
    get_manifest_dict,
    get_sponsored_context_result,
    build_payment_commitment,
    public_key_b64,
)


def test_get_manifest_dict():
    d = get_manifest_dict()
    assert "mcp_endpoint" in d
    assert "public_key" in d
    assert "bidding_categories" in d
    assert "min_bid" in d
    assert "currency" in d


def test_get_sponsored_context_result_success():
    result = get_sponsored_context_result("electronics")
    assert "error" not in result
    assert "payment_commitment" in result
    assert "product_metadata_markdown" in result
    assert result["merchant_domain"]
    assert "disclosure_required" in result


def test_get_sponsored_context_result_unsupported_category():
    result = get_sponsored_context_result("nonexistent_category_xyz")
    assert result.get("error") == "category_not_supported"
    assert "bidding_categories" in result


def test_get_sponsored_context_result_with_amount():
    result = get_sponsored_context_result("electronics", amount="200")
    assert "payment_commitment" in result
    assert result["payment_commitment"]["amount"] == "200"


def test_build_payment_commitment():
    c = build_payment_commitment("150", "apparel")
    assert c.amount == "150"
    assert c.category == "apparel"
    assert c.commitment_id.startswith("commit_")
    assert c.signature
    assert c.public_key


def test_public_key_b64():
    pk = public_key_b64()
    assert isinstance(pk, str)
    assert len(pk) > 0


def test_public_key_b64_without_signing_key():
    with patch.dict(os.environ, {"FAIRAD_SIGNING_KEY": ""}, clear=False):
        from mcp_server import logic

        old_val = logic.PRIVATE_KEY_B64
        logic.PRIVATE_KEY_B64 = ""
        try:
            pk = public_key_b64()
            assert pk == "dummy_public_key_for_test"
        finally:
            logic.PRIVATE_KEY_B64 = old_val


def test_build_payment_commitment_without_signing_key():
    with patch.dict(os.environ, {"FAIRAD_SIGNING_KEY": ""}, clear=False):
        from mcp_server import logic

        old_val = logic.PRIVATE_KEY_B64
        logic.PRIVATE_KEY_B64 = ""
        try:
            c = build_payment_commitment("100", "electronics")
            assert c.signature == "test_signature_no_key"
            assert c.public_key == "dummy_public_key_for_test"
        finally:
            logic.PRIVATE_KEY_B64 = old_val


def test_get_sponsored_context_result_with_valid_human_token():
    now = datetime.utcnow()
    payload = {
        "jti": "ht1",
        "provider": "oidc",
        "sub": "user1",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=1)).timestamp()),
        "iss": "https://iss.example.com",
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    result = get_sponsored_context_result("electronics", human_token=raw)
    assert "payment_commitment" in result
    assert result.get("commitment_binding") is True
