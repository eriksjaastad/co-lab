# Requirements Document

## Introduction

The Multi-CLI Project Audit System is a token-efficient, multi-agent collaboration framework for systematically verifying that existing Python projects actually work as intended. The system addresses the trust gap in AI-assisted development where projects are marked "complete" despite containing dead code, untested paths, broken endpoints, and architectural issues.

The MVP (Phase 0, 1, 2) establishes a mechanical audit toolkit, validates multi-CLI orchestration, and proves the single-model baseline before expanding to full multi-model collaboration.

## Glossary

- **Mechanical_Audit**: Deterministic, zero-token analysis using static analysis tools (vulture, pytest, mypy, etc.)
- **Layer_0**: The mechanical audit toolkit that runs before any AI model involvement
- **Layer_1**: Gemini Flash acting as Reader/Summarizer with massive context window
- **Layer_2**: Claude acting as Architect/Skeptic reviewing compressed briefings
- **Layer_3**: Codex acting as Verifier/Fact-Checker for mechanical concerns
- **Token_Funnel**: Architecture pattern where each layer compresses information for the next
- **Concern**: A specific, targeted issue identified by Claude requiring verification
- **Contested_Finding**: A disagreement between models that requires human judgment
- **PAL**: CLI orchestration system (formerly Zen MCP) using clink for multi-agent workflows
- **Audit_Report**: Consolidated markdown output containing all findings and recommendations
- **Stop_Condition**: Layer 0 critical failure that skips expensive AI layers

## Requirements

### Requirement 1: Phase 0 - PAL Validation Spike

**User Story:** As a system architect, I want to validate that PAL can support multi-CLI orchestration with bidirectional handoffs, so that I can confidently build the audit system on this foundation.

#### Acceptance Criteria

1. WHEN PAL is configured with Claude Code, Gemini CLI, and Codex CLI, THEN the System SHALL successfully pass structured prompts between CLIs via clink
2. WHEN Gemini produces a structured response, THEN the System SHALL chain that output into Claude as input
3. WHEN Claude sends a follow-up request back to Gemini, THEN the System SHALL support bidirectional handoff and return Gemini's response
4. WHEN configuring agent roles, THEN the System SHALL enforce read-only mode for audit operations
5. WHEN configuring agent roles, THEN the System SHALL set token budgets per role
6. IF PAL cannot reliably support bidirectional handoffs, THEN the System SHALL document the limitation and recommend a custom orchestration script fallback

### Requirement 2: Phase 1 - Mechanical Audit Toolkit (MVP)

**User Story:** As a developer, I want automated mechanical checks to catch common issues with zero token cost, so that AI models only analyze what mechanical tools cannot detect.

#### Acceptance Criteria

1. THE System SHALL provide a `dead_code_check.py` script that runs vulture and outputs unused functions, variables, and imports with file:line references
2. THE System SHALL provide a `coverage_gaps.py` script that runs pytest with coverage and outputs files/functions with zero test coverage
3. THE System SHALL provide an `endpoint_verify.py` script that hits every registered FastAPI/Flask route and reports routes that return 500 errors or don't match documentation
5. WHEN any mechanical script runs, THEN the System SHALL produce valid JSON output with sections: file, line, severity (error/warning/info), category, description
6. WHEN all mechanical scripts complete, THEN the System SHALL consolidate outputs into a single `audit_mechanical_report.json` file
7. WHEN generating the mechanical report, THEN the System SHALL include a header with tool versions for all tools actually invoked, Python version, timestamp, and project path
8. THE System SHALL provide a `requirements-audit.txt` file with pinned exact versions of all audit dependencies
9. WHEN mechanical scripts run against a project, THEN the System SHALL work against any Python project without hardcoded paths
10. THE System SHALL provide a `run_audit.py` entry point that executes all mechanical scripts as a batch
11. WHEN mechanical scripts are tested against 2-3 known projects, THEN the System SHALL produce valid JSON and correctly identify known issues

### Requirement 3: Phase 1 - Layer 0 Stop Condition

**User Story:** As a cost-conscious developer, I want the system to skip expensive AI analysis when critical failures are found, so that I don't pay for analysis of fundamentally broken projects.

