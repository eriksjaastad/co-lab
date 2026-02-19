import importlib.util
import subprocess
import sys
from typing import List
from ..models import MechanicalFinding, Severity, Category, ProjectManifest

class ImportCheck:
    def run(self, project_path: str, manifest: ProjectManifest) -> List[MechanicalFinding]:
        findings = []

        for entry_point in manifest.entry_points:
            # Derive module name from file path (e.g. "src/main.py" -> "src.main")
            module_name = entry_point.replace("/", ".").replace("\\", ".")
            if module_name.endswith(".py"):
                module_name = module_name[:-3]

            if not self._can_import(module_name, project_path):
                findings.append(MechanicalFinding(
                    file=entry_point,
                    line=0,
                    severity=Severity.ERROR,
                    category=Category.IMPORT_FAILURE,
                    description=f"Failed to import entry point '{entry_point}' (module: {module_name})",
                    tool="import_check"
                ))

        return findings

    def _can_import(self, module_name: str, project_path: str) -> bool:
        # First try importlib.util.find_spec (fast, no side effects)
        try:
            spec = importlib.util.find_spec(module_name)
            if spec is not None:
                return True
        except (ModuleNotFoundError, ValueError):
            pass

        # Fallback: run python -c "import <module>" in the project directory
        try:
            result = subprocess.run(
                [sys.executable, "-c", f"import {module_name}"],
                cwd=project_path,
                capture_output=True,
                text=True,
                check=False,
                timeout=10
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, Exception):
            return False
