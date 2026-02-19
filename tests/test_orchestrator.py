import pytest
import os
import json
from multi_cli_audit.run_audit import AuditOrchestrator
from multi_cli_audit.models import Severity, Category

class TestAuditOrchestrator:
    def test_run_audit(self, tmp_path):
        d = tmp_path / "project"
        d.mkdir()
        (d / "src").mkdir()
        # Use unused import for high confidence dead code
        (d / "src" / "main.py").write_text("""import os
def foo(): pass
""", encoding='utf-8')
        (d / "README.md").write_text("""# Purpose
Test project""", encoding='utf-8')
        
        orchestrator = AuditOrchestrator()
        report = orchestrator.run(str(d))
        
        assert len(report.findings) > 0
        categories = [f.category for f in report.findings]
        
        # DeadCodeCheck should find unused import
        assert Category.DEAD_CODE in categories
        
        # CoverageCheck runs pytest. Might produce TEST_FAILURE if no tests collected (warning)
        # Or COVERAGE_GAP if tests collected.
        # Since no tests, probably TEST_FAILURE (warning) or COVERAGE_GAP if it treats 0 tests as 0% coverage?
        # My CoverageCheck implementation:
        # If exit code 5 (no tests), returns TEST_FAILURE (Warning).
        # So check for either COVERAGE_GAP or TEST_FAILURE.
        assert (Category.COVERAGE_GAP in categories or Category.TEST_FAILURE in categories)
        
        # Endpoint check:
        # Fallback detects src/main.py -> python -m src.main
        # App exits immediately -> STARTUP_FAILURE
        # Or if fallback fails -> CONFIG_ERROR
        assert (Category.STARTUP_FAILURE in categories or Category.CONFIG_ERROR in categories)

    def test_stop_condition(self, tmp_path):
        d = tmp_path / "broken"
        d.mkdir()
        # Create broken python file that fails import
        (d / "test_broken.py").write_text("""import broken_package_123
""", encoding='utf-8')
        
        orchestrator = AuditOrchestrator()
        report = orchestrator.run(str(d))
        
        test_failures = [f for f in report.findings if f.category == Category.TEST_FAILURE]
        assert len(test_failures) > 0
        
        # Stop condition should trigger on TEST_FAILURE ERROR
        # Verify EndpointCheck didn't run (because of stop condition)
        # EndpointCheck would produce CONFIG_ERROR/STARTUP_FAILURE if it ran
        # If stopped, we see only test failures (and maybe dead code).
        
        config_errors = [f for f in report.findings if f.category in [Category.CONFIG_ERROR, Category.STARTUP_FAILURE]]
        assert len(config_errors) == 0
