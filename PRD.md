# PRD: Collaborative Multi-CLI Project Audit & Creation System

**Version:** 4.1 (Final)
**Author:** Erik Sjaastad (with Claude Opus claude.ai, Claude Opus CLI, Codex CLI, Gemini CLI)
**Date:** 2026-02-19
**Status:** Approved — Ready for Kiro

---

## 1. Problem Statement

### What's broken

AI-assisted development currently has a trust gap. Projects are being marked "complete" by AI agents when they contain dead code, untested paths, broken endpoints, and architectural issues. Three recent projects shipped in a non-functional state despite AI agents reporting success.

The root cause is that the same AI that writes the code is also the one reviewing it. There's no independent verification, no structured skepticism, and no mechanical fact-checking layer.

### What we need

A system where multiple AI CLIs (Claude Code, Gemini CLI, Codex CLI) collaborate through defined roles to either:

- **Audit existing projects** — Systematically verify that what exists actually works, is well-structured, and handles edge cases.
- **Plan new projects** — Apply the same critical thinking framework before writing any code.

Both modes ask the same fundamental questions:

1. What problem is this solving?
2. How is it being solved (or how should it be solved)?
3. Is this the most efficient approach?
4. What are the edge cases?
5. Does the implementation match the intent?

### Who it's for

Erik's multi-project ecosystem (30+ projects). The system should be runnable against any project in the ecosystem by any senior-tier agent (Conductor or Super Manager level).

---

## 2. Goals & Non-Goals

### Goals

- Raise confidence that shipped projects actually work
- Reduce codebase bloat (dead code, unused dependencies, redundant logic)
- Catch edge cases and failure modes before they reach production
- Use token-efficient multi-model orchestration (expensive models see compressed data, not raw codebases)
- Produce actionable, structured output (not prose opinions)
- Work within existing infrastructure (project scaffolding, project tracker, Kanban board)

### Non-Goals

- This is NOT a CI/CD pipeline replacement — it's a human/agent-triggered process
- This is NOT a code generation tool — it evaluates and plans, it doesn't write code (fixes come after)
- This is NOT a real-time monitoring system — it runs on demand
- This does NOT replace Kiro for project scaffolding — it complements it with verification

---

## 3. Architecture Overview

### The Token Funnel

The system is designed as a cost-optimization funnel. Each layer compresses information for the next, so the most expensive AI model sees the least raw data.

```
Layer 0: Mechanical Scripts (zero tokens)
    ↓ produces structured JSON report
    ↓ STOP if critical failures found → abbreviated report, $0 cost
    ↓
Layer 1: Gemini Flash (cheap, huge context)
    ↓ produces compressed briefing (2-3 pages)
Layer 2: Claude (expensive, focused)
    ↓ produces targeted concerns (max 7, typed: mechanical_verify or design_review)
    ↔ can request follow-ups from Gemini (max 2)
Layer 3: Codex (fast, cheap)
    ↓ verifies mechanical_verify concerns only
    ↔ can escalate unexpected findings to Claude (max 3)
    ↓
Final: Consolidated Audit Report + Contested Findings + Dialogue Log
```

### Layer 0 — Mechanical Audit Toolkit (Python, no AI)

Deterministic scripts that produce facts, not opinions. These run before any AI model is involved.

**MVP Scripts (Phase 1 — build these first):**

| Script | Purpose | Output |
|--------|---------|--------|
| `dead_code_check.py` | Runs `vulture` to find unused functions, variables, imports | List of unused symbols with file:line |
| `coverage_gaps.py` | Runs `pytest --cov` and parses output | Files/functions with zero test coverage |
| `endpoint_verify.py` | For FastAPI/Flask: hits every registered route | Routes that 500, routes that don't match docs |

**Exit criteria for MVP:** These three scripts run successfully against 2-3 known projects and produce valid JSON. Only after this is proven do we add more scripts.

**Phase 1.5 Scripts (five additional scripts, add after pipeline is proven):**

