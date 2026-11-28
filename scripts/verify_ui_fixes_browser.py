#!/usr/bin/env python3
"""Focused browser verification for the Batch 2/3/4 UI fixes.

Verifies against a dedicated isolated database:
1. Settings → Prometheus Observability renders a real configuration form and no
   pre-baked success state.
2. Settings → Flagsmith snapshot panel labels the seeded snapshot as
   SYNTHETIC FIXTURE (no false live provenance).
3. Gate page shows the documented "no assessment" empty state (not an error)
   for a rollout without a Gate assessment.
4. Guard page shows the documented "no assessment" empty state (not an error)
   for a rollout without a Guard assessment.
5. Command Center integration health card surfaces the snapshot provenance
   badge (SYNTHETIC FIXTURE) instead of implying live evidence.
6. The persistent development database (rampart.db) is never modified.

Exit code: 0 on success, non-zero on failure.
"""

from __future__ import annotations

import asyncio
import os
import sqlite3
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.verify_stage3_browser import (  # noqa: E402
    ADMIN_PASS,
    ADMIN_USER,
    FRONTEND_URL,
    ChromeSession,
    ensure_chrome_running,
    ensure_isolated_backend_running,
    enforce_e2e_database_isolation,
    get_db_table_counts,
    get_page_target,
    setup_e2e_isolated_database,
)

SOURCE_DB = Path(__file__).resolve().parent.parent / "rampart.db"


