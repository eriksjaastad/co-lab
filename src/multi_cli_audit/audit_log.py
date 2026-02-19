import os
import json
from typing import List, Optional
from .models import AuditLogEntry, RatingBand

class AuditLogManager:
    LOG_FILENAME = "AUDIT_LOG.jsonl"

    def get_log_path(self, project_path: str) -> str:
        return os.path.join(project_path, "audits", self.LOG_FILENAME)

    def append_audit_log(self, project_path: str, entry: AuditLogEntry):
        log_path = self.get_log_path(project_path)
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry.to_dict()) + chr(10))

    def get_audit_trends(self, project_path: str) -> List[AuditLogEntry]:
        log_path = self.get_log_path(project_path)
        if not os.path.exists(log_path):
            return []
            
        entries = []
        with open(log_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        data = json.loads(line)
                        if "health_rating" in data:
                            try:
                                data["health_rating"] = RatingBand(data["health_rating"])
                            except ValueError:
                                pass
                        
                        entries.append(AuditLogEntry(**data))
                    except (json.JSONDecodeError, TypeError):
                        pass
        return entries
