"""Tests for FairAd manifest schema."""

import pytest
from pydantic import ValidationError

from interfaces.manifest import FairAdManifest


def test_manifest_valid():
    m = FairAdManifest(
        mcp_endpoint="https://shop.example.com/mcp",
        public_key="dGVzdF9rZXk=",
        bidding_categories=["electronics"],
        currency="USD",
        min_bid="100",
    )
    assert m.mcp_endpoint.host == "shop.example.com"
    assert m.bidding_categories == ["electronics"]
    assert m.min_bid == "100"


def test_manifest_extra_forbidden():
    with pytest.raises(ValidationError):
        FairAdManifest(
            mcp_endpoint="https://shop.example.com/mcp",
            public_key="dGVzdF9rZXk=",
            bidding_categories=["electronics"],
            min_bid="100",
            unknown_field="x",
        )


def test_manifest_empty_categories_rejected():
    with pytest.raises(ValidationError):
        FairAdManifest(
            mcp_endpoint="https://shop.example.com/mcp",
            public_key="dGVzdF9rZXk=",
            bidding_categories=[],
            min_bid="100",
        )
