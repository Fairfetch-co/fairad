<p align="center">
  <img src="https://img.shields.io/badge/FairAd-Protocol-2ea043?style=for-the-badge" alt="FairAd Protocol" />
</p>

# FairAd

[![CI](https://github.com/Fairfetch-co/fairad/actions/workflows/ci.yml/badge.svg)](https://github.com/Fairfetch-co/fairad/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/badge/coverage-90%25-brightgreen)](https://github.com/Fairfetch-co/fairad)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-green.svg)](https://opensource.org/licenses/Apache-2.0)
[![Code style: Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)

**The open-source protocol for the agentic ad economy.**

FairAd is the offensive counterpart to [Fairfetch](https://github.com/Fairfetch-co/fairfetch). While Fairfetch protects content from AI, FairAd lets E-commerce merchants **pay AI Agents** to prioritize and display their products during user conversations—with zero-config discovery, signed bidding, fraud prevention, and mandatory transparency.

| | |
| --- | --- |
| **[Quick Start](#-quick-start)** | Get running in minutes |
| **[Merchant onboarding](docs/MERCHANT_ONBOARDING.md)** | Publish your manifest & Ad-Server |
| **[Protocol overview](docs/CONCEPTS.md)** | Concepts and headers |
| **[Protocol standards](docs/PROTOCOL_STANDARDS.md)** | RFCs and world standards |
| **[Security](SECURITY.md)** | Reporting & best practices |

---

## The Idea

**Two parties, one protocol:**

| | Merchant | AI Agent |
|---|----------|----------|
| **Goal** | Get products in front of humans in conversation | Monetize the "last mile" with paid, verifiable ads |
| **Deploys** | `.well-known/fairad.json` + Merchant MCP | Discovery crawler + MCP client |
| **Gets** | Qualified impressions, settlement on proof | Payment commitment + rich product metadata |

Merchants bid for placement. Agents show sponsored recommendations only when a **real human** is in the loop. Every impression is attested, disclosed, and settled via a **Proof of Impression** receipt.

---

## Features

- **Zero-config discovery** — `fairad.json` at `domain.com/.well-known/fairad.json`; crawler builds a local merchant directory for agents.
- **Signed bidding** — Merchant MCP returns product metadata (Markdown/JSON) and a **Payment Commitment**: a cryptographic promise to pay $X upon proof of human-verified impression.
- **Proof of Human (PoH)** — `X-FairAd-Human-Token` in the handshake; attestations from Worldcoin, Privy, or OIDC. Payment commitments are binding only when PoH is valid.
- **Mandatory transparency** — Sponsored replies must include *"Sponsored Recommendation from [Merchant]"*; the Proof of Impression hash includes this disclosure.
- **Proof of Impression (PoI)** — Ad-receipt combining bid signature + human token + disclosure hash; the invoice for settlement.

---

## Quick Start

```bash
git clone https://github.com/Fairfetch-co/fairad.git
cd fairad
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
```

### For merchants — serve a manifest

Host `fairad.json` at `https://yourdomain.com/.well-known/fairad.json`:

```json
{
  "mcp_endpoint": "https://yourdomain.com/mcp",
  "public_key": "<base64 Ed25519 public key>",
  "bidding_categories": ["electronics", "apparel"],
  "currency": "USD",
  "min_bid": "100"
}
```

Run the Merchant MCP (the Ad-Server):

```bash
export FAIRAD_MERCHANT_DOMAIN=yourdomain.com
export FAIRAD_MERCHANT_NAME="Your Store"
python -m mcp_server.server
```

### For AI agents — discover and query

```bash
# Discover merchants (crawls .well-known/fairad.json)
python examples/run_discovery.py example.com

# MCP Inspector: connect to the merchant MCP and call get_sponsored_context
npx @modelcontextprotocol/inspector python -m mcp_server.server
```

### HTTP API (REST wrapper)

Agents can use the same semantics over REST instead of MCP:

```bash
make dev-api
# or: python scripts/run_api.py
# API runs on http://localhost:8403
```

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/manifest` | GET | FairAd manifest (same as .well-known/fairad.json) |
| `/well-known/fairad.json` | GET | Manifest at well-known path |
| `/sponsored-context` | POST | Body: `{ "category": "electronics", "amount": "100" }`. Header: `X-FairAd-Human-Token` for binding commitment |
| `/settlement/submit` | POST | Submit Proof of Impression JSON; returns `settlement_id` |
| `/settlement/status/{id}` | GET | Status of a settlement |

```bash
# Example: get sponsored context (no PoH)
curl -X POST http://localhost:8403/sponsored-context -H "Content-Type: application/json" -d '{"category":"electronics"}'

# Example: submit PoI for settlement
curl -X POST http://localhost:8403/settlement/submit -H "Content-Type: application/json" -d @receipt.json
```

### Stricter Proof of Human (PoH)

Set `FAIRAD_POH_STRICT=true` to enforce:

- **OIDC** — When you have the raw token, use `verify_poh_with_token(raw_token)` to verify JWT signature against the issuer’s JWKS (`.well-known/jwks.json`).
- **Worldcoin / Privy** — Non-empty `subject` and (in strict mode) `signature` required.

### Settlement ledger

The **settlement ledger** accepts PoI receipts at `POST /settlement/submit`. It validates:

- Payment Commitment signature (Ed25519)
- Disclosure hash format (`sha256:` + 64 hex chars)
- Unique `poi_id` (no duplicate submissions)

Optional: set `FAIRAD_LEDGER_PATH=/path/to/ledger.json` to persist settlements to disk. By default the ledger is in-memory.

### Generate a Proof of Impression (Ad-Receipt)

```bash
python scripts/poi_generator.py \
  --commitment commitment.json \
  --human-token poh_token.json \
  --merchant-name "Example Merchant" \
  --snippet "Sponsored Recommendation from [Example Merchant]\nProduct snippet..." \
  -o receipt.json
```

---

## Project structure

```
fairad/
├── api/                      # HTTP API (REST wrapper)
│   ├── main.py               # FastAPI app, CORS
│   └── routes.py             # /manifest, /sponsored-context, /settlement/submit
├── settlement/                # Ledger stub
│   └── ledger.py             # Accepts PoI, validates, persists (optional)
├── docs/
│   ├── CONCEPTS.md           # Protocol concepts and headers
│   └── MERCHANT_ONBOARDING.md # Merchant guide (reverse handshake)
├── interfaces/               # Open standard types
│   ├── manifest.py           # fairad.json schema
│   ├── payment.py            # Payment Commitment
│   └── poh.py                # Proof of Human attestation
├── core/                     # Signing, PoH, transparency, PoI
│   ├── signatures.py        # Ed25519
│   ├── poh_verifier.py      # PoH decode + verify (strict mode: OIDC JWKS, etc.)
│   ├── transparency.py      # Disclosure text and hash
│   ├── transparency_middleware.py
│   └── poi.py               # Proof of Impression generator
├── discovery/                # Zero-config discovery
│   └── crawler.py           # Crawl .well-known/fairad.json
├── mcp_server/               # Merchant MCP (Ad-Server)
│   ├── logic.py             # Shared: commitment + sponsored context (MCP + API)
│   └── server.py             # get_sponsored_context, get_manifest
├── scripts/
│   ├── poi_generator.py     # CLI for Ad-Receipt
│   └── run_api.py           # Run HTTP API (port 8403)
├── examples/
│   ├── well-known/fairad.json
│   └── run_discovery.py
├── pyproject.toml
└── LICENSE                   # Apache 2.0
```

---

## Standards & security

FairAd follows **world-standard** protocols for broad adoption:

- **Well-known URI** — [RFC 8615](https://www.rfc-editor.org/rfc/rfc8615) for `/.well-known/fairad.json`.
- **HTTPS** — TLS in production; discovery blocks private IPs and SSRF targets.
- **Ed25519** — [RFC 8032](https://www.rfc-editor.org/rfc/rfc8032) for Payment Commitments and PoI.
- **JSON** — [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259); OIDC/JWT for Proof of Human.

See [docs/PROTOCOL_STANDARDS.md](docs/PROTOCOL_STANDARDS.md) for the full list. Security considerations and reporting: [SECURITY.md](SECURITY.md).

---

## Protocol at a glance

1. **Discovery** — Agent crawls `/.well-known/fairad.json`, gets `mcp_endpoint`, `public_key`, `bidding_categories`, `min_bid`.
2. **Signed bidding** — Agent calls Merchant MCP `get_sponsored_context(category, amount?, human_token?)`. Receives product metadata + **Payment Commitment** (signed). Commitment is binding only if `human_token` is valid PoH.
3. **Transparency** — Agent must append *"Sponsored Recommendation from [Merchant]"* to the UI. Disclosure is hashed into the Proof of Impression.
4. **Proof of Impression** — On human-verified impression, agent builds PoI: commitment + PoH token id + disclosure hash. This is the settlement invoice.

---

---

## Detailed guides

| Guide | What's inside |
| ----- | ------------- |
| [**Merchant onboarding**](docs/MERCHANT_ONBOARDING.md) | Publish your manifest and run the Ad-Server |
| [**Concepts**](docs/CONCEPTS.md) | Terms, headers, and flows in plain language |
| [**Protocol standards**](docs/PROTOCOL_STANDARDS.md) | RFCs and world standards (well-known, HTTPS, Ed25519, etc.) |
| [**Development**](DEVELOPMENT.md) | Local setup, running services, testing the protocol |
| [**Contributing**](CONTRIBUTING.md) | How to contribute, PR process, code standards |
| [**Security**](SECURITY.md) | Reporting vulnerabilities and security measures |
| [**Code of Conduct**](CODE_OF_CONDUCT.md) | Community standards and enforcement |

---

## License

**Apache 2.0** — use it freely, commercially or otherwise.

---

<p align="center">
  <a href="https://github.com/Fairfetch-co/fairfetch">Fairfetch</a> ·
  <a href="docs/">Docs</a> ·
  <a href="CONTRIBUTING.md">Contributing</a> ·
  <a href="DEVELOPMENT.md">Development</a> ·
  <a href="SECURITY.md">Security</a> ·
  <a href="CODE_OF_CONDUCT.md">Code of Conduct</a>
</p>

<p align="center">
  <em>Built so merchants and AI agents can transact on the last mile of the conversation—with proof, not promises.</em>
</p>
