from typing import List, Dict, Any
from agent_base import Agent


class SecurityAnalystAgent(Agent):
    """
    SecurityAnalystAgent scans for vulnerabilities, monitors for suspicious behavior,
    and raises and mitigates security incidents.
    """

    def perceive_signals(self, signals: List[Dict[str, Any]]) -> None:
        """
        Process incoming signals and update internal memory or state.
        """
        for signal in signals:
            if signal["type"] in ["suspicious_activity_detected", "vulnerability_reported"]:
                self.memory.append(signal)

    def decide_action(self) -> Dict[str, Any]:
        """
        Decide the next action based on internal state and memory.
        Returns a signal to be emitted.
        """
        if self.memory:
            security_signal = self.memory.pop(0)  # Process the first security-related signal in memory
            signal_data = security_signal.get("signal", security_signal)  # Handle both old and new memory format
            signal_type = signal_data.get("type")
            if not signal_type:
                return None  # Skip signals without type
            ticket_id = signal_data.get("tags", {}).get("ticket_id", "UNKNOWN")
            if signal_type == "suspicious_activity_detected":
                return self.emit_signal(
                    signal_type="incident_mitigated",
                    tags={
                        "actor": self.agent_id,
                        "ticket_id": ticket_id,
                        "llm_trace": "Mitigated suspicious activity after analysis."
                    },
                    impact_description=f"{self.agent_id} mitigated a security incident for ticket {ticket_id}.",
                    confidence_score=0.92,
                )
            elif signal_type == "vulnerability_reported":
                return self.emit_signal(
                    signal_type="vulnerability_resolved",
                    tags={
                        "actor": self.agent_id,
                        "ticket_id": ticket_id,
                        "llm_trace": "Resolved reported vulnerability after scanning."
                    },
                    impact_description=f"{self.agent_id} resolved a vulnerability for ticket {ticket_id}.",
                    confidence_score=0.94,
                )
        return None