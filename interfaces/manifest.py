"""FairAd manifest specification (fairad.json)."""

from pydantic import BaseModel, HttpUrl, Field


class FairAdManifest(BaseModel):
    """
    Manifest hosted at domain.com/.well-known/fairad.json.
    Enables zero-config discovery for AI agents.
    """

    mcp_endpoint: HttpUrl = Field(
        ...,
        description="URL of the Merchant MCP server (e.g. https://shop.example.com/mcp)",
    )
    public_key: str = Field(
        ...,
        description="Base64-encoded Ed25519 public key for verifying Payment Commitments",
    )
    bidding_categories: list[str] = Field(
        ...,
        min_length=1,
        description="Product categories the merchant bids on (e.g. electronics, apparel)",
    )
    currency: str = Field(
        default="USD",
        description="Currency code for min_bid and settlements",
    )
    min_bid: str = Field(
        ...,
        description="Minimum bid amount in smallest currency unit (e.g. cents for USD)",
    )

    model_config = {"extra": "forbid"}
