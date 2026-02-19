import subprocess
import time
import os
import ast
import signal
import sys
import httpx
from urllib.parse import urlparse
from typing import List, Dict, Any, Tuple, Optional
from ..models import MechanicalFinding, Severity, Category, AuditConfig, ProjectManifest
from ..harness import HarnessConfigParser

SAFE_METHODS = {"GET", "HEAD"}

class EndpointVerifyCheck:
    def run(self, project_path: str, manifest: ProjectManifest, safe_mode: bool = True) -> List[MechanicalFinding]:
        parser = HarnessConfigParser()
        config = parser.parse(project_path)

        if not config.start_cmd:
            return [MechanicalFinding(
                file="audit-config",
                line=0,
                severity=Severity.ERROR,
                category=Category.CONFIG_ERROR,
                description="No start command found. Cannot verify endpoints.",
                tool="endpoint_verify"
            )]

        env = os.environ.copy()
        env.update(config.env_vars)

        # Run seed command
        if config.seed_cmd:
            try:
                subprocess.run(
                    config.seed_cmd,
                    shell=True,
                    cwd=project_path,
                    env=env,
                    check=True,
                    capture_output=True,
                    text=True
                )
            except subprocess.CalledProcessError as e:
                return [MechanicalFinding(
                    file="seed_cmd",
                    line=0,
                    severity=Severity.ERROR,
                    category=Category.STARTUP_FAILURE,
                    description=f"Seed command failed: {e.stderr}",
                    tool="endpoint_verify"
                )]

        # Start App
        process = subprocess.Popen(
            config.start_cmd,
            shell=True,
            cwd=project_path,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            preexec_fn=os.setsid
        )

        findings = []
        started = False
        health_url = config.healthcheck_url or "http://localhost:8000"
        parsed_url = urlparse(health_url)
        base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"

        try:
            # Poll Healthcheck
            start_time = time.time()
            timeout = 15 # Seconds

            while time.time() - start_time < timeout:
                try:
                    r = httpx.get(health_url, timeout=2)
                    if r.status_code < 500:
                        started = True
                        break
                except (httpx.RequestError, httpx.ConnectError):
                    time.sleep(1)

            if not started:
                stdout, stderr = self._kill_and_get_logs(process)
                return [MechanicalFinding(
                    file="start_cmd",
                    line=0,
                    severity=Severity.ERROR,
                    category=Category.STARTUP_FAILURE,
                    description=f"App failed to start within {timeout}s at {health_url}. Stderr: {stderr[-500:]}",
                    tool="endpoint_verify",
                    evidence={"stderr": stderr[-500:]}
                )]

            # Discover Endpoints via OpenAPI
            endpoints = self._discover_openapi(base_url)

            # Fallback: Flask route discovery
            if not endpoints:
                endpoints = self._discover_flask_routes(base_url, project_path)

            if not endpoints:
                findings.append(MechanicalFinding(
                    file="openapi.json",
                    line=0,
                    severity=Severity.WARNING,
                    category=Category.CONFIG_ERROR,
                    description="Could not discover endpoints via OpenAPI or Flask AST. Only healthcheck verified.",
                    tool="endpoint_verify"
                ))

            # Filter to safe methods if safe_mode
            skipped_methods = set()
            if safe_mode:
                safe_endpoints = []
                for method, path in endpoints:
                    if method in SAFE_METHODS:
                        safe_endpoints.append((method, path))
                    else:
                        skipped_methods.add(method)
                endpoints = safe_endpoints

                if skipped_methods:
                    findings.append(MechanicalFinding(
                        file="endpoint_verify",
                        line=0,
                        severity=Severity.INFO,
                        category=Category.CONFIG_ERROR,
                        description=f"Safe mode: skipped mutating methods {sorted(skipped_methods)}. Use safe_mode=False to test all.",
                        tool="endpoint_verify"
                    ))

            # Verify Endpoints
            total_endpoints = 0
            error_500_count = 0

            for method, path in endpoints:
                url = f"{base_url}{path}"
                try:
                    if method == "GET":
                        r = httpx.get(url, timeout=5)
                    elif method == "HEAD":
                        r = httpx.head(url, timeout=5)
                    elif method == "POST":
                        r = httpx.post(url, json={}, timeout=5)
                    elif method == "PUT":
                        r = httpx.put(url, json={}, timeout=5)
                    elif method == "DELETE":
                        r = httpx.delete(url, timeout=5)
                    else:
                        continue

                    total_endpoints += 1

                    if r.status_code >= 500:
                        error_500_count += 1
                        findings.append(MechanicalFinding(
                            file=path,
                            line=0,
                            severity=Severity.ERROR,
                            category=Category.ENDPOINT_FAILURE,
                            description=f"Endpoint {method} {path} returned {r.status_code}",
                            tool="endpoint_verify",
                            evidence={"status_code": r.status_code, "response": r.text[:200]}
                        ))
                except httpx.RequestError as e:
                    total_endpoints += 1
                    findings.append(MechanicalFinding(
                        file=path,
                        line=0,
                        severity=Severity.WARNING,
                        category=Category.ENDPOINT_FAILURE,
                        description=f"Endpoint {method} {path} failed: {e}",
                        tool="endpoint_verify"
                    ))

            # "All endpoints 500" aggregate detection
            if total_endpoints > 0 and error_500_count == total_endpoints:
                findings.append(MechanicalFinding(
                    file="endpoint_verify",
                    line=0,
                    severity=Severity.ERROR,
                    category=Category.STARTUP_FAILURE,
                    description=f"All {total_endpoints} discovered endpoints returned 500. Application may be broken.",
                    tool="endpoint_verify",
                    evidence={"total": total_endpoints, "all_500": True}
                ))

        finally:
             self._kill_and_get_logs(process)

        return findings

    def _discover_openapi(self, base_url: str) -> List[Tuple[str, str]]:
        endpoints = []
        try:
            openapi_url = f"{base_url}/openapi.json"
            r = httpx.get(openapi_url, timeout=5)
            if r.status_code == 200:
                schema = r.json()
                paths = schema.get("paths", {})
                for path, methods in paths.items():
                    for method in methods:
                        endpoints.append((method.upper(), path))
        except Exception:
            pass
        return endpoints

    def _discover_flask_routes(self, base_url: str, project_path: str) -> List[Tuple[str, str]]:
        """Attempt Flask route discovery via Server header + AST parsing."""
        try:
            r = httpx.get(f"{base_url}/", timeout=5)
            server = r.headers.get("Server", "")
            if "Werkzeug" not in server and "Flask" not in server:
                return []
        except Exception:
            return []

        # Flask detected — parse source for @app.route() / @blueprint.route() decorators
        endpoints = []
        for root, dirs, files in os.walk(project_path):
            # Skip venv/hidden dirs
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ('venv', '.venv', '__pycache__', 'node_modules')]
            for fname in files:
                if not fname.endswith('.py'):
                    continue
                fpath = os.path.join(root, fname)
                try:
                    with open(fpath, 'r', encoding='utf-8') as f:
                        source = f.read()
                    tree = ast.parse(source, filename=fpath)
                    for node in ast.walk(tree):
                        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            continue
                        for dec in node.decorator_list:
                            route_info = self._extract_route_from_decorator(dec)
                            if route_info:
                                methods, path = route_info
                                for m in methods:
                                    endpoints.append((m, path))
                except Exception:
                    continue

        return endpoints

    def _extract_route_from_decorator(self, dec) -> Optional[Tuple[List[str], str]]:
        """Extract (methods, path) from a @app.route('/path') or @bp.route('/path', methods=[...]) decorator."""
        if not isinstance(dec, ast.Call):
            return None

        # Match *.route(...)
        func = dec.func
        if isinstance(func, ast.Attribute) and func.attr == "route":
            if not dec.args:
                return None
            path_arg = dec.args[0]
            if not isinstance(path_arg, ast.Constant) or not isinstance(path_arg.value, str):
                return None
            path = path_arg.value

            # Extract methods from keyword arg
            methods = ["GET"]
            for kw in dec.keywords:
                if kw.arg == "methods" and isinstance(kw.value, ast.List):
                    methods = []
                    for elt in kw.value.elts:
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                            methods.append(elt.value.upper())
            return methods, path

        return None

    def _kill_and_get_logs(self, process):
        if process.poll() is None:
            try:
                os.killpg(os.getpgid(process.pid), signal.SIGTERM)
            except (ProcessLookupError, OSError):
                pass
            try:
                stdout, stderr = process.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                except (ProcessLookupError, OSError):
                    pass
                stdout, stderr = process.communicate()
        else:
            stdout, stderr = process.communicate()

        return stdout.decode(errors='replace'), stderr.decode(errors='replace')
