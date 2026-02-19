import subprocess
import re
import os
import sys
from typing import List
from ..models import MechanicalFinding, Severity, Category

class DeadCodeCheck:
    def run(self, project_path: str) -> List[MechanicalFinding]:
        cmd = [sys.executable, "-m", "vulture", project_path, "--min-confidence", "80", "--exclude", "venv,.venv,__pycache__,.git"]
        
        whitelist_path = os.path.join(project_path, ".vulture-whitelist")
        if os.path.exists(whitelist_path):
            cmd.append(whitelist_path)
            
        try:
            # Capture output
            result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        except FileNotFoundError:
            return []

        findings = []
        # Regex for vulture output:
        # file.py:10: unused function 'foo' (60% confidence)
        pattern = re.compile(r"(.+):(\d+): (.+) \((\d+)% confidence\)")
        
        for line in result.stdout.split('\n'):
            line = line.strip()
            if not line:
                continue
                
            match = pattern.match(line)
            if match:
                file_path, line_num, desc, confidence = match.groups()
                
                # Check for in-code whitelist
                # file_path from vulture is relative to cwd (where script is run)
                # Ensure we can find the file
                abs_path = os.path.abspath(file_path)
                
                if self._is_whitelisted(abs_path, int(line_num)):
                    continue
                
                # Relativize path for report
                try:
                    rel_path = os.path.relpath(abs_path, project_path)
                except ValueError:
                    rel_path = file_path

                finding = MechanicalFinding(
                    file=rel_path,
                    line=int(line_num),
                    severity=Severity.WARNING,
                    category=Category.DEAD_CODE,
                    description=desc,
                    tool="vulture",
                    evidence={"confidence": int(confidence)}
                )
                findings.append(finding)
        
        return findings

    def _is_whitelisted(self, file_path: str, line_num: int) -> bool:
        if not os.path.exists(file_path):
            return False
            
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            idx = line_num - 1
            if idx < 0 or idx >= len(lines):
                return False
            
            # Check for inline comment
            if "# audit: whitelist" in lines[idx]:
                return True
            
            # Check for decorator on preceding lines
            # Scan backwards from line-1
            # Usually decorator is immediately above, but could be multiple
            scan_idx = idx - 1
            while scan_idx >= 0:
                line = lines[scan_idx].strip()
                if line.startswith("@audit_whitelist"):
                    return True
                if line.startswith("@"):
                    # Another decorator, keep scanning
                    scan_idx -= 1
                elif not line:
                     # Empty line, keep scanning?
                     scan_idx -= 1
                else:
                    # Found code or comment that isn't decorator
                    break
            
            return False
        except Exception:
            return False
