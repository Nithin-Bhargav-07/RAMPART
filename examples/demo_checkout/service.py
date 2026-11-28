"""RAMPART E2E Demo Checkout Service.

Isolated FastAPI checkout service running on port 8001.
Instrumented with RampartMetrics and RampartMiddleware, exposing:
- GET /checkout
- GET /metrics
- GET /
"""

from __future__ import annotations

import argparse
import logging

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from prometheus_client import CollectorRegistry

from rampart.metrics import (
    CONTENT_TYPE_LATEST,
    RampartMetrics,
    RampartMetricsConfig,
    generate_latest,
)
from rampart.middleware import RampartMiddleware
from rampart.wrapper import evaluate

from examples.demo_checkout.config import (
    ALLOWED_VARIANTS,
    DEFAULT_HOST,
    DEFAULT_PORT,
    FEATURE_NAME,
)
from examples.demo_checkout.flagsmith_client import DemoFlagsmithClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("demo_checkout.service")


def create_app(flagsmith_client: DemoFlagsmithClient | None = None) -> tuple[FastAPI, RampartMetrics]:
    """Factory to create configured FastAPI app and RampartMetrics instance."""
    metrics_config = RampartMetricsConfig(
        allowed_features=frozenset({FEATURE_NAME}),
        allowed_variants=ALLOWED_VARIANTS,
    )
    registry = CollectorRegistry()
    metrics = RampartMetrics(metrics_config, registry=registry)

    fs_client = flagsmith_client or DemoFlagsmithClient()

    app = FastAPI(
        title="RAMPART E2E Demo Checkout Service",
        description="Checkout service instrumented with RAMPART SDK and metrics exposition.",
        version="1.0.0",
    )
    app.add_middleware(RampartMiddleware, metrics=metrics)

    @app.get("/")
    def index():
        return {
            "service": "rampart-demo-checkout",
            "status": "healthy",
            "feature": FEATURE_NAME,
            "allowed_variants": sorted(list(ALLOWED_VARIANTS)),
            "flagsmith_live": fs_client.is_live,
        }

    @app.get("/checkout")
    def checkout(
        identity: str = Query(default="user_anon", description="Identity for feature evaluation"),
        simulate_error: bool = Query(default=False, description="Simulate HTTP 500 error"),
        status_code: int = Query(default=200, description="HTTP status code on success"),
    ):
        """Checkout endpoint instrumented with RAMPART feature evaluation.

        Variant assignments are derived strictly from genuine Flagsmith evaluations.
        Callers cannot force or override the variant.
        """
        # Evaluate feature using real RAMPART SDK with genuine Flagsmith client
        snapshot = evaluate(
            fs_client,
            feature_name=FEATURE_NAME,
            identity=identity,
            allowed_variants=ALLOWED_VARIANTS,
        )

        if simulate_error:
            # RampartMiddleware classifies status >= 400 as outcome="http_error",
            # associating it strictly with snapshot.variant_label
            raise HTTPException(
                status_code=500,
                detail={
                    "error": "simulated_checkout_failure",
                    "feature": snapshot.feature_name,
                    "variant": snapshot.variant_label,
                    "state": snapshot.state.value,
                    "enabled": snapshot.enabled,
                    "identity": identity,
                },
            )

        return JSONResponse(
            status_code=status_code,
            content={
                "status": "success",
                "message": "Order processed successfully",
                "feature": snapshot.feature_name,
                "variant": snapshot.variant_label,
                "state": snapshot.state.value,
                "enabled": snapshot.enabled,
                "order_id": f"ord_{identity}",
                "cart_total": 49.99,
            },
        )

    @app.get("/metrics")
    def get_metrics():
        """Expose Prometheus metrics in exposition format."""
        return Response(
            content=generate_latest(metrics.registry),
            media_type=CONTENT_TYPE_LATEST,
        )

    return app, metrics


# Default instance for CLI runner
app, default_metrics = create_app()


def run_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT):
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run RAMPART Demo Checkout Service")
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"Host to bind (default: {DEFAULT_HOST})")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Port to bind (default: {DEFAULT_PORT})")
    args = parser.parse_args()
    run_server(args.host, args.port)
