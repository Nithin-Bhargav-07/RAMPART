"""SSRF (Server-Side Request Forgery) protection and URL validation utilities.

Protects against:
- Loopback addresses (127.0.0.0/8, ::1, localhost)
- Private network ranges (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, fc00::/7)
- Link-local and cloud metadata endpoints (169.254.169.254, fe80::/10, etc.)
- Non-HTTP(S) schemes (file://, ftp://, gopher://, etc.)
- Insecure plain HTTP unless explicitly allowed by configuration
"""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

from app.integrations.flagsmith.exceptions import (
    FlagsmithConnectionError,
    FlagsmithSSRFError,
)

# Known cloud metadata IPv4 and IPv6 addresses
CLOUD_METADATA_IPS = {
    ipaddress.ip_address("169.254.169.254"),  # AWS / Azure / GCP
    ipaddress.ip_address("169.254.170.2"),    # AWS ECS task metadata
    ipaddress.ip_address("100.100.100.200"),  # Alibaba Cloud metadata
}


def _is_ip_restricted(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Check if an IP address belongs to any restricted range."""
    # Check if IPv6 address is an IPv4-mapped address (::ffff:x.x.x.x)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped

    if ip in CLOUD_METADATA_IPS:
        return True

    return (
        ip.is_loopback
        or ip.is_private
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def validate_url_target(
    url: str,
    *,
    allow_private_ips: bool = False,
    allow_insecure_http: bool = False,
) -> None:
    """Validate a target URL against SSRF policy and protocol requirements.

    Parameters
    ----------
    url : str
        The URL to validate.
    allow_private_ips : bool, optional
        Whether to permit private network/localhost IPs (for controlled self-hosted dev).
    allow_insecure_http : bool, optional
        Whether to permit http:// instead of https:// (for local development).

    Raises
    ------
    FlagsmithSSRFError
        If the scheme or resolved destination violates policy.
    FlagsmithConnectionError
        If DNS resolution fails.
    """
    try:
        parsed = urlparse(url)
    except Exception as exc:
        raise FlagsmithSSRFError(f"Malformed URL: {exc}") from exc

    scheme = (parsed.scheme or "").lower()
    if scheme == "http":
        if not allow_insecure_http:
            raise FlagsmithSSRFError(
                "Insecure HTTP scheme is not allowed; HTTPS is required unless allow_insecure_http is explicitly enabled"
            )
    elif scheme == "https":
        pass
    else:
        raise FlagsmithSSRFError(
            f"Unsupported URL scheme '{scheme}'; only HTTPS (or HTTP with allow_insecure_http) is permitted"
        )

    hostname = parsed.hostname
    if not hostname:
        raise FlagsmithSSRFError("URL must contain a valid hostname")

    if allow_private_ips:
        return

    # Check for localhost naming
    hostname_lower = hostname.lower()
    if (
        hostname_lower == "localhost"
        or hostname_lower.endswith(".localhost")
        or hostname_lower.endswith(".local")
        or hostname_lower.endswith(".internal")
    ):
        raise FlagsmithSSRFError(
            f"Access to '{hostname}' is blocked by SSRF protection policy"
        )

    # Check if hostname is an IP literal
    try:
        ip_literal = ipaddress.ip_address(hostname)
        if _is_ip_restricted(ip_literal):
            raise FlagsmithSSRFError(
                f"Target IP '{hostname}' belongs to a private, loopback, or metadata network"
            )
        return
    except ValueError:
        pass  # It's a domain name, proceed to DNS resolution

    # Resolve domain to all IP addresses and check all candidates
    try:
        addr_info = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        raise FlagsmithConnectionError(
            f"DNS resolution failed for host '{hostname}'"
        ) from exc
    except Exception as exc:
        raise FlagsmithConnectionError(
            f"DNS query failed for host '{hostname}': {exc}"
        ) from exc

    for info in addr_info:
        sockaddr = info[4]
        ip_str = sockaddr[0]
        try:
            ip = ipaddress.ip_address(ip_str)
            if _is_ip_restricted(ip):
                raise FlagsmithSSRFError(
                    f"Target host '{hostname}' resolves to restricted IP: {ip_str}"
                )
        except ValueError:
            continue