#### Acceptance Criteria

1. WHEN Layer 0 finds tests that won't run (pytest fails to execute), THEN the System SHALL trigger the stop condition
2. WHEN Layer 0 finds endpoints that return 500 on every route, THEN the System SHALL trigger the stop condition
3. WHEN Layer 0 finds the project fails to import (pytest import failure), THEN the System SHALL trigger the stop condition
4. WHEN the stop condition triggers, THEN the System SHALL return an abbreviated report containing only mechanical findings
5. WHEN the stop condition triggers, THEN the System SHALL include a recommendation to fix critical issues before running a full audit
6. WHEN the stop condition triggers, THEN the System SHALL record `layer0_stop: true` in the audit log
7. WHEN the stop condition triggers, THEN the System SHALL incur zero API costs

### Requirement 4: Phase 2 - Single-Model Audit Baseline

**User Story:** As a system architect, I want to establish a single-model baseline before adding multi-model complexity, so that I can measure whether the token funnel architecture actually improves results.

#### Acceptance Criteria

1. WHEN running a Phase 2 audit, THEN the System SHALL use only Claude CLI to read the mechanical report and codebase
2. WHEN Claude reads the inputs, THEN the System SHALL provide the mechanical report JSON, full project source code, and project manifest
3. WHEN Claude completes analysis, THEN the System SHALL produce an audit report with sections: Summary, Mechanical Findings, Architectural Concerns, Recommended Actions, Files to Review (Verification Results and Contested Findings sections are omitted in Phase 2 as placeholders for Phase 3+)
4. WHEN the Phase 2 audit completes, THEN the System SHALL record total token count and API cost
5. WHEN comparing Phase 2 to future Phase 3 results, THEN the System SHALL demonstrate measurable improvement in quality or cost to justify multi-model complexity

### Requirement 5: Audit Report Generation

**User Story:** As a developer, I want a consolidated audit report in both human-readable and machine-parseable formats, so that I can review findings and generate Kanban cards.

#### Acceptance Criteria

1. WHEN an audit completes, THEN the System SHALL generate a markdown report with sections: Summary, Mechanical Findings, Architectural Concerns, Recommended Actions, Files to Review, and optionally Verification Results and Contested Findings (Phase 3+ only)
2. WHEN generating the Summary section, THEN the System SHALL include project name, date, overall health score, and issue counts by severity (critical/major/minor)
3. WHEN generating Recommended Actions, THEN the System SHALL prioritize findings by severity and group related issues
4. WHEN an audit completes, THEN the System SHALL generate a JSON sidecar file for machine parsing
5. WHEN storing audit outputs, THEN the System SHALL save files to `audits/[date]/` within the audited project
6. THE System SHALL store the markdown report as `audit_report_[project-name]_[date].md`

### Requirement 6: Audit Log Index

**User Story:** As a project maintainer, I want to track audit history over time, so that I can identify trends and regressions without maintaining a separate database.

#### Acceptance Criteria

1. WHEN an audit completes, THEN the System SHALL append one line to `audits/AUDIT_LOG.jsonl` in the audited project
2. WHEN writing to the audit log, THEN the System SHALL include fields: date, version, health_score, critical, major, minor, contested, design_review, layer0_stop, dialogue_tokens, total_api_cost_usd, tool_versions
3. WHEN the audit log doesn't exist, THEN the System SHALL create it on first audit run
4. WHEN reading the audit log, THEN the System SHALL enable trend tracking by comparing issue counts across runs

### Requirement 7: Project Manifest Integration

**User Story:** As a developer, I want the audit system to understand project purpose and entry points from the manifest, so that analysis is grounded in stated intent.

#### Acceptance Criteria

1. WHEN reading a project manifest, THEN the System SHALL look for `<!-- MANIFEST:AUTO:START -->` and `<!-- MANIFEST:AUTO:END -->` anchors in README.md
2. IF manifest anchors are missing, THEN the System SHALL fall back to parsing the first H1 and any "Purpose", "Status", "Entry Points", or "Commands" headings
3. WHEN providing inputs to AI models, THEN the System SHALL include the parsed manifest content
4. WHEN the manifest is missing or incomplete, THEN the System SHALL log a warning in the audit report

