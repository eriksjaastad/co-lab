import pytest
import os
import datetime
from multi_cli_audit.layout import AuditLayoutManager

class TestAuditLayoutManager:
    def test_paths(self, tmp_path):
        project_path = str(tmp_path / "my_project")
        os.mkdir(project_path)
        
        manager = AuditLayoutManager(project_path)
        date_str = datetime.date.today().isoformat()
        
        run_dir = manager.ensure_run_directory()
        assert os.path.exists(run_dir)
        assert date_str in run_dir
        
        mechanical_report = manager.get_mechanical_report_path()
        assert "audit_mechanical_report.json" in mechanical_report
        assert run_dir in mechanical_report
        
        md_report = manager.get_markdown_report_path()
        assert f"audit_report_my_project_{date_str}.md" in md_report
        
        audit_log = manager.get_audit_log_path()
        assert audit_log.endswith("audits/AUDIT_LOG.jsonl")
        # AUDIT_LOG.jsonl is NOT in run_dir
        assert run_dir not in audit_log
