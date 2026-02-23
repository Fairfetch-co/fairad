"""Tests for Ed25519 signing and verification."""

import base64
from nacl.signing import SigningKey

from core.signatures import sign_payload, verify_signature


def test_sign_and_verify():
    sk = SigningKey.generate()
    private_b64 = base64.b64encode(sk.encode()).decode("ascii")
    pk_b64 = base64.b64encode(bytes(sk.verify_key)).decode("ascii")
    payload = b"commit_1|shop.example.com|100|USD|electronics|2025-01-01T00:00:00Z"
    sig = sign_payload(private_b64, payload)
    assert verify_signature(pk_b64, payload, sig) is True
    assert verify_signature(pk_b64, payload + b"x", sig) is False
