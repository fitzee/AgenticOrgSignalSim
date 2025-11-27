import random
from typing import List, Dict, Any
from agent_base import Agent


class ProcessAgent(Agent):
    """
    ProcessAgent monitors signal flow across agents, triggers governance actions,
    and observes latency of actions over time.
    """

    def perceive_signals(self, signals: List[Dict[str, Any]]) -> None:
        """
        Process incoming signals and update internal memory or state.
        """
        for signal in signals:
            if signal["type"] in ["postmortem_triggered", "investigation_started"]:
                self.memory.append(signal)

    def decide_action(self) -> Dict[str, Any]:
        """
        Decide the next action based on internal state and memory.
        Returns a signal to be emitted.
        """
        if self.memory:
            governance_signal = self.memory.pop(0)  # Process the first governance-related signal in memory
            tags = governance_signal.get("tags", {})
            correlation_id = tags.get("correlation_id", "UNKNOWN")
            impact_descriptions = [
                f"{self.agent_id} triggered a postmortem for correlation ID {correlation_id}.",
                f"A postmortem has been initiated by {self.agent_id} for correlation ID {correlation_id}.",
                f"{self.agent_id} has started a postmortem process for correlation ID {correlation_id}.",
            ]
            return self.emit_signal(
                signal_type="postmortem_triggered",
                tags={"actor": self.agent_id, "correlation_id": correlation_id},
                impact_description=random.choice(impact_descriptions),
                confidence_score=0.92,
            )
        return None