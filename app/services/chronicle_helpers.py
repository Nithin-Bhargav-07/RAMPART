"""Helper utilities for sanitizing and formatting Chronicle payloads."""

from __future__ import annotations

from typing import Any, Dict
from urllib.parse import urlparse

# Suffixes and exact key names prohibited in Chronicle payloads to enforce security boundaries
_PROHIBITED_KEY_SUFFIXES: tuple[str, ...] = (
    "api_key",
    "secret",
    "token",
    "password",
    "auth_token",
    "identity",
    "traits",
)


def sanitize_payload_for_chronicle(data: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively sanitize keys and string values to comply with Chronicle security boundaries.

    - Strips prohibited credential/PII keys (e.g. passwords, tokens, API keys, traits).
    - Normalizes URLs to hostname/endpoint identifiers to prevent query-param leakage.
    - Recursively traverses nested dictionaries and lists.
    """
    cleaned: Dict[str, Any] = {}
    for k, v in data.items():
        k_lower = k.lower()
        if any(k_lower.endswith(sfx) or k_lower == sfx for sfx in _PROHIBITED_KEY_SUFFIXES):
            continue
        if "url" in k_lower and isinstance(v, str):
            try:
                v = urlparse(v).netloc or "host"
            except Exception:
                v = "host"
        elif isinstance(v, str) and ("http://" in v.lower() or "https://" in v.lower()):
            try:
                v = urlparse(v).netloc or "endpoint"
            except Exception:
                v = "endpoint"
        elif isinstance(v, dict):
            v = sanitize_payload_for_chronicle(v)
        elif isinstance(v, list):
            v = [
                sanitize_payload_for_chronicle(item) if isinstance(item, dict) else item
                for item in v
            ]
        cleaned[k] = v
    return cleaned

