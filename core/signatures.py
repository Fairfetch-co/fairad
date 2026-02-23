"""Ed25519 signing and verification for Payment Commitments and PoI."""

import base64
from nacl.signing import SigningKey, VerifyKey
from nacl.encoding import RawEncoder


def sign_payload(private_key_b64: str, payload: bytes) -> str:
    """Sign payload with Ed25519; return base64 signature."""
    key_bytes = base64.b64decode(private_key_b64)
    sk = SigningKey(key_bytes)
    sig = sk.sign(payload, encoder=RawEncoder)
    return base64.b64encode(sig.signature).decode("ascii")


def verify_signature(public_key_b64: str, payload: bytes, signature_b64: str) -> bool:
    """Verify Ed25519 signature; return True if valid."""
    try:
        pk = base64.b64decode(public_key_b64)
        sig = base64.b64decode(signature_b64)
        vk = VerifyKey(pk)
        vk.verify(payload, sig)
        return True
    except Exception:
        return False
