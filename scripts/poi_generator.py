#!/usr/bin/env python3
"""
Proof of Impression (PoI) generator — produces the Ad-Receipt for settlement.
Usage: agent combines [Merchant Bid Signature] + [Human Attestation Token] + [Agent Disclosure Hash].
"""

import argparse
import json
import sys
from pathlib import Path

# Add project root for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from interfaces.payment import PaymentCommitment
from interfaces.poh import HumanAttestation, AttestationProvider
from core.poi import generate_poi
from core.transparency import disclosure_text, validate_disclosure_in_content


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Generate FairAd Proof of Impression (Ad-Receipt) for settlement"
    )
    ap.add_argument("--commitment", required=True, help="Path to payment_commitment JSON file")
    ap.add_argument(
        "--human-token", required=True, help="Path to human attestation JSON or inline token ID"
    )
    ap.add_argument("--merchant-name", required=True, help="Merchant display name (for disclosure)")
    ap.add_argument("--snippet", default="", help="Snippet preview to include in disclosure hash")
    ap.add_argument("--poi-id", default=None, help="Optional PoI ID")
    ap.add_argument(
        "--verify-disclosure",
        action="store_true",
        help="Require snippet to contain disclosure text",
    )
    ap.add_argument("-o", "--output", default=None, help="Write receipt JSON to file")
    args = ap.parse_args()

    with open(args.commitment) as f:
        commitment_data = json.load(f)
    commitment = PaymentCommitment.model_validate(commitment_data)

    # Human token: either path to JSON or inline token_id for testing
    human_path = Path(args.human_token)
    if human_path.exists():
        with open(human_path) as f:
            poh_data = json.load(f)
        attestation = HumanAttestation.model_validate(poh_data)
    else:
        # Inline token ID (testing)
        from datetime import datetime, timedelta

        attestation = HumanAttestation(
            token_id=args.human_token,
            provider=AttestationProvider.OIDC,
            subject="test_subject",
            issued_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=1),
            signature="test",
            public_key_or_issuer="https://example.com",
        )

    if args.verify_disclosure and args.snippet:
        if not validate_disclosure_in_content(args.snippet, args.merchant_name):
            print(
                "Error: snippet must contain disclosure:",
                disclosure_text(args.merchant_name),
                file=sys.stderr,
            )
            return 1

    poi = generate_poi(
        payment_commitment=commitment,
        human_attestation=attestation,
        merchant_name=args.merchant_name,
        snippet_preview=args.snippet,
        poi_id=args.poi_id,
    )
    out = {
        "poi_id": poi.poi_id,
        "receipt_hash": poi.receipt_hash(),
        "payment_commitment": poi.payment_commitment.model_dump(mode="json"),
        "human_attestation_token_id": poi.human_attestation_token_id,
        "disclosure_hash": poi.disclosure_hash,
        "merchant_name": poi.merchant_name,
        "created_at": poi.created_at.isoformat() + "Z",
    }
    json_out = json.dumps(out, indent=2)
    if args.output:
        Path(args.output).write_text(json_out)
        print("Wrote", args.output)
    else:
        print(json_out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
