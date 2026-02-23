"""Payment Commitment: merchant promise to pay upon proof of human-verified impression."""

from datetime import datetime
from pydantic import BaseModel, Field


class PaymentCommitment(BaseModel):
    """
    Cryptographic commitment from the Merchant to pay $X upon proof of
    human-verified impression. Becomes legally binding only when PoH is valid.
    """

    commitment_id: str = Field(..., description="Unique ID for this commitment")
    merchant_domain: str = Field(..., description="Merchant origin (e.g. shop.example.com)")
    amount: str = Field(..., description="Amount in smallest currency unit")
    currency: str = Field(default="USD")
    category: str = Field(..., description="Bidding category this commitment applies to")
    committed_at: datetime = Field(default_factory=datetime.utcnow)
    signature: str = Field(..., description="Ed25519 signature over commitment payload (base64)")
    public_key: str = Field(..., description="Merchant public key (base64) for verification")

    def payload_for_signature(self) -> bytes:
        """Canonical payload used for signing/verification (excludes signature/public_key)."""
        parts = [
            self.commitment_id,
            self.merchant_domain,
            self.amount,
            self.currency,
            self.category,
            self.committed_at.isoformat() + "Z",
        ]
        return "|".join(parts).encode("utf-8")
