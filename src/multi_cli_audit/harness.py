import os
import json
import sys
from typing import Optional, Dict
from .models import AuditConfig

try:
    import tomllib
except ImportError:
    # Fallback for older python if ever run there, but requirement is 3.11+
    # If tomllib missing (e.g. 3.10), use tomli if installed, or fail.
    # Assuming 3.11+
    pass

class HarnessConfigParser:
    def parse(self, project_path: str) -> AuditConfig:
        config = AuditConfig()
        
        # 1. Check .audit-config.json
        json_path = os.path.join(project_path, ".audit-config.json")
        if os.path.exists(json_path):
            try:
                with open(json_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    config = self._update_config(config, data)
                    return config
            except json.JSONDecodeError:
                pass
        
        # 2. Check pyproject.toml [tool.audit]
        toml_path = os.path.join(project_path, "pyproject.toml")
        if os.path.exists(toml_path):
            try:
                with open(toml_path, 'rb') as f:
                    data = tomllib.load(f)
                    tool_audit = data.get("tool", {}).get("audit", {})
                    if tool_audit:
                        config = self._update_config(config, tool_audit)
                        return config
            except Exception:
                pass
        
        # 3. Fallback
        return self._detect_defaults(project_path)

    def _update_config(self, config: AuditConfig, data: Dict) -> AuditConfig:
        if "start_cmd" in data:
            config.start_cmd = data["start_cmd"]
        if "healthcheck_url" in data:
            config.healthcheck_url = data["healthcheck_url"]
        if "seed_cmd" in data:
            config.seed_cmd = data["seed_cmd"]
        if "env_vars" in data:
            config.env_vars.update(data["env_vars"])
        return config

    def _detect_defaults(self, project_path: str) -> AuditConfig:
        start_cmd = None
        healthcheck_url = "http://localhost:8000"
        
        has_fastapi = False
        has_flask = False
        
        toml_path = os.path.join(project_path, "pyproject.toml")
        if os.path.exists(toml_path):
            try:
                with open(toml_path, 'rb') as f:
                    data = tomllib.load(f)
                    # Check standard dependencies
                    deps = str(data.get("project", {}).get("dependencies", []))
                    if "fastapi" in deps: has_fastapi = True
                    if "flask" in deps: has_flask = True
                    
                    # Check poetry dependencies
                    poetry_deps = data.get("tool", {}).get("poetry", {}).get("dependencies", {})
                    if "fastapi" in poetry_deps: has_fastapi = True
                    if "flask" in poetry_deps: has_flask = True
            except Exception as e:
                print(f"DEBUG TOML ERROR: {e}")
                pass

        if has_fastapi:
            if os.path.exists(os.path.join(project_path, "src", "main.py")):
                start_cmd = f"{sys.executable} -m uvicorn src.main:app --host 0.0.0.0 --port 8000"
            elif os.path.exists(os.path.join(project_path, "main.py")):
                start_cmd = f"{sys.executable} -m uvicorn main:app --host 0.0.0.0 --port 8000"
            healthcheck_url = "http://localhost:8000/docs" # Good default for FastAPI
        elif has_flask:
            if os.path.exists(os.path.join(project_path, "app.py")):
                start_cmd = f"{sys.executable} -m flask run --host 0.0.0.0 --port 8000"
            
        if not start_cmd:
            if os.path.exists(os.path.join(project_path, "src", "main.py")):
                start_cmd = f"{sys.executable} -m src.main"
        
        return AuditConfig(
            start_cmd=start_cmd,
            healthcheck_url=healthcheck_url
        )
