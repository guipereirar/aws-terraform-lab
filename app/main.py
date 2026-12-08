"""Lightweight HTTP service exposing health, readiness, and Prometheus metrics."""

import json
import logging
import os
import signal
import threading
import time
from datetime import UTC, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


class MetricsRegistry:
    """Thread-safe in-memory Prometheus metrics collector."""

    def __init__(self, environment: str, version: str) -> None:
        self._lock = threading.Lock()
        self._started_monotonic = time.monotonic()
        self._environment = environment
        self._version = version
        self._request_counts: dict[tuple[str, str, int], int] = {}
        self._duration_sum = 0.0
        self._duration_count = 0

    def observe(self, method: str, path: str, status_code: int, duration_seconds: float) -> None:
        """Record an HTTP request count and duration."""
        key = (method, path, status_code)
        with self._lock:
            self._request_counts[key] = self._request_counts.get(key, 0) + 1
            self._duration_sum += max(duration_seconds, 0.0)
            self._duration_count += 1

    def uptime_seconds(self) -> float:
        """Return process uptime in seconds."""
        return time.monotonic() - self._started_monotonic

    def render_prometheus(self) -> str:
        """Render all collected metrics in Prometheus text exposition format 0.0.4."""
        uptime = self.uptime_seconds()
        with self._lock:
            counts_snapshot = sorted(self._request_counts.items())
            duration_sum = self._duration_sum
            duration_count = self._duration_count

        lines = [
            "# HELP cloud_app_up Indicates if the cloud observability service is running (1 = up).",
            "# TYPE cloud_app_up gauge",
            "cloud_app_up 1",
            "# HELP cloud_app_uptime_seconds Process uptime in seconds.",
            "# TYPE cloud_app_uptime_seconds gauge",
            f"cloud_app_uptime_seconds {uptime:.3f}",
            "# HELP cloud_app_info Build and runtime metadata for the service.",
            "# TYPE cloud_app_info gauge",
            (
                f'cloud_app_info{{environment="{self._escape_label(self._environment)}",'
                f'version="{self._escape_label(self._version)}"}} 1'
            ),
            "# HELP cloud_app_http_requests_total Total HTTP requests by method, path, and status.",
            "# TYPE cloud_app_http_requests_total counter",
        ]

        for (method, path, status_code), count in counts_snapshot:
            lines.append(
                f'cloud_app_http_requests_total{{method="{self._escape_label(method)}",'
                f'path="{self._escape_label(path)}",status="{status_code}"}} {count}'
            )

        lines.extend(
            [
                "# HELP cloud_app_http_request_duration_seconds Request handling duration.",
                "# TYPE cloud_app_http_request_duration_seconds summary",
                f"cloud_app_http_request_duration_seconds_sum {duration_sum:.6f}",
                f"cloud_app_http_request_duration_seconds_count {duration_count}",
            ]
        )
        return "\n".join(lines) + "\n"

    @staticmethod
    def _escape_label(value: str) -> str:
        """Escape characters reserved by the Prometheus exposition format."""
        return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


class AppState:
    """Runtime configuration shared across request handlers."""

    def __init__(self, service_name: str, environment: str, version: str) -> None:
        self.service_name = service_name
        self.environment = environment
        self.version = version
        self.started_at = datetime.now(UTC).isoformat()
        self.metrics = MetricsRegistry(environment=environment, version=version)


def make_handler(state: AppState) -> type[BaseHTTPRequestHandler]:
    """Create a request handler class bound to the provided application state."""

    class ObservabilityHandler(BaseHTTPRequestHandler):
        """HTTP handler serving health, readiness, and Prometheus metrics endpoints."""

        protocol_version = "HTTP/1.1"

        def do_GET(self) -> None:  # noqa: N802
            started = time.perf_counter()
            clean_path = self.path.split("?", 1)[0]
            status_code = HTTPStatus.OK

            if clean_path == "/health":
                payload: dict[str, Any] = {
                    "status": "healthy",
                    "service": state.service_name,
                    "environment": state.environment,
                    "version": state.version,
                    "started_at": state.started_at,
                    "uptime_seconds": round(state.metrics.uptime_seconds(), 3),
                }
                body = json.dumps(payload).encode("utf-8")
                content_type = "application/json; charset=utf-8"
            elif clean_path == "/ready":
                body = json.dumps({"status": "ready"}).encode("utf-8")
                content_type = "application/json; charset=utf-8"
            elif clean_path == "/metrics":
                body = state.metrics.render_prometheus().encode("utf-8")
                content_type = "text/plain; version=0.0.4; charset=utf-8"
            else:
                status_code = HTTPStatus.NOT_FOUND
                body = json.dumps({"error": "not_found", "path": clean_path}).encode("utf-8")
                content_type = "application/json; charset=utf-8"

            elapsed = time.perf_counter() - started
            state.metrics.observe("GET", clean_path, int(status_code), elapsed)
            self._send_response(int(status_code), content_type, body)

        def _send_response(self, status_code: int, content_type: str, body: bytes) -> None:
            self.send_response(status_code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            logger.info("%s - %s", self.client_address[0], format % args)

    return ObservabilityHandler


def create_server(
    host: str = "0.0.0.0",
    port: int = 8000,
    service_name: str | None = None,
    environment: str | None = None,
    version: str | None = None,
) -> tuple[ThreadingHTTPServer, AppState]:
    """Instantiate the HTTP server without starting the blocking loop."""
    state = AppState(
        service_name=service_name or os.getenv("APP_NAME", "aws-cloud-observability-app"),
        environment=environment or os.getenv("APP_ENV", "dev"),
        version=version or os.getenv("APP_VERSION", "1.0.0"),
    )
    server = ThreadingHTTPServer((host, port), make_handler(state))
    return server, state


def main() -> None:
    """Start the HTTP service and handle graceful shutdown signals."""
    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", "8000"))
    server, state = create_server(host=host, port=port)

    def _shutdown(signum: int, _frame: object) -> None:
        logger.info("Received signal %s; shutting down server.", signum)
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    logger.info(
        "Starting %s (env=%s, version=%s) on %s:%s",
        state.service_name,
        state.environment,
        state.version,
        host,
        port,
    )
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
