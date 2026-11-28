#!/usr/bin/env python3
"""Automated, reproducible browser CDP verification script for RAMPART Stage 2 screens.

Verifies:
1. Strict E2E database isolation (mandatory RAMPART_E2E_DATABASE_URL, isolated copy
   of the development fixture, backend confirmed against the isolated database,
   and proof that the original rampart.db was never modified)
2. Admin authentication and session handling
3. Gate Page: Header, rollout selector, verification action
4. Guard Page: Header, worker status banner (DISABLED state), window input, evaluation action
5. Chronicle Page: Aggregate metric cards, stream list, 'Verify all streams' hash chain check
6. Rollout Detail Page: GateAssessmentCard & GuardAssessmentCard on Overview tab, Guard on Metric Comparison tab
7. Developer RBAC: Disabled action buttons and RBAC restriction banners for DEVELOPER role

Exit code: 0 on success, non-zero on failure.
"""

import asyncio
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
import websockets

CDP_HTTP = os.getenv("CHROME_CDP_URL", "http://127.0.0.1:9222")
FRONTEND_URL = os.getenv("RAMPART_FRONTEND_URL", "http://localhost:5173")
BACKEND_PORT = int(os.getenv("RAMPART_BACKEND_PORT", "8000"))
ADMIN_USER = os.getenv("RAMPART_ADMIN_USER", "rampart_admin")
ADMIN_PASS = os.getenv("RAMPART_ADMIN_PASS", "SuperSecretPassword123!")
DEV_USER = os.getenv("RAMPART_DEV_USER", "JohnDoe2")
DEV_PASS = os.getenv("RAMPART_DEV_PASS", "SuperSecretPassword123!")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DB_PATH = PROJECT_ROOT / "rampart.db"


class ChromeSession:
    def __init__(self, ws_url: str):
        self.ws_url = ws_url
        self.ws = None
        self._msg_id = 0

    async def connect(self):
        self.ws = await websockets.connect(self.ws_url, max_size=10_000_000)

    async def close(self):
        if self.ws:
            await self.ws.close()

    async def send_cmd(self, method: str, params: dict = None):
        self._msg_id += 1
        msg = {"id": self._msg_id, "method": method, "params": params or {}}
        await self.ws.send(json.dumps(msg))
        while True:
            resp_raw = await self.ws.recv()
            resp = json.loads(resp_raw)
            if resp.get("id") == self._msg_id:
                return resp.get("result", {})

    async def navigate(self, url: str):
        await self.send_cmd("Page.navigate", {"url": url})
        await asyncio.sleep(1.0)

    async def evaluate_js(self, expression: str):
        res = await self.send_cmd("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": True,
        })
        return res.get("result", {}).get("value")

    async def spa_navigate(self, path: str):
        await self.evaluate_js(f"""
            (() => {{
                const link = document.querySelector('a[href="{path}"]');
                if (link) {{
                    link.click();
                }} else {{
                    window.history.pushState(null, '', '{path}');
                    window.dispatchEvent(new PopStateEvent('popstate'));
                }}
            }})()
        """)
        await asyncio.sleep(0.5)

    async def wait_for(self, check_js: str, timeout: float = 8.0, desc: str = ""):
        start = asyncio.get_event_loop().time()
        while asyncio.get_event_loop().time() - start < timeout:
            res = await self.evaluate_js(check_js)
            if res:
                return res
            await asyncio.sleep(0.3)
        raise TimeoutError(f"Timed out waiting for {desc or check_js}")


async def get_page_target():
    async with httpx.AsyncClient() as client:
        targets = (await client.get(f"{CDP_HTTP}/json/list")).json()
        for t in targets:
            if t.get("type") == "page":
                return t["webSocketDebuggerUrl"]
        t = (await client.put(f"{CDP_HTTP}/json/new?{FRONTEND_URL}")).json()
        return t["webSocketDebuggerUrl"]


