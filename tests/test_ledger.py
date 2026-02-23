"""Tests for settlement ledger (PoI submit and validation)."""

from datetime import datetime, timedelta
import base64
from nacl.signing import SigningKey

from settlement.ledger import Ledger
from core.transparency import agent_disclosure_hash
from interfaces.payment import PaymentCommitment
from interfaces.poh import HumanAttestation, AttestationProvider


def _make_signed_commitment():
    sk = SigningKey.generate()
    pk_b64 = base64.b64encode(bytes(sk.verify_key)).decode("ascii")
    commitment_id = "commit_test123"
    committed_at = datetime.utcnow()
    parts = [
        commitment_id,
        "shop.example.com",
        "100",
        "USD",
        "electronics",
        committed_at.isoformat() + "Z",
    ]
    payload = "|".join(parts).encode("utf-8")
    sig = base64.b64encode(sk.sign(payload).signature).decode("ascii")
    return PaymentCommitment(
        commitment_id=commitment_id,
        merchant_domain="shop.example.com",
        amount="100",
        currency="USD",
        category="electronics",
        committed_at=committed_at,
        signature=sig,
        public_key=pk_b64,
    )


def test_ledger_accepts_valid_poi():
    commitment = _make_signed_commitment()
    now = datetime.utcnow()
    attestation = HumanAttestation(
        token_id="poh_1",
        provider=AttestationProvider.OIDC,
        subject="sub_1",
        issued_at=now,
        expires_at=now + timedelta(hours=1),
        signature="s",
        public_key_or_issuer="https://issuer.example.com",
    )
    disclosure_hash = agent_disclosure_hash("Example Merchant", "snippet")
    payload = {
        "poi_id": "poi_abc123",
        "payment_commitment": commitment.model_dump(mode="json"),
        "human_attestation_token_id": attestation.token_id,
        "disclosure_hash": disclosure_hash,
        "merchant_name": "Example Merchant",
    }
    ledger = Ledger()
    out = ledger.submit_poi(payload)
    assert out["accepted"] is True
    assert "settlement_id" in out
    assert out["settlement_id"].startswith("set_")
    assert ledger.get_settlement(out["settlement_id"]) is not None


def test_ledger_rejects_duplicate_poi_id():
    commitment = _make_signed_commitment()
    disclosure_hash = agent_disclosure_hash("Merchant", "snippet")
    payload = {
        "poi_id": "poi_dup",
        "payment_commitment": commitment.model_dump(mode="json"),
        "human_attestation_token_id": "poh_1",
        "disclosure_hash": disclosure_hash,
        "merchant_name": "Merchant",
    }
    ledger = Ledger()
    assert ledger.submit_poi(payload)["accepted"] is True
    assert ledger.submit_poi(payload)["accepted"] is False
    assert ledger.submit_poi(payload)["error"] == "duplicate_poi_id"


def test_ledger_rejects_invalid_signature():
    commitment = _make_signed_commitment()
    # Tamper with signature
    commitment.signature = "invalid_sig"
    disclosure_hash = agent_disclosure_hash("Merchant", "snippet")
    payload = {
        "poi_id": "poi_tampered",
        "payment_commitment": commitment.model_dump(mode="json"),
        "human_attestation_token_id": "poh_1",
        "disclosure_hash": disclosure_hash,
        "merchant_name": "Merchant",
    }
    ledger = Ledger()
    out = ledger.submit_poi(payload)
    assert out["accepted"] is False
    assert "invalid_commitment_signature" in out["error"]


def test_ledger_rejects_invalid_disclosure_hash():
    commitment = _make_signed_commitment()
    payload = {
        "poi_id": "poi_badhash",
        "payment_commitment": commitment.model_dump(mode="json"),
        "human_attestation_token_id": "poh_1",
        "disclosure_hash": "not_sha256_format",
        "merchant_name": "M",
    }
    ledger = Ledger()
    out = ledger.submit_poi(payload)
    assert out["accepted"] is False
    assert "invalid_disclosure_hash_format" in out["error"]


def test_ledger_get_settlement_returns_none_for_unknown():
    ledger = Ledger()
    assert ledger.get_settlement("set_nonexistent") is None


def test_ledger_load_invalid_json_falls_back_to_empty(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("not valid json {")
    ledger = Ledger(persist_path=path)
    assert ledger.get_settlement("set_any") is None


def test_ledger_persist_and_load(tmp_path):
    commitment = _make_signed_commitment()
    disclosure_hash = agent_disclosure_hash("P", "s")
    path = tmp_path / "ledger.json"
    ledger = Ledger(persist_path=path)
    payload = {
        "poi_id": "poi_persist",
        "payment_commitment": commitment.model_dump(mode="json"),
        "human_attestation_token_id": "poh_1",
        "disclosure_hash": disclosure_hash,
        "merchant_name": "P",
    }
    out = ledger.submit_poi(payload)
    assert out["accepted"] is True
    sid = out["settlement_id"]
    ledger2 = Ledger(persist_path=path)
    entry = ledger2.get_settlement(sid)
    assert entry is not None
    assert entry["poi_id"] == "poi_persist"
