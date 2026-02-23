"""
Shared merchant logic for MCP and HTTP API.
Builds payment commitments and sponsored context response.
"""

import os
import uuid
from datetime import datetime
import base64
from nacl.signing import SigningKey
from nacl.encoding import RawEncoder

from interfaces.manifest import FairAdManifest
from interfaces.payment import PaymentCommitment
from core.poh_verifier import decode_human_token, verify_poh
from core.transparency import disclosure_text

# Config (same as server.py)
MERCHANT_DOMAIN = os.environ.get("FAIRAD_MERCHANT_DOMAIN", "merchant.example.com")
MERCHANT_NAME = os.environ.get("FAIRAD_MERCHANT_NAME", "Example Merchant")
BIDDING_CATEGORIES = os.environ.get("FAIRAD_BIDDING_CATEGORIES", "electronics,apparel").split(",")
CURRENCY = os.environ.get("FAIRAD_CURRENCY", "USD")
MIN_BID = os.environ.get("FAIRAD_MIN_BID", "100")
PRIVATE_KEY_B64 = os.environ.get("FAIRAD_SIGNING_KEY")


def _signing_key() -> SigningKey | None:
    if not PRIVATE_KEY_B64:
        return None
    try:
        return SigningKey(base64.b64decode(PRIVATE_KEY_B64))
    except Exception:
        return None


def public_key_b64() -> str:
    sk = _signing_key()
    if sk is None:
        return "dummy_public_key_for_test"
    return base64.b64encode(bytes(sk.verify_key)).decode("ascii")


def build_payment_commitment(amount: str, category: str) -> PaymentCommitment:
    """Create and sign a Payment Commitment for the given bid."""
    commitment_id = f"commit_{uuid.uuid4().hex[:16]}"
    committed_at = datetime.utcnow()
    parts = [
        commitment_id,
        MERCHANT_DOMAIN,
        amount,
        CURRENCY,
        category,
        committed_at.isoformat() + "Z",
    ]
    payload = "|".join(parts).encode("utf-8")
    if _signing_key():
        sig = _signing_key().sign(payload, encoder=RawEncoder)
        signature_b64 = base64.b64encode(sig.signature).decode("ascii")
    else:
        signature_b64 = "test_signature_no_key"
    return PaymentCommitment(
        commitment_id=commitment_id,
        merchant_domain=MERCHANT_DOMAIN,
        amount=amount,
        currency=CURRENCY,
        category=category,
        committed_at=committed_at,
        signature=signature_b64,
        public_key=public_key_b64(),
    )


def sample_products_markdown(category: str) -> str:
    """Sample rich product metadata in Markdown (in production, fetch from catalog)."""
    return f"""## Sponsored products ({category})

| Product | Price | Description |
|---------|-------|-------------|
| Wireless Earbuds Pro | $79.99 | Noise-cancelling, 24h battery |
| Smart Watch Series X | $249.00 | Health tracking, GPS |
| Portable Charger 20K | $34.99 | Fast charge, compact |

*Sponsored Recommendation from [{MERCHANT_NAME}]*
"""


def get_manifest_dict() -> dict:
    """Return merchant manifest as dict (for API and MCP get_manifest)."""
    mcp_endpoint = os.environ.get("FAIRAD_MCP_ENDPOINT", f"https://{MERCHANT_DOMAIN}/mcp")
    manifest = FairAdManifest(
        mcp_endpoint=mcp_endpoint,
        public_key=public_key_b64(),
        bidding_categories=BIDDING_CATEGORIES,
        currency=CURRENCY,
        min_bid=MIN_BID,
    )
    return manifest.model_dump(mode="json")


def get_sponsored_context_result(
    category: str,
    amount: str | None = None,
    human_token: str | None = None,
) -> dict:
    """Compute sponsored context and payment commitment; used by MCP tool and HTTP API."""
    if category not in BIDDING_CATEGORIES:
        return {
            "error": "category_not_supported",
            "message": f"Merchant only bids on: {', '.join(BIDDING_CATEGORIES)}",
            "bidding_categories": BIDDING_CATEGORIES,
        }
    bid = amount or MIN_BID
    commitment = build_payment_commitment(bid, category)
    poh_valid = False
    if human_token:
        attestation = decode_human_token(human_token)
        if attestation:
            poh_valid = verify_poh(attestation)
    disclosure = disclosure_text(MERCHANT_NAME)
    return {
        "merchant_name": MERCHANT_NAME,
        "merchant_domain": MERCHANT_DOMAIN,
        "product_metadata_markdown": sample_products_markdown(category),
        "product_metadata_json": {
            "category": category,
            "products": [
                {"name": "Wireless Earbuds Pro", "price": "79.99", "currency": CURRENCY},
                {"name": "Smart Watch Series X", "price": "249.00", "currency": CURRENCY},
                {"name": "Portable Charger 20K", "price": "34.99", "currency": CURRENCY},
            ],
        },
        "payment_commitment": commitment.model_dump(mode="json"),
        "commitment_binding": poh_valid,
        "disclosure_required": disclosure,
        "message": "Include the disclosure_required text in the UI and hash it into Proof of Impression for valid settlement.",
    }