### Requirement 8: Reproducibility and Versioning

**User Story:** As a developer, I want audit results to be reproducible across machines and over time, so that findings are consistent and debuggable.

#### Acceptance Criteria

1. THE System SHALL provide a `requirements-audit.txt` file with pinned exact versions of all dependencies
2. WHEN generating the mechanical report header, THEN the System SHALL include tool versions for vulture, pytest-cov, mypy, radon, and Python version
3. WHEN generating the mechanical report header, THEN the System SHALL include timestamp and project path
4. WHEN the same project is audited on different machines with the same tool versions, THEN the System SHALL produce identical mechanical findings

### Requirement 9: Python-Only Scope (MVP)

**User Story:** As a system architect, I want to explicitly scope the MVP to Python-only projects, so that multi-language support can be addressed as a future phase.

#### Acceptance Criteria

1. THE System SHALL target Python 3.11+ projects only
2. WHEN encountering a multi-language project (e.g., JavaScript frontend + Python backend), THEN the System SHALL analyze only the Python components
3. THE System SHALL document multi-language support as deferred to Phase 5
4. WHEN a project contains no Python code, THEN the System SHALL report that the project is out of scope for the current version

### Requirement 10: Cost Efficiency

**User Story:** As a cost-conscious developer, I want audits to be token-efficient, so that I can audit frequently without excessive API costs.

#### Acceptance Criteria

1. WHEN auditing a medium-sized project (50-100 files), THEN the System SHALL cost less than $2 in API calls for a full audit
2. WHEN the Layer 0 stop condition triggers, THEN the System SHALL cost $0 in API calls
3. WHEN an audit completes, THEN the System SHALL log the total API cost in the audit log
4. WHEN mechanical checks catch 40-50% of issues, THEN the System SHALL reduce token spend by avoiding AI analysis of those issues

### Requirement 11: Project Harness Configuration

**User Story:** As a developer, I want to define how my project boots for endpoint testing, so that endpoint verification is reliable and not flaky.

#### Acceptance Criteria

1. WHEN a project has a `.audit-config.json` file, THEN the System SHALL read the audit configuration from it
2. WHEN a project has a `[tool.audit]` section in `pyproject.toml`, THEN the System SHALL read the audit configuration from it
3. WHEN the audit configuration specifies `start_cmd`, THEN the System SHALL use it to boot the application
4. WHEN the audit configuration specifies `healthcheck_url`, THEN the System SHALL poll it to verify the app started
5. WHEN the audit configuration specifies `seed_cmd`, THEN the System SHALL run it before testing endpoints
6. WHEN the audit configuration specifies `env_vars`, THEN the System SHALL set them before starting the app
7. WHEN no audit configuration exists, THEN the System SHALL try common patterns (python -m src.main, uvicorn, flask run) and use default port 8000
8. WHEN the app fails to start within the configured timeout, THEN the System SHALL report it as a critical finding and trigger the stop condition

### Requirement 12: Concern ID Stability

**User Story:** As a developer tracking issues over time, I want concern IDs to be deterministic and stable, so that I can track whether issues were fixed or regressed.

#### Acceptance Criteria

1. WHEN a mechanical finding is generated, THEN the System SHALL assign it a deterministic concern_id based on file:line:category
2. WHEN the same issue is found in multiple audit runs, THEN the System SHALL assign the same concern_id
3. WHEN a finding includes provenance, THEN the System SHALL include source_layer, tool, tool_version, and evidence fields
4. THE System SHALL use the format `{tool}_{category}_{hash}` for concern IDs
5. WHEN generating the hash component, THEN the System SHALL use file path, line number, and symbol/category as inputs

### Requirement 13: Severity Taxonomy and Health Score Mapping

**User Story:** As a developer, I want consistent severity classification across all tools and clear mapping to health score tiers, so that I can prioritize fixes effectively and track trends.

#### Acceptance Criteria

