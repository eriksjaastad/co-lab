from typing import List, Dict, Any
from .models import MechanicalReport, Severity, Category, AuditLogEntry, RatingBand, ProjectManifest
import datetime
import os

class ReportGenerator:
    def generate_markdown(self, report: MechanicalReport, manifest: ProjectManifest, 
                         health_score: int, rating: RatingBand) -> str:
        project_name = os.path.basename(report.header.project_path)
        date_str = report.header.timestamp[:10]
        
        # Count severities
        critical = len([f for f in report.findings if f.severity == Severity.ERROR])
        major = len([f for f in report.findings if f.severity == Severity.WARNING])
        minor = len([f for f in report.findings if f.severity == Severity.INFO])
        
        lines = [
            f"# Audit Report: {project_name}",
            "",
            "## Summary",
            f"- **Project:** {project_name}",
            f"- **Date:** {date_str}",
            f"- **Overall Health Score:** {health_score}/100 ({rating.value})",
            f"- **Critical Issues:** {critical}",
            f"- **Major Issues:** {major}",
            f"- **Minor Issues:** {minor}",
            "",
            "## Mechanical Findings",
            ""
        ]
        
        if not report.findings:
            lines.append("No mechanical findings.")
        else:
            for f in report.findings:
                sev_label = f.severity.value.upper()
                lines.append(f"### {f.category.value.replace('_', ' ').title()}: {f.file}:{f.line}")
                lines.append(f"- **Severity:** {sev_label}")
                lines.append(f"- **Description:** {f.description}")
                lines.append(f"- **Concern ID:** `{f.concern_id}`")
                lines.append("")

        lines.extend([
            "## Architectural Concerns",
            "(Phase 2 single-model analysis placeholder)",
            "",
            "## Recommended Actions",
            ""
        ])
        
        # Simple prioritization
        sorted_findings = sorted(report.findings, key=lambda x: (0 if x.severity == Severity.ERROR else (1 if x.severity == Severity.WARNING else 2)))
        
        if not sorted_findings:
            lines.append("No actions recommended at this time.")
        else:
            for i, f in enumerate(sorted_findings, 1):
                priority = "HIGH" if f.severity == Severity.ERROR else ("MEDIUM" if f.severity == Severity.WARNING else "LOW")
                lines.append(f"{i}. **[{priority}]** {f.description} (See `{f.concern_id}`)")
        
        lines.extend([
            "",
            "## Files to Review",
            ""
        ])
        
        files_to_review = sorted(list(set(f.file for f in report.findings if f.file != "orchestrator")))
        for f in files_to_review:
            lines.append(f"- {f}")
            
        return chr(10).join(lines)

    def generate_json_sidecar(self, report: MechanicalReport, health_score: int, rating: RatingBand) -> Dict[str, Any]:
        data = report.to_dict()
        data["summary"] = {
            "health_score": health_score,
            "health_rating": rating.value,
            "issue_counts": {
                "critical": len([f for f in report.findings if f.severity == Severity.ERROR]),
                "major": len([f for f in report.findings if f.severity == Severity.WARNING]),
                "minor": len([f for f in report.findings if f.severity == Severity.INFO])
            }
        }
        return data
