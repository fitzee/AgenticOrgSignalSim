from typing import List, Dict, Any
from agent_base import Agent


class ReleaseManagerAgent(Agent):
    """
    ReleaseManagerAgent manages deployments, validates release readiness, and coordinates rollbacks.
    """

    def perceive_signals(self, signals: List[Dict[str, Any]]) -> None:
        """
        Process incoming signals and update internal memory or state.
        """
        for signal in signals:
            if signal["type"] in ["deployment_started", "rollback_requested"]:
                self.memory.append(signal)

    def decide_action(self) -> Dict[str, Any]:
        """
        Decide the next action based on internal state and memory.
        Returns a signal to be emitted.
        """
        if self.memory:
            release_signal = self.memory.pop(0)  # Process the first release-related signal in memory
            signal_data = release_signal.get("signal", release_signal)  # Handle both old and new memory format
            signal_type = signal_data.get("type")
            if not signal_type:
                return None  # Skip signals without type
            ticket_id = signal_data.get("tags", {}).get("ticket_id", "UNKNOWN")
            if signal_type == "deployment_started":
                return self.emit_signal(
                    signal_type="release_validated",
                    tags={
                        "actor": self.agent_id,
                        "ticket_id": ticket_id,
                        "llm_trace": "Validated release readiness after deployment started."
                    },
                    impact_description=f"{self.agent_id} validated the release for ticket {ticket_id}.",
                    confidence_score=0.93,
                )
            elif signal_type == "rollback_requested":
                return self.emit_signal(
                    signal_type="rollback_coordinated",
                    tags={
                        "actor": self.agent_id,
                        "ticket_id": ticket_id,
                        "llm_trace": "Coordinated rollback due to deployment issues."
                    },
                    impact_description=f"{self.agent_id} coordinated a rollback for ticket {ticket_id}.",
                    confidence_score=0.91,
                )
        return None