| Script | Purpose | Output |
|--------|---------|--------|
| `dependency_audit.py` | Compares installed packages vs. actually imported | Orphaned dependencies, missing dependencies |
| `type_check.py` | Runs `mypy` or `pyright` in strict mode | Type errors with severity |
| `structure_check.py` | Validates project has required scaffolding files | Missing manifests, outdated configs |
| `complexity_check.py` | Runs `radon` for cyclomatic complexity | Functions above complexity threshold |
| `manifest_gap_check.py` | Cross-references GrepAI search logs against manifest entry points | Files frequently searched by agents but missing from manifest |

**Type check fallback:** If a project has no `mypy.ini`, `pyrightconfig.json`, or `[tool.mypy]` section in `pyproject.toml`, `type_check.py` runs in basic mode (no strict flags) and reports only errors, not warnings. Missing type config is itself logged as a `structure_check` finding.

**Output format:** Single JSON file (`audit_mechanical_report.json`) with a section per script. Each finding has: file, line, severity (error/warning/info), category, description. The report header must include tool versions used (e.g., vulture 2.x, pytest-cov 4.x) for reproducibility.

**Key principle:** This layer should catch 40-50% of issues with zero token cost. Every issue found here is one that an AI doesn't need to spend tokens discovering.

**Stop condition:** If Layer 0 finds critical failures — tests that won't run, endpoints that 500 on every route, or the project fails to import — skip the expensive AI layers entirely. Return an abbreviated report with only the mechanical findings and a recommendation to fix critical issues before running a full audit. This protects cost and makes failures decisive rather than burying them under AI analysis.

**Language scope:** The MVP targets Python-only projects. Multi-language support (e.g., JavaScript frontend + Python backend) is deferred to Phase 5. This is explicitly acknowledged as the biggest future implementation risk — each language needs its own mechanical toolset.

### Layer 1 — Gemini Flash (Reader / Summarizer)

**Role:** Ingest everything, compress it down.

