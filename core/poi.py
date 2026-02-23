"""Proof of Impression (PoI) generator — the Ad-Receipt for settlement."""

import hashlib
import json
from datetime import datetime
from pydantic import BaseModel, Field

from interfaces.payment import PaymentCommitment
from interfaces.poh import HumanAttestation
from core.transparency import agent_disclosure_hash


class ProofOfImpression(BaseModel):
    """
    Ad-Receipt: [Merchant Bid Signature] + [Human Attestation Token] + [Agent Disclosure Hash].
    This is the invoice the Agent sends to the FairAd network for settlement.
    """

    poi_id: str = Field(..., description="Unique Proof of Impression ID")
    payment_commitment: PaymentCommitment = Field(...)
    human_attestation_token_id: str = Field(
        ...,
        description="Reference to the PoH token that made this commitment binding",
    )
    disclosure_hash: str = Field(
        ...,
        description="sha256 hash including 'Sponsored Recommendation from [Merchant]'",
    )
    merchant_name: str = Field(..., description="Merchant display name for disclosure")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    receipt_signature: str | None = Field(
        default=None,
        description="Optional agent or network signature over the receipt",
    )

    def canonical_payload(self) -> bytes:
        """Payload for receipt signing or hashing."""
        data = {
            "poi_id": self.poi_id,
            "commitment_id": self.payment_commitment.commitment_id,
            "human_token_id": self.human_attestation_token_id,
            "disclosure_hash": self.disclosure_hash,
            "merchant_name": self.merchant_name,
            "created_at": self.created_at.isoformat() + "Z",
        }
        return json.dumps(data, sort_keys=True).encode("utf-8")

    def receipt_hash(self) -> str:
        """Unique hash of this PoI for ledger/settlement."""
        return "sha256:" + hashlib.sha256(self.canonical_payload()).hexdigest()


def generate_poi(
    payment_commitment: PaymentCommitment,
    human_attestation: HumanAttestation,
    merchant_name: str,
    snippet_preview: str = "",
    poi_id: str | None = None,
) -> ProofOfImpression:
    """
    Build the final Ad-Receipt (Proof of Impression) from:
    - Merchant bid signature (inside PaymentCommitment)
    - Human attestation token
    - Agent disclosure hash (must include "Sponsored Recommendation from [Merchant]")
    """
    import uuid

    disclosure_hash = agent_disclosure_hash(merchant_name, snippet_preview)
    return ProofOfImpression(
        poi_id=poi_id or f"poi_{uuid.uuid4().hex[:16]}",
        payment_commitment=payment_commitment,
        human_attestation_token_id=human_attestation.token_id,
        disclosure_hash=disclosure_hash,
        merchant_name=merchant_name,
    )
