# Contributing to FairAd

Thank you for your interest in contributing to FairAd. This document provides
guidelines, instructions, and legal information for contributors. FairAd
follows the same collaborative spirit as [Fairfetch](https://github.com/Fairfetch-co/fairfetch).

## Fork and Pull Request Model

**We use a fork-and-PR model.** To contribute:

1. **Fork** the repository on GitHub.
2. **Create a branch** in your fork (e.g. `feature/your-feature-name`).
3. **Submit a pull request** from your branch to the upstream `main` branch.

Only **core maintainers** can merge code into the upstream repository. This keeps
FairAd open and collaborative while maintaining clear control over what gets
merged. All contributions go through review via pull requests.

## Contributor License Agreement (CLA)

**By submitting a pull request or otherwise contributing code to this repository,
you agree to the following terms:**

1. You grant FairAd and its affiliates a perpetual, worldwide, non-exclusive,
   royalty-free, irrevocable license to use, reproduce, modify, distribute,
   sublicense, and create derivative works from your contribution.

2. You grant FairAd the right to use your contribution in both:
   - The **open-source** FairAd project (Apache 2.0 License), and
   - Any **commercial FairAd offering** (e.g. managed settlement, clearinghouse, or related services).

3. You represent that you have the legal right to grant these licenses and that
   your contribution does not violate any third-party rights.

4. You understand that your contribution is provided "as-is" without warranty.

This CLA is necessary to maintain the Open Core model: the open-source standard
remains freely available while enabling a sustainable commercial offering that
funds continued development.

If you have questions about the CLA, please open an issue or contact the project
maintainers.

## Getting Started

1. Fork the repository on GitHub.
2. Clone your fork locally:

   ```bash
   git clone https://github.com/YOUR_USERNAME/fairad.git
   cd fairad
   ```

3. Set up the development environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   make setup-dev
   ```

4. Create a feature branch:

   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Workflow

1. Make your changes.
2. Write or update tests.
3. Run the test suite: `make test`
4. Run linting: `make lint`
5. Run type checking: `make typecheck` (optional)

## Code Standards

- **Python 3.10+** with type hints where appropriate.
- **Pydantic v2** for all data models (manifest, payment, PoH, PoI).
- **ruff** for linting and formatting.
- **mypy** (optional) for type checking.

### Architecture Boundaries

FairAd follows the **Open Core** model with clear boundaries:

| Layer | Directory | Purpose |
| ----- | --------- | ------- |
| **Standard (Open)** | `interfaces/` | Manifest, Payment Commitment, PoH types; anyone can implement |
| **Core (Open)** | `core/` | Signing, PoH verification, transparency, PoI, URL validation |
| **Protocol (Open)** | `api/`, `mcp_server/` | REST + MCP endpoints; shared logic in `mcp_server/logic.py` |
| **Discovery (Open)** | `discovery/` | Crawler for `/.well-known/fairad.json` |
| **Settlement (Open)** | `settlement/` | Ledger stub for PoI acceptance and validation |

When contributing, ensure your changes respect these boundaries. Interface
changes should go in `interfaces/`, not be hardcoded into implementations.

### Style Guidelines

- Use `from __future__ import annotations` in new modules where practical.
- Use Pydantic `BaseModel` for serializable/API models.
- All public classes and functions must have docstrings.
- No comments that merely restate the code.

## Testing

- All new features must include tests.
- Use `pytest` with `pytest-asyncio` for async tests where needed.
- Mock external services (HTTP for discovery, etc.) in unit tests.
- Test fixtures can go in `tests/conftest.py` when shared.
- Validate protocol behavior (e.g. sponsored context response shape, PoI validation, settlement accept/reject).

### Running Tests

```bash
make test            # Full suite with verbose output
make coverage        # With coverage report and fail-under
make dev-api         # HTTP API manual testing
# MCP: npx @modelcontextprotocol/inspector python -m mcp_server.server
```

## Pull Request Process

1. Ensure all tests pass.
2. Update documentation if adding new features.
3. Create a pull request from your fork to upstream with a clear description of the changes.
4. Reference any related issues.

Only core maintainers merge pull requests. Your PR will be reviewed; you may be asked for changes before it is merged.

### PR Title Convention

- `feat:` New functionality
- `fix:` Bug fixes
- `docs:` Documentation only
- `refactor:` No behavior change
- `test:` Test additions
- `chore:` Maintenance

## Areas for Contribution

### High Priority

- Production settlement/ledger integration (on-chain or trusted clearinghouse).
- Additional PoH providers (e.g. full Worldcoin/Privy verification).
- OpenAPI spec for the HTTP API.
- Edge or gateway examples (rate limiting, auth).

### Good First Issues

- More tests for `core/url_validation.py` and `core/poh_verifier.py`.
- Improve error messages in the API and MCP responses.
- Add more crawler or validation edge cases.
- Extra examples (e.g. minimal merchant site with `/.well-known/fairad.json`).
- Documentation and examples for strict PoH (JWKS) setup.

## License

By contributing, you agree that your contributions will be licensed under the
Apache 2.0 License, subject to the CLA terms above.
