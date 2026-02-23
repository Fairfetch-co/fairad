"""Tests for Proof of Impression generation."""

from datetime import datetime, timedelta
from interfaces.payment import PaymentCommitment
from interfaces.poh import HumanAttestation, AttestationProvider
from core.poi import generate_poi


def test_generate_poi():
    now = datetime.utcnow()
    commitment = PaymentCommitment(
        commitment_id="c1",
        merchant_domain="shop.example.com",
        amount="100",
        currency="USD",
        category="electronics",
        committed_at=now,
        signature="sig",
        public_key="pk",
    )
    attestation = HumanAttestation(
        token_id="poh_1",
        provider=AttestationProvider.OIDC,
        subject="sub_1",
        issued_at=now,
        expires_at=now + timedelta(hours=1),
        signature="s",
        public_key_or_issuer="https://issuer.example.com",
    )
    poi = generate_poi(
        payment_commitment=commitment,
        human_attestation=attestation,
        merchant_name="Example Merchant",
        snippet_preview="Product X",
    )
    assert poi.poi_id.startswith("poi_")
    assert poi.human_attestation_token_id == "poh_1"
    assert poi.merchant_name == "Example Merchant"
    assert poi.disclosure_hash.startswith("sha256:")
    assert poi.receipt_hash().startswith("sha256:")
