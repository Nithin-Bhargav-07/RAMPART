"""Traffic generation utility for RAMPART E2E Demo Checkout Service.

Generates HTTP requests against http://localhost:8001/checkout with distinct identities.
Reads genuine evaluation results returned from Flagsmith (control, treatment, disabled, not_reported).
Verifies whether Guard observation criteria are met:
- EvidencePolicy.min_control_samples = 100
- EvidencePolicy.min_treatment_samples = 100
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Dict


def send_request(url: str, params: Dict[str, str]) -> tuple[int, dict]:
    """Send a single GET request and return (status_code, body_dict)."""
    query_str = urllib.parse.urlencode(params)
    target = f"{url}?{query_str}"
    req = urllib.request.Request(target, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            status = response.status
            body = json.loads(response.read().decode("utf-8"))
            return status, body
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read().decode("utf-8"))
        except Exception:
            body = {"raw": str(exc)}
        return exc.code, body
    except Exception as exc:
        return 0, {"error": str(exc)}


def run_traffic(
    base_url: str = "http://localhost:8001",
    total_requests: int = 250,
    error_percentage: float = 0.0,
    delay_seconds: float = 0.01,
) -> dict:
    """Run traffic generation batch reading genuine Flagsmith evaluations."""
    checkout_url = f"{base_url.rstrip('/')}/checkout"
    print("=" * 65)
    print("RAMPART Genuine Telemetry Traffic Generator")
    print(f"Target:           {checkout_url}")
    print(f"Total requests:   {total_requests}")
    print(f"Error simulation: {error_percentage:.1f}%")
    print("=" * 65)

    stats = {
        "control_success": 0,
        "control_error": 0,
        "treatment_success": 0,
        "treatment_error": 0,
        "disabled": 0,
        "not_reported": 0,
        "unrecognised": 0,
        "failed_connections": 0,
    }

    start_time = time.perf_counter()

    print("\nSending requests with distinct identities...")
    for i in range(1, total_requests + 1):
        should_fail = (error_percentage > 0) and ((i % int(100 / error_percentage)) == 0 if error_percentage <= 100 else True)
        identity = f"user_{uuid.uuid4().hex[:12]}"
        params: dict[str, str] = {"identity": identity}
        if should_fail:
            params["simulate_error"] = "true"

        status, body = send_request(checkout_url, params)

        if status == 0:
            stats["failed_connections"] += 1
            continue

        # Extract genuine evaluated variant from payload
        data = body.get("detail", body) if status >= 400 else body
        variant = data.get("variant")
        state = data.get("state")

        if state == "disabled" or variant == "disabled":
            stats["disabled"] += 1
        elif state == "not_reported" or variant == "not_reported":
            stats["not_reported"] += 1
        elif variant == "control":
            if status < 400:
                stats["control_success"] += 1
            else:
                stats["control_error"] += 1
        elif variant == "treatment":
            if status < 400:
                stats["treatment_success"] += 1
            else:
                stats["treatment_error"] += 1
        else:
            stats["unrecognised"] += 1

        if i % 25 == 0 or i == total_requests:
            ctrl_cur = stats["control_success"] + stats["control_error"]
            treat_cur = stats["treatment_success"] + stats["treatment_error"]
            print(f"  Progress: {i}/{total_requests} requests sent (Observed: {ctrl_cur} control, {treat_cur} treatment, {stats['disabled']} disabled)...")

        if delay_seconds > 0:
            time.sleep(delay_seconds)

    duration = time.perf_counter() - start_time
    ctrl_total = stats["control_success"] + stats["control_error"]
    treat_total = stats["treatment_success"] + stats["treatment_error"]

    print("\n" + "=" * 65)
    print("Genuine Traffic Generation Summary")
    print("=" * 65)
    print(f"Elapsed time:             {duration:.2f} seconds")
    print(f"Genuine Control observed: {ctrl_total} ({stats['control_success']} success, {stats['control_error']} error)")
    print(f"Genuine Treatment observed:{treat_total} ({stats['treatment_success']} success, {stats['treatment_error']} error)")
    if stats["disabled"] > 0:
        print(f"Disabled observations:    {stats['disabled']}")
    if stats["not_reported"] > 0:
        print(f"Not-reported (standard):  {stats['not_reported']}")
    if stats["unrecognised"] > 0:
        print(f"Unrecognised variants:    {stats['unrecognised']}")
    if stats["failed_connections"] > 0:
        print(f"Connection failures:      {stats['failed_connections']}")
    print("-" * 65)

    if stats["disabled"] == total_requests:
        print("[WARNING] ALL requests evaluated as DISABLED.")
        print("          The feature flag is currently disabled in Flagsmith.")
        print("          Zero control/treatment metrics were emitted into Prometheus.")
        print("          Enable and configure multivariate options in Flagsmith to generate rollout evidence.")
    elif stats["not_reported"] == total_requests:
        print("[WARNING] ALL requests evaluated as NOT_REPORTED.")
        print("          The feature flag is currently a standard Boolean toggle without multivariate variants.")
        print("          Zero control/treatment metrics were emitted into Prometheus.")
    else:
        ctrl_pass = ctrl_total >= 100
        treat_pass = treat_total >= 100
        print(f"Control sample threshold (>= 100):   {'[PASS]' if ctrl_pass else '[FAIL]'}")
        print(f"Treatment sample threshold (>= 100): {'[PASS]' if treat_pass else '[FAIL]'}")
    print("=" * 65)
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate genuine traffic for RAMPART checkout service")
    parser.add_argument("--url", default="http://localhost:8001", help="Base URL of checkout service (default: http://localhost:8001)")
    parser.add_argument("--total", type=int, default=250, help="Total requests to send (default: 250)")
    parser.add_argument("--error-percent", type=float, default=0.0, help="Percentage of requests to simulate as HTTP 500 (default: 0.0)")
    parser.add_argument("--delay-ms", type=float, default=10.0, help="Delay between requests in ms (default: 10)")
    args = parser.parse_args()

    run_traffic(
        base_url=args.url,
        total_requests=args.total,
        error_percentage=args.error_percent,
        delay_seconds=args.delay_ms / 1000.0,
    )
