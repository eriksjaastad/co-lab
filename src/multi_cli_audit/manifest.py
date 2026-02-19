import os
import re
from typing import Optional, Dict, List, Tuple
from .models import ProjectManifest

class ManifestParser:
    ANCHOR_START = "<!-- MANIFEST:AUTO:START -->"
    ANCHOR_END = "<!-- MANIFEST:AUTO:END -->"

    def parse(self, project_path: str) -> ProjectManifest:
        readme_path = os.path.join(project_path, "README.md")
        if not os.path.exists(readme_path):
            return self._empty_manifest()
        
        with open(readme_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        manifest_content = self._extract_manifest_block(content)
        if manifest_content:
            return self._parse_content(manifest_content)
        else:
            return self._parse_content(content)

    def _empty_manifest(self) -> ProjectManifest:
        return ProjectManifest(
            purpose="",
            status="",
            entry_points=[],
            commands={}
        )

    def _extract_manifest_block(self, content: str) -> Optional[str]:
        start = content.find(self.ANCHOR_START)
        end = content.find(self.ANCHOR_END)
        if start != -1 and end != -1:
            return content[start + len(self.ANCHOR_START):end].strip()
        return None

    def _parse_content(self, content: str) -> ProjectManifest:
        lines = content.split('\n')
        sections: Dict[str, List[str]] = {}
        current_section = None
        
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('#'):
                header = stripped.lstrip('#').strip().lower()
                current_section = header
                if current_section not in sections:
                    sections[current_section] = []
            elif current_section:
                if stripped:
                    sections[current_section].append(stripped)
        
        purpose = self._extract_purpose(sections)
        status = self._extract_status(sections)
        entry_points = self._extract_entry_points(sections)
        commands = self._extract_commands(sections)
        
        return ProjectManifest(
            purpose=purpose,
            status=status,
            entry_points=entry_points,
            commands=commands
        )

    def _extract_purpose(self, sections: Dict[str, List[str]]) -> str:
        for key in sections:
            if "purpose" in key:
                return " ".join(sections[key])
        return ""

    def _extract_status(self, sections: Dict[str, List[str]]) -> str:
        for key in sections:
            if "status" in key:
                return " ".join(sections[key])
        return ""

    def _extract_entry_points(self, sections: Dict[str, List[str]]) -> List[str]:
        entry_points = []
        for key in sections:
            if "entry points" in key:
                for line in sections[key]:
                    # Handle bullet points
                    clean = line.lstrip('-*').strip()
                    # Handle code blocks?
                    if clean.startswith('`') and clean.endswith('`'):
                        clean = clean[1:-1]
                    if clean:
                        entry_points.append(clean)
        return entry_points

    def _extract_commands(self, sections: Dict[str, List[str]]) -> Dict[str, str]:
        commands = {}
        for key in sections:
            if "commands" in key:
                for line in sections[key]:
                    # Expect "name: command" or "- name: command"
                    clean = line.lstrip('-*').strip()
                    if ':' in clean:
                        name, cmd = clean.split(':', 1)
                        commands[name.strip()] = cmd.strip()
        return commands
