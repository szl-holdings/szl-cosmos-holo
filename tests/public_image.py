"""Executed inside the built public container with networking disabled."""
from pathlib import Path
from unittest.mock import patch

import app

assert Path("prepare.html").is_file()
assert not Path("operator_client.py").exists()
assert not Path("x402").exists()
assert "allow-scripts allow-downloads" in app.preparation_frame()
assert "allow-same-origin" not in app.preparation_frame()
config = str(app.demo.get_config_file())
for marker in ("Three", "Estate ledger", "Private request", "Download request"):
    assert marker.lower() in config.lower(), marker
assert "PAYMENT_CONTEXT" not in config
assert config.count("<iframe") >= 2
assert "<script" not in config

with patch("app.http.client.HTTPSConnection") as transport:
    conn = transport.return_value
    response = conn.getresponse.return_value
    response.status = 200
    response.read.return_value = b'{"data":[{"id":"SZLHOLDINGS/cosmos3-nano-vlm-forge-run2"}]}'
    assert "Cosmos listed" in app.probe_gateway()
    transport.assert_called_once_with("inference.a-11-oy.com", timeout=8)
    conn.request.assert_called_once_with("GET", "/v1/models", headers={"Accept": "application/json"})
    for raw in (b"{}", b"invalid", b"x" * 65537, b'{"data":[]}'):
        response.read.return_value = raw
        assert "unavailable" in app.probe_gateway()
    response.status = 302
    assert "unavailable" in app.probe_gateway()
print("Public packaging, visualization, local preparation and metadata checks passed.")
