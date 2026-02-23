"""
Merchant MCP Server (the Ad-Server).
Exposes Signed Bidding: rich product metadata + Payment Commitment.
"""

from fastmcp import FastMCP
from mcp_server.logic import get_manifest_dict, get_sponsored_context_result

mcp = FastMCP(
    "FairAd Merchant",
    description="MCP server for FairAd merchants. Returns product context and signed payment commitments for human-verified impressions.",
)


@mcp.tool()
def get_sponsored_context(
    category: str,
    amount: str | None = None,
    human_token: str | None = None,
) -> dict:
    """
    Request sponsored product context from this merchant. Returns rich product
    metadata (Markdown/JSON) and a Payment Commitment: the merchant's signed
    promise to pay the given amount upon proof of a human-verified impression.

    The Payment Commitment becomes legally binding only when the agent presents
    a valid X-FairAd-Human-Token (Proof of Human) for the session. Pass
    human_token if the user session has been attested.

    Args:
        category: Bidding category (e.g. electronics, apparel). Must match merchant's bidding_categories.
        amount: Bid amount in smallest currency unit (e.g. cents). If omitted, merchant min_bid is used.
        human_token: Optional. The X-FairAd-Human-Token value proving a real human initiated the session.
    """
    return get_sponsored_context_result(category, amount, human_token)


@mcp.tool()
def get_manifest() -> dict:
    """
    Return this merchant's FairAd manifest (as would be served at
    .well-known/fairad.json). Used by agents for discovery and config.
    """
    return get_manifest_dict()


if __name__ == "__main__":
    mcp.run()
