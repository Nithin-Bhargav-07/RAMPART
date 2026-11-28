# RAMPART End-to-End Demo Checkout Service

This directory contains an isolated demo checkout service designed for real end-to-end operational acceptance testing of the RAMPART safety pipeline.

---

## 1. Provenance Architecture

- **Runtime:** Independent FastAPI service running on port 8001 on the Mac host.
- **Instrumentation:** Uses the real RAMPART SDK (`RampartMiddleware` and `RampartMetrics`) with an isolated `CollectorRegistry`.
- **Feature Flagging:** Evaluates real Flagsmith feature `rampart_e2e_checkout_banner` via `rampart.wrapper.evaluate`.
- **Strict Provenance Guarantees:**
  - Variant assignments are derived **exclusively** from genuine Flagsmith SDK evaluations.
  - Zero query-parameter overrides (the `/checkout` endpoint accepts NO variant parameter).
  - Zero identity-name heuristics or hash-based assignments.
  - Zero forced `enabled=True` overrides.
  - If Flagsmith returns `enabled=False` or `variant=None`, RAMPART records `state="disabled"` or `state="not_reported"`; **never** `control` or `treatment`.

---

## 2. File Manifest

| File | Purpose |
|---|---|
| [`config.py`](file:///Users/gadda/Downloads/RAMPART/examples/demo_checkout/config.py) | Configuration constants, feature allowlists, and Flagsmith credentials resolver. |
| [`flagsmith_client.py`](file:///Users/gadda/Downloads/RAMPART/examples/demo_checkout/flagsmith_client.py) | Compliant Flagsmith SDK client adapter. Directly delegates identity evaluations to the official Flagsmith SDK client. |
| [`service.py`](file:///Users/gadda/Downloads/RAMPART/examples/demo_checkout/service.py) | FastAPI service with `/checkout`, `/metrics`, and `/` endpoints. Caller cannot choose variants. |
| [`generate_traffic.py`](file:///Users/gadda/Downloads/RAMPART/examples/demo_checkout/generate_traffic.py) | CLI traffic generator to send requests with distinct identities and observe genuine Flagsmith evaluations. |
| [`tests/test_demo_checkout.py`](file:///Users/gadda/Downloads/RAMPART/tests/test_demo_checkout.py) | Automated test suite verifying genuine provenance, disabled-state rejection, and metrics attribution. |

---

## 3. How to Run the Demo Service

Run the service with a single command:
```bash
python3 -m examples.demo_checkout.service --host 0.0.0.0 --port 8001
```

Verify service status:
```bash
curl -s http://localhost:8001/
```

---

## 4. Endpoints & Request Examples

### 1. Checkout Request
```bash
curl -s "http://localhost:8001/checkout?identity=user_001"
```

Response when multivariate feature is enabled in Flagsmith:
```json
{
  "status": "success",
  "message": "Order processed successfully",
  "feature": "rampart_e2e_checkout_banner",
  "variant": "control",
  "state": "assigned",
  "enabled": true,
  "order_id": "ord_user_001",
  "cart_total": 49.99
}
```

Response when feature is disabled in Flagsmith:
```json
{
  "status": "success",
  "message": "Order processed successfully",
  "feature": "rampart_e2e_checkout_banner",
  "variant": "disabled",
  "state": "disabled",
  "enabled": false,
  "order_id": "ord_user_001",
  "cart_total": 49.99
}
```

### 2. Simulated Error Request
```bash
curl -s "http://localhost:8001/checkout?identity=user_002&simulate_error=true"
```
Response (HTTP 500):
```json
{
  "detail": {
    "error": "simulated_checkout_failure",
    "feature": "rampart_e2e_checkout_banner",
    "variant": "treatment",
    "state": "assigned",
    "enabled": true,
    "identity": "user_002"
  }
}
```

---

## 5. Traffic Generation & Pre-Rollout Checks

Generate distinct identity traffic against the service:
```bash
python3 examples/demo_checkout/generate_traffic.py --url http://localhost:8001 --total 250
```

The script inspects the genuine variant returned by Flagsmith and reports whether the feature is disabled, unassigned, or meeting Guard thresholds.