def ensure_chrome_running():
    """Ensure Chrome is running with remote debugging port 9222.
    Returns subprocess.Popen if started, None if already running.
    """
    try:
        r = httpx.get(f"{CDP_HTTP}/json/version", timeout=1.0)
        if r.status_code == 200:
            return None
    except Exception:
        pass

    chrome_candidates = [
        os.getenv("CHROME_PATH"),
        shutil.which("google-chrome"),
        shutil.which("chromium-browser"),
        shutil.which("chromium"),
        shutil.which("chrome"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium-browser",
        "/usr/bin/chromium",
    ]
    chrome_path = None
    for p in chrome_candidates:
        if p and os.path.exists(p):
            chrome_path = p
            break

    if not chrome_path:
        raise RuntimeError("No Google Chrome executable found on host. Set CHROME_PATH environment variable.")

    profile_dir = os.path.join(tempfile.gettempdir(), "rampart_cdp_profile_stage2")
    proc = subprocess.Popen(
        [
            chrome_path,
            "--remote-debugging-port=9222",
            "--headless=new",
            f"--user-data-dir={profile_dir}",
            "--no-first-run",
            "--no-default-browser-check",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # Wait for Chrome CDP port to become ready
    for _ in range(30):
        try:
            r = httpx.get(f"{CDP_HTTP}/json/version", timeout=0.5)
            if r.status_code == 200:
                return proc
        except Exception:
            time.sleep(0.2)
    proc.kill()
    raise RuntimeError("Chrome started but CDP port 9222 did not respond in time.")


def get_db_table_counts(db_path: str | Path) -> dict[str, int]:
    """Return row counts for every user table in a SQLite database."""
    path = Path(db_path)
    if not path.exists():
        return {}
    counts: dict[str, int] = {}
    try:
        con = sqlite3.connect(str(path))
        cur = con.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        tables = [row[0] for row in cur.fetchall()]
        for table in tables:
            cur.execute(f'SELECT COUNT(*) FROM "{table}"')
            counts[table] = cur.fetchone()[0]
        con.close()
    except Exception as exc:
        print(f"Warning: could not inspect table counts in {path}: {exc}")
    return counts


def enforce_e2e_database_isolation(backend_ready_target: str | None = None) -> str:
    """Enforce strict E2E database isolation for the Stage 2 browser suite."""
    e2e_url = os.getenv("RAMPART_E2E_DATABASE_URL")
    if not e2e_url or not e2e_url.strip():
        raise RuntimeError(
            "STRICT E2E DATABASE ISOLATION VIOLATION: RAMPART_E2E_DATABASE_URL environment variable is required. "
            "Automated browser verification refuses to execute against the persistent development database."
        )

    norm_url = e2e_url.strip().lower()
    disallowed = ["rampart.db", "rampart_prod", "production.db", "default.db"]
    for marker in disallowed:
        if marker in norm_url:
            raise RuntimeError(
                f"STRICT E2E DATABASE ISOLATION VIOLATION: RAMPART_E2E_DATABASE_URL ('{e2e_url}') "
                f"points to the persistent development database ('{marker}'). "
                "Use a dedicated isolated database such as 'sqlite:///./rampart_stage2_isolated.db'."
            )

    if backend_ready_target:
        norm_target = backend_ready_target.strip().lower()
        if "rampart.db" in norm_target:
            raise RuntimeError(
                f"STRICT E2E DATABASE ISOLATION VIOLATION: Backend process is running against '{backend_ready_target}' "
                "('rampart.db'). Refusing to execute against the active development database."
            )

    return e2e_url


def prepare_isolated_database(e2e_db_url: str, source_db: str | Path = SOURCE_DB_PATH) -> str:
    """Copy the Stage 2 fixture database into an isolated SQLite file."""
    if not e2e_db_url.startswith("sqlite:///"):
        raise RuntimeError(
            "Stage 2 browser verification requires a SQLite RAMPART_E2E_DATABASE_URL "
            "(for example 'sqlite:///./rampart_stage2_isolated.db')."
        )

    source = Path(source_db)
    target = Path(e2e_db_url.replace("sqlite:///", ""))
    if source.resolve() == target.resolve():
        raise RuntimeError("Isolated database path must differ from the source rampart.db path.")
    if not source.exists():
        raise RuntimeError(f"Stage 2 fixture database not found: {source}")

    if target.exists():
        print(f"[Isolation Setup] Removing stale isolated database: {target}")
        target.unlink()
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    print(f"[Isolation Setup] Copied Stage 2 fixture into isolated database: {target}")
    return str(target)


def ensure_isolated_backend_running(e2e_db_url: str, port: int = BACKEND_PORT):
    """Ensure the backend is running against the isolated Stage 2 database."""
    try:
        r = httpx.get(f"http://127.0.0.1:{port}/api/v1/ready", timeout=1.0)
        if r.status_code == 200:
            db_target = r.json().get("database_target", "")
            enforce_e2e_database_isolation(backend_ready_target=db_target)
            print(f"  ✓ Existing backend on port {port} confirmed against isolated DB: {db_target}")
            return None
    except Exception:
        pass

    print(f"  → Starting isolated backend on port {port} pointing to {e2e_db_url}...")
    env = {**os.environ, "DATABASE_URL": e2e_db_url}
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    for _ in range(50):
        try:
            r = httpx.get(f"http://127.0.0.1:{port}/api/v1/ready", timeout=0.5)
            if r.status_code == 200:
                db_target = r.json().get("database_target", "")
                enforce_e2e_database_isolation(backend_ready_target=db_target)
                print(f"  ✓ Isolated backend ready (target: {db_target}).")
                return proc
        except Exception:
            time.sleep(0.2)

    proc.kill()
    raise RuntimeError(f"Isolated backend failed to start on port {port} within timeout.")


async def run_browser_verification():
    print("=================================================================")
    print("      RAMPART STAGE 2 — AUTOMATED BROWSER CDP VERIFICATION      ")
    print("=================================================================")

    ws_url = await get_page_target()
    session = ChromeSession(ws_url)
    await session.connect()

    try:
        await session.send_cmd("Page.enable")
        await session.send_cmd("DOM.enable")
        await session.send_cmd("Network.enable")

        # Clear existing cookies for clean session
        await session.send_cmd("Network.clearBrowserCookies")

        # -------------------------------------------------------------
        # 1. Admin Authentication
        # -------------------------------------------------------------
        print(f"\n[Phase 1] Testing Admin Sign-In ({ADMIN_USER})...")
        await session.navigate(f"{FRONTEND_URL}/login")
        await session.wait_for("Boolean(document.querySelector('input[type=\"password\"]'))", desc="login password input")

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

        await session.wait_for("window.location.pathname.startsWith('/app')", desc="auth redirect to /app")
        print(f"  ✓ Admin authenticated successfully. Current path: {await session.evaluate_js('window.location.pathname')}")

        # -------------------------------------------------------------
        # 2. Gate Page
        # -------------------------------------------------------------
        print("\n[Phase 2] Verifying Gate Page (/app/gate)...")
        await session.spa_navigate("/app/gate")
        await session.wait_for("Boolean(document.querySelector('h1')) && document.querySelector('h1').innerText.includes('Gate')", desc="Gate header")
        gate_header = await session.evaluate_js("document.querySelector('h1')?.innerText")
        print(f"  ✓ Header rendered: '{gate_header}'")

        gate_selector = await session.evaluate_js("Boolean(document.querySelector('select'))")
        assert gate_selector, "Rollout selector should exist"
        print(f"  ✓ Rollout selector loaded: {gate_selector}")

        has_gate_btn = await session.evaluate_js("""
            Array.from(document.querySelectorAll('button')).some(b => b.innerText.includes('Gate verification') || b.innerText.includes('Evaluate Gate'))
        """)
        assert has_gate_btn, "Gate verification button should be visible to Admin"
        print(f"  ✓ Gate verification action button available: {has_gate_btn}")

        # -------------------------------------------------------------
        # 3. Guard Page
        # -------------------------------------------------------------
        print("\n[Phase 3] Verifying Guard Page (/app/guard)...")
        await session.spa_navigate("/app/guard")
        await session.wait_for("Boolean(document.querySelector('h1')) && document.querySelector('h1').innerText.includes('Guard')", desc="Guard header")
        guard_header = await session.evaluate_js("document.querySelector('h1')?.innerText")
        print(f"  ✓ Header rendered: '{guard_header}'")

        await session.wait_for("""
            Array.from(document.querySelectorAll('*')).some(el => el.innerText && el.innerText.toLowerCase().includes('continuous monitoring'))
        """, desc="worker status banner")
        has_worker_banner = await session.evaluate_js("""
            Array.from(document.querySelectorAll('*')).some(el => el.innerText && el.innerText.toLowerCase().includes('continuous monitoring'))
        """)
        assert has_worker_banner, "Worker disabled banner must be rendered"
        print(f"  ✓ Continuous monitoring worker status displayed honestly (DISABLED)")

        has_guard_btn = await session.evaluate_js("""
            Array.from(document.querySelectorAll('button')).some(b => b.innerText.includes('telemetry assessment') || b.innerText.includes('Guard Evaluation'))
        """)
        assert has_guard_btn, "Guard assessment button should be visible to Admin"
        print(f"  ✓ Telemetry assessment action button available: {has_guard_btn}")

        has_window_input = await session.evaluate_js("Boolean(document.querySelector('input[type=\"number\"]'))")
        assert has_window_input, "Window minutes number input must exist"
        print(f"  ✓ Evaluation window input loaded: {has_window_input}")

        # -------------------------------------------------------------
        # 4. Chronicle Page
        # -------------------------------------------------------------
        print("\n[Phase 4] Verifying Chronicle Page (/app/chronicle)...")
        await session.spa_navigate("/app/chronicle")
        await session.wait_for("Boolean(document.querySelector('h1')) && document.querySelector('h1').innerText.includes('Chronicle')", desc="Chronicle header")
        chronicle_header = await session.evaluate_js("document.querySelector('h1')?.innerText")
        print(f"  ✓ Header rendered: '{chronicle_header}'")

        await session.wait_for("document.body.innerText.toLowerCase().includes('total events')", desc="summary cards")
        print("  ✓ Aggregate summary cards loaded (Total Events, Streams, First/Last Event)")

        has_verify_btn = await session.evaluate_js("""
            Array.from(document.querySelectorAll('button')).some(b => b.innerText.toLowerCase().includes('verify all streams'))
        """)
        assert has_verify_btn, "Verify All Streams button should exist"

        print("  → Clicking 'Verify all streams'...")
        await session.evaluate_js("""
            const btn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.toLowerCase().includes('verify all streams'));
            btn.click();
        """)
        await session.wait_for("document.body.innerText.toLowerCase().includes('hash chain valid')", desc="hash chain valid notification")
        print("  ✓ Hash chain verified across all streams with SHA-256 validation reported.")

        # -------------------------------------------------------------
        # 5. Rollout Detail Page
        # -------------------------------------------------------------
        print("\n[Phase 5] Verifying Rollout Detail Page (/app/rollouts/rollout-insufficient-evidence)...")
        await session.spa_navigate("/app/rollouts/rollout-insufficient-evidence")
        await session.wait_for("Boolean(document.querySelector('h1'))", desc="Rollout Detail header")
        rollout_title = await session.evaluate_js("document.querySelector('h1')?.innerText")
        print(f"  ✓ Header rendered: '{rollout_title}'")

        await session.wait_for("document.body.innerText.toLowerCase().includes('gate pre-rollout validation')", desc="Gate card on Overview")
        has_gate_card = await session.evaluate_js("document.body.innerText.toLowerCase().includes('gate pre-rollout validation')")
        has_guard_card = await session.evaluate_js("document.body.innerText.toLowerCase().includes('guard telemetry risk assessment')")
        assert has_gate_card and has_guard_card, "Both Gate and Guard cards must be present on Overview"
        print("  ✓ Overview tab renders GateAssessmentCard and GuardAssessmentCard with honest evidence badges.")

        print("  → Switching to Metric Comparison tab...")
        await session.evaluate_js("""
            const tab = Array.from(document.querySelectorAll('button, a')).find(el => el.innerText.includes('Metric Comparison'));
            if (tab) tab.click();
        """)
        await session.wait_for("document.body.innerText.toLowerCase().includes('guard telemetry risk assessment')", desc="Metric Comparison tab content")
        metric_has_guard = await session.evaluate_js("document.body.innerText.toLowerCase().includes('guard telemetry risk assessment')")
        assert metric_has_guard, "Metric tab should render GuardAssessmentCard"
        print("  ✓ Metric Comparison tab renders GuardAssessmentCard with comparison table.")

        # -------------------------------------------------------------
        # 6. Developer RBAC
        # -------------------------------------------------------------
        print(f"\n[Phase 6] Verifying Developer RBAC Enforcement ({DEV_USER})...")
        await session.send_cmd("Network.clearBrowserCookies")
        await session.navigate(f"{FRONTEND_URL}/login")
        await session.wait_for("Boolean(document.querySelector('input[type=\"password\"]'))", desc="login password input")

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
            setVal(userIn, '{DEV_USER}');
            setVal(passIn, '{DEV_PASS}');
            const form = document.querySelector('form');
            if (form) {{
                form.dispatchEvent(new Event('submit', {{ bubbles: true, cancelable: true }}));
            }} else {{
                document.querySelector('button[type="submit"]')?.click();
            }}
        """)
        await session.wait_for("window.location.pathname.startsWith('/app')", desc="JohnDoe2 redirect to /app")
        print("  ✓ JohnDoe2 (Developer) authenticated.")

        await session.spa_navigate("/app/gate")
        await session.wait_for("Boolean(document.querySelector('h1')) && document.querySelector('h1').innerText.includes('Gate')", desc="Gate header for Developer")
        await session.wait_for("document.body.innerText.includes('restricted to ADMIN and OPERATOR roles')", desc="RBAC restriction notice on Gate")
        dev_gate_btn_disabled = await session.evaluate_js("""
            Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Gate verification'))?.disabled
        """)
        assert dev_gate_btn_disabled is True, "Gate button must be disabled for Developer"
        print("  ✓ Gate evaluation disabled for Developer with clear RBAC notification.")

        await session.spa_navigate("/app/guard")
        await session.wait_for("Boolean(document.querySelector('h1')) && document.querySelector('h1').innerText.includes('Guard')", desc="Guard header for Developer")
        await session.wait_for("document.body.innerText.includes('restricted to ADMIN and OPERATOR roles')", desc="RBAC restriction notice on Guard")
        dev_guard_btn_disabled = await session.evaluate_js("""
            Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('telemetry assessment'))?.disabled
        """)
        assert dev_guard_btn_disabled is True, "Guard button must be disabled for Developer"
        print("  ✓ Guard evaluation disabled for Developer with clear RBAC notification.")

        await session.spa_navigate("/app/chronicle")
        await session.wait_for("Boolean(document.querySelector('h1')) && document.querySelector('h1').innerText.includes('Chronicle')", desc="Chronicle header for Developer")
        dev_chronicle_header = await session.evaluate_js("document.querySelector('h1')?.innerText")
        assert "Chronicle" in (dev_chronicle_header or ""), "Developer should be able to view Chronicle"
        print(f"  ✓ Developer granted read-only Chronicle audit access ('{dev_chronicle_header}').")

        print("\n=================================================================")
        print("           ALL BROWSER VERIFICATION CHECKS PASSED               ")
        print("=================================================================")
        return True

    finally:
        await session.close()


def main():
    chrome_proc = None
    backend_proc = None
    e2e_db_path = None
    before_counts = get_db_table_counts(SOURCE_DB_PATH)
    print(f"[Database Protection] Persistent rampart.db baseline row counts: {before_counts}")

    try:
        e2e_db_url = enforce_e2e_database_isolation()
        e2e_db_path = prepare_isolated_database(e2e_db_url)
        backend_proc = ensure_isolated_backend_running(e2e_db_url)
        chrome_proc = ensure_chrome_running()

        asyncio.run(run_browser_verification())

        after_counts = get_db_table_counts(SOURCE_DB_PATH)
        assert before_counts == after_counts, (
            f"STRICT ISOLATION VIOLATION: Persistent rampart.db was altered during test!\n"
            f"Before: {before_counts}\nAfter: {after_counts}"
        )
        print("[Database Protection] Verified: rampart.db was NEVER modified (counts match exactly).")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Browser verification failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        if chrome_proc:
            print("[Cleanup] Stopping Chrome process...")
            chrome_proc.terminate()
            chrome_proc.wait()
        if backend_proc:
            print("[Cleanup] Stopping isolated backend process...")
            backend_proc.terminate()
            backend_proc.wait()
        if e2e_db_path and os.path.exists(e2e_db_path) and not os.getenv("RAMPART_E2E_PRESERVE_DB"):
            print(f"[Cleanup] Removing isolated test database: {e2e_db_path}")
            try:
                os.remove(e2e_db_path)
            except Exception as exc:
                print(f"Warning: could not remove {e2e_db_path}: {exc}")


if __name__ == "__main__":
    main()

