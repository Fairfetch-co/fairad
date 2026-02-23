"""
Transparency Middleware: enforces disclosure when serving FairAd sponsored snippets.
The agent MUST append "Sponsored Recommendation from [Merchant]" to the UI;
the Proof of Impression hash must include this disclosure to be valid for payment.
"""

from core.transparency import DISCLOSURE_PREFIX, disclosure_text

# Header that agents/clients must set when including sponsored content
TRANSPARENCY_HEADER = "X-FairAd-Disclosure"
# Header indicating which merchant sponsored the snippet
SPONSOR_HEADER = "X-FairAd-Sponsor"


def transparency_headers(merchant_name: str) -> dict[str, str]:
    """
    Headers that MUST be present when a response contains FairAd sponsored content.
    Agents should add these when returning sponsored snippets.
    """
    return {
        TRANSPARENCY_HEADER: disclosure_text(merchant_name),
        SPONSOR_HEADER: merchant_name,
    }


def enforce_disclosure_in_body(body: str, merchant_name: str) -> str:
    """
    If body contains sponsored content but not the required disclosure, append it.
    Use this in agent pipelines before returning to the user.
    """
    required = disclosure_text(merchant_name)
    if DISCLOSURE_PREFIX in body and required not in body:
        # Malformed disclosure — could replace or append correct one
        return body + "\n\n" + required
    if required not in body:
        return body + "\n\n" + required
    return body
