from enum import Enum
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any
import hashlib
import json
import datetime

class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"

class Category(str, Enum):
    DEAD_CODE = "dead_code"
    COVERAGE_GAP = "coverage_gap"
    ENDPOINT_FAILURE = "endpoint_failure"
    IMPORT_FAILURE = "import_failure"
    TEST_FAILURE = "test_failure"
    STARTUP_FAILURE = "startup_failure"
    CONFIG_ERROR = "config_error"

@dataclass
class MechanicalFinding:
    file: str
    line: int
    severity: Severity
    category: Category
    description: str
    tool: str
    tool_version: Optional[str] = None
    concern_id: Optional[str] = None
    evidence: Optional[Dict[str, Any]] = None
    source_layer: str = "layer_0"

    def __post_init__(self):
        if self.concern_id is None:
            self.generate_concern_id()

    def generate_concern_id(self) -> str:
        # Req 12.1, 12.4, 12.5
        # content for hash: file:line:category
        # format: {tool}_{category}_{hash}
        content = f"{self.file}:{self.line}:{self.category.value}"
        hash_val = hashlib.sha256(content.encode()).hexdigest()[:8]
        self.concern_id = f"{self.tool}_{self.category.value}_{hash_val}"
        return self.concern_id

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if isinstance(self.severity, Enum):
            data['severity'] = self.severity.value
        if isinstance(self.category, Enum):
            data['category'] = self.category.value
        return data

@dataclass
class ReportHeader:
    tool_versions: Dict[str, str]
    python_version: str
    timestamp: str
    project_path: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class MechanicalReport:
    header: ReportHeader
    findings: List[MechanicalFinding] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "header": self.header.to_dict(),
            "findings": [f.to_dict() for f in self.findings]
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)

class RatingBand(str, Enum):
    EXCELLENT = "Excellent" # 90-100
    GOOD = "Good" # 75-89
    FAIR = "Fair" # 60-74
    POOR = "Poor" # 40-59
    CRITICAL = "Critical" # 0-39

@dataclass
class AuditLogEntry:
    date: str
    version: str
    health_score: int
    critical: int
    major: int
    minor: int
    contested: int
    design_review: int
    layer0_stop: bool
    dialogue_tokens: int
    total_api_cost_usd: float
    tool_versions: Dict[str, str]
    health_rating: RatingBand

    @staticmethod
    def calculate_health_score(critical: int, major: int, minor: int) -> int:
        # Req 15.1, 15.2, 15.3, 15.4, 15.5
        score = 100 - (20 * critical) - (5 * major) - (1 * minor)
        return max(0, score)

    @staticmethod
    def get_rating_band(score: int) -> RatingBand:
        # Req 15.6
        if score >= 90:
            return RatingBand.EXCELLENT
        elif score >= 75:
            return RatingBand.GOOD
        elif score >= 60:
            return RatingBand.FAIR
        elif score >= 40:
            return RatingBand.POOR
        else:
            return RatingBand.CRITICAL

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if isinstance(self.health_rating, Enum):
            data['health_rating'] = self.health_rating.value
        return data

@dataclass
class ProjectManifest:
    purpose: str
    status: str
    entry_points: List[str]
    commands: Dict[str, str]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class AuditConfig:
    start_cmd: Optional[str] = None
    healthcheck_url: Optional[str] = None
    seed_cmd: Optional[str] = None
    env_vars: Dict[str, str] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
