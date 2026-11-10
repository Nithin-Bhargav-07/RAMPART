"""SSRF protection and target URL validation for Prometheus integration."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

from app.integrations.prometheus.exceptions import (
    PrometheusConnectionError,
    PrometheusSSRFError,
)

CLOUD_METADATA_IPS = {
    ipaddress.ip_address("169.254.169.254"),
    ipaddress.ip_address("169.254.170.2"),
    ipaddress.ip_address("100.100.100.200"),
}


def _is_ip_restricted(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Check if an IP address belongs to any restricted range."""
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
    """Validate Prometheus API URL target against SSRF policy and protocol requirements.

    Parameters
    ----------
    url : str
        The URL to validate.
    allow_private_ips : bool
        Whether to permit private network/localhost IPs.
    allow_insecure_http : bool
        Whether to permit http:// instead of https://.

    Raises
    ------
    PrometheusSSRFError
        If the scheme or resolved destination violates policy.
    PrometheusConnectionError
        If DNS resolution fails.
    """
    try:
        parsed = urlparse(url)
    except Exception as exc:
        raise PrometheusSSRFError(f"Malformed Prometheus URL: {exc}") from exc

    scheme = (parsed.scheme or "").lower()
    if scheme == "http":
        if not allow_insecure_http:
            raise PrometheusSSRFError(
                "Insecure HTTP scheme is not allowed for Prometheus; HTTPS is required unless allow_insecure_http is explicitly enabled"
            )
    elif scheme == "https":
        pass
    else:
        raise PrometheusSSRFError(
            f"Unsupported URL scheme '{scheme}'; only HTTPS (or HTTP with allow_insecure_http) is permitted"
        )

    hostname = parsed.hostname
    if not hostname:
        raise PrometheusSSRFError("Prometheus URL must contain a valid hostname")

    if allow_private_ips:
        return

    hostname_lower = hostname.lower()
    if (
        hostname_lower == "localhost"
        or hostname_lower.endswith(".localhost")
        or hostname_lower.endswith(".local")
        or hostname_lower.endswith(".internal")
    ):
        raise PrometheusSSRFError(
            f"Access to '{hostname}' is blocked by Prometheus SSRF protection policy"
        )

    try:
        ip_literal = ipaddress.ip_address(hostname)
        if _is_ip_restricted(ip_literal):
            raise PrometheusSSRFError(
                f"Target IP '{hostname}' belongs to a private, loopback, or metadata network"
            )
        return
    except ValueError:
        pass  # Domain name, resolve via DNS

    try:
        addr_info = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        raise PrometheusConnectionError(
            f"DNS resolution failed for Prometheus host '{hostname}'"
        ) from exc
    except Exception as exc:
        raise PrometheusConnectionError(
            f"DNS query failed for Prometheus host '{hostname}': {exc}"
        ) from exc

    for info in addr_info:
        sockaddr = info[4]
        ip_str = sockaddr[0]
        try:
            ip = ipaddress.ip_address(ip_str)
            if _is_ip_restricted(ip):
                raise PrometheusSSRFError(
                    f"Target host '{hostname}' resolves to restricted IP: {ip_str}"
                )
        except ValueError:
            continue

