# Development Guide

This guide covers local setup, running the services, testing the protocol, and
relevant architecture decisions for FairAd.

## Prerequisites

- **Python 3.10+**
- **Node.js 18+** (optional; for MCP Inspector)
- **Git**

## Setup

```bash
git clone https://github.com/Fairfetch-co/fairad.git
cd fairad
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

make setup-dev
```

## Running

### Merchant MCP (Ad-Server)

```bash
export FAIRAD_MERCHANT_DOMAIN=shop.example.com
export FAIRAD_MERCHANT_NAME="Example Store"
python -m mcp_server.server
# Exposes get_sponsored_context and get_manifest via MCP
```

### HTTP API

```bash
make dev-api
# or: python scripts/run_api.py
# API at http://localhost:8403
```

### Discovery Crawler

```bash
python examples/run_discovery.py example.com
# Fetches https://example.com/.well-known/fairad.json and registers merchant (if valid)
```

### MCP Inspector (manual testing)

```bash
npx @modelcontextprotocol/inspector python -m mcp_server.server
# Connect in browser → Tools → call get_sponsored_context / get_manifest
```

## Testing

### Run All Tests

```bash
make test
```

### With Coverage

```bash
make coverage
# Enforces coverage threshold (see pyproject.toml)
```

### Lint and Format

```bash
make lint      # ruff check
make format    # ruff format
```

## Testing the Protocol Locally

### 1. Manifest and discovery

- **Manifest:** `GET http://localhost:8403/manifest` or `GET http://localhost:8403/well-known/fairad.json` returns the FairAd manifest (mcp_endpoint, public_key, bidding_categories, min_bid).
- **Discovery:** Run the crawler against a domain that serves `/.well-known/fairad.json` (or mock in tests). SSRF-safe: private IPs and blocked hostnames are rejected before any HTTP call.

### 2. Sponsored context and Payment Commitment

```bash
curl -X POST http://localhost:8403/sponsored-context \
  -H "Content-Type: application/json" \
  -d '{"category":"electronics"}'
```

Response includes `product_metadata_markdown`, `product_metadata_json`, `payment_commitment` (signed), and `disclosure_required`. Optional header `X-FairAd-Human-Token` (valid PoH) makes `commitment_binding` true.

### 3. Proof of Impression and settlement

1. Build a PoI (e.g. with `scripts/poi_generator.py`) from a payment commitment, human token, merchant name, and snippet.
2. Submit to the ledger:

   ```bash
   curl -X POST http://localhost:8403/settlement/submit \
     -H "Content-Type: application/json" \
     -d @receipt.json
   ```

3. Check status: `GET http://localhost:8403/settlement/status/{settlement_id}` (settlement_id format: `set_` + 16 hex chars).

### 4. Transparency

- Disclosure text must be: `Sponsored Recommendation from [Merchant Name]`.
- The PoI’s `disclosure_hash` includes this text; the ledger validates the hash format. See `core/transparency.py` and `core/transparency_middleware.py`.

## Security

### URL validation (SSRF protection)

The discovery crawler validates every URL before fetching. Blocked:

- Non-HTTPS schemes (HTTP only if `FAIRAD_DISCOVERY_ALLOW_HTTP=true`).
- Loopback and private IPs, link-local, cloud metadata hosts (e.g. `169.254.169.254`).
- Blocked hostnames (e.g. `localhost`, `metadata`).

See `core/url_validation.py` and [SECURITY.md](SECURITY.md).

### API input validation

- **Category:** length 1–128, pattern `[a-zA-Z0-9_-]+`.
- **Amount:** optional; when present, digits only, max length 24.
- **Settlement ID:** path param must match `^set_[a-f0-9]{16}$` (400 if not).

### Test vs production

- **CORS:** Default `*`; set `FAIRAD_CORS_ORIGINS` to your allowed origins in production.
- **Discovery:** Do not set `FAIRAD_DISCOVERY_ALLOW_HTTP` in production.
- **Secrets:** Use env or a secrets manager for `FAIRAD_SIGNING_KEY`; never commit keys.

## Architecture Decisions

### Why a separate interfaces/ layer?

`interfaces/` holds the manifest schema, Payment Commitment, and PoH types. This
keeps the protocol definition independent of implementations and makes it easy
for other runtimes or languages to implement the same contracts.

### Why Ed25519 for commitments and PoI?

Ed25519 is fast, deterministic, and widely supported (RFC 8032). The same
style of signing is used in Fairfetch and many identity systems, which eases
tooling and audits.

### Why Proof of Human (PoH)?

Without PoH, agents could claim impressions that never involved a real user.
PoH ties the Payment Commitment to an attested human session, so settlement
is only for genuine, disclosed impressions.

### Why mandatory disclosure in the hash?

The disclosure text is included in the PoI’s disclosure hash so that a valid
receipt cannot be produced without the agent having shown “Sponsored
Recommendation from [Merchant]” to the user. This keeps the protocol
transparent and auditable.

## Related Docs

- [README](README.md) — Quick start and overview.
- [Merchant onboarding](docs/MERCHANT_ONBOARDING.md) — Publishing a manifest and running the Ad-Server.
- [Concepts](docs/CONCEPTS.md) — Terms, headers, and flows.
- [Protocol standards](docs/PROTOCOL_STANDARDS.md) — RFCs and standards.
- [SECURITY.md](SECURITY.md) — Reporting vulnerabilities and security measures.
