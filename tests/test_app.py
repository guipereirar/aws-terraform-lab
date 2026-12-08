"""Unit tests for the observability HTTP service endpoints and Prometheus metrics."""

import http.client
import json
import threading

from app.main import create_server


def _start_ephemeral_server():
    server, state = create_server(host="127.0.0.1", port=0, environment="test", version="1.2.3")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, state, server.server_address[1]


def _get(port: int, path: str) -> tuple[int, str, str]:
    """Perform a direct HTTP GET request bypassing environment proxy variables."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        body = resp.read().decode("utf-8")
        return resp.status, resp.getheader("Content-Type", ""), body
    finally:
        conn.close()


def test_health_and_ready_endpoints() -> None:
    """Health and readiness endpoints should return 200 JSON payloads."""
    server, _state, port = _start_ephemeral_server()
    try:
        status, _ct, body = _get(port, "/health")
        assert status == 200
        data = json.loads(body)
        assert data["status"] == "healthy"
        assert data["environment"] == "test"
        assert data["version"] == "1.2.3"

        status, _ct, body = _get(port, "/ready")
        assert status == 200
        ready = json.loads(body)
        assert ready["status"] == "ready"
    finally:
        server.shutdown()
        server.server_close()


def test_metrics_endpoint_records_requests_and_404() -> None:
    """Prometheus metrics endpoint should expose gauges and increment request counters."""
    server, _state, port = _start_ephemeral_server()
    try:
        status, _ct, _body = _get(port, "/health")
        assert status == 200

        status, _ct, _body = _get(port, "/does-not-exist")
        assert status == 404

        status, content_type, metrics_body = _get(port, "/metrics")
        assert status == 200
        assert "text/plain" in content_type

        assert "# TYPE cloud_app_up gauge" in metrics_body
        assert "cloud_app_up 1" in metrics_body
        assert 'cloud_app_info{environment="test",version="1.2.3"} 1' in metrics_body
        assert (
            'cloud_app_http_requests_total{method="GET",path="/health",status="200"} 1'
            in metrics_body
        )
        assert (
            'cloud_app_http_requests_total{method="GET",path="/does-not-exist",status="404"} 1'
            in metrics_body
        )
        assert "cloud_app_http_request_duration_seconds_count 2" in metrics_body
    finally:
        server.shutdown()
        server.server_close()
