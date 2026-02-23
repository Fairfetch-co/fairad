"""Tests for stricter PoH provider checks."""

from datetime import datetime, timedelta

from interfaces.poh import HumanAttestation, AttestationProvider
from core.poh_verifier import verify_poh, decode_human_token


def test_verify_poh_rejects_expired():
    now = datetime.utcnow()
    attestation = HumanAttestation(
        token_id="jti1",
        provider=AttestationProvider.OIDC,
        subject="user_1",
        issued_at=now - timedelta(hours=2),
        expires_at=now - timedelta(hours=1),
        signature="sig",
        public_key_or_issuer="https://issuer.example.com",
    )
    assert verify_poh(attestation) is False


def test_verify_poh_rejects_empty_subject():
    now = datetime.utcnow()
    attestation = HumanAttestation(
        token_id="jti1",
        provider=AttestationProvider.OIDC,
        subject="",
        issued_at=now,
        expires_at=now + timedelta(hours=1),
        signature="sig",
        public_key_or_issuer="https://issuer.example.com",
    )
    assert verify_poh(attestation) is False


def test_verify_poh_rejects_empty_token_id():
    now = datetime.utcnow()
    attestation = HumanAttestation(
        token_id="",
        provider=AttestationProvider.OIDC,
        subject="user_1",
        issued_at=now,
        expires_at=now + timedelta(hours=1),
        signature="sig",
        public_key_or_issuer="https://issuer.example.com",
    )
    assert verify_poh(attestation) is False


def test_verify_poh_accepts_valid_oidc():
    now = datetime.utcnow()
    attestation = HumanAttestation(
        token_id="jti1",
        provider=AttestationProvider.OIDC,
        subject="user_1",
        issued_at=now,
        expires_at=now + timedelta(hours=1),
        signature="sig",
        public_key_or_issuer="https://issuer.example.com",
    )
    assert verify_poh(attestation) is True


def test_verify_worldcoin_requires_subject():
    now = datetime.utcnow()
    attestation = HumanAttestation(
        token_id="wc_1",
        provider=AttestationProvider.WORLDCOIN,
        subject="",
        issued_at=now,
        expires_at=now + timedelta(hours=1),
        signature="sig",
        public_key_or_issuer="",
    )
    assert verify_poh(attestation) is False


def test_decode_human_token_base64_json():
    import base64
    import json

    now = datetime.utcnow()
    payload = {
        "jti": "token_1",
        "provider": "oidc",
        "sub": "sub_1",
        "iat": now.isoformat() + "Z",
        "exp": (now + timedelta(hours=1)).isoformat() + "Z",
        "iss": "https://iss.example.com",
    }
    token = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    att = decode_human_token(token)
    assert att is not None
    assert att.token_id == "token_1"
    assert att.subject == "sub_1"
    assert att.provider == AttestationProvider.OIDC
