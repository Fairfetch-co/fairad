# FairAd — dev commands (aligned with Fairfetch-style Makefile)
.PHONY: setup-dev dev install test lint typecheck clean

setup-dev:
	pip install -e ".[dev]"

install:
	pip install -e .

dev:
	@echo "Run Merchant MCP: python -m mcp_server.server"
	@echo "Run discovery:   python examples/run_discovery.py <domain>"
	@echo "Generate PoI:    python scripts/poi_generator.py --help"
	python -m mcp_server.server

dev-api:
	python scripts/run_api.py

test:
	pytest tests/ -v

coverage:
	pytest tests/ --cov=api --cov=core --cov=discovery --cov=interfaces --cov=mcp_server --cov=settlement --cov-report=term-missing --cov-fail-under=87

lint:
	ruff check . && ruff format --check .

typecheck:
	@python -m mypy . 2>/dev/null || true

format:
	ruff format .

clean:
	rm -rf build/ dist/ *.egg-info .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
