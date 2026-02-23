"""
Settlement ledger stub: accepts PoI receipts, validates commitment + disclosure hash,
and records them for settlement. In production this would integrate with a real ledger.
"""

import json
import os
import uuid
from pathlib import Path
from datetime import datetime

from pydantic import ValidationError

from core.signatures import verify_signature
from core.poi import ProofOfImpression

# Optional: persist ledger to file (set FAIRAD_LEDGER_PATH)
LEDGER_PATH = os.environ.get("FAIRAD_LEDGER_PATH")
_ledger: "Ledger | None" = None


def get_ledger() -> "Ledger":
    global _ledger
    if _ledger is None:
        path = Path(LEDGER_PATH) if LEDGER_PATH else None
        _ledger = Ledger(persist_path=path)
    return _ledger


class Ledger:
    """
    In-memory (and optional file) ledger that accepts Proof of Impression receipts.
    Validates: commitment signature, disclosure hash format, unique poi_id.
    """

    def __init__(self, persist_path: Path | None = None):
        self._settlements: list[dict] = []
        self._poi_ids: set[str] = set()
        self._persist_path = persist_path
        if persist_path and persist_path.exists():
            self._load()

    def _load(self) -> None:
        if not self._persist_path:
            return
        try:
            data = json.loads(self._persist_path.read_text())
            self._settlements = data.get("settlements", [])
            self._poi_ids = {s["poi_id"] for s in self._settlements}
        except Exception:
            self._settlements = []
            self._poi_ids = set()

    def _save(self) -> None:
        if not self._persist_path:
            return
        self._persist_path.parent.mkdir(parents=True, exist_ok=True)
        self._persist_path.write_text(
            json.dumps(
                {"settlements": self._settlements, "version": "1.0"},
                indent=2,
            )
        )

    def submit_poi(self, payload: dict) -> dict:
        """
        Validate and accept a Proof of Impression. Returns
        { "accepted": True, "settlement_id": "...", "receipt_hash": "..." }
        or { "accepted": False, "error": "..." }.
        """
        try:
            poi = ProofOfImpression.model_validate(payload)
        except ValidationError as e:
            return {"accepted": False, "error": f"Invalid PoI: {e.errors()}"}

        if poi.poi_id in self._poi_ids:
            return {"accepted": False, "error": "duplicate_poi_id"}

        commitment = poi.payment_commitment
        payload_bytes = commitment.payload_for_signature()
        if not verify_signature(commitment.public_key, payload_bytes, commitment.signature):
            return {"accepted": False, "error": "invalid_commitment_signature"}

        if not poi.disclosure_hash.startswith("sha256:") or len(poi.disclosure_hash) != 7 + 64:
            return {"accepted": False, "error": "invalid_disclosure_hash_format"}

        receipt_hash = poi.receipt_hash()
        settlement_id = f"set_{uuid.uuid4().hex[:16]}"
        entry = {
            "settlement_id": settlement_id,
            "poi_id": poi.poi_id,
            "receipt_hash": receipt_hash,
            "merchant_domain": commitment.merchant_domain,
            "merchant_name": poi.merchant_name,
            "amount": commitment.amount,
            "currency": commitment.currency,
            "human_attestation_token_id": poi.human_attestation_token_id,
            "disclosure_hash": poi.disclosure_hash,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "status": "accepted",
        }
        self._settlements.append(entry)
        self._poi_ids.add(poi.poi_id)
        self._save()
        return {
            "accepted": True,
            "settlement_id": settlement_id,
            "receipt_hash": receipt_hash,
        }

    def get_settlement(self, settlement_id: str) -> dict | None:
        """Return settlement entry by settlement_id or None."""
        for s in self._settlements:
            if s["settlement_id"] == settlement_id:
                return s
        return None