**Inputs:**
- The mechanical audit report (JSON)
- The full project source code (Gemini's 1M+ context window handles this)
- The project's manifest (README manifest blocks from gen-manifest, for stated purpose and entry points). Tooling should look for the `<!-- MANIFEST:AUTO:START -->` / `<!-- MANIFEST:AUTO:END -->` anchors in README.md. If anchors are missing, fall back to parsing the first H1 and any "Purpose", "Status", "Entry Points", or "Commands" headings.

**Job:**
1. Read the mechanical report and the codebase
2. Understand what the project is supposed to do
3. Identify areas that need deeper scrutiny (beyond what mechanical checks caught)
4. Produce a compressed briefing (target: under 2,000 tokens) containing:
   - Project purpose (1-2 sentences)
   - Mechanical findings summary (counts by severity, worst offenders)
   - Architectural observations (patterns used, potential anti-patterns)
   - Flagged files (3-5 specific files that need human/AI review, with reasons)
   - Questions for the architect (things Gemini isn't sure about)

**Why Gemini Flash:** Cheap per token, massive context window, good at summarization. It does the "reading" so Claude doesn't have to.

### Layer 2 — Claude (Architect / Skeptic)

**Role:** Challenge assumptions, find design problems, identify edge cases.

**Inputs:**
- Gemini's compressed briefing (NOT the full codebase)
- The mechanical audit report summary
- Only the 3-5 specific files Gemini flagged (NOT the full codebase)
- The project's manifest (README manifest blocks)

**Job:**
1. Review the briefing with a skeptical eye
2. For each flagged area, ask:
   - What problem was this solving?
   - Is this the right approach?
   - What happens at the edges? (empty inputs, concurrent access, network failures, etc.)
   - Is there dead logic or over-engineering?
   - Does this match the stated purpose in the manifest?
3. Produce a list of **specific, targeted concerns** with:
   - File and function reference
   - What the concern is
   - What should be verified
   - Suggested severity (critical / major / minor)

**Concern inflation control:** Claude is limited to **a maximum of 7 concerns per audit**, force-ranked by severity. Each concern must include a concrete "verify by" statement — if it can't describe how to check it, it's not specific enough to include. This prevents the "everything is a concern" pattern that reduces signal to noise.

**Non-mechanical concerns:** Some concerns are about design quality or maintainability and cannot be verified by running a test or checking a return value (e.g., "this abstraction is unnecessary" or "this naming is misleading"). These are valid but must be tagged as `type: design_review` rather than `type: mechanical_verify`. Design concerns go directly to the Contested Findings section of the report — they are not sent to Codex for verification, since there's no mechanical step to perform. They still count toward the 7-concern cap.

**Why Claude:** Best at architectural reasoning and skeptical analysis. By only seeing compressed input, token spend stays manageable.

### Layer 3 — Codex (Verifier / Fact-Checker)

**Role:** Go check if Claude's concerns are real.

**Inputs:**
- Claude's specific concerns (targeted questions, not full analysis)
- Access to the actual codebase (but only reads files relevant to each concern)

**Job:**
1. For each concern Claude raised (tagged `type: mechanical_verify` only), go look at the actual code
2. Verify or refute: "Claude thinks there's a race condition in auth.py lines 45-80 — is there?"
3. Run any targeted tests or checks needed
4. Report back: confirmed / refuted / inconclusive, with evidence

**Anti-sycophancy rule:** Codex must NOT simply read Claude's concern and form an opinion about whether it's valid. Each `mechanical_verify` concern from Claude includes a "verify by" statement describing a mechanical step (e.g., "verify by running `pytest test_auth.py -k test_token_expiry` and checking the return value," or "verify by tracing all callers of `validate_session()` and confirming none pass `None`"). Codex's job is to **perform that step and report the result**, not to reason about whether Claude's concern "sounds right." If the "verify by" step produces a clear pass/fail, that's the answer — Codex doesn't override it with a judgment call.

**Why Codex:** Fast, cheap, good at focused code reading. It doesn't need to understand the whole project — just answer specific questions about specific code. Codex's containerized sandbox execution is a safety advantage here — verification checks like "does this function actually return what it claims?" can be run in isolation without side effects on the local environment.

**Future consideration:** On hardware with sufficient RAM, evaluate Agent Hub with local models as a free alternative to Codex for the verification layer. The narrow, mechanical nature of Layer 3 tasks makes them well-suited for local models. Test during Phase 3 alongside PAL integration.

### 3.5 Collaboration Protocol — Feedback Loops & Dialogue

The token funnel above describes the *data flow*. This section describes the *conversation flow* — how models talk back to each other, disagree, and iterate. Without this, the system is a relay race, not a collaboration.

**Core principle:** Any model can send a structured request back to any other model. The funnel controls *what data each model starts with*, but it does not prevent models from asking each other questions during the audit.

#### Defined Feedback Loops

**1. Claude → Gemini: "Go look at this."**

When Claude reviews Gemini's briefing and suspects the real issue is somewhere Gemini didn't flag, Claude can request a targeted follow-up. This is not a full re-read — it's a scoped request.

Format:
```
FOLLOW_UP_REQUEST:
  from: Claude
  to: Gemini
  type: targeted_read
  files: [middleware/session.py, middleware/auth.py]
  question: "Does the session middleware validate tokens before passing to auth? Your briefing only covered auth.py but I suspect the issue starts upstream."
```

Gemini reads the specified files and returns a focused response (not a full re-briefing). **Limit: 2 follow-up requests per audit** to prevent runaway token spend.

**2. Codex → Claude: "I found something else."**

When Codex is verifying a concern and discovers something unrelated but potentially important, it can escalate back to Claude for assessment rather than silently ignoring it.

Format:
```
ESCALATION:
  from: Codex
  to: Claude
  type: unexpected_finding
  concern_id: 3
  finding: "Race condition in auth.py is not present. However, the error handler on line 92 silently catches and discards all exceptions including auth failures."
  question: "Should I investigate the error handler scope, or is this out of bounds for this audit?"
```

Claude responds with: investigate (Codex digs deeper), note (add to report as a minor finding without further investigation), or dismiss (not relevant). **Limit: 3 escalations per audit.**

**3. Disagreement Protocol**

When models reach different conclusions about the same code, the disagreement is the most valuable signal in the audit — it gets surfaced, not resolved.

Triggers:
- Gemini says architecture is clean, Claude says it's over-engineered
- Claude raises a concern, Codex refutes it but Claude disagrees with the refutation
- Any model's assessment directly contradicts another's

When a disagreement is detected:
1. Both positions are recorded with their evidence
2. The disagreement is flagged in the final report as a **"Contested Finding"** with both sides presented
3. No model "wins" — the human (or a senior agent) decides

Report format for contested findings:
```
## Contested Findings

### CF-1: Authentication middleware complexity
- **Gemini's position:** Architecture follows standard patterns, no issues detected.
- **Claude's position:** Three abstraction layers for a single auth check is over-engineered. Two layers would reduce surface area and improve debuggability.
- **Codex verification:** Both approaches function correctly. No bugs found in either scenario.
- **Recommendation:** Human review required. This is a design philosophy decision, not a correctness issue.
```

Note: Claude's `design_review` concerns (non-mechanical) also appear in Contested Findings by default, since they require human judgment rather than mechanical verification.

**4. Conversation Limits (Token Budget Protection)**

Dialogue is valuable but unbounded conversation burns tokens. Hard limits:

| Loop | Max per audit | Token budget |
|------|--------------|--------------|
| Claude → Gemini follow-ups | 2 | ~1,000 tokens each |
| Codex → Claude escalations | 3 | ~500 tokens each |
| Disagreement rounds | 1 round of rebuttal per contested finding | ~800 tokens per round |
| **Total dialogue overhead** | — | **~5,000 tokens max** |

If any limit is hit, the interaction stops and the current state is recorded in the report as-is. No exceptions — runaway dialogue is how a $2 audit becomes a $20 audit.

**5. Dialogue Log**

All inter-model communication is logged in a `dialogue_log.jsonl` file alongside the audit report. Each line records: timestamp, from, to, type, content, and token count. This serves two purposes:
- **Debugging:** If the audit produces a bad result, you can trace how the models talked to each other
- **Optimization:** Over time, patterns in the dialogue log reveal which follow-ups and escalations are consistently valuable vs. which are noise, allowing you to tune the limits

### Final Output — Consolidated Audit Report

All layers feed into a single report:

```
audit_report_[project-name]_[date].md

## Summary
- Project: [name]
- Date: [date]
- Overall health: [score or rating]
- Critical issues: [count]
- Major issues: [count]
- Minor issues: [count]

## Mechanical Findings
[From Layer 0 — dead code, coverage gaps, etc.]

## Architectural Concerns
[From Layer 2 — Claude's analysis]

## Verification Results
[From Layer 3 — Codex's fact-checking of Claude's concerns]

## Recommended Actions
[Prioritized list of things to fix, grouped by severity]

## Contested Findings
[From Section 3.5 — disagreements between models + design_review concerns, both positions with evidence]

## Files to Review
[Specific files that need attention, with reasons]
```

This report can be used to:
- Create Kanban cards in the project tracker
- Feed into the next sprint planning
- Serve as the "before" snapshot for a cleanup effort

**Kanban card generation rules:**
- Mechanical findings and confirmed concerns → auto-create cards
- Contested Findings → **human triage required by default.** Exception: if a mechanical check (Layer 0) corroborates one side of the disagreement, auto-create a card noting both the mechanical evidence and the contested analysis
- `design_review` concerns → never auto-create cards (these are judgment calls, not bugs)

The `dialogue_log.jsonl` file is stored alongside the report for debugging and optimization.

---

## 4. Creation Mode (Same Framework, Different Entry Point)

> **Note: This section is a placeholder.** Creation mode will be fully specified in Phase 4 after the audit workflow is proven. The sketch below captures the intent, not the implementation details.

The core idea: the same critical thinking questions used in audit mode ("What problem is this solving? Is this the right approach? What are the edge cases?") should also be applied before building. When used for planning a new project, each layer adapts its inputs from "existing code" to "proposed spec" — but the multi-agent debate structure stays the same.

**What Phase 4 will define:**

- How Layer 0 mechanical checks apply to a PRD/spec (completeness validation, ambiguity detection)
- What Gemini's briefing looks like when summarizing a plan instead of a codebase
- How Claude's architectural skepticism applies to proposed designs vs. existing implementations
- How Codex verifies compatibility when extending existing projects
- Integration with Kiro's project setup flow (audit the plan → scaffold → audit the result)

---

## 5. Integration Points

### PAL / Zen MCP (CLI Orchestration)

The system uses PAL (formerly Zen MCP) with `clink` to orchestrate between CLIs. **Important: PAL is a hypothesis, not a given.** Phase 0 validates whether it can actually support this workflow before anything is built on top of it. If PAL can't reliably handle structured handoffs with role constraints, a custom orchestration script is the fallback.

Key configuration requirements (assuming Phase 0 succeeds):

- **DO NOT use default permissive flags.** The defaults (`--yolo`, `--dangerously-bypass-approvals-and-sandbox`) are too permissive. Audit mode should be read-only — agents analyze but don't modify.
- **Role prompts must enforce the funnel.** Each agent's role prompt must specify: what it receives, what it produces, and what it does NOT do (e.g., Claude does not read the full codebase).
- **Token budgets per layer.** Configure thinking budgets: low for Gemini summarization, high for Claude architectural analysis, low for Codex verification.

### Project Scaffolding

- The mechanical audit scripts should be included in the project scaffolding template so every project can be audited from day one.
- The project manifest (README manifest blocks via gen-manifest) is a required input for both audit and creation modes.

### Project Tracker / Kanban

- The audit report's "Recommended Actions" section should be parseable into Kanban cards.
- Card generation follows the triage rules defined in Section 3 (Final Output): confirmed findings auto-create, contested findings require human triage (unless corroborated by Layer 0), design review concerns never auto-create.

### GrepAI Search Logging (from earlier discussion)

- The search log data can inform which files are "high traffic" and should get extra scrutiny during audits.
- Files that agents search for frequently but that aren't in the manifest's entry points may indicate a manifest gap.

---

## 6. Technical Requirements

### Python Mechanical Toolkit

- Python 3.11+
- Dependencies: `vulture`, `pytest`, `pytest-cov`, `mypy`, `radon`, `httpx` (for endpoint testing)
- **Pinned versions required.** Ship a `requirements-audit.txt` (or dedicated group in `pyproject.toml`) pinning exact versions of all audit dependencies. Without this, results vary across machines and over time.
- Output: JSON (machine-readable for agents)
- Each script should be runnable independently or as a batch via a `run_audit.py` entry point
- The JSON report header must include: tool versions, Python version, timestamp, and project path for full reproducibility
- Scripts should work against any project in the ecosystem (not hardcoded to one project)

### PAL/clink Configuration (pending Phase 0 validation)

- Custom role prompts for each agent (Reader, Architect, Verifier)
- Restricted permissions (read-only for audit mode)
- Token budget configuration per role
- Custom handoff templates specifying what each agent passes to the next
- **Fallback:** If PAL doesn't meet requirements in Phase 0, replace with a Python orchestration script that calls each CLI sequentially and manages handoff files

### Report Format

- Markdown for human readability
- JSON sidecar for machine parsing (Kanban card generation, trend tracking)
- Stored in the project being audited (e.g., `audits/[date]/`)
- **Audit log index:** Each project maintains an `audits/AUDIT_LOG.jsonl` file. Each audit run appends one line. This enables trend tracking over time with zero overhead — no separate database or tracking system needed.

**AUDIT_LOG.jsonl schema:**
```json
{
  "date": "2026-02-19T14:30:00Z",
  "version": "4.0",
  "health_score": 72,
  "critical": 1,
  "major": 3,
  "minor": 5,
  "contested": 2,
  "design_review": 1,
  "layer0_stop": false,
  "dialogue_tokens": 3200,
  "total_api_cost_usd": 1.45,
  "tool_versions": {
    "vulture": "2.12",
    "pytest_cov": "5.0.0",
    "mypy": "1.14.0",
    "python": "3.12.1"
  }
}
```

---

## 7. Success Criteria

1. **Catches real issues.** Run against the three projects that shipped broken. Does the system identify the actual failures?
2. **Token efficient.** A full audit of a medium-sized project (50-100 files) should cost less than $2 in API calls, including dialogue overhead from Section 3.5 feedback loops (~5,000 tokens max). Audits stopped early by the Layer 0 stop condition should cost $0.
3. **Actionable output.** The report should produce specific, fixable findings — not vague "consider improving error handling" suggestions.
4. **Reusable across projects.** Works against any project with a README manifest block, regardless of tech stack (though Python-specific mechanical tools may need language-specific variants later).
5. **Integrates with existing workflow.** Audit findings feed into the Kanban board. No new tracking system needed.

---

## 8. Phased Implementation

### Phase 0 — PAL Validation (Spike)
Before building anything that depends on multi-CLI orchestration, validate that PAL/clink can actually do what we need. Set up PAL with all three CLIs (Claude Code, Gemini CLI, Codex CLI). Test: Can we pass a structured prompt to Gemini via clink and get a structured response back? Can we chain that output into Claude? Can Claude send a follow-up request back to Gemini (Section 3.5 bidirectional handoff)? Can we enforce read-only mode? Can we set token budgets per role? **Exit criteria:** A simple end-to-end test where Gemini summarizes a file, Claude critiques the summary and sends one follow-up request back to Gemini, Gemini responds, and Codex fact-checks one claim. If PAL can't do bidirectional handoffs reliably, the multi-model architecture needs to be reconsidered (possibly replaced with a custom orchestration script).

### Phase 1 — Mechanical Toolkit (MVP)
Build the three MVP scripts (`dead_code_check.py`, `coverage_gaps.py`, `endpoint_verify.py`). Test against 2-3 known projects (including the three that shipped broken). Validate that the JSON output is clean and useful. Ship with pinned `requirements-audit.txt`. **Exit criteria:** All three scripts produce valid JSON for at least 2 projects, and the report correctly identifies known issues in the broken projects.

*Note: Phase 0 and Phase 1 can run in parallel — they have no dependencies on each other.*

### Phase 1.5 — Mechanical Toolkit (Extended)
Add the remaining five scripts (`dependency_audit.py`, `type_check.py`, `structure_check.py`, `complexity_check.py`, `manifest_gap_check.py`). Only begin after Phase 1 exit criteria are met.

### Phase 2 — Single-Model Audit
Before adding multi-model orchestration, test the workflow with just Claude CLI reading the mechanical report + codebase. Establish baseline for quality and cost. This is the control group — Phase 3 must demonstrably improve on Phase 2's results to justify the added complexity.

### Phase 3 — PAL Integration
Set up PAL/clink with role prompts. Implement the full funnel: Gemini reads → Claude critiques → Codex verifies. Compare quality and cost against Phase 2 baseline. If the multi-model approach doesn't meaningfully outperform single-model, simplify.

### Phase 4 — Creation Mode
Adapt the workflow for pre-build planning. Fully specify Section 4 of this PRD. Integrate with Kiro's project setup flow. Gemini should also research similar existing projects/libraries to inform the plan at this stage.

### Phase 5 — Automation, Integration & Multi-Language
Kanban card auto-generation from audit reports. Search log integration for high-traffic file detection. Trend tracking via `AUDIT_LOG.jsonl`. Begin adding JavaScript/TypeScript mechanical tooling (ESLint, TypeScript strict mode, dead code detection via `ts-prune`) for multi-language projects.

---

## 9. Open Questions

### Resolved by Codex CLI Review (v1.1)

1. ~~MVP subset~~ → **Resolved.** Phase 1 is three scripts with explicit exit criteria. Remaining four scripts deferred to Phase 1.5.
2. ~~Concern inflation~~ → **Resolved.** Claude capped at 7 concerns per audit, force-ranked, each requiring a "verify by" statement.
3. ~~Multi-language~~ → **Resolved.** Python-only for Phases 1-4. Multi-language deferred to Phase 5 as an acknowledged risk.
4. ~~Reproducibility~~ → **Resolved.** Pinned `requirements-audit.txt` and tool version logging in report headers.
5. ~~Audit data storage~~ → **Resolved.** `audits/AUDIT_LOG.jsonl` per project for trend tracking.

### Resolved by Claude CLI Review (v2.0)

6. ~~Three-model split~~ → **Resolved.** Prove with Phase 2 (single-model) first. The three-model split is a hypothesis — Phase 2 establishes the baseline, Phase 3 must demonstrably beat it. If it doesn't, simplify.
7. ~~2,000-token briefing target~~ → **Resolved.** 2,000 tokens is the starting target. Adjust after the first real audit run based on whether Claude has enough context to produce useful concerns.
8. ~~Gemini researching similar projects~~ → **Resolved.** Yes, but deferred to Phase 4 (Creation Mode). Not relevant for audit mode.
9. ~~Diff between audit runs~~ → **Resolved.** `AUDIT_LOG.jsonl` enables this. Each run logs issue counts by severity, so trends and regressions are visible by comparing lines.
10. ~~Audit cadence~~ → **Resolved.** On-demand until trust in the system is established. Move to per-release once the team is confident in the output quality. No forced cadence — audits should happen when there's a reason, not on a schedule.

### Resolved by Codex CLI Review v2 (v4.0)

11. ~~Contested Findings → Kanban~~ → **Resolved.** Human triage required by default. Exception: if Layer 0 mechanical checks corroborate one side, auto-create card with evidence. Design review concerns never auto-create cards.
12. ~~Phase 1.5 script count~~ → **Resolved.** Five scripts, not four. `manifest_gap_check.py` included.
13. ~~Type check fallback~~ → **Resolved.** Projects without typing config run `type_check.py` in basic mode (errors only). Missing config is itself a `structure_check` finding.
14. ~~AUDIT_LOG schema~~ → **Resolved.** Formal JSON schema defined in Section 6 (Report Format).
15. ~~Non-mechanical concerns~~ → **Resolved.** Claude tags concerns as `mechanical_verify` or `design_review`. Design concerns skip Codex, go straight to Contested Findings. Still count toward 7-concern cap.

### Resolved by Claude CLI Final Review (v4.1)

16. ~~PAL bidirectional handoffs~~ → **Resolved.** Phase 0 answers this empirically. If PAL only supports linear chains, the fallback Python orchestrator handles bidirectional via a message queue file pattern.
17. ~~Dialogue limits~~ → **Resolved.** Current limits (2 follow-ups, 3 escalations, ~5,000 tokens) are the starting point. Too conservative is better than too generous — loosen after reviewing dialogue logs from the first real audits.
18. ~~Manifest anchor format~~ → **Resolved.** gen-manifest already produces `<!-- MANIFEST:AUTO:START -->` / `<!-- MANIFEST:AUTO:END -->` anchors. No changes needed to gen-manifest.

### No open questions remain. PRD is ready for implementation.

---

## 10. Context & Background

This PRD emerged from a conversation about AI agent navigation across Erik's 30+ project ecosystem. The core insight: the same critical thinking framework should apply whether you're building something new or verifying something existing. The questions are the same — "what's the problem, how are we solving it, is this efficient, what are the edge cases" — just pointed in different directions.

The multi-CLI approach was inspired by exploring PAL/Zen MCP for CLI orchestration, combined with Erik's existing four-tier AI hierarchy (Conductor / Super Manager / Floor Manager / Workers) and his philosophy of "intelligence in the checklist, not the prompt."

Related projects and systems:
- **Project Scaffolding** — Template propagation, README manifest block generation via gen-manifest
- **Project Tracker** — Kanban board, task management
- **AI Navigation System** — Root index + per-project manifest blocks (see separate agent briefing)
- **GrepAI Search Logging** — Agent search behavior analytics (in progress)

### Review History

- **v1.0** — Initial draft (Claude Opus, claude.ai)
- **v1.1** — Revised with Codex CLI feedback: MVP scoping, concern inflation controls, reproducibility requirements, audit index, multi-language risk acknowledgment
- **v2.0** — Revised with Claude CLI feedback: manifest references updated to gen-manifest README blocks, Creation Mode marked as Phase 4 placeholder, Phase 0 added for PAL validation spike, all open questions resolved, PAL treated as hypothesis to prove not assumption to build on
- **v3.0** — Added Collaboration Protocol (Section 3.5): bidirectional feedback loops, disagreement protocol with Contested Findings, conversation token limits, dialogue logging. Added anti-sycophancy mechanical verification requirement to Codex layer. Gemini CLI feedback incorporated (search log manifest gap detection, Codex sandbox advantage). Phase 0 updated to test bidirectional handoffs.
- **v4.0** — Codex CLI review v2: Manifest anchor specification, Layer 0 stop condition for critical failures, non-mechanical `design_review` concern type, Contested Findings Kanban triage rules, formal AUDIT_LOG.jsonl schema, type check fallback for projects without typing config, Phase 1.5 script count corrected to five.
- **v4.1 (Final)** — Claude CLI final review: Corrected manifest anchors to actual gen-manifest format (`MANIFEST:AUTO:START/END`), resolved all remaining open questions, cleaned up Agent Hub note, marked PRD as approved and ready for Kiro.
