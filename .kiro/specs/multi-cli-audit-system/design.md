# Design Document: Multi-CLI Project Audit System

## Overview

The Multi-CLI Project Audit System implements a token-efficient audit pipeline for Python projects using a layered architecture. The MVP (Phase 0, 1, 2) focuses on:

1. **Phase 0**: Validating PAL/clink for multi-CLI orchestration
2. **Phase 1**: Building a mechanical audit toolkit (3 core scripts)
3. **Phase 2**: Establishing a single-model baseline with Claude

The system follows a "token funnel" pattern where mechanical checks (zero cost) catch 40-50% of issues before any AI involvement, and each subsequent layer compresses information for the next.

**Key Design Principles:**
- Mechanical checks before AI analysis (cost optimization)
- Structured JSON output for machine parsing
- Reproducible results via pinned dependencies
- Python-only scope for MVP
- Stop early on critical failures

## Architecture

### System Layers (MVP Scope)

```
┌─────────────────────────────────────────────────────────┐
│ Layer 0: Mechanical Audit Toolkit (Python, no AI)      │
│ - dead_code_check.py (vulture)                          │
│ - coverage_gaps.py (pytest-cov)                         │
│ - endpoint_verify.py (httpx)                            │
│                                                          │
│ Output: audit_mechanical_report.json                    │
│ Cost: $0                                                 │
└─────────────────────────────────────────────────────────┘
                         ↓
              ┌──────────────────┐
              │ Stop Condition?  │
              │ (critical fails) │
              └──────────────────┘
                    ↓ NO
┌─────────────────────────────────────────────────────────┐
│ Phase 2: Single-Model Baseline (Claude CLI)            │
│ - Reads mechanical report + full codebase + manifest   │
│ - Produces architectural analysis                       │
│ - Generates consolidated audit report                   │
│                                                          │
│ Output: audit_report_[project]_[date].md               │
│ Cost: < $2 for 50-100 file project                     │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ Audit Log & Report Storage                              │
│ - audits/[date]/audit_report_[project]_[date].md       │
│ - audits/[date]/audit_report_[project]_[date].json     │
│ - audits/AUDIT_LOG.jsonl (append-only trend tracking)  │
└─────────────────────────────────────────────────────────┘
```

### Phase 0: PAL Validation Architecture

Phase 0 is a validation spike to prove PAL can support the workflow before building on it.

**Test Scenario:**
```
Gemini CLI (summarize file)
    ↓
Claude CLI (critique summary, send follow-up request)
    ↓
Gemini CLI (respond to follow-up)
    ↓
Codex CLI (fact-check one claim)
```

**Success Criteria:**
- Structured data passes between CLIs via clink
- Bidirectional handoffs work (Claude → Gemini → Claude)
- Read-only mode enforced
- Token budgets configurable per role

**Fallback Plan:**
If PAL cannot reliably support bidirectional handoffs, implement a custom Python orchestration script using a message queue file pattern:
- Each CLI writes output to `handoff_[from]_to_[to].json`
- Orchestrator reads output, formats next prompt, invokes next CLI
- Bidirectional requests handled via a `requests/` directory with numbered files

## Components and Interfaces

### 1. Mechanical Audit Scripts (Layer 0)

#### 1.1 dead_code_check.py

**Purpose:** Detect unused code using vulture static analysis.

**Interface:**
```python
def run_dead_code_check(project_path: str) -> dict:
    """
    Run vulture against project to find unused code.
    
    Args:
        project_path: Absolute path to project root
        
    Returns:
        {
            "tool": "vulture",
            "version": "2.12",
            "findings": [
                {
                    "file": "src/auth.py",
                    "line": 45,
                    "severity": "warning",
                    "category": "unused_function",
                    "description": "unused function 'validate_legacy_token'"
                }
            ]
        }
    """
```

**Implementation Notes:**
- Run vulture with `--min-confidence 80` to reduce false positives
- Exclude common patterns: `__init__.py` imports, test fixtures, CLI entry points
- Parse vulture output and convert to structured JSON
- Handle projects without vulture config gracefully

#### 1.2 coverage_gaps.py

**Purpose:** Identify untested code using pytest coverage analysis.

**Interface:**
```python
def run_coverage_check(project_path: str) -> dict:
    """
    Run pytest with coverage and identify gaps.
    
    Args:
        project_path: Absolute path to project root
        
    Returns:
        {
            "tool": "pytest-cov",
            "version": "5.0.0",
            "overall_coverage": 72.5,
            "findings": [
                {
                    "file": "src/middleware/session.py",
                    "line": null,
                    "severity": "warning",
                    "category": "zero_coverage",
                    "description": "0% coverage (0/45 lines covered)"
                },
                {
                    "file": "src/utils/helpers.py",
                    "function": "format_timestamp",
                    "line": 89,
                    "severity": "info",
                    "category": "uncovered_function",
                    "description": "function never executed in tests"
                }
            ]
        }
    """
```

