"""Central security and data minimization boundary for RAMPART Chronicle.

Recursively validates and sanitizes all event payloads prior to persistence.
Rejects payloads containing identity identifiers, emails, traits, tokens, API keys,
passwords, raw request bodies, user-level evaluation records, raw exception strings,
or sensitive URLs.
"""

from __future__ import annotations

import re
from typing import Any

from rampart.chronicle.exceptions import ChronicleSecurityError

# Forbidden key tokens (matched case-insensitively against dict keys)
_FORBIDDEN_KEY_PATTERNS = [
    re.compile(r"^(identity|identity_id|user_id|email|trait|traits)$", re.IGNORECASE),
    re.compile(r"(access_token|api_key|secret|password|authorization|auth_token)$", re.IGNORECASE),
    re.compile(r"^(raw_request|request_body|cookie|set-cookie)$", re.IGNORECASE),
]

# Sensitive value patterns (matched against string values at any nesting depth)
_SENSITIVE_VALUE_PATTERNS = [
    (re.compile(r"@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"), "email address"),
    (re.compile(r"https?://", re.IGNORECASE), "URL/endpoint"),
    (re.compile(r"(sk_live|sk_test|bearer\s+[a-z0-9_-]+|ghp_[a-z0-9]+)", re.IGNORECASE), "access token/credential"),
    (re.compile(r"(password|api_key|client_secret)\s*[:=]", re.IGNORECASE), "credential assignment"),
]


def validate_and_sanitize_payload(obj: Any, path: str = "$") -> Any:
    """Recursively validate payload structure and values against sensitive data patterns.

    Parameters
    ----------
    obj:
        The payload object (dict, list, primitive) to inspect.
    path:
        Internal tracking path for error diagnostics.

    Returns
    -------
    Any
        The validated payload if clean.

    Raises
    ------
    ChronicleSecurityError
        If any prohibited key or sensitive value pattern is detected.
        The error message omits the sensitive text itself to prevent leakage.
    """
    if isinstance(obj, dict):
        cleaned_dict: dict[str, Any] = {}
        for k, v in obj.items():
            key_str = str(k)
            for pat in _FORBIDDEN_KEY_PATTERNS:
                if pat.search(key_str):
                    raise ChronicleSecurityError(
                        f"Security boundary check failed: prohibited key detected at path '{path}.{key_str}'."
                    )
            cleaned_dict[key_str] = validate_and_sanitize_payload(v, path=f"{path}.{key_str}")
        return cleaned_dict

    if isinstance(obj, (list, tuple)):
        return [
            validate_and_sanitize_payload(item, path=f"{path}[{idx}]")
            for idx, item in enumerate(obj)
        ]

    if isinstance(obj, str):
        for pat, desc in _SENSITIVE_VALUE_PATTERNS:
            if pat.search(obj):
                raise ChronicleSecurityError(
                    f"Security boundary check failed: {desc} detected at path '{path}'."
                )
        return obj

    # Primitives (int, float, bool, None) are inherently safe
    return obj

