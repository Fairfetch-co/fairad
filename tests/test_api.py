"""Tests for FairAd HTTP API."""

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["protocol"] == "fairad"


def test_manifest():
    r = client.get("/manifest")
    assert r.status_code == 200
    data = r.json()
    assert "mcp_endpoint" in data
    assert "public_key" in data
    assert "bidding_categories" in data
    assert "min_bid" in data


def test_well_known_fairad():
    r = client.get("/well-known/fairad.json")
    assert r.status_code == 200
    assert "mcp_endpoint" in r.json()


def test_sponsored_context():
    r = client.post("/sponsored-context", json={"category": "electronics"})
    assert r.status_code == 200
    data = r.json()
    assert "payment_commitment" in data
    assert data["merchant_domain"] is not None
    assert "disclosure_required" in data


def test_sponsored_context_unsupported_category():
    r = client.post("/sponsored-context", json={"category": "nonexistent_category_xyz"})
    assert r.status_code == 400


def test_settlement_submit_invalid_poi():
    r = client.post("/settlement/submit", json={"poi_id": "x"})  # missing required fields
    assert r.status_code == 400


def test_settlement_submit_success_and_status():
    from datetime import datetime
    import base64
    from nacl.signing import SigningKey
    from core.transparency import agent_disclosure_hash
    from interfaces.payment import PaymentCommitment

    sk = SigningKey.generate()
    committed_at = datetime.utcnow()
    parts = ["c1", "shop.example.com", "100", "USD", "electronics", committed_at.isoformat() + "Z"]
    payload_bytes = "|".join(parts).encode("utf-8")
    sig = base64.b64encode(sk.sign(payload_bytes).signature).decode("ascii")
    pk_b64 = base64.b64encode(bytes(sk.verify_key)).decode("ascii")
    commitment = PaymentCommitment(
        commitment_id="c1",
        merchant_domain="shop.example.com",
        amount="100",
        currency="USD",
        category="electronics",
        committed_at=committed_at,
        signature=sig,
        public_key=pk_b64,
    )
    disclosure_hash = agent_disclosure_hash("Test Merchant", "snippet")
    poi_payload = {
        "poi_id": "poi_api_test_1",
        "payment_commitment": commitment.model_dump(mode="json"),
        "human_attestation_token_id": "poh_1",
        "disclosure_hash": disclosure_hash,
        "merchant_name": "Test Merchant",
    }
    r = client.post("/settlement/submit", json=poi_payload)
    assert r.status_code == 200
    data = r.json()
    assert "settlement_id" in data
    sid = data["settlement_id"]
    r2 = client.get(f"/settlement/status/{sid}")
    assert r2.status_code == 200
    assert r2.json()["poi_id"] == "poi_api_test_1"


def test_settlement_status_404():
    r = client.get("/settlement/status/set_0000000000000000")
    assert r.status_code == 404


def test_settlement_status_invalid_id_400():
    r = client.get("/settlement/status/invalid")
    assert r.status_code == 400
    r2 = client.get("/settlement/status/set_short")
    assert r2.status_code == 400