**Implementation Notes:**
- Run `pytest --cov=. --cov-report=json --cov-report=term`
- Parse JSON coverage report to identify 0% coverage files
- Use term report to identify specific uncovered functions
- If pytest fails to run, report as critical finding and trigger stop condition

#### 1.3 endpoint_verify.py

**Purpose:** Verify API endpoints are functional (FastAPI/Flask projects).

**Interface:**
```python
def run_endpoint_verification(project_path: str) -> dict:
    """
    Discover and test all registered API endpoints.
    
    Args:
        project_path: Absolute path to project root
        
    Returns:
        {
            "tool": "endpoint_verify",
            "version": "1.0.0",
            "framework": "fastapi",
            "findings": [
                {
                    "file": "src/api/routes.py",
                    "line": 34,
                    "severity": "error",
                    "category": "endpoint_500",
                    "description": "GET /api/users/{id} returns 500 for valid input"
                },
                {
                    "file": "src/api/routes.py",
                    "line": 67,
                    "severity": "warning",
                    "category": "undocumented_endpoint",
                    "description": "POST /api/internal/reset not in OpenAPI spec"
                }
            ]
        }
    """
```

**Implementation Notes:**
- Detect framework (FastAPI via `app.routes`, Flask via `app.url_map`)
- For FastAPI: parse OpenAPI schema for expected endpoints
- Start app in test mode (test database, mock external services)
- Hit each endpoint with minimal valid input
- Report 500 errors, 404s for documented endpoints, undocumented endpoints
- If app fails to start, report as critical finding and trigger stop condition

#### 1.4 run_audit.py (Orchestrator)

**Purpose:** Execute all mechanical scripts and consolidate output.

**Interface:**
```python
def run_mechanical_audit(project_path: str) -> str:
    """
    Run all mechanical audit scripts and generate consolidated report.
    
    Args:
        project_path: Absolute path to project root
        
    Returns:
        Path to generated audit_mechanical_report.json
    """
```

**Report Structure:**
```json
{
  "header": {
    "project_path": "/Users/erik/projects/my-api",
    "timestamp": "2026-02-19T14:30:00Z",
    "python_version": "3.12.1",
    "tool_versions": {
      "vulture": "2.12",
      "pytest_cov": "5.0.0",
      "endpoint_verify": "1.0.0"
    }
  },
  "stop_condition_triggered": false,
  "critical_failures": [],
  "dead_code": { /* output from dead_code_check.py */ },
  "coverage_gaps": { /* output from coverage_gaps.py */ },
  "endpoint_verification": { /* output from endpoint_verify.py */ }
}
```

**Stop Condition Logic:**
```python
def check_stop_condition(results: dict) -> bool:
    """
    Determine if critical failures warrant stopping before AI analysis.
    
    Stop if:
    - pytest failed to run (coverage_gaps has critical error)
    - app failed to start (endpoint_verify has critical error)
    - all endpoints return 500
    - project fails to import
    """
    critical_failures = []
    
    if results["coverage_gaps"].get("pytest_failed"):
        critical_failures.append("Tests cannot run")
    
    if results["endpoint_verification"].get("app_failed_to_start"):
        critical_failures.append("Application cannot start")
    
    endpoint_findings = results["endpoint_verification"]["findings"]
    if all(f["category"] == "endpoint_500" for f in endpoint_findings):
        critical_failures.append("All endpoints return 500")
    
    return len(critical_failures) > 0, critical_failures
```

### 2. Phase 2 Single-Model Audit (Claude CLI)

**Purpose:** Establish baseline for quality and cost before multi-model complexity.

**Inputs:**
- `audit_mechanical_report.json` (from Layer 0)
- Full project source code
- Project manifest (from README.md)

**Process:**
1. Read mechanical report to understand what's already been checked
2. Read project manifest to understand stated purpose and entry points
3. Read source code to perform architectural analysis
4. Identify concerns beyond mechanical checks (design issues, edge cases, maintainability)
5. Generate consolidated audit report

**Output Format:**
```markdown
# Audit Report: [Project Name]

## Summary
- Project: my-api
- Date: 2026-02-19
- Overall Health: 72/100
- Critical Issues: 1
- Major Issues: 3
- Minor Issues: 5

## Mechanical Findings
[Summarized from Layer 0 report]

### Dead Code (3 findings)
- src/auth.py:45 - unused function 'validate_legacy_token'
- src/utils/helpers.py:120 - unused import 'datetime'
- src/models/user.py:89 - unused variable 'DEFAULT_ROLE'

### Coverage Gaps (2 findings)
- src/middleware/session.py - 0% coverage (0/45 lines)
- src/utils/helpers.py:format_timestamp - function never tested

### Endpoint Issues (1 finding)
- GET /api/users/{id} returns 500 for valid input

## Architectural Concerns
[Claude's analysis of design issues, edge cases, maintainability]

### Concern 1: Session Middleware Untested (Critical)
The session middleware has zero test coverage and handles authentication tokens. This is a critical security component that should have comprehensive tests including edge cases (expired tokens, malformed tokens, concurrent requests).

**Files:** src/middleware/session.py
**Recommended Action:** Write property-based tests for token validation covering all edge cases

### Concern 2: Error Handling Inconsistency (Major)
Error handling varies across endpoints - some return structured JSON errors, others return plain text. This makes client-side error handling unpredictable.

**Files:** src/api/routes.py, src/api/error_handlers.py
**Recommended Action:** Standardize error response format across all endpoints

## Recommended Actions
1. [Critical] Fix GET /api/users/{id} endpoint (returns 500)
2. [Critical] Add tests for session middleware (0% coverage)
3. [Major] Standardize error response format
4. [Major] Remove dead code (3 unused functions/imports)
5. [Minor] Add tests for format_timestamp utility

## Files to Review
- src/middleware/session.py (untested, handles auth)
- src/api/routes.py (endpoint errors, inconsistent error handling)
- src/auth.py (contains dead code)
```

