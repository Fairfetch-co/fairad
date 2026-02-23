# Merchant onboarding

> This guide walks you through making your store **discoverable** and **bid-ready** for AI agents—minimal steps, clear outcomes. Same spirit as the [Fairfetch Publisher Guide](https://github.com/Fairfetch-co/fairfetch/blob/main/docs/PUBLISHER_GUIDE.md).

---

## What you get

- **Discovery** — Agents find you via `/.well-known/fairad.json` (no central registry).
- **Signed bids** — You offer product context and a **Payment Commitment**: you promise to pay $X when the agent proves a **human-verified impression**.
- **Settlement** — Only impressions that include a valid **Proof of Human** and the required **disclosure** become binding; you pay on **Proof of Impression** receipts.

---

## The reverse handshake

In Fairfetch, the *agent pays the publisher* for content. In FairAd, the **merchant pays the agent** for the **last mile** of the conversation: the moment a real human sees your sponsored recommendation inside the chat.

Flow in one sentence: you publish a manifest and an MCP server; agents discover you, request context and a bid; when they show your products to a user, they must prove a human was present and that the disclosure was shown—then they submit a Proof of Impression for you to settle.

---

## Step 1 — Publish your manifest

Host a JSON file at:

```text
https://yourdomain.com/.well-known/fairad.json
```

**Required fields:**

| Field | Description |
|-------|-------------|
| `mcp_endpoint` | Full URL of your Merchant MCP server (e.g. `https://shop.example.com/mcp`) |
| `public_key` | Base64-encoded Ed25519 public key (used to verify your Payment Commitments) |
| `bidding_categories` | Array of categories you bid on (e.g. `["electronics", "apparel"]`) |
| `currency` | Currency code (e.g. `USD`) |
| `min_bid` | Minimum bid in smallest unit (e.g. cents: `"100"` = $1.00) |

**Example:**

```json
{
  "mcp_endpoint": "https://shop.example.com/mcp",
  "public_key": "J2nlmFsgoUtF3Avdmkt...",
  "bidding_categories": ["electronics", "apparel", "home"],
  "currency": "USD",
  "min_bid": "100"
}
```

Agents (or the FairAd Discovery Crawler) will request this URL to find you. No sign-up; just HTTPS and valid JSON.

---

## Step 2 — Run the Merchant MCP (Ad-Server)

The Merchant MCP is the **Ad-Server**: it answers agent requests with product context and a **signed Payment Commitment**.

**Environment variables:**

| Variable | Description |
|----------|-------------|
| `FAIRAD_MERCHANT_DOMAIN` | Your domain (e.g. `shop.example.com`) |
| `FAIRAD_MERCHANT_NAME` | Display name (used in disclosure text) |
| `FAIRAD_BIDDING_CATEGORIES` | Comma-separated categories (must match manifest) |
| `FAIRAD_CURRENCY` | e.g. `USD` |
| `FAIRAD_MIN_BID` | Default bid in smallest unit |
| `FAIRAD_SIGNING_KEY` | Base64 Ed25519 **private** key (for signing commitments) |
| `FAIRAD_MCP_ENDPOINT` | Optional; URL of this MCP (for `get_manifest`) |

**Run:**

```bash
export FAIRAD_MERCHANT_DOMAIN=shop.example.com
export FAIRAD_MERCHANT_NAME="Example Store"
export FAIRAD_SIGNING_KEY="<your-base64-private-key>"
python -m mcp_server.server
```

Agents call:

- **`get_sponsored_context(category, amount?, human_token?)`** — Returns product metadata (Markdown + JSON) and a **Payment Commitment**. If `human_token` is a valid Proof of Human, the commitment is marked as binding for settlement.
- **`get_manifest()`** — Returns the same data as your `fairad.json` (useful for programmatic discovery).

---

## Step 3 — Understand Payment Commitment and PoH

- **Payment Commitment** — Your signed promise to pay a given amount when the agent proves a human-verified impression. It is only **legally binding** when the agent provides a valid **Proof of Human** token (`X-FairAd-Human-Token`) for that session.
- **Proof of Human (PoH)** — A signed attestation (e.g. Worldcoin, Privy, OIDC) that a real human initiated the session. The protocol requires it so agents cannot fake conversations to claim your bid.

When you receive a **Proof of Impression** for settlement, it will contain:

1. Your signed Payment Commitment  
2. The human attestation token ID  
3. The **disclosure hash** (which must include the required transparency text)

Only then is the receipt valid for payment.

---

## Step 4 — Transparency is mandatory

The protocol **enforces** that when an agent shows your sponsored content, the UI must include:

```text
Sponsored Recommendation from [Your Merchant Name]
```

The agent must hash this disclosure (plus the snippet) into the **Proof of Impression**. If the disclosure is missing from the hash, the receipt is invalid. This keeps the experience transparent for users and your brand aligned with the rules.

---

## Summary

1. Put **`fairad.json`** at `https://yourdomain.com/.well-known/fairad.json`.  
2. Run the **Merchant MCP** with your domain, name, categories, and signing key.  
3. Agents discover you, call `get_sponsored_context`, and get product data + a **Payment Commitment**.  
4. When they show your products to a user, they must have **Proof of Human** and the **disclosure** in the UI; then they generate a **Proof of Impression** and send it for settlement.

You pay for the last mile—the human-verified, disclosed impression—and the protocol makes that leg provable and auditable.

For protocol details and header reference, see [CONCEPTS.md](CONCEPTS.md).
