import pytest
import os
import sys
from multi_cli_audit.checks.dead_code import DeadCodeCheck
from multi_cli_audit.checks.coverage import CoverageCheck
from multi_cli_audit.models import ProjectManifest, Severity, Category

class TestDeadCodeCheck:
    def test_detection(self, tmp_path):
        d = tmp_path / "project"
        d.mkdir()
        (d / "unused.py").write_text("import os\n", encoding='utf-8')
        
        check = DeadCodeCheck()
        findings = check.run(str(d))
        
        assert len(findings) > 0
        f = findings[0]
        assert f.file == "unused.py"
        assert f.line == 1
        assert "unused import 'os'" in f.description
        assert f.category == Category.DEAD_CODE

    def test_whitelist_comment(self, tmp_path):
        d = tmp_path / "whitelisted"
        d.mkdir()
        content = """
def ignored(): # audit: whitelist
    pass
"""
        (d / "ignored.py").write_text(content, encoding='utf-8')
        
        check = DeadCodeCheck()
        findings = check.run(str(d))
        assert len(findings) == 0

    def test_whitelist_decorator(self, tmp_path):
        d = tmp_path / "decorated"
        d.mkdir()
        content = """
@audit_whitelist
def ignored():
    pass
"""
        (d / "decorated.py").write_text(content, encoding='utf-8')
        
        check = DeadCodeCheck()
        findings = check.run(str(d))
        assert len(findings) == 0

class TestCoverageCheck:
    def test_zero_coverage(self, tmp_path):
        d = tmp_path / "cov_project"
        d.mkdir()
        (d / "main.py").write_text("def foo(): return 1\n", encoding='utf-8')
        (d / "test_main.py").write_text("def test_nothing(): pass\n", encoding='utf-8')
        
        manifest = ProjectManifest(purpose="", status="", entry_points=["main.py"], commands={})
        check = CoverageCheck()
        findings = check.run(str(d), manifest)
        
        found = False
        for f in findings:
            if "main.py" in f.file and f.category == Category.COVERAGE_GAP:
                found = True
                assert f.severity == Severity.ERROR
                assert f.evidence["percent"] == 0
        assert found

    def test_import_error(self, tmp_path):
        d = tmp_path / "broken_project"
        d.mkdir()
        (d / "main.py").write_text("import non_existent_package_12345\n", encoding='utf-8')
        (d / "test_main.py").write_text("from main import foo\ndef test_foo(): pass\n", encoding='utf-8')
        
        manifest = ProjectManifest(purpose="", status="", entry_points=[], commands={})
        check = CoverageCheck()
        findings = check.run(str(d), manifest)
        
        assert len(findings) > 0
        f = findings[0]
        assert f.category == Category.TEST_FAILURE
        assert f.severity == Severity.ERROR
