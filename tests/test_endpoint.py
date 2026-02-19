import pytest
import sys
import os
from multi_cli_audit.checks.endpoint import EndpointVerifyCheck
from multi_cli_audit.models import ProjectManifest, Severity, Category

class TestEndpointVerify:
    def test_startup_failure(self, tmp_path):
        d = tmp_path / "broken_app"
        d.mkdir()

        (d / ".audit-config.json").write_text('{"start_cmd": "exit 1"}', encoding='utf-8')

        manifest = ProjectManifest(purpose="", status="", entry_points=[], commands={})
        check = EndpointVerifyCheck()
        findings = check.run(str(d), manifest)

        assert len(findings) > 0
        f = findings[0]
        assert f.category == Category.STARTUP_FAILURE
        assert f.severity == Severity.ERROR

    def test_healthcheck_success(self, tmp_path):
        d = tmp_path / "ok_app"
        d.mkdir()

        script = """
from http.server import HTTPServer, BaseHTTPRequestHandler
import sys

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

if __name__ == "__main__":
    port = 9090
    server = HTTPServer(('localhost', port), Handler)
    print(f"Starting on {port}")
    sys.stdout.flush()
    server.serve_forever()
"""
        (d / "server.py").write_text(script, encoding='utf-8')

        import json
        cmd = f"{sys.executable} -u server.py"
        config_data = {
            "start_cmd": cmd,
            "healthcheck_url": "http://localhost:9090"
        }
        (d / ".audit-config.json").write_text(json.dumps(config_data), encoding='utf-8')

        manifest = ProjectManifest(purpose="", status="", entry_points=[], commands={})
        check = EndpointVerifyCheck()
        findings = check.run(str(d), manifest)

        # Should succeed healthcheck, then fail endpoint discovery
        assert len(findings) > 0
        f = findings[0]
        assert "Could not discover endpoints" in f.description
        assert f.severity == Severity.WARNING

    def test_safe_mode_skips_mutating(self, tmp_path):
        """Verify safe_mode filters out POST/PUT/DELETE and logs an INFO finding."""
        d = tmp_path / "safe_app"
        d.mkdir()

        # Server that returns 200 for all requests and serves a fake OpenAPI spec
        script = """
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
import sys

OPENAPI = {
    "openapi": "3.0.0",
    "paths": {
        "/items": {"get": {}, "post": {}, "delete": {}},
        "/health": {"get": {}}
    }
}

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/openapi.json":
            body = json.dumps(OPENAPI).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
    def log_message(self, fmt, *args):
        pass

if __name__ == "__main__":
    server = HTTPServer(('localhost', 9091), Handler)
    print("up", flush=True)
    server.serve_forever()
"""
        (d / "server.py").write_text(script, encoding='utf-8')
        config_data = {
            "start_cmd": f"{sys.executable} -u server.py",
            "healthcheck_url": "http://localhost:9091/health"
        }
        import json
        (d / ".audit-config.json").write_text(json.dumps(config_data), encoding='utf-8')

        manifest = ProjectManifest(purpose="", status="", entry_points=[], commands={})
        check = EndpointVerifyCheck()
        findings = check.run(str(d), manifest, safe_mode=True)

        # Should have an INFO finding about skipped methods
        info_findings = [f for f in findings if f.severity == Severity.INFO]
        assert len(info_findings) >= 1
        assert "skipped mutating methods" in info_findings[0].description
