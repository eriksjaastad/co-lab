import pytest
from multi_cli_audit.manifest import ManifestParser
from multi_cli_audit.models import ProjectManifest
import os

class TestManifestParser:
    def test_parse_with_anchors(self, tmp_path):
        content = """
# Project
Ignored content.

<!-- MANIFEST:AUTO:START -->
# Purpose
To serve man.

# Status
Serving.

# Entry Points
- main.py
- worker.py

# Commands
- start: python main.py
<!-- MANIFEST:AUTO:END -->

ignored footer.
"""
        d = tmp_path / "project"
        d.mkdir()
        p = d / "README.md"
        p.write_text(content, encoding='utf-8')
        
        parser = ManifestParser()
        m = parser.parse(str(d))
        
        assert "To serve man." in m.purpose
        assert "Serving." in m.status
        assert "main.py" in m.entry_points
        assert "worker.py" in m.entry_points
        assert m.commands["start"] == "python main.py"

    def test_parse_fallback(self, tmp_path):
        content = """
# My Project

# Purpose
Fallback purpose.

# Status
Unknown.
"""
        d = tmp_path / "project_fallback"
        d.mkdir()
        p = d / "README.md"
        p.write_text(content, encoding='utf-8')
        
        parser = ManifestParser()
        m = parser.parse(str(d))
        
        assert "Fallback purpose." in m.purpose
        assert "Unknown." in m.status

    def test_missing_readme(self, tmp_path):
        d = tmp_path / "empty"
        d.mkdir()
        parser = ManifestParser()
        m = parser.parse(str(d))
        assert m.purpose == ""
        assert m.entry_points == []
