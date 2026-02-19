import pytest
from multi_cli_audit.checks.import_check import ImportCheck
from multi_cli_audit.models import ProjectManifest, Severity, Category

class TestImportCheck:
    def test_valid_module(self, tmp_path):
        d = tmp_path / "project"
        d.mkdir()
        (d / "valid.py").write_text("x = 1\n", encoding='utf-8')

        manifest = ProjectManifest(purpose="", status="", entry_points=["valid.py"], commands={})
        check = ImportCheck()
        findings = check.run(str(d), manifest)

        # "valid" should be importable from within the project dir
        # (subprocess runs python -c "import valid" with cwd=project_path)
        import_failures = [f for f in findings if f.category == Category.IMPORT_FAILURE]
        assert len(import_failures) == 0

    def test_invalid_module(self, tmp_path):
        d = tmp_path / "project"
        d.mkdir()

        manifest = ProjectManifest(
            purpose="", status="",
            entry_points=["nonexistent_module_xyz_12345.py"],
            commands={}
        )
        check = ImportCheck()
        findings = check.run(str(d), manifest)

        assert len(findings) == 1
        f = findings[0]
        assert f.category == Category.IMPORT_FAILURE
        assert f.severity == Severity.ERROR
        assert "nonexistent_module_xyz_12345" in f.description

    def test_no_entry_points(self, tmp_path):
        d = tmp_path / "project"
        d.mkdir()

        manifest = ProjectManifest(purpose="", status="", entry_points=[], commands={})
        check = ImportCheck()
        findings = check.run(str(d), manifest)

        assert len(findings) == 0
