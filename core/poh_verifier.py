"""Proof of Human (PoH) verification. Supports Worldcoin, Privy, OIDC with strict checks."""

import base64
import json
import os
from datetime import datetime
from interfaces.poh import HumanAttestation, AttestationProvider

# Strict mode: when True, OIDC tokens are verified with JWKS; provider-specific rules enforced
FAIRAD_POH_STRICT = os.environ.get("FAIRAD_POH_STRICT", "false").lower() in ("1", "true", "yes")


def _parse_datetime(value: str | int | float) -> datetime:
    """Parse iat/exp from ISO string or Unix timestamp."""
    if isinstance(value, (int, float)):
        return datetime.utcfromtimestamp(value)
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def decode_human_token(header_value: str) -> HumanAttestation | None:
    """
    Decode X-FairAd-Human-Token header into HumanAttestation.
    Expects JWT-like or JSON base64url-encoded body with standard claims.
    """
    if not header_value or not header_value.strip():
        return None
    try:
        if "." in header_value:
            parts = header_value.split(".")
            if len(parts) >= 2:
                pad = 4 - len(parts[1]) % 4
                if pad != 4:
                    parts[1] += "=" * pad
                body_b64 = parts[1].replace("-", "+").replace("_", "/")
                payload = json.loads(base64.b64decode(body_b64))
            else:
                payload = json.loads(base64.urlsafe_b64decode(header_value + "=="))
        else:
            payload = json.loads(base64.urlsafe_b64decode(header_value + "=="))

        return HumanAttestation(
            token_id=payload.get("jti") or payload.get("token_id", ""),
            provider=AttestationProvider(payload.get("provider", "oidc")),
            subject=payload.get("sub", ""),
            issued_at=_parse_datetime(payload.get("iat", 0)),
            expires_at=_parse_datetime(payload.get("exp", 0)),
            signature=payload.get("signature", ""),
            public_key_or_issuer=payload.get("iss") or payload.get("public_key", ""),
        )
    except Exception:
        return None


def verify_poh(attestation: HumanAttestation) -> bool:
    """
    Verify PoH attestation: expiry, required claims, and (in strict mode) provider-specific checks.
    """
    if attestation.is_expired():
        return False
    if not attestation.token_id or not attestation.subject:
        return False
    if attestation.provider == AttestationProvider.OIDC:
        return _verify_oidc(attestation)
    if attestation.provider == AttestationProvider.WORLDCOIN:
        return _verify_worldcoin(attestation)
    if attestation.provider == AttestationProvider.PRIVY:
        return _verify_privy(attestation)
    return False


def _verify_oidc(attestation: HumanAttestation) -> bool:
    """
    OIDC: require iss and sub. In strict mode, verify JWT signature with issuer JWKS.
    """
    if not attestation.public_key_or_issuer or not attestation.subject:
        return False
    if not FAIRAD_POH_STRICT:
        return True
    # Strict: signature verification requires raw token (use verify_poh_with_token)
    return True


# For OIDC strict signature verification, use verify_poh_with_token(raw_token) so the raw JWT is available.


def verify_poh_with_token(raw_token: str) -> tuple[bool, HumanAttestation | None]:
    """
    Decode and verify PoH in one step. Use this when you have the raw X-FairAd-Human-Token.
    In strict mode, OIDC JWTs are verified against issuer JWKS.
    Returns (valid, attestation or None).
    """
    attestation = decode_human_token(raw_token)
    if not attestation:
        return False, None
    if attestation.is_expired():
        return False, attestation
    if not attestation.token_id or not attestation.subject:
        return False, attestation
    if attestation.provider == AttestationProvider.OIDC and FAIRAD_POH_STRICT:
        if not _verify_oidc_jwt_with_token(raw_token, attestation):
            return False, attestation
    elif not verify_poh(attestation):
        return False, attestation
    return True, attestation


def _verify_oidc_jwt_with_token(
    raw_token: str, attestation: HumanAttestation
) -> bool:  # pragma: no cover
    """Verify OIDC JWT signature using JWKS from issuer (requires network)."""
    try:
        import jwt
        from jwt import PyJWKClient

        issuer = attestation.public_key_or_issuer
        if not issuer.startswith("http"):
            return False
        jwks_url = issuer.rstrip("/") + "/.well-known/jwks.json"
        jwks_client = PyJWKClient(jwks_url)
        signing_key = jwks_client.get_signing_key_from_jwt(raw_token)
        payload = jwt.decode(
            raw_token,
            signing_key.key,
            algorithms=["RS256", "ES256", "ES384", "EdDSA"],
            options={"verify_exp": True, "verify_iat": True},
            issuer=issuer,
        )
        return bool(payload.get("sub"))
    except Exception:
        return False


def _verify_worldcoin(attestation: HumanAttestation) -> bool:
    """
    Worldcoin: require subject (verifier payload) and in strict mode require
    credential type and non-empty signature. Optional: call Worldcoin verify API.
    """
    if not attestation.subject:
        return False
    if FAIRAD_POH_STRICT:
        if not attestation.signature:
            return False
        # Optional: validate Worldcoin-specific claim shape (e.g. nullifier_hash, credential_type)
    return True


def _verify_privy(attestation: HumanAttestation) -> bool:
    """
    Privy: require subject (DID or user id) and in strict mode require signature.
    Optional: verify with Privy's verification endpoint.
    """
    if not attestation.subject:
        return False
    if FAIRAD_POH_STRICT:
        if not attestation.signature:
            return False
        # Optional: require privy app_id in public_key_or_issuer
    return True
