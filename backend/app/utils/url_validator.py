"""Lightweight validation to fail fast on obviously bad/unsafe URLs before
we ever attempt an outbound network request in the ingestion service."""

import ipaddress
from urllib.parse import urlparse

from app.core.exceptions import InvalidURLError

_BLOCKED_HOSTS = {"localhost", "0.0.0.0"}


def assert_safe_public_url(url: str) -> None:
    """Reject non-http(s) schemes and obvious loopback/private targets.

    This is a best-effort guard against basic SSRF footguns (e.g. someone
    pasting `http://localhost:8000/admin`) — not a full security boundary.
    """
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise InvalidURLError(f"Unsupported URL scheme: '{parsed.scheme}'. Use http or https.")

    if not parsed.netloc:
        raise InvalidURLError("URL is missing a host.")

    hostname = parsed.hostname or ""
    if hostname.lower() in _BLOCKED_HOSTS:
        raise InvalidURLError("URLs pointing to localhost are not allowed.")

    try:
        ip = ipaddress.ip_address(hostname)
        if ip.is_private or ip.is_loopback or ip.is_link_local:
            raise InvalidURLError("URLs pointing to private/internal IP ranges are not allowed.")
    except ValueError:
        # hostname is a domain name, not a raw IP — fine, nothing further to check here.
        pass
