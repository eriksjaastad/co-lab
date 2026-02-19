import pytest
from multi_cli_audit.models import MechanicalFinding, Severity, Category, AuditLogEntry, RatingBand
import json

class TestMechanicalFinding:
    def test_concern_id_deterministic(self):
        f1 = MechanicalFinding(file="src/main.py", line=10, severity=Severity.ERROR, category=Category.DEAD_CODE, description="Unused function", tool="vulture")
        f2 = MechanicalFinding(file="src/main.py", line=10, severity=Severity.ERROR, category=Category.DEAD_CODE, description="Unused function", tool="vulture")
        assert f1.concern_id is not None
        assert f1.concern_id == f2.concern_id
        
        f3 = MechanicalFinding(file="src/other.py", line=10, severity=Severity.ERROR, category=Category.DEAD_CODE, description="Unused function", tool="vulture")
        assert f1.concern_id != f3.concern_id

    def test_concern_id_format(self):
        f = MechanicalFinding(file="src/main.py", line=10, severity=Severity.ERROR, category=Category.DEAD_CODE, description="Unused function", tool="vulture")
        # {tool}_{category}_{hash}
        parts = f.concern_id.split('_')
        assert f.concern_id.startswith("vulture_dead_code_")
        assert len(parts) >= 3

    def test_serialization(self):
        f = MechanicalFinding(file="src/main.py", line=10, severity=Severity.ERROR, category=Category.DEAD_CODE, description="Unused function", tool="vulture")
        d = f.to_dict()
        assert d["severity"] == "error"
        assert d["category"] == "dead_code"
        assert d["concern_id"] == f.concern_id
        # Verify JSON serializability
        json_str = json.dumps(d)
        assert json_str

class TestAuditLogEntry:
    def test_health_score_calculation(self):
        # 100 - 20*critical - 5*major - 1*minor
        assert AuditLogEntry.calculate_health_score(0, 0, 0) == 100
        assert AuditLogEntry.calculate_health_score(1, 0, 0) == 80
        assert AuditLogEntry.calculate_health_score(0, 1, 0) == 95
        assert AuditLogEntry.calculate_health_score(0, 0, 1) == 99
        assert AuditLogEntry.calculate_health_score(5, 0, 0) == 0 # 100 - 100 = 0
        assert AuditLogEntry.calculate_health_score(6, 0, 0) == 0 # Floor at 0
        
        # Mixed
        # 100 - 20*1 - 5*2 - 1*5 = 100 - 20 - 10 - 5 = 65
        assert AuditLogEntry.calculate_health_score(1, 2, 5) == 65

    def test_rating_bands(self):
        assert AuditLogEntry.get_rating_band(100) == RatingBand.EXCELLENT
        assert AuditLogEntry.get_rating_band(90) == RatingBand.EXCELLENT
        assert AuditLogEntry.get_rating_band(89) == RatingBand.GOOD
        assert AuditLogEntry.get_rating_band(75) == RatingBand.GOOD
        assert AuditLogEntry.get_rating_band(74) == RatingBand.FAIR
        assert AuditLogEntry.get_rating_band(60) == RatingBand.FAIR
        assert AuditLogEntry.get_rating_band(59) == RatingBand.POOR
        assert AuditLogEntry.get_rating_band(40) == RatingBand.POOR
        assert AuditLogEntry.get_rating_band(39) == RatingBand.CRITICAL
        assert AuditLogEntry.get_rating_band(0) == RatingBand.CRITICAL
