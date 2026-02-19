# Implementation Plan: Multi-CLI Project Audit System

## Overview

This implementation plan focuses on Phase 0 (PAL validation spike) and Phase 1 (mechanical audit toolkit MVP) of the Multi-CLI Project Audit System. The approach is to build the mechanical foundation first, validate it against real projects, then add AI orchestration layers.

**Key Principles:**
- Build Phase 1 mechanical scripts first (proven value at $0 cost)
- Test against 3 known broken projects to validate 40-50% issue detection
- Phase 0 PAL validation runs in parallel (doesn't block Phase 1)
- Each task builds incrementally with validation checkpoints

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create directory structure following canonical layout
  - Create `pyproject.toml` with project metadata
  - Create `requirements-audit.txt` with pinned versions: vulture==2.12, pytest==8.0.0, pytest-cov==5.0.0, httpx==0.27.0
  - Set up Python 3.11+ virtual environment
  - Initialize git repository with .gitignore
  - _Requirements: 2.7, 8.1_

- [x] 2. Implement core data models
  - [ ] 2.1 Create data models for mechanical findings
    - Implement `Severity` enum (ERROR, WARNING, INFO)
    - Implement `Category` enum (all finding types)
    - Implement `MechanicalFinding` dataclass with concern_id generation
    - Implement `ReportHeader` dataclass with tool versions
    - Implement `MechanicalReport` dataclass with JSON serialization
    - _Requirements: 2.5, 12.1, 12.4, 13.1_
  
  - [ ] 2.2 Write unit tests for MechanicalFinding
    - Test concern_id generation is deterministic
    - Test JSON serialization
    - Test severity mapping
    - _Requirements: 2.5, 2.6, 8.2, 8.3_
  
  - [ ] 2.3 Create data models for audit log
    - Implement `AuditLogEntry` dataclass
    - Implement health score calculation function (100 - 20×critical - 5×major - 1×minor, floor 0)
    - Implement JSONL serialization
    - _Requirements: 6.2, 15.1, 15.2, 15.3, 15.4, 15.5, 15.6_
  
  - [ ] 2.4 Write unit tests for health score calculation
    - Test zero findings = 100 score
    - Test score floors at 0
    - Test rating bands
    - _Requirements: 15.1, 15.2, 15.3, 15.4, 15.5, 15.6_
  
  - [ ] 2.5 Create data models for project manifest
    - Implement `ProjectManifest` dataclass
    - _Requirements: 7.1, 7.2_

- [x] 3. Implement manifest parser
  - [x] 3.1 Create manifest parser module
    - Implement anchor-based parsing (MANIFEST:AUTO:START/END)
    - Implement fallback parsing (H1, Purpose, Status, Entry Points, Commands)
    - Handle missing README.md gracefully
    - _Requirements: 7.1, 7.2, 7.4_
  
  - [x] 3.2 Write unit tests for manifest parser
    - Test with manifest anchors present
    - Test fallback without anchors
    - Test with missing README.md
    - Test with malformed markdown
    - _Requirements: 7.1, 7.2, 7.4_

- [x] 4. Implement concern ID generation
  - [x] 4.1 Create concern ID module
    - Implement deterministic hash function (file:line:category)
    - Implement concern_id format: `{tool}_{category}_{hash}`
    - Implement provenance tracking (source_layer, tool, evidence)
    - _Requirements: 12.1, 12.2, 12.3, 12.4, 12.5_
  
  - [x] 4.2 Write unit tests for concern ID stability
    - Test same input produces same ID
    - Test different inputs produce different IDs
    - Test ID format is correct
    - _Requirements: 12.1, 12.2, 12.4_

- [x] 5. Implement dead_code_check.py
  - [x] 5.1 Create dead code detection script
    - Implement vulture runner with --min-confidence 80
    - Parse vulture output to structured JSON
    - Implement whitelist mechanism (@audit_whitelist, # audit: whitelist, .vulture-whitelist)
    - Generate concern IDs for each finding
    - Map to severity taxonomy (unused code → warning/major)
    - _Requirements: 2.1, 12.1, 13.6, 14.1, 14.2, 14.3, 14.4_
  
  - [x] 5.2 Write unit tests for dead code check
    - Test against project with known unused code
    - Test whitelist decorator
    - Test whitelist comment
    - Test .vulture-whitelist file
    - Test JSON output format
    - _Requirements: 2.1, 14.1, 14.2, 14.3_

- [x] 6. Implement coverage_gaps.py
  - [x] 6.1 Create coverage analysis script
    - Implement pytest runner with --cov flags
    - Parse JSON coverage report
    - Identify 0% coverage files and functions
    - Generate concern IDs for each finding
    - Map to severity taxonomy (0% coverage → warning/major, error/critical if entry point)
    - Handle pytest failure gracefully including import errors (trigger stop condition)
    - _Requirements: 2.2, 3.1, 3.3, 12.1, 13.7_
  
  - [x] 6.2 Write unit tests for coverage check
    - Test against project with uncovered code
    - Test pytest failure handling (including import errors)
    - Test JSON output format
    - Test stop condition triggering
    - _Requirements: 2.2, 3.1, 3.3_

- [x] 7. Implement project harness configuration
  - [x] 7.1 Create configuration parser
    - Read `.audit-config.json` if present
    - Read `[tool.audit]` from `pyproject.toml` if present
    - Implement fallback to common patterns
    - _Requirements: 11.1, 11.2, 11.7_
  
  - [x] 7.2 Write unit tests for configuration parsing
    - Test .audit-config.json parsing
    - Test pyproject.toml parsing
    - Test fallback behavior
    - _Requirements: 11.1, 11.2, 11.7_

- [x] 8. Implement endpoint_verify.py
  - [x] 8.1 Create endpoint verification script
    - Read project harness configuration
    - Set environment variables from config
    - Run seed command if provided (with timeout)
    - Start app with configured command
    - Poll healthcheck URL until success or timeout
    - Detect framework (FastAPI/Flask)
    - Parse OpenAPI schema for FastAPI
    - Hit each endpoint with minimal valid input
    - Generate concern IDs for each finding
    - Map to severity taxonomy (500 → error, undocumented → warning)
    - Clean up: kill process, delete test database
    - Handle app startup failure (trigger stop condition)
    - _Requirements: 2.3, 11.3, 11.4, 11.5, 11.6, 11.8, 12.1, 13.8_
  
  - [x] 8.2 Write property test for endpoint verification
    - **Property 3: Endpoint Verification Completeness**
    - **Validates: Requirements 2.3**
  
  - [x] 8.3 Write unit tests for endpoint verification
    - Test against FastAPI project with broken endpoints
    - Test against Flask project
    - Test app startup failure
    - Test healthcheck polling
    - Test seed command execution
    - Test JSON output format
    - _Requirements: 2.3, 11.3, 11.4, 11.5, 11.8_

- [x] 9. Checkpoint - Ensure individual scripts work
  - Ensure all tests pass, ask the user if questions arise.

- [x] 10. Implement run_audit.py orchestrator
  - [x] 10.1 Create audit orchestrator
    - Run all three mechanical scripts (dead_code, coverage, endpoint)
    - Consolidate outputs into single JSON report
    - Generate report header with tool versions for all tools invoked, Python version, timestamp, project path
    - Implement stop condition logic (pytest fails including imports, app won't start, all endpoints 500)
    - Generate abbreviated report if stop condition triggers
    - _Requirements: 2.5, 2.6, 2.7, 2.9, 3.1, 3.2, 3.3, 3.4, 3.5, 8.2, 8.3_
  
  - [x] 10.2 Write unit tests for orchestrator
    - Test consolidation of all script outputs
    - Test stop condition with pytest failure (including import errors)
    - Test stop condition with app startup failure
    - Test stop condition with all endpoints 500
    - Test JSON output format and schema
    - _Requirements: 2.5, 2.6, 2.7, 2.8, 3.1-3.7, 8.2, 8.3, 10.2_
  
  - [x] 10.3 Write integration tests for full mechanical audit
    - Test against project with dead code
    - Test against project with coverage gaps
    - Test against project with broken endpoints
    - Test against project with import failures (via pytest)
    - Test JSON output format and schema
    - _Requirements: 2.5, 2.9, 2.10, 2.11, 3.1, 3.2, 3.3_

- [x] 11. Implement audit log system
  - [x] 11.1 Create audit log module
    - Implement append_audit_log function
    - Implement get_audit_trends function
    - Create AUDIT_LOG.jsonl on first run
    - Calculate health score before appending (100 - 20×critical - 5×major - 1×minor, floor 0)
    - _Requirements: 6.1, 6.2, 6.3, 15.1, 15.2, 15.3, 15.4, 15.5, 15.7_
  
  - [x] 11.2 Write unit tests for audit log
    - Test log creation on first run
    - Test appending to existing log
    - Test JSONL format validity
    - Test trend extraction
    - Test health score calculation (zero findings = 100, floors at 0)
    - Test rating bands
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 15.1, 15.2, 15.3, 15.4, 15.5, 15.6_

- [x] 12. Implement canonical directory layout
  - [x] 12.1 Create directory management module
    - Implement create_audit_directory function (audits/[date]/)
    - Implement file naming functions (audit_report_[project]_[date].md)
    - Ensure all outputs go to correct locations
    - _Requirements: 16.1, 16.2, 16.3, 16.4, 16.5, 16.6_
  
  - [x] 12.2 Write unit tests for directory layout
    - Test directory creation
    - Test file naming
    - Test path resolution
    - _Requirements: 5.4, 5.5, 5.6, 16.1, 16.2_

- [x] 13. Implement read-only enforcement
  - [x] 13.1 Create read-only wrapper
    - Implement ReadOnlyFileSystem class with temp_dirs support
    - Log attempted writes to write_attempts.log
    - Allow writes to audits/, temp directories, and configured DB paths
    - _Requirements: 17.1, 17.2, 17.3, 17.5, 17.6_
  
  - [x] 13.2 Write unit tests for read-only enforcement
    - Test write blocking outside allowed paths
    - Test write allowing inside audits/
    - Test write allowing to temp dirs
    - Test write attempt logging
    - _Requirements: 17.1, 17.2, 17.3, 17.6_

- [x] 14. Checkpoint - Test against real projects
  - Run mechanical audit against 3 projects from the ecosystem that shipped broken
  - Verify system identifies actual failures
  - Verify 40-50% of issues caught at $0 cost
  - Document findings and adjust thresholds if needed
  - _Requirements: 2.10, 2.11, 10.4_

- [x] 15. Implement Phase 2 single-model baseline
  - [x] 15.1 Create Phase 2 orchestrator
    - Read mechanical report JSON
    - Read project manifest
    - Read full project source code
    - Invoke Claude CLI with all inputs
    - Parse Claude's output into structured format
    - _Requirements: 4.1, 4.2_
  
  - [x] 15.2 Create audit report generator
    - Generate markdown report with all required sections
    - Generate JSON sidecar for machine parsing
    - Include Summary with health score and issue counts
    - Prioritize Recommended Actions by severity
    - Group related issues
    - Omit Verification Results and Contested Findings (Phase 3+ only)
    - _Requirements: 5.1, 5.2, 5.3, 5.4_
  
  - [x] 15.3 Write unit tests for Phase 2
    - Test report structure
    - Test summary section completeness
    - Test recommended actions prioritization
    - _Requirements: 4.3, 5.1, 5.2, 5.3_
  
  - [x] 15.4 Write integration test for Phase 2 end-to-end
    - Test full pipeline: Layer 0 → Claude → Report
    - Verify token count and API cost recording
    - Verify report structure and content
    - _Requirements: 4.1, 4.2, 4.3, 4.4_

- [x] 16. Implement Phase 0 PAL validation (parallel track)
  - [x] 16.1 Set up PAL with three CLIs
    - Install PAL/clink
    - Configure Claude Code CLI
    - Configure Gemini CLI
    - Configure Codex CLI
    - _Requirements: 1.1_
  
  - [x] 16.2 Test structured prompt passing
    - Create test prompt with structured JSON
    - Pass from Gemini to Claude via clink
    - Verify Claude receives correct input
    - _Requirements: 1.1, 1.2_
  
  - [x] 16.3 Test bidirectional handoffs
    - Have Claude send follow-up request to Gemini
    - Verify Gemini receives and responds
    - Verify response returns to Claude
    - _Requirements: 1.3_
  
  - [x] 16.4 Test read-only mode and token budgets
    - Configure agents in read-only mode
    - Attempt write operation and verify blocking
    - Set token budgets per role
    - Verify budgets are enforced
    - _Requirements: 1.4, 1.5_
  
  - [x] 16.5 Document Phase 0 results
    - Document which requirements passed/failed
    - If bidirectional handoffs fail, document limitation
    - Recommend fallback to custom orchestration if needed
    - _Requirements: 1.6_

- [x] 17. Final checkpoint - End-to-end validation
  - Run full Phase 2 audit against medium-sized project (50-100 files)
  - Verify API cost < $2
  - Verify all outputs in canonical directory structure
  - Verify audit log appended correctly
  - Verify health score and trends trackable
  - Verify findings are actionable (not vague)
  - _Requirements: 10.1_

## Notes

- Phase 0 (tasks 16.x) runs in parallel with Phase 1 and doesn't block progress
- Phase 1 (tasks 1-14) should be completed and validated before Phase 2
- Each task references specific requirements for traceability
- Checkpoints (tasks 9, 14, 17) ensure incremental validation
- Unit tests validate specific examples and edge cases
- Integration tests validate end-to-end workflows

## Success Criteria

**Phase 1 Exit Criteria:**
- All three mechanical scripts (dead_code_check, coverage_gaps, endpoint_verify) produce valid JSON
- Scripts work against 2-3 real projects from the ecosystem
- System correctly identifies known issues in 3 projects from the ecosystem that shipped broken
- Mechanical checks catch 40-50% of issues at $0 cost
- Import failures are detected via pytest (no separate import check needed)

**Phase 2 Exit Criteria:**
- Single-model Claude audit works end-to-end
- Mechanical report + full codebase → structured audit report
- API cost < $2 for 50-100 file project
- Audit log tracks runs over time
- Health scores enable trend analysis

**Phase 0 Exit Criteria:**
- PAL can pass structured data between CLIs
- Bidirectional handoffs work (or limitation documented)
- Read-only mode and token budgets configurable
- Decision made: use PAL or build custom orchestrator
