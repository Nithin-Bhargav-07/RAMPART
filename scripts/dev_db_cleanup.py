#!/usr/bin/env python3
"""Development-only SQLite inspection and cleanup utility for RAMPART.

Safety guarantees:
- Never runs automatically. Requires an explicit ``--confirm-delete`` flag.
- Refuses to run when ``ENVIRONMENT`` is production/staging.
- Always creates a timestamped backup before deleting anything.
- Retains user accounts and integrations unless explicitly requested.
- Prints an inventory and data-integrity observations first.

Usage:
    python scripts/dev_db_cleanup.py                      # inspect only
    python scripts/dev_db_cleanup.py --scope data --confirm-delete
    python scripts/dev_db_cleanup.py --scope all --confirm-delete
    python scripts/dev_db_cleanup.py --include-users --confirm-delete
"""

from __future__ import annotations

import argparse
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

SAFE_ENVIRONMENTS = {"development", "dev", "local", "test"}

# Deletion order respects dependencies (children first).
DATA_TABLES: list[str] = [
    "chronicle_events",
    "guard_states",
    "investigation_notes",
    "investigations",
    "rollout_lifecycle_transitions",
    "rollouts",
]

INTEGRATION_TABLES: list[str] = [
    "flagsmith_snapshots",
    "flagsmith_integrations",
    "prometheus_integrations",
]

USER_TABLES: list[str] = ["admin_sessions", "admin_users"]

ALL_KNOWN_TABLES: list[str] = [
    "admin_users",
    "admin_sessions",
    "rollouts",
    "guard_states",
    "rollout_lifecycle_transitions",
    "investigations",
    "investigation_notes",
    "chronicle_events",
    "flagsmith_integrations",
    "flagsmith_snapshots",
    "prometheus_integrations",
]


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    return row is not None


def _count(conn: sqlite3.Connection, table: str) -> int:
    if not _table_exists(conn, table):
        return 0
    return int(conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0])


def inspect_database(conn: sqlite3.Connection) -> None:
    """Print table inventory and obvious data-integrity observations."""
    print("Table inventory")
    print("---------------")
    for table in ALL_KNOWN_TABLES:
        if _table_exists(conn, table):
            print(f"  {table:<32} {_count(conn, table):>6}")
        else:
            print(f"  {table:<32} {'missing':>6}")

    print("\nData integrity observations")
    print("---------------------------")
    if _table_exists(conn, "rollouts") and _table_exists(conn, "flagsmith_snapshots"):
        orphan_rows = conn.execute(
            """
            SELECT r.rollout_id, r.snapshot_id
            FROM rollouts r
            LEFT JOIN flagsmith_snapshots s ON s.snapshot_id = r.snapshot_id
            WHERE r.snapshot_id IS NOT NULL AND r.snapshot_id != '' AND s.id IS NULL
            """
        ).fetchall()
        if orphan_rows:
            print(
                f"  {len(orphan_rows)} rollout(s) reference a snapshot that no longer exists:"
            )
            for rollout_id, snapshot_id in orphan_rows:
                print(f"    - rollout {rollout_id!r} -> snapshot {snapshot_id!r}")
        else:
            print("  No rollouts reference missing snapshots.")

    if _table_exists(conn, "flagsmith_snapshots"):
        empty_snapshots = conn.execute(
            """
            SELECT snapshot_id
            FROM flagsmith_snapshots
            WHERE features_count = 0 OR feature_states_count = 0 OR fingerprint = ''
            """
        ).fetchall()
        if empty_snapshots:
            print(f"  {len(empty_snapshots)} snapshot(s) are empty/untrusted:")
            for (snapshot_id,) in empty_snapshots:
                print(f"    - {snapshot_id}")
        else:
            print("  No empty snapshots found.")

    if _table_exists(conn, "chronicle_events"):
        streams = conn.execute(
            "SELECT COUNT(DISTINCT stream_key) FROM chronicle_events"
        ).fetchone()[0]
        print(f"  Chronicle streams: {streams}")


def _delete_tables(conn: sqlite3.Connection, tables: Iterable[str]) -> dict[str, int]:
    deleted: dict[str, int] = {}
    for table in tables:
        if not _table_exists(conn, table):
            continue
        before = _count(conn, table)
        conn.execute(f'DELETE FROM "{table}"')
        deleted[table] = before
    return deleted


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--db",
        default=os.environ.get("RAMPART_DB_PATH", "rampart.db"),
        help="Path to the SQLite database file (default: rampart.db)",
    )
    parser.add_argument(
        "--scope",
        choices=["data", "all"],
        default="data",
        help="'data' clears rollouts/investigations/Chronicle; 'all' also clears integrations",
    )
    parser.add_argument(
        "--include-users",
        action="store_true",
        help="Also delete users and sessions (never implied by --scope)",
    )
    parser.add_argument(
        "--confirm-delete",
        action="store_true",
        help="Actually perform deletion. Without this flag the tool only inspects.",
    )
    args = parser.parse_args()

    environment = os.environ.get("ENVIRONMENT", "development").lower()
    db_path = Path(args.db).expanduser().resolve()

    print(f"Database: {db_path}")
    print(f"Environment: {environment}")
    print(f"Scope: {args.scope}")
    print()

    if not db_path.exists():
        print(f"ERROR: database file does not exist: {db_path}", file=sys.stderr)
        return 2
    if db_path.suffix not in {".db", ".sqlite", ".sqlite3"}:
        print(
            "ERROR: refusing to operate on a file that does not look like SQLite.",
            file=sys.stderr,
        )
        return 2

    with db_path.open("rb") as fh:
        header = fh.read(16)
    if not header.startswith(b"SQLite format 3"):
        print("ERROR: file is not a SQLite database.", file=sys.stderr)
        return 2

    conn = sqlite3.connect(str(db_path))
    try:
        inspect_database(conn)

        if not args.confirm_delete:
            print(
                "\nInspection only. Nothing was changed.\n"
                "Re-run with --confirm-delete to apply the cleanup."
            )
            return 0

        if environment not in SAFE_ENVIRONMENTS:
            print(
                f"\nERROR: refusing destructive cleanup in environment {environment!r}. "
                "This utility is development-only.",
                file=sys.stderr,
            )
            return 3

        tables = list(DATA_TABLES)
        if args.scope == "all":
            tables += INTEGRATION_TABLES
        if args.include_users:
            tables += USER_TABLES

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        backup_path = db_path.with_name(f"{db_path.name}.backup-{stamp}")
        shutil.copy2(db_path, backup_path)
        print(f"\nBackup created: {backup_path}")

        deleted = _delete_tables(conn, tables)
        conn.commit()

        print("\nDeleted rows")
        print("------------")
        for table, count in deleted.items():
            print(f"  {table:<32} {count:>6}")

        print("\nCleanup complete.")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
