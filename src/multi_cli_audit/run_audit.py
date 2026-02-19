import datetime
import sys
import os
import subprocess
import json
from typing import List, Dict, Any
from .models import MechanicalReport, ReportHeader, MechanicalFinding, Severity, Category, ProjectManifest, AuditLogEntry, RatingBand
from .manifest import ManifestParser
from .checks.dead_code import DeadCodeCheck
from .checks.coverage import CoverageCheck
from .checks.endpoint import EndpointVerifyCheck
from .checks.import_check import ImportCheck
from .layout import AuditLayoutManager
from .audit_log import AuditLogManager
from .report import ReportGenerator
from .readonly import ReadOnlyFileSystem

class AuditOrchestrator:
    def run(self, project_path: str, use_readonly: bool = True) -> MechanicalReport:
        layout = AuditLayoutManager(project_path)
        log_manager = AuditLogManager()
        report_gen = ReportGenerator()
        manifest_parser = ManifestParser()

        manifest = manifest_parser.parse(project_path)
        run_dir = layout.ensure_run_directory()

        write_log = layout.get_write_attempts_log_path()
        ro = None
        if use_readonly:
            allowed = [run_dir, layout.audits_root, "/tmp", "/var/folders"]
            ro = ReadOnlyFileSystem(allowed, write_log)
            ro.enable()

        try:
            findings: List[MechanicalFinding] = []

            checks = [
                ("import_check", ImportCheck()),
                ("dead_code", DeadCodeCheck()),
                ("coverage", CoverageCheck()),
                ("endpoint", EndpointVerifyCheck())
            ]

            tool_versions = self._get_tool_versions()
            stop_triggered = False

            for name, check in checks:
                if stop_triggered:
                    break

                try:
                    if name == "import_check":
                        new_findings = check.run(project_path, manifest)
                    elif name == "dead_code":
                        new_findings = check.run(project_path)
                    elif name == "coverage":
                        new_findings = check.run(project_path, manifest, output_dir=run_dir)
                    elif name == "endpoint":
                        new_findings = check.run(project_path, manifest, safe_mode=True)
                    else:
                        new_findings = []

                    findings.extend(new_findings)

                    if self._check_stop_condition(new_findings):
                        stop_triggered = True

                except Exception as e:
                    findings.append(MechanicalFinding(
                        file="orchestrator",
                        line=0,
                        severity=Severity.ERROR,
                        category=Category.CONFIG_ERROR,
                        description=f"Check {name} failed: {e}",
                        tool="orchestrator"
                    ))

            header = ReportHeader(
                tool_versions=tool_versions,
                python_version=sys.version.split()[0],
                timestamp=datetime.datetime.now().isoformat(),
                project_path=project_path
            )

            mech_report = MechanicalReport(header=header, findings=findings)

            # Save mechanical report
            mech_report_path = layout.get_mechanical_report_path()
            with open(mech_report_path, "w", encoding="utf-8") as f:
                f.write(mech_report.to_json())

            # Health Score
            critical = len([f for f in findings if f.severity == Severity.ERROR])
            major = len([f for f in findings if f.severity == Severity.WARNING])
            minor = len([f for f in findings if f.severity == Severity.INFO])

            health_score = AuditLogEntry.calculate_health_score(critical, major, minor)
            rating = AuditLogEntry.get_rating_band(health_score)

            # Generate Reports
            md_report = report_gen.generate_markdown(mech_report, manifest, health_score, rating)
            md_path = layout.get_markdown_report_path()
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md_report)

            json_sidecar = report_gen.generate_json_sidecar(mech_report, health_score, rating)
            json_path = layout.get_json_sidecar_path()
            with open(json_path, "w", encoding="utf-8") as f:
                f.write(json.dumps(json_sidecar, indent=2))

            # Log run
            log_entry = AuditLogEntry(
                date=header.timestamp,
                version="0.1.0",
                health_score=health_score,
                critical=critical,
                major=major,
                minor=minor,
                contested=0,
                design_review=0,
                layer0_stop=stop_triggered,
                dialogue_tokens=0,
                total_api_cost_usd=0.0,
                tool_versions=tool_versions,
                health_rating=rating
            )
            log_manager.append_audit_log(project_path, log_entry)

            return mech_report

        finally:
            if ro:
                ro.disable()

    def _check_stop_condition(self, findings: List[MechanicalFinding]) -> bool:
        for f in findings:
            if f.category == Category.TEST_FAILURE and f.severity == Severity.ERROR:
                return True
            if f.category == Category.STARTUP_FAILURE and f.severity == Severity.ERROR:
                return True
            if f.category == Category.IMPORT_FAILURE and f.severity == Severity.ERROR:
                return True
        return False

    def _get_tool_versions(self) -> Dict[str, str]:
        versions = {}
        # Vulture
        try:
            res = subprocess.run([sys.executable, "-m", "vulture", "--version"], capture_output=True, text=True)
            if res.returncode == 0:
                versions["vulture"] = res.stdout.strip()
        except: pass
        # Pytest
        try:
            res = subprocess.run([sys.executable, "-m", "pytest", "--version"], capture_output=True, text=True)
            out = res.stdout.strip() or res.stderr.strip()
            import re
            m = re.search(r"pytest (\d+\.\d+\.\d+)", out)
            if m: versions["pytest"] = m.group(1)
        except: pass
        # Httpx
        try:
            import httpx
            versions["httpx"] = httpx.__version__
        except: pass
        return versions

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run mechanical audit")
    parser.add_argument("project_path", help="Path to project to audit")

    args = parser.parse_args()

    orchestrator = AuditOrchestrator()
    report = orchestrator.run(args.project_path)

    print(f"Audit complete. {len(report.findings)} findings.")
