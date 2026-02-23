"""
URL validation for SSRF prevention.
Blocks private IPs, loopback, link-local, cloud metadata, and non-HTTP(S) schemes.
"""

import ipaddress
import re
from urllib.parse import urlparse

# Cloud metadata and internal hostnames (SSRF)
BLOCKED_HOSTNAMES = frozenset(
    {
        "localhost",
        "metadata",
        "metadata.google.internal",
        "169.254.169.254",  # AWS/GCP/Azure metadata
    }
)
# Scheme must be https (or http only for local dev if allowed)
ALLOWED_SCHEMES = frozenset({"https", "http"})
# Max hostname length to avoid abuse
MAX_HOST_LEN = 253


def is_private_or_reserved(host: str) -> bool:
    """Return True if host is an IP in a private, loopback, or reserved range."""
    try:
        ip = ipaddress.ip_address(host)
        return (
            ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast
        )
    except ValueError:
        return False


def is_blocked_hostname(host: str) -> bool:
    """Return True if host is in the blocked list or is an IP."""
    if not host or len(host) > MAX_HOST_LEN:
        return True
    host_lower = host.lower().strip()
    if host_lower in BLOCKED_HOSTNAMES:
        return True
    # Block IP literals (IPv4 and bracketed IPv6)
    if re.match(r"^\[?[\d.a-f:]+\]?$", host_lower):
        clean = host_lower.strip("[]")
        if is_private_or_reserved(clean):
            return True
        # Allow public IPs for discovery
        try:
            ipaddress.ip_address(clean)
            return False  # public IP allowed
        except ValueError:
            pass
    return False


def validate_manifest_url(url: str, allow_http: bool = False) -> bool:
    """
    Validate a URL for safe use in discovery (fetch .well-known/fairad.json).
    Returns True if the URL is allowed; blocks SSRF targets.
    """
    try:
        parsed = urlparse(url)
    except Exception:
        return False
    scheme = (parsed.scheme or "").lower()
    if scheme not in ALLOWED_SCHEMES:
        return False
    if scheme == "http" and not allow_http:
        return False
    host = (parsed.hostname or parsed.netloc or "").split(":")[0].strip()
    if not host:
        return False
    if is_blocked_hostname(host):
        return False
    if is_private_or_reserved(host):
        return False
    path = parsed.path or "/"
    if not path.startswith("/"):
        return False
    return True
