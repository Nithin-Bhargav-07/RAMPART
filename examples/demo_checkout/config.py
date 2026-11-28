"""Configuration constants and helpers for RAMPART E2E demo checkout service."""

from __future__ import annotations

import os
import sqlite3
from typing import FrozenSet

DEFAULT_HOST: str = "0.0.0.0"
DEFAULT_PORT: int = 8001
FEATURE_NAME: str = "rampart_e2e_checkout_banner"
ALLOWED_VARIANTS: FrozenSet[str] = frozenset({"control", "treatment"})
DEFAULT_FEATURE_ID: int = 299166
DEFAULT_FLAGSMITH_API_URL: str = "https://api.flagsmith.com/api/v1"


def get_flagsmith_environment_key() -> str | None:
    """Retrieve Flagsmith environment key from environment or rampart.db."""
    # 1. Environment variable override
    env_key = os.getenv("FLAGSMITH_ENVIRONMENT_KEY")
    if env_key:
        return env_key.strip()

    # 2. Extract from local rampart.db if configured
    try:
        from app.integrations.flagsmith.crypto import decrypt_credential

        db_path = os.getenv("RAMPART_DB_PATH", "rampart.db")
        if os.path.exists(db_path):
            con = sqlite3.connect(db_path)
            try:
                row = con.cursor().execute(
                    "SELECT selected_environment_api_key FROM flagsmith_integrations WHERE id=1"
                ).fetchone()
                if row and row[0]:
                    decrypted = decrypt_credential(row[0])
                    if decrypted:
                        return decrypted.strip()
            finally:
                con.close()
    except Exception:
        pass

    return None
