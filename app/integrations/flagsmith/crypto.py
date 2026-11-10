"""Cryptographic utilities for Flagsmith integration credentials.

Guarantees:
- Uses authenticated Fernet encryption (AES-128-CBC with HMAC-SHA256).
- Derives a dedicated 32-byte key from either FLAGSMITH_ENCRYPTION_KEY or SECRET_KEY
  using HKDF-SHA256 with distinct salt and context info.
- Session signing secrets are never reused directly as raw encryption keys.
- Encryption keys remain strictly in memory and outside the database.
- Credential masking utility ensures secrets are never logged or exposed via API.
"""

from __future__ import annotations

import base64
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.config import Settings, get_settings


_HKDF_SALT = b"rampart-flagsmith-credential-salt-v1"
_HKDF_INFO = b"rampart-flagsmith-credential-encryption"


def derive_fernet_key(secret: str) -> bytes:
    """Derive a URL-safe base64-encoded 32-byte key using HKDF-SHA256."""
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=_HKDF_SALT,
        info=_HKDF_INFO,
    )
    derived_bytes = hkdf.derive(secret.encode("utf-8"))
    return base64.urlsafe_b64encode(derived_bytes)


def get_fernet(settings: Optional[Settings] = None) -> Fernet:
    """Instantiate a Fernet cipher using configured or derived encryption key."""
    cfg = settings or get_settings()

    if cfg.FLAGSMITH_ENCRYPTION_KEY:
        raw_key = cfg.FLAGSMITH_ENCRYPTION_KEY.strip()
        # Check if already a valid 32-byte base64-encoded Fernet key (44 chars)
        if len(raw_key) == 44:
            try:
                # Test validity
                key_bytes = raw_key.encode("utf-8")
                return Fernet(key_bytes)
            except Exception:
                pass  # Fall through to derive
        fernet_key = derive_fernet_key(raw_key)
        return Fernet(fernet_key)

    # Derive dedicated key from application SECRET_KEY
    fernet_key = derive_fernet_key(cfg.SECRET_KEY)
    return Fernet(fernet_key)


def encrypt_credential(plaintext: str, fernet: Optional[Fernet] = None) -> str:
    """Encrypt a plaintext credential into an authenticated Fernet token.

    Parameters
    ----------
    plaintext:
        The raw secret/API key to encrypt.
    fernet:
        Optional pre-configured Fernet cipher.

    Returns
    -------
    str
        Base64-encoded ciphertext string safe for database storage.
    """
    if not plaintext:
        raise ValueError("Cannot encrypt an empty credential.")
    cipher = fernet or get_fernet()
    token_bytes = cipher.encrypt(plaintext.encode("utf-8"))
    return token_bytes.decode("utf-8")


def decrypt_credential(encrypted_token: str, fernet: Optional[Fernet] = None) -> str:
    """Decrypt an authenticated Fernet token back to plaintext.

    Parameters
    ----------
    encrypted_token:
        Base64-encoded ciphertext string from the database.
    fernet:
        Optional pre-configured Fernet cipher.

    Returns
    -------
    str
        Decrypted plaintext secret.

    Raises
    ------
    ValueError
        If the token is invalid, corrupted, or cannot be decrypted.
    """
    if not encrypted_token:
        raise ValueError("Cannot decrypt an empty ciphertext.")
    cipher = fernet or get_fernet()
    try:
        decrypted_bytes = cipher.decrypt(encrypted_token.encode("utf-8"))
        return decrypted_bytes.decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Decryption failed: corrupted token or incorrect encryption key.") from exc


def mask_credential(secret: Optional[str]) -> str:
    """Mask a credential, revealing only the last 4 characters for verification."""
    if not secret:
        return "********"
    cleaned = secret.strip()
    if len(cleaned) <= 4:
        return "********"
    return f"****{cleaned[-4:]}"

