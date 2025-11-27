from typing import List, Dict, Any
from agent_base import Agent


class QAManagerAgent(Agent):
    """
    QAManagerAgent verifies fixes, detects test failures, and flags regressions pre-deployment.
    """

    def perceive_signals(self, signals: List[Dict[str, Any]]) -> None:
        """
        Process incoming signals and update internal memory or state.
        """
        for signal in signals:
            if signal["type"] in ["code_fix_deployed", "test_failure_detected"]:
                self.memory.append(signal)

    def decide_action(self) -> Dict[str, Any]:
        """
        Decide the next action based on internal state and memory.
        Returns a signal to be emitted.
        """
        if self.memory:
            qa_signal = self.memory.pop(0)  # Process the first QA-related signal in memory
            signal_data = qa_signal.get("signal", qa_signal)  # Handle both old and new memory format
            signal_type = signal_data.get("type")
            if not signal_type:
                return None  # Skip signals without type
            ticket_id = signal_data.get("tags", {}).get("ticket_id", "UNKNOWN")
            if signal_type == "test_failure_detected":
                return self.emit_signal(
                    signal_type="regression_flagged",
                    tags={
                        "actor": self.agent_id,
                        "ticket_id": ticket_id,
                        "llm_trace": "Detected regression during pre-deployment testing."
                    },
                    impact_description=f"{self.agent_id} flagged a regression for ticket {ticket_id}.",
                    confidence_score=0.9,
                )
            elif signal_type == "code_fix_deployed":
                return self.emit_signal(
                    signal_type="fix_verified",
                    tags={
                        "actor": self.agent_id,
                        "ticket_id": ticket_id,
                        "llm_trace": "Verified the fix for the reported issue."
                    },
                    impact_description=f"{self.agent_id} verified the fix for ticket {ticket_id}.",
                    confidence_score=0.95,
                )
        return None