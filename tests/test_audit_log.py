import pytest
import os
from multi_cli_audit.audit_log import AuditLogManager
from multi_cli_audit.models import AuditLogEntry, RatingBand

class TestAuditLogManager:
    def test_append_and_read(self, tmp_path):
        d = tmp_path / "project"
        d.mkdir()
        
        manager = AuditLogManager()
        entry = AuditLogEntry(
            date="2024-01-01T00:00:00",
            version="1.0",
            health_score=80,
            critical=1,
            major=0,
            minor=0,
            contested=0,
            design_review=0,
            layer0_stop=False,
            dialogue_tokens=100,
            total_api_cost_usd=0.01,
            tool_versions={},
            health_rating=RatingBand.GOOD
        )
        
        manager.append_audit_log(str(d), entry)
        
        log_path = d / "audits" / "AUDIT_LOG.jsonl"
        assert log_path.exists()
        
        trends = manager.get_audit_trends(str(d))
        assert len(trends) == 1
        assert trends[0].health_score == 80
        assert trends[0].health_rating == RatingBand.GOOD

    def test_trends(self, tmp_path):
        d = tmp_path / "trends"
        d.mkdir()
        manager = AuditLogManager()
        
        e1 = AuditLogEntry(
            date="1", version="1", health_score=80, critical=0, major=0, minor=0, contested=0, design_review=0, 
            layer0_stop=False, dialogue_tokens=0, total_api_cost_usd=0, tool_versions={}, health_rating=RatingBand.GOOD
        )
        e2 = AuditLogEntry(
            date="2", version="1", health_score=90, critical=0, major=0, minor=0, contested=0, design_review=0, 
            layer0_stop=False, dialogue_tokens=0, total_api_cost_usd=0, tool_versions={}, health_rating=RatingBand.EXCELLENT
        )
        
        manager.append_audit_log(str(d), e1)
        manager.append_audit_log(str(d), e2)
        
        trends = manager.get_audit_trends(str(d))
        assert len(trends) == 2
        assert trends[0].health_score == 80
        assert trends[1].health_score == 90
