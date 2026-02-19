import json
from typing import Dict, Any

class PALOrchestratorMock:
    def chain_handoff(self, from_cli: str, to_cli: str, data: Dict[str, Any]) -> str:
        # Mocking the clink handoff
        prompt = f"From: {from_cli}" + chr(10) + f"To: {to_cli}" + chr(10) + f"Data: {json.dumps(data, indent=2)}" + chr(10)
        print(f"DEBUG: Chaining prompt from {from_cli} to {to_cli}")
        return prompt

    def bidirectional_handoff(self, agent_a: str, agent_b: str, initial_data: Dict[str, Any]) -> Dict[str, Any]:
        # Mock Gemini -> Claude -> Gemini
        # 1. Gemini reads
        briefing = {"purpose": "audit", "summary": "Found 3 issues"}
        
        # 2. Handoff to Claude
        claude_input = self.chain_handoff("Gemini", "Claude", briefing)
        
        # 3. Claude asks follow-up
        follow_up = "Why is auth.py not tested?"
        
        # 4. Handoff back to Gemini
        gemini_input = self.chain_handoff("Claude", "Gemini", {"question": follow_up})
        
        # 5. Gemini responds
        response = "auth.py is missing from entry points in manifest."
        
        return {"result": response}
