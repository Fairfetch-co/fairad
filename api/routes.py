"""FairAd API routes: manifest, sponsored context, settlement."""

import re

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from mcp_server.logic import get_manifest_dict, get_sponsored_context_result
from settlement.ledger import get_ledger

router = APIRouter()

# Header name for Proof of Human (protocol requirement)
X_FAIRAD_HUMAN_TOKEN = "x-fairad-human-token"

# Input validation: prevent abuse and injection
CATEGORY_MAX_LEN = 128
AMOUNT_MAX_LEN = 24
SETTLEMENT_ID_PATTERN = re.compile(r"^set_[a-f0-9]{16}$")


class SponsoredContextRequest(BaseModel):
    """Body for POST /sponsored-context."""

    category: str = Field(
        ...,
        min_length=1,
        max_length=CATEGORY_MAX_LEN,
        description="Bidding category (e.g. electronics, apparel)",
        pattern=r"^[a-zA-Z0-9_-]+$",
    )
    amount: str | None = Field(
        default=None,
        max_length=AMOUNT_MAX_LEN,
        description="Bid amount in smallest currency unit; omit for min_bid",
        pattern=r"^\d+$",
    )


@router.get("/manifest", response_model=dict)
def get_manifest():
    """
    Return the FairAd manifest (same as .well-known/fairad.json).
    Used by agents for discovery when calling the HTTP API instead of MCP.
    """
    return get_manifest_dict()


@router.get("/well-known/fairad.json", response_model=dict)
def well_known_fairad():
    """Serve manifest at well-known path (also available at /manifest)."""
    return get_manifest_dict()


@router.post("/sponsored-context", response_model=dict)
def post_sponsored_context(
    body: SponsoredContextRequest,
    x_fairad_human_token: str | None = Header(None, alias=X_FAIRAD_HUMAN_TOKEN),
):
    """
    Request sponsored product context and a Payment Commitment.
    Pass X-FairAd-Human-Token header for binding commitment (Proof of Human).
    """
    result = get_sponsored_context_result(
        category=body.category,
        amount=body.amount,
        human_token=x_fairad_human_token,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result)
    return result


@router.post("/settlement/submit", response_model=dict)
def submit_poi(body: dict):
    """
    Submit a Proof of Impression (PoI) for settlement.
    Body must be the PoI JSON (poi_id, payment_commitment, human_attestation_token_id, disclosure_hash, merchant_name, etc.).
    Returns settlement_id when accepted.
    """
    ledger = get_ledger()
    out = ledger.submit_poi(body)
    if not out["accepted"]:
        raise HTTPException(status_code=400, detail=out.get("error", "Invalid PoI"))
    return {"settlement_id": out["settlement_id"], "receipt_hash": out.get("receipt_hash")}


@router.get("/settlement/status/{settlement_id}", response_model=dict)
def settlement_status(settlement_id: str):
    """Get status of a submitted PoI by settlement_id."""
    if not settlement_id or not SETTLEMENT_ID_PATTERN.match(settlement_id):
        raise HTTPException(status_code=400, detail="Invalid settlement_id format")
    ledger = get_ledger()
    entry = ledger.get_settlement(settlement_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Settlement not found")
    return entry