def seed_flagsmith_integration(db_path: Path) -> None:
    """Attach a configured Flagsmith integration to the seeded synthetic snapshot."""
    con = sqlite3.connect(db_path)
    try:
        con.execute(
            """
            INSERT INTO flagsmith_integrations (
                singleton_lock, api_url, encrypted_master_api_key,
                master_api_key_last_four, status, selected_project_id,
                selected_project_name, selected_environment_id,
                selected_environment_name, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                1,
                "http://127.0.0.1:9/api/v1",
                "encrypted-placeholder-for-ui-verification",
                "abcd",
                "CONNECTED",
                1,
                "CheckoutPlatform",
                1,
                "development",
                "2026-11-20T00:00:00+00:00",
                "2026-11-20T00:00:00+00:00",
            ),
        )
        integration_id = con.execute(
            "SELECT id FROM flagsmith_integrations ORDER BY id DESC LIMIT 1"
        ).fetchone()[0]
        con.execute(
            "UPDATE flagsmith_snapshots SET integration_id = ?",
            (integration_id,),
        )
        con.commit()
    finally:
        con.close()


async def login_as_admin(session: ChromeSession) -> None:
    await session.send_cmd("Page.enable")
    await session.send_cmd("DOM.enable")
    await session.send_cmd("Network.enable")
    await session.send_cmd("Runtime.enable")
    await session.send_cmd("Network.clearBrowserCookies")

    await session.navigate(f"{FRONTEND_URL}/login")
    await session.wait_for(
        "Boolean(document.querySelector('input[type=\"password\"]'))",
        desc="login password input",
    )
    await session.evaluate_js(f"""
        function setVal(input, val) {{
            const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            setter.call(input, val);
            input.dispatchEvent(new Event('input', {{ bubbles: true }}));
            input.dispatchEvent(new Event('change', {{ bubbles: true }}));
        }}
        const inputs = Array.from(document.querySelectorAll('input'));
        const userIn = inputs.find(i => i.name === 'username' || i.type === 'text') || inputs[0];
        const passIn = inputs.find(i => i.type === 'password');
        setVal(userIn, '{ADMIN_USER}');
        setVal(passIn, '{ADMIN_PASS}');
        const form = document.querySelector('form');
        if (form) {{
            form.dispatchEvent(new Event('submit', {{ bubbles: true, cancelable: true }}));
        }} else {{
            document.querySelector('button[type="submit"]')?.click();
        }}
    """)
    await session.wait_for(
        "window.location.pathname.startsWith('/app')",
        desc="auth redirect to /app",
    )


async def run_verification() -> None:
    print("=================================================================")
    print("   RAMPART FOCUSED UI FIX VERIFICATION (PROM / EMPTY / PROVENANCE)")
    print("=================================================================")

    ws_url = await get_page_target()
    session = ChromeSession(ws_url)
    await session.connect()
    try:
        await login_as_admin(session)
        print("  ✓ Admin authenticated.")

        # ── Settings: Prometheus + synthetic snapshot labelling ──────────
        print("\n[Phase 1] Settings — Prometheus and snapshot provenance...")
        await session.navigate(f"{FRONTEND_URL}/app/settings")
        await session.wait_for(
            "document.body.innerText.toLowerCase().includes('prometheus server url')",
            desc="Prometheus settings section",
        )
        settings_text = await session.evaluate_js("document.body.innerText")
        settings_lower = settings_text.lower()
        for expected in (
            "prometheus server url",
            "test connection",
            "save configuration",
            "disconnect",
        ):
            assert expected in settings_lower, f"Missing Prometheus control: {expected}"
        assert (
            "Prometheus connection validated and saved." not in settings_text
        ), "Settings must not render a pre-baked Prometheus success state."
        print("  ✓ Prometheus configuration form rendered with real controls.")
        print("  ✓ No fabricated Prometheus success state present.")

        await session.wait_for(
            "document.body.innerText.includes('SYNTHETIC FIXTURE')",
            desc="synthetic snapshot provenance label",
        )
        print("  ✓ Flagsmith snapshot panel labels seeded data as SYNTHETIC FIXTURE.")

        # ── Gate page: 404 is an empty state ────────────────────────────
        print("\n[Phase 2] Gate page empty state...")
        await session.navigate(f"{FRONTEND_URL}/app/gate")
        await session.wait_for(
            "document.body.innerText.includes('No Gate assessment has been recorded for this rollout')",
            desc="Gate empty state",
        )
        gate_text = await session.evaluate_js("document.body.innerText")
        assert "Gate request failed" not in gate_text, (
            "A 404 must not be rendered as a Gate request failure."
        )
        print("  ✓ Gate shows the documented empty state, not an error banner.")

        # ── Guard page: 404 is an empty state ───────────────────────────
        print("\n[Phase 3] Guard page empty state...")
        await session.navigate(f"{FRONTEND_URL}/app/guard")
        await session.wait_for(
            "document.body.innerText.includes('No Guard assessment has been recorded for this rollout')",
            desc="Guard empty state",
        )
        guard_text = await session.evaluate_js("document.body.innerText")
        assert "Guard request failed" not in guard_text, (
            "A 404 must not be rendered as a Guard request failure."
        )
        print("  ✓ Guard shows the documented empty state, not an error banner.")

        # ── Command Center: provenance badge ───────────────────────────
        print("\n[Phase 4] Command Center integration provenance badge...")
        await session.navigate(f"{FRONTEND_URL}/app")
        await session.wait_for(
            "document.body.innerText.includes('Integration & Backing Store Health')",
            desc="Command Center integration health card",
        )
        await session.wait_for(
            "document.body.innerText.includes('SYNTHETIC FIXTURE')",
            desc="Command Center synthetic provenance badge",
        )
        cc_text = await session.evaluate_js("document.body.innerText")
        assert "LIVE SNAPSHOT" not in cc_text, (
            "Synthetic snapshot must not be labelled as a live snapshot."
        )
        print("  ✓ Command Center marks the snapshot as SYNTHETIC FIXTURE, not live.")

        print("\n=================================================================")
        print("        ALL FOCUSED UI FIX VERIFICATION CHECKS PASSED           ")
        print("=================================================================")
    finally:
        await session.close()


def main() -> None:
    chrome_proc = None
    backend_proc = None
    e2e_db_path = None
    before_counts = get_db_table_counts(SOURCE_DB)
    print(f"[Database Protection] rampart.db baseline: {before_counts}")

    try:
        e2e_db_url = enforce_e2e_database_isolation()
        if not e2e_db_url.startswith("sqlite:///"):
            raise RuntimeError("Focused UI verification requires a SQLite E2E database URL.")

        setup_e2e_isolated_database(e2e_db_url)
        e2e_db_path = Path(e2e_db_url.replace("sqlite:///", ""))
        seed_flagsmith_integration(e2e_db_path)
        print("  ✓ Seeded configured Flagsmith integration for provenance rendering.")

        backend_proc = ensure_isolated_backend_running(e2e_db_url)
        chrome_proc = ensure_chrome_running()

        asyncio.run(run_verification())

        after_counts = get_db_table_counts(SOURCE_DB)
        assert before_counts == after_counts, (
            "STRICT ISOLATION VIOLATION: rampart.db was modified during verification!\n"
            f"Before: {before_counts}\nAfter: {after_counts}"
        )
        print("[Database Protection] Verified: rampart.db was never modified.")
        sys.exit(0)
    except Exception as exc:  # noqa: BLE001
        print(f"\n❌ Focused UI verification failed: {exc}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        sys.exit(1)
    finally:
        if chrome_proc:
            chrome_proc.terminate()
            chrome_proc.wait()
        if backend_proc:
            backend_proc.terminate()
            backend_proc.wait()
        if e2e_db_path and e2e_db_path.exists() and not os.getenv("RAMPART_E2E_PRESERVE_DB"):
            try:
                e2e_db_path.unlink()
            except Exception as exc:  # noqa: BLE001
                print(f"Warning: could not remove {e2e_db_path}: {exc}")


if __name__ == "__main__":
    main()
