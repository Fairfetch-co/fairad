<div align="center">

# FairAd

**The open-source protocol for the agentic ad economy.**

[![CI](https://github.com/Fairfetch-co/fairad/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Fairfetch-co/fairad/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://python.org)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Code style: Ruff](https://img.shields.io/badge/code%20style-ruff-30173d.svg)](https://docs.astral.sh/ruff/)
[![MCP](https://img.shields.io/badge/protocol-MCP-7c3aed.svg)](https://modelcontextprotocol.io)
[![Security Policy](https://img.shields.io/badge/Security-Policy-blue.svg)](SECURITY.md)

<br />

Merchants **pay AI agents** to prioritize and display their products during user conversations—with zero-config discovery, signed bidding, Proof of Human, and mandatory transparency. FairAd is the counterpart to [Fairfetch](https://github.com/Fairfetch-co/fairfetch): one protects content from AI; FairAd lets e-commerce transact on the last mile with proof, not promises.

[Quick Start](#-quick-start) · [Merchant onboarding](docs/MERCHANT_ONBOARDING.md) · [Concepts](docs/CONCEPTS.md) · [Development](DEVELOPMENT.md)

</div>

<br />

## The Idea

Two parties, one protocol: merchants bid for placement; agents show sponsored recommendations only when a **real human** is in the loop. Every impression is attested, disclosed, and settled via a **Proof of Impression** receipt.

<table>
<tr>
<th></th>
<th>🛒 Merchant</th>
<th>🤖 AI Agent</th>
</tr>
<tr>
<td><strong>Goal</strong></td>
<td>Get products in front of humans in conversation</td>
<td>Monetize the last mile with paid, verifiable ads</td>
</tr>
<tr>
<td><strong>Deploys</strong></td>
<td><code>.well-known/fairad.json</code> + Merchant MCP</td>
<td>Discovery crawler + MCP client</td>
</tr>
<tr>
<td><strong>Gets</strong></td>
<td>Qualified impressions, settlement on proof</td>
<td>Payment commitment + rich product metadata</td>
</tr>
<tr>
<td><strong>Guide</strong></td>
<td><a href="docs/MERCHANT_ONBOARDING.md"><strong>Merchant onboarding →</strong></a></td>
<td><a href="docs/CONCEPTS.md"><strong>Concepts &amp; protocol →</strong></a></td>
</tr>
</table>

<br />

## Features

- **Zero-config discovery** — `fairad.json` at `domain.com/.well-known/fairad.json`; crawler builds a local merchant directory for agents.
- **Signed bidding** — Merchant MCP returns product metadata (Markdown/JSON) and a **Payment Commitment**: a cryptographic promise to pay $X upon proof of human-verified impression.
- **Proof of Human (PoH)** — `X-FairAd-Human-Token` in the handshake; attestations from Worldcoin, Privy, or OIDC. Payment commitments are binding only when PoH is valid.
- **Mandatory transparency** — Sponsored replies must include *"Sponsored Recommendation from [Merchant]"*; the Proof of Impression hash includes this disclosure.
- **Proof of Impression (PoI)** — Ad-receipt combining bid signature + human token + disclosure hash; the invoice for settlement.

<br />

## 🚀 Quick Start

```bash
git clone https://github.com/Fairfetch-co/fairad.git
cd fairad
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
make setup-dev
```

<details>
<summary><strong>For merchants — serve a manifest and run the Ad-Server</strong></summary>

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

```bash
export FAIRAD_MERCHANT_DOMAIN=yourdomain.com
export FAIRAD_MERCHANT_NAME="Your Store"
python -m mcp_server.server
```

</details>

<details>
<summary><strong>For AI agents — discover and query</strong></summary>

```bash
# Discover merchants (crawls .well-known/fairad.json)
python examples/run_discovery.py example.com

# MCP Inspector: connect and call get_sponsored_context
npx @modelcontextprotocol/inspector python -m mcp_server.server
```

**HTTP API (same semantics as MCP):**

```bash
make dev-api
# API runs on http://localhost:8403
curl -X POST http://localhost:8403/sponsored-context -H "Content-Type: application/json" -d '{"category":"electronics"}'
```

</details>

<br />

## HTTP API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/manifest` | GET | FairAd manifest (same as .well-known/fairad.json) |
| `/well-known/fairad.json` | GET | Manifest at well-known path |
| `/sponsored-context` | POST | Body: `{ "category": "electronics", "amount": "100" }`. Header: `X-FairAd-Human-Token` for binding commitment |
| `/settlement/submit` | POST | Submit Proof of Impression JSON; returns `settlement_id` |
| `/settlement/status/{id}` | GET | Status of a settlement |

```bash
# Get sponsored context (no PoH)
curl -X POST http://localhost:8403/sponsored-context -H "Content-Type: application/json" -d '{"category":"electronics"}'

# Submit PoI for settlement
curl -X POST http://localhost:8403/settlement/submit -H "Content-Type: application/json" -d @receipt.json
```

<br />

## Stricter Proof of Human (PoH)

Set `FAIRAD_POH_STRICT=true` to enforce:

- **OIDC** — When you have the raw token, use `verify_poh_with_token(raw_token)` to verify JWT signature against the issuer’s JWKS (`.well-known/jwks.json`).
- **Worldcoin / Privy** — Non-empty `subject` and (in strict mode) `signature` required.

<br />

## Settlement ledger

The **settlement ledger** accepts PoI receipts at `POST /settlement/submit`. It validates:

- Payment Commitment signature (Ed25519)
- Disclosure hash format (`sha256:` + 64 hex chars)
- Unique `poi_id` (no duplicate submissions)

Optional: set `FAIRAD_LEDGER_PATH=/path/to/ledger.json` to persist settlements to disk. By default the ledger is in-memory.

<br />

## Generate a Proof of Impression (Ad-Receipt)

```bash
python scripts/poi_generator.py \
  --commitment commitment.json \
  --human-token poh_token.json \
  --merchant-name "Example Merchant" \
  --snippet "Sponsored Recommendation from [Example Merchant]\nProduct snippet..." \
  -o receipt.json
```

<br />

## Protocol at a glance

1. **Discovery** — Agent crawls `/.well-known/fairad.json`, gets `mcp_endpoint`, `public_key`, `bidding_categories`, `min_bid`.
2. **Signed bidding** — Agent calls Merchant MCP `get_sponsored_context(category, amount?, human_token?)`. Receives product metadata + **Payment Commitment** (signed). Commitment is binding only if `human_token` is valid PoH.
3. **Transparency** — Agent must append *"Sponsored Recommendation from [Merchant]"* to the UI. Disclosure is hashed into the Proof of Impression.
4. **Proof of Impression** — On human-verified impression, agent builds PoI: commitment + PoH token id + disclosure hash. This is the settlement invoice.

<br />

## 📁 Project structure

```
fairad/
├── api/                      # HTTP API (REST wrapper)
│   ├── main.py               # FastAPI app, CORS
│   └── routes.py             # /manifest, /sponsored-context, /settlement
├── settlement/               # Ledger stub
│   └── ledger.py            # Accepts PoI, validates, persists (optional)
├── docs/
│   ├── CONCEPTS.md           # Protocol concepts and headers
│   ├── MERCHANT_ONBOARDING.md
│   ├── PROTOCOL_STANDARDS.md # RFCs and world standards
│   └── WELL_KNOWN_SPEC.md
├── interfaces/               # Open standard types
│   ├── manifest.py           # fairad.json schema
│   ├── payment.py            # Payment Commitment
│   └── poh.py                # Proof of Human attestation
├── core/                     # Signing, PoH, transparency, PoI
│   ├── signatures.py
│   ├── poh_verifier.py
│   ├── transparency.py
│   ├── transparency_middleware.py
│   ├── poi.py
│   └── url_validation.py     # SSRF protection
├── discovery/                # Zero-config discovery
│   └── crawler.py
├── mcp_server/               # Merchant MCP (Ad-Server)
│   ├── logic.py
│   └── server.py
├── scripts/
│   ├── poi_generator.py
│   └── run_api.py
├── examples/
│   ├── well-known/fairad.json
│   └── run_discovery.py
├── tests/
├── .github/workflows/
├── pyproject.toml
├── Makefile
└── LICENSE                   # Apache 2.0
```

<br />

## Standards & security

FairAd follows **world-standard** protocols:

- **Well-known URI** — [RFC 8615](https://www.rfc-editor.org/rfc/rfc8615) for `/.well-known/fairad.json`.
- **HTTPS** — TLS in production; discovery blocks private IPs and SSRF targets.
- **Ed25519** — [RFC 8032](https://www.rfc-editor.org/rfc/rfc8032) for Payment Commitments and PoI.
- **JSON** — [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259); OIDC/JWT for Proof of Human.

See [docs/PROTOCOL_STANDARDS.md](docs/PROTOCOL_STANDARDS.md) for the full list. [SECURITY.md](SECURITY.md) for reporting and best practices.

<br />

## 📖 Detailed guides

| Guide | What's inside |
|-------|---------------|
| [**Merchant onboarding**](docs/MERCHANT_ONBOARDING.md) | Publish your manifest and run the Ad-Server |
| [**Concepts**](docs/CONCEPTS.md) | Terms, headers, and flows in plain language |
| [**Protocol standards**](docs/PROTOCOL_STANDARDS.md) | RFCs and world standards (well-known, HTTPS, Ed25519) |
| [**Development**](DEVELOPMENT.md) | Local setup, running services, testing |
| [**Contributing**](CONTRIBUTING.md) | How to contribute, CLA, code standards |
| [**Security**](SECURITY.md) | Reporting vulnerabilities and security measures |
| [**Code of Conduct**](CODE_OF_CONDUCT.md) | Community standards |

<br />

## 📄 License

[Apache 2.0](LICENSE) — use it freely, commercially or otherwise.

<br />

---

<div align="center">

**[Fairfetch](https://github.com/Fairfetch-co/fairfetch)** · **[Docs](docs/)** · **[Issues](https://github.com/Fairfetch-co/fairad/issues)** · **[Contributing](CONTRIBUTING.md)**

<sub>Built so merchants and AI agents can transact on the last mile of the conversation—with proof, not promises.</sub>

</div>