### 3. Audit Log System

**Purpose:** Track audit history over time for trend analysis.

**File:** `audits/AUDIT_LOG.jsonl` (one line per audit run)

**Schema:**
```json
{
  "date": "2026-02-19T14:30:00Z",
  "version": "1.0",
  "health_score": 72,
  "critical": 1,
  "major": 3,
  "minor": 5,
  "contested": 0,
  "design_review": 0,
  "layer0_stop": false,
  "dialogue_tokens": 0,
  "total_api_cost_usd": 1.45,
  "tool_versions": {
    "vulture": "2.12",
    "pytest_cov": "5.0.0",
    "endpoint_verify": "1.0.0",
    "python": "3.12.1"
  }
}
```

**Usage:**
```python
def append_audit_log(project_path: str, audit_data: dict):
    """Append audit result to AUDIT_LOG.jsonl"""
    log_path = Path(project_path) / "audits" / "AUDIT_LOG.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(log_path, "a") as f:
        f.write(json.dumps(audit_data) + "\n")

def get_audit_trends(project_path: str) -> list[dict]:
    """Read audit log and return trend data"""
    log_path = Path(project_path) / "audits" / "AUDIT_LOG.jsonl"
    if not log_path.exists():
        return []
    
    with open(log_path) as f:
        return [json.loads(line) for line in f]
```

### 4. Manifest Parser

**Purpose:** Extract project purpose and entry points from README.md.

**Interface:**
```python
def parse_manifest(project_path: str) -> dict:
    """
    Parse project manifest from README.md.
    
    Returns:
        {
            "purpose": "API for user authentication and session management",
            "status": "Active",
            "entry_points": ["src/main.py", "src/cli.py"],
            "commands": ["python -m src.main", "pytest"],
            "source": "manifest_anchors"  # or "fallback_parsing"
        }
    """
```

**Implementation:**
1. Look for `<!-- MANIFEST:AUTO:START -->` and `<!-- MANIFEST:AUTO:END -->` anchors
2. If found, parse content between anchors
3. If not found, fall back to parsing first H1 and specific headings:
   - "Purpose" or "## Purpose"
   - "Status" or "## Status"
   - "Entry Points" or "## Entry Points"
   - "Commands" or "## Commands"
4. If README.md doesn't exist, return empty manifest with warning

## Data Models

### MechanicalFinding

```python
from dataclasses import dataclass
from enum import Enum

class Severity(Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"

class Category(Enum):
    UNUSED_FUNCTION = "unused_function"
    UNUSED_VARIABLE = "unused_variable"
    UNUSED_IMPORT = "unused_import"
    ZERO_COVERAGE = "zero_coverage"
    UNCOVERED_FUNCTION = "uncovered_function"
    ENDPOINT_500 = "endpoint_500"
    ENDPOINT_404 = "endpoint_404"
    UNDOCUMENTED_ENDPOINT = "undocumented_endpoint"

@dataclass
class MechanicalFinding:
    file: str
    line: int | None
    severity: Severity
    category: Category
    description: str
    function: str | None = None
```

### MechanicalReport

```python
@dataclass
class ReportHeader:
    project_path: str
    timestamp: str
    python_version: str
    tool_versions: dict[str, str]

@dataclass
class MechanicalReport:
    header: ReportHeader
    stop_condition_triggered: bool
    critical_failures: list[str]
    dead_code: dict
    coverage_gaps: dict
    endpoint_verification: dict
    
    def to_json(self) -> str:
        """Serialize to JSON string"""
        
    @classmethod
    def from_json(cls, json_str: str) -> "MechanicalReport":
        """Deserialize from JSON string"""
```

### AuditLogEntry

```python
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
    tool_versions: dict[str, str]
    
    def to_jsonl_line(self) -> str:
        """Serialize to single-line JSON for JSONL format"""
```

### ProjectManifest

```python
@dataclass
class ProjectManifest:
    purpose: str
    status: str
    entry_points: list[str]
    commands: list[str]
    source: str  # "manifest_anchors" or "fallback_parsing"
    warnings: list[str]  # e.g., ["README.md not found"]
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

