import os
import datetime
from typing import Optional

class AuditLayoutManager:
    def __init__(self, project_path: str):
        self.project_path = project_path
        self.date_str = datetime.date.today().isoformat()
        self.audits_root = os.path.join(self.project_path, "audits")
        self.run_dir = os.path.join(self.audits_root, self.date_str)
        self.project_name = os.path.basename(os.path.abspath(project_path))

    def ensure_run_directory(self) -> str:
        os.makedirs(self.run_dir, exist_ok=True)
        return self.run_dir

    def get_mechanical_report_path(self) -> str:
        return os.path.join(self.run_dir, "audit_mechanical_report.json")

    def get_markdown_report_path(self) -> str:
        filename = f"audit_report_{self.project_name}_{self.date_str}.md"
        return os.path.join(self.run_dir, filename)

    def get_json_sidecar_path(self) -> str:
        filename = f"audit_report_{self.project_name}_{self.date_str}.json"
        return os.path.join(self.run_dir, filename)

    def get_audit_log_path(self) -> str:
        return os.path.join(self.audits_root, "AUDIT_LOG.jsonl")

    def get_write_attempts_log_path(self) -> str:
        return os.path.join(self.run_dir, "write_attempts.log")
