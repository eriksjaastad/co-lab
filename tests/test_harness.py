import pytest
import os
import json
from multi_cli_audit.harness import HarnessConfigParser
from multi_cli_audit.models import AuditConfig

class TestHarnessConfigParser:
    def test_audit_config_json(self, tmp_path):
        d = tmp_path / "project_json"
        d.mkdir()
        config = {
            "start_cmd": "python app.py",
            "healthcheck_url": "http://localhost:9000",
            "env_vars": {"FOO": "BAR"}
        }
        (d / ".audit-config.json").write_text(json.dumps(config), encoding='utf-8')
        
        parser = HarnessConfigParser()
        c = parser.parse(str(d))
        
        assert c.start_cmd == "python app.py"
        assert c.healthcheck_url == "http://localhost:9000"
        assert c.env_vars["FOO"] == "BAR"

    def test_pyproject_toml(self, tmp_path):
        d = tmp_path / "project_toml"
        d.mkdir()
        content = """
[tool.audit]
start_cmd = "uvicorn main:app"
healthcheck_url = "http://localhost:8000/health"
env_vars = { DEBUG = "true" }
"""
        (d / "pyproject.toml").write_text(content, encoding='utf-8')
        
        parser = HarnessConfigParser()
        c = parser.parse(str(d))
        
        assert c.start_cmd == "uvicorn main:app"
        assert c.healthcheck_url == "http://localhost:8000/health"
        assert c.env_vars["DEBUG"] == "true"

    def test_fallback_detection(self, tmp_path):
        d = tmp_path / "project_fallback"
        d.mkdir()
        (d / "src").mkdir()
        (d / "src" / "main.py").write_text("# main app", encoding='utf-8')
        # Simulate fastapi dependency
        (d / "pyproject.toml").write_text('''[project]
dependencies = ["fastapi"]''', encoding='utf-8')
        
        parser = HarnessConfigParser()
        c = parser.parse(str(d))
        
        assert c.start_cmd is not None
        assert "uvicorn src.main:app" in c.start_cmd
        assert "8000" in c.start_cmd
