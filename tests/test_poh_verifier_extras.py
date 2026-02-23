"""Extra tests for PoH verifier: decode JWT-style, verify_poh_with_token, providers."""

import base64
import json
from datetime import datetime, timedelta
from unittest.mock import patch

from interfaces.poh import HumanAttestation, AttestationProvider
from core import poh_verifier
from core.poh_verifier import (
    decode_human_token,
    verify_poh,
    verify_poh_with_token,
)


def test_decode_empty_returns_none():
    assert decode_human_token("") is None
    assert decode_human_token("   ") is None


def test_decode_invalid_base64_returns_none():
    assert decode_human_token("not-valid-base64!!!") is None


def test_decode_jwt_style():
    now = datetime.utcnow()
    payload = {
        "jti": "jwt_1",
        "provider": "oidc",
        "sub": "user_1",
        "iat": now.isoformat() + "Z",
        "exp": (now + timedelta(hours=1)).isoformat() + "Z",
        "iss": "https://iss.example.com",
    }
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    token = f"header.{payload_b64}.sig"
    att = decode_human_token(token)
    assert att is not None
    assert att.token_id == "jwt_1"
    assert att.subject == "user_1"
    assert att.provider == AttestationProvider.OIDC


def test_verify_poh_with_token_valid():
    now = datetime.utcnow()
    # Use 24h expiry so token is not expired regardless of clock
    payload = {
        "jti": "t1",
        "provider": "oidc",
        "sub": "u1",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=1)).timestamp()),
        "iss": "https://iss.example.com",
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    att = decode_human_token(raw)
    assert att is not None
    assert not att.is_expired(), "token should not be expired"
    assert verify_poh(att) is True
    with patch.object(poh_verifier, "FAIRAD_POH_STRICT", False):
        valid, _ = verify_poh_with_token(raw)
        assert valid is True


def test_verify_poh_with_token_invalid_decode():
    valid, att = verify_poh_with_token("not-valid-token")
    assert valid is False
    assert att is None


def test_verify_privy_valid():
    now = datetime.utcnow()
    att = HumanAttestation(
        token_id="privy_1",
        provider=AttestationProvider.PRIVY,
        subject="did:privy:abc",
        issued_at=now,
        expires_at=now + timedelta(hours=1),
        signature="sig",
        public_key_or_issuer="",
    )
    assert verify_poh(att) is True


def test_verify_worldcoin_valid():
    now = datetime.utcnow()
    att = HumanAttestation(
        token_id="wc_1",
        provider=AttestationProvider.WORLDCOIN,
        subject="0xabc",
        issued_at=now,
        expires_at=now + timedelta(hours=1),
        signature="s",
        public_key_or_issuer="",
    )
    assert verify_poh(att) is True


def test_decode_iat_exp_unix_timestamp():
    now = datetime.utcnow()
    iat = int(now.timestamp())
    exp = int((now + timedelta(hours=1)).timestamp())
    payload = {
        "jti": "u1",
        "sub": "u1",
        "iat": iat,
        "exp": exp,
        "iss": "https://i.com",
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    att = decode_human_token(raw)
    assert att is not None
    assert att.subject == "u1"
