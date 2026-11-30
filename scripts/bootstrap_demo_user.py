#!/usr/bin/env python3
"""Idempotent dedicated demo user bootstrap and explicit password rotation utility.

Safety guarantees:
- Reads credentials exclusively from environment variables (DEMO_USER_USERNAME,
  DEMO_USER_PASSWORD).
- Never hardcodes passwords or default credentials.
- Never logs passwords or password hashes.
- Default mode creates the DEMO account only if absent; it NEVER resets passwords
  or overwrites existing accounts on repeated application restarts.
- Password rotation requires explicit `--rotate-password`.
"""

from __future__ import annotations

import argparse
import os
import sys

from app.auth.demo_user import bootstrap_demo_user
from app.database import SessionLocal


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Bootstrap or rotate RAMPART dedicated public demo account."
    )
    parser.add_argument(
        "--rotate-password",
        action="store_true",
        help="Explicitly rotate the existing demo user password and revoke active sessions.",
    )
    args = parser.parse_args(argv)

    username = os.getenv("DEMO_USER_USERNAME", "").strip()
    password = os.getenv("DEMO_USER_PASSWORD", "")

    if not username or not password:
        print(
            "Error: DEMO_USER_USERNAME and DEMO_USER_PASSWORD must be set.",
            file=sys.stderr,
        )
        return 2

    with SessionLocal() as db:
        outcome = bootstrap_demo_user(
            db,
            username=username,
            password=password,
            rotate_password=args.rotate_password,
        )

    print(f"Demo user bootstrap outcome: {outcome} (username={username})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
