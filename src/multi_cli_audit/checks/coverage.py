import subprocess
import json
import os
import sys
import tempfile
from typing import List, Optional
from ..models import MechanicalFinding, Severity, Category, ProjectManifest

class CoverageCheck:
    def run(self, project_path: str, manifest: ProjectManifest, output_dir: Optional[str] = None) -> List[MechanicalFinding]:
        if output_dir is None:
            output_dir = tempfile.mkdtemp(prefix="audit_cov_")

        report_path = os.path.join(output_dir, "coverage.json")
        abs_report_path = os.path.abspath(report_path)

        # Ensure clean state
        if os.path.exists(abs_report_path):
            try:
                os.remove(abs_report_path)
            except OSError:
                pass

        cmd = [sys.executable, "-m", "pytest", "--cov=.", f"--cov-report=json:{abs_report_path}"]

        try:
            result = subprocess.run(
                cmd,
                cwd=project_path,
                capture_output=True,
                text=True,
                check=False
            )

            # Check for catastrophic failure (3.1, 3.3)
            # 0: Passed, 1: Failed (assertions), 5: No tests collected
            if result.returncode not in [0, 1, 5]:
                return [MechanicalFinding(
                    file="pytest",
                    line=0,
                    severity=Severity.ERROR,
                    category=Category.TEST_FAILURE,
                    description=f"Pytest failed to execute (exit code {result.returncode}). Stderr: {result.stderr[:500]}",
                    tool="pytest"
                )]

            if not os.path.exists(abs_report_path):
                if result.returncode == 5:
                    return [MechanicalFinding(
                        file="pytest",
                        line=0,
                        severity=Severity.WARNING,
                        category=Category.TEST_FAILURE,
                        description="No tests collected.",
                        tool="pytest"
                    )]
                else:
                     return [MechanicalFinding(
                        file="pytest",
                        line=0,
                        severity=Severity.ERROR,
                        category=Category.TEST_FAILURE,
                        description=f"Coverage report not generated. Return code {result.returncode}",
                        tool="pytest"
                    )]

            with open(abs_report_path, 'r') as f:
                data = json.load(f)

            findings = []
            files = data.get("files", {})
            for fname, stats in files.items():
                summary = stats.get("summary", {})
                percent = summary.get("percent_covered", 0)

                # Report 0% coverage
                if percent == 0:
                    is_entry_point = False
                    for ep in manifest.entry_points:
                        if ep in fname or fname in ep:
                            is_entry_point = True
                            break

                    severity = Severity.ERROR if is_entry_point else Severity.WARNING

                    findings.append(MechanicalFinding(
                        file=fname,
                        line=1,
                        severity=severity,
                        category=Category.COVERAGE_GAP,
                        description=f"0% coverage for file {fname}",
                        tool="pytest-cov",
                        evidence={"percent": 0}
                    ))

            # Cleanup temp dir
            try:
                os.remove(abs_report_path)
                if output_dir.startswith(tempfile.gettempdir()):
                    os.rmdir(output_dir)
            except OSError:
                pass

            return findings

        except Exception as e:
            return [MechanicalFinding(
                file="pytest",
                line=0,
                severity=Severity.ERROR,
                category=Category.TEST_FAILURE,
                description=f"Exception running coverage: {str(e)}",
                tool="pytest-cov"
            )]
