#!/usr/bin/env python3
"""Idempotent judge administrator bootstrap and explicit password rotation utility.

Safety guarantees:
- Reads credentials exclusively from environment variables (JUDGE_ADMIN_USERNAME,
  JUDGE_ADMIN_PASSWORD, optional JUDGE_ADMIN_EMAIL / JUDGE_ADMIN_FULL_NAME).
- Never hardcodes passwords or default credentials.
- Never logs passwords or password hashes.
- Default mode creates the ADMIN account only if no matching user/admin exists;
  it NEVER resets passwords or revokes sessions on repeated application restarts.
- Password rotation requires explicit `--rotate-password`.
"""

from __future__ import annotations

import argparse
import os
import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.models import AdminUser, UserRole
from app.auth.security import hash_password, revoke_user_sessions
from app.database import SessionLocal


def bootstrap_judge_admin(
    db: Session,
    *,
    username: str,
    password: str,
    email: str | None = None,
    full_name: str | None = None,
    rotate_password: bool = False,
) -> str:
    """Create the judge ADMIN account if absent, or rotate password if explicitly requested.

    Returns one of: 'created', 'unchanged', 'rotated'.
    """
    clean_username = username.strip()
    if not clean_username or not password:
        raise ValueError("JUDGE_ADMIN_USERNAME and JUDGE_ADMIN_PASSWORD must be non-empty.")

    existing_by_username = db.execute(
        select(AdminUser).where(func.lower(AdminUser.username) == clean_username.lower())
    ).scalar_one_or_none()

    if existing_by_username is not None:
        if not rotate_password:
            return "unchanged"
        existing_by_username.password_hash = hash_password(password)
        existing_by_username.is_active = True
        existing_by_username.role = UserRole.ADMIN.value
        revoke_user_sessions(db, existing_by_username.id)
        db.commit()
        return "rotated"

    if rotate_password:
        raise LookupError(f"Cannot rotate password: administrator '{clean_username}' does not exist.")

    existing_any_admin = db.execute(
        select(AdminUser.id).where(AdminUser.role == UserRole.ADMIN.value)
    ).scalar_one_or_none()
    if existing_any_admin is not None:
        return "unchanged"

    user = AdminUser(
        username=clean_username,
        email=email.strip().lower() if email else None,
        password_hash=hash_password(password),
        role=UserRole.ADMIN.value,
        is_active=True,
        full_name=full_name.strip() if full_name else "Hackathon Judge Administrator",
    )
    db.add(user)
    db.commit()
    return "created"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bootstrap or rotate RAMPART judge admin account.")
    parser.add_argument(
        "--rotate-password",
        action="store_true",
        help="Explicitly rotate the existing judge admin password and revoke active sessions.",
    )
    args = parser.parse_args(argv)

    username = os.getenv("JUDGE_ADMIN_USERNAME", "").strip()
    password = os.getenv("JUDGE_ADMIN_PASSWORD", "")
    email = os.getenv("JUDGE_ADMIN_EMAIL")
    full_name = os.getenv("JUDGE_ADMIN_FULL_NAME")

    if not username or not password:
        print("Error: JUDGE_ADMIN_USERNAME and JUDGE_ADMIN_PASSWORD must be set.", file=sys.stderr)
        return 2

    with SessionLocal() as db:
        outcome = bootstrap_judge_admin(
            db,
            username=username,
            password=password,
            email=email,
            full_name=full_name,
            rotate_password=args.rotate_password,
        )

    print(f"Judge admin bootstrap outcome: {outcome} (username={username})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
