"""Proof of Human (PoH) attestation types."""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class AttestationProvider(str, Enum):
    """Supported human attestation providers."""

    WORLDCOIN = "worldcoin"
    PRIVY = "privy"
    OIDC = "oidc"


class HumanAttestation(BaseModel):
    """
    Signed attestation proving a real human initiated the session.
    Carried in X-FairAd-Human-Token. Only valid PoH makes Payment Commitment binding.
    """

    token_id: str = Field(..., description="Unique token/claim ID")
    provider: AttestationProvider = Field(...)
    subject: str = Field(..., description="Provider-specific human identifier (opaque)")
    issued_at: datetime = Field(...)
    expires_at: datetime = Field(...)
    signature: str = Field(..., description="Provider or protocol signature (base64)")
    public_key_or_issuer: str = Field(
        ...,
        description="Public key or issuer URL for verification",
    )

    def is_expired(self) -> bool:
        """True if the attestation has expired."""
        return datetime.utcnow() >= self.expires_at
