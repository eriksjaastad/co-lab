# Code Review: Multi-CLI Project Audit System

Date: 2026-02-19
Reviewer: Codex
Scope: `/Users/eriksjaastad/projects/co-lab/src/multi_cli_audit/**`, tests not executed.

## Summary
The core structure is in place and readable, but there are several behavior gaps that will break audits in read-only mode and reduce reliability of the mechanical checks. Most issues are fixable by tightening read-only enforcement, rethinking where temporary artifacts are written, and completing stop-condition handling.

## Findings (ordered by severity)

1) **Read-only mode does not actually prevent writes outside `audits/`**
- Only `open`, `mkdir`, `makedirs` are patched; `remove`, `rename`, `rmdir`, and most file system writes via subprocesses are unblocked. This means the “read-only” guarantee is ineffective and audits can still mutate the target project. See `ReadOnlyFileSystem` patch coverage and the use of `subprocess` in checks.
- Impact: audit runs can alter project state and violate the PRD’s read-only guarantee.

2) **Coverage check fails under read-only mode**
- `pytest --cov-report=json:coverage.json` writes `coverage.json` to the project root. When read-only mode is enabled, the patched `open` redirects writes to `/dev/null`, so the coverage report never materializes and the audit reports `TEST_FAILURE` even for healthy projects.
- Impact: false failures and premature stop condition (if enabled) when `use_readonly=True`.

3) **Endpoint verification can mutate live data**
- The verifier issues `POST`, `PUT`, and `DELETE` with empty payloads for every OpenAPI endpoint. This can create or destroy records on running services, which is risky in any environment and contradicts the “audit is read-only” posture.
- Impact: data corruption or state mutation during audits.

4) **Stop condition is incomplete**
- The PRD requires stopping for “project fails to import” and “all endpoints return 500,” but there is no import check and the orchestrator only triggers on specific categories. Endpoint checks also don’t report an “all endpoints 500” aggregate.
- Impact: audits can continue into higher layers even when the project is fundamentally broken.

5) **FastAPI-only endpoint discovery**
- Endpoint discovery is OpenAPI-only. Flask projects (or FastAPI apps without OpenAPI enabled) will skip endpoint verification and only log a config warning.
- Impact: missing coverage of required endpoint verification for Flask projects.

6) **Vulture confidence threshold does not match spec**
- Vulture runs with `--min-confidence 60`, but the spec calls for `80`. This will increase false positives and noise in reports.
- Impact: higher false-positive rate and reduced signal quality.

## Tests
Not run (review only).

## Suggested Next Steps
1. Align read-only enforcement with actual filesystem mutation paths (patch `os.remove`, `os.rename`, `shutil`, and consider isolating subprocesses with a temp dir or env var redirection).
2. Write coverage artifacts into `audits/[date]/` or a temp directory so read-only mode doesn’t break coverage.
3. Add a “safe mode” for endpoint verification that defaults to GET/HEAD only unless explicitly opted in.
4. Implement import checks and aggregate “all endpoints 500” detection to satisfy stop-condition requirements.
5. Add Flask route discovery (or a documented fallback for Flask).

