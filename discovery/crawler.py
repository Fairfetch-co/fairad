"""Discovery Crawler: detect fairad.json manifests and register merchants for AI agents."""

import json
import os
from pathlib import Path
from urllib.parse import urljoin

import httpx
from pydantic import ValidationError

from core.url_validation import validate_manifest_url
from interfaces.manifest import FairAdManifest

WELL_KNOWN_PATH = "/.well-known/fairad.json"
DEFAULT_DIRECTORY_PATH = Path(__file__).resolve().parent / "merchant_directory.json"
ALLOW_HTTP_DISCOVERY = os.environ.get("FAIRAD_DISCOVERY_ALLOW_HTTP", "").lower() in (
    "1",
    "true",
    "yes",
)


def manifest_url(domain: str) -> str:
    """Build URL for fairad.json from domain (with or without scheme)."""
    domain = domain.strip().lower()
    if not domain.startswith("http"):
        domain = "https://" + domain
    return urljoin(domain.rstrip("/") + "/", ".well-known/fairad.json")


def crawl_domain(domain: str, client: httpx.Client | None = None) -> FairAdManifest | None:
    """
    Fetch and validate fairad.json for a domain.
    Returns FairAdManifest if valid, else None.
    SSRF-safe: only public HTTPS (or HTTP if FAIRAD_DISCOVERY_ALLOW_HTTP) URLs are fetched.
    """
    url = manifest_url(domain)
    if not validate_manifest_url(url, allow_http=ALLOW_HTTP_DISCOVERY):
        return None
    if client is None:
        client = httpx.Client(timeout=10.0, follow_redirects=True)
    try:
        resp = client.get(url)
        resp.raise_for_status()
        data = resp.json()
        return FairAdManifest.model_validate(data)
    except (httpx.HTTPError, ValidationError, json.JSONDecodeError):
        return None


def load_directory(path: Path = DEFAULT_DIRECTORY_PATH) -> list[dict]:
    """Load merchant directory from JSON file."""
    if not path.exists():
        return []
    with open(path) as f:
        data = json.load(f)
    return data.get("merchants", [])


def save_directory(merchants: list[dict], path: Path = DEFAULT_DIRECTORY_PATH) -> None:
    """Persist merchant directory to JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump({"merchants": merchants, "version": "1.0"}, f, indent=2)


class DiscoveryCrawler:
    """
    Crawls domains for .well-known/fairad.json, validates manifests,
    and registers merchants into a local directory for AI agents to find.
    """

    def __init__(
        self,
        directory_path: Path = DEFAULT_DIRECTORY_PATH,
        client: httpx.Client | None = None,
    ):
        self.directory_path = directory_path
        self._client = client or httpx.Client(timeout=10.0, follow_redirects=True)

    def discover(self, domain: str) -> bool:
        """
        Discover one domain. If manifest is valid, add/update merchant in directory.
        Returns True if merchant was added or updated.
        """
        manifest = crawl_domain(domain, self._client)
        if not manifest:
            return False
        entry = {
            "domain": domain,
            "mcp_endpoint": str(manifest.mcp_endpoint),
            "public_key": manifest.public_key,
            "bidding_categories": manifest.bidding_categories,
            "currency": manifest.currency,
            "min_bid": manifest.min_bid,
        }
        merchants = load_directory(self.directory_path)
        existing = next((i for i, m in enumerate(merchants) if m.get("domain") == domain), None)
        if existing is not None:
            merchants[existing] = entry
        else:
            merchants.append(entry)
        save_directory(merchants, self.directory_path)
        return True

    def discover_many(self, domains: list[str]) -> dict[str, bool]:
        """Discover multiple domains; return dict of domain -> success."""
        return {d: self.discover(d) for d in domains}

    def list_merchants(self) -> list[dict]:
        """Return current merchant directory."""
        return load_directory(self.directory_path)