1. THE System SHALL classify all findings using two parallel taxonomies: tool-level (error/warning/info) and report-level (critical/major/minor)
2. THE System SHALL map tool-level severities to report-level tiers: error → critical, warning → major, info → minor
3. WHEN a finding prevents functionality, THEN the System SHALL classify it as error (critical)
4. WHEN a finding reduces quality or maintainability, THEN the System SHALL classify it as warning (major)
5. WHEN a finding is informational, THEN the System SHALL classify it as info (minor)
6. THE System SHALL map vulture unused code to warning (major) severity
7. THE System SHALL map pytest 0% coverage to warning (major) severity (error/critical if in manifest entry points)
8. THE System SHALL map endpoint 500 errors to error (critical) severity
9. THE System SHALL map pytest won't run to error (critical) severity
10. WHEN generating audit logs, THEN the System SHALL use report-level tiers (critical/major/minor) for issue counts
11. WHEN generating mechanical reports, THEN the System SHALL use tool-level severities (error/warning/info) for individual findings

### Requirement 14: Vulture Whitelist

**User Story:** As a developer, I want to whitelist intentional unused code (plugin hooks, framework patterns), so that it doesn't create noise in audit reports.

#### Acceptance Criteria

1. WHEN a function has an `@audit_whitelist` decorator, THEN the System SHALL exclude it from dead code findings
2. WHEN a function has a `# audit: whitelist` comment, THEN the System SHALL exclude it from dead code findings
3. WHEN a project has a `.vulture-whitelist` file, THEN the System SHALL exclude patterns listed in it
4. WHEN whitelisted code is excluded, THEN the System SHALL log the whitelist usage in the report for transparency

### Requirement 15: Health Score Calculation

**User Story:** As a project maintainer, I want a quantitative health score, so that I can track project quality trends over time.

#### Acceptance Criteria

1. WHEN an audit completes, THEN the System SHALL calculate an overall health score from 0-100
2. WHEN calculating the health score, THEN the System SHALL start from 100 and deduct 20 points per critical issue
3. WHEN calculating the health score, THEN the System SHALL deduct 5 points per major issue
4. WHEN calculating the health score, THEN the System SHALL deduct 1 point per minor issue
5. WHEN the health score falls below 0, THEN the System SHALL floor it at 0
6. WHEN the health score is calculated, THEN the System SHALL assign a rating band (Excellent: 90-100, Good: 75-89, Fair: 60-74, Poor: 40-59, Critical: 0-39)
7. WHEN writing to the audit log, THEN the System SHALL include both health_score and health_rating

### Requirement 16: Canonical Directory Layout

**User Story:** As a developer, I want audit outputs in a predictable directory structure, so that orchestration scripts are simple and reliable.

#### Acceptance Criteria

1. WHEN an audit runs, THEN the System SHALL create a date-stamped directory under `audits/[date]/`
2. WHEN storing audit outputs, THEN the System SHALL place all artifacts from one run in the same date-stamped directory
3. THE System SHALL store mechanical report as `audits/[date]/audit_mechanical_report.json`
4. THE System SHALL store markdown report as `audits/[date]/audit_report_[project]_[date].md`
5. THE System SHALL store JSON sidecar as `audits/[date]/audit_report_[project]_[date].json`
6. THE System SHALL store audit log as `audits/AUDIT_LOG.jsonl` (not in date-stamped directory)

### Requirement 17: Read-Only Enforcement

**User Story:** As a developer, I want audit mode to be strictly read-only, so that audits never accidentally modify my project.

#### Acceptance Criteria

1. WHEN running an audit, THEN the System SHALL prevent all write operations except to the `audits/` directory, temporary directories for app startup, and configured database paths
2. WHEN a write operation is attempted outside allowed paths, THEN the System SHALL block it and log the attempt
3. WHEN an audit completes, THEN the System SHALL log all attempted writes to `audits/[date]/write_attempts.log`
4. WHEN using PAL/clink orchestration, THEN the System SHALL configure CLI roles with read-only permissions with exceptions for audit outputs and test harness needs
5. WHEN a read-only violation occurs, THEN the System SHALL log and block the operation rather than failing the audit
6. WHEN endpoint_verify.py runs, THEN the System SHALL allow writes to temporary directories and configured test database paths for app startup and seed commands
7. WHEN the audit completes, THEN the System SHALL clean up temporary files and test databases created during endpoint verification
