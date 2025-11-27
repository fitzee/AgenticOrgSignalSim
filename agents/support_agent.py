import random
from typing import List, Dict, Any
from agent_base import Agent


class SupportAgent(Agent):
    """
    SupportAgent handles ticket creation, triage, and escalation.
    Now implements proper escalation chains and multi-step processing.
    """

    def __init__(self, agent_id: str, llm_integration=None):
        super().__init__(agent_id, llm_integration)
        self.personality = {
            "traits": ["customer-focused", "methodical", "escalation-happy"],
            "communication_style": "professional and clear",
            "stress_response": "escalates quickly under pressure",
            "work_style": "follows procedures strictly"
        }
        self.state.update({
            "workload": 0,
            "escalation_threshold": 0.7,
            "handled_tickets": set()
        })

    def perceive_signals(self, signals: List[Dict[str, Any]]) -> None:
        """
        Process incoming signals and update internal memory or state.
        """
        for signal in signals:
            # Listen for more signal types
            if signal["type"] in ["ticket_raised", "ticket_assigned", "customer_report_received", 
                                "service_unavailable", "error_rate_spike", "ack_received"]:
                self.memory.append(signal)
                self.state["workload"] += 1

    def decide_action(self) -> Dict[str, Any]:
        """
        Decide the next action based on internal state and memory.
        Returns a signal to be emitted.
        """
        if not self.memory:
            return None
            
        signal = self.memory.pop(0)  # Process the first signal in memory
        signal_data = signal.get("signal", signal)  # Handle both old and new memory format
        signal_type = signal_data.get("type")
        if not signal_type:
            return None  # Skip signals without type
        ticket_id = signal_data.get("tags", {}).get("ticket_id", "UNKNOWN")
        
        # Avoid duplicate handling
        if ticket_id in self.state["handled_tickets"]:
            return None

        if signal_type == "ticket_raised":
            # Step 1: Acknowledge the ticket
            self.state["handled_tickets"].add(ticket_id)
            
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="SupportAgent",
                    context={"action": "acknowledging ticket", "ticket_id": ticket_id, "step": "initial triage"}
                )
            else:
                impact_description = f"{self.agent_id} acknowledged ticket {ticket_id} and began initial triage."
            
            return self.emit_signal(
                signal_type="ticket_acknowledged",
                tags={"actor": self.agent_id, "ticket_id": ticket_id, "step": "triage"},
                impact_description=impact_description,
                confidence_score=0.9,
            )
            
        elif signal_type == "ticket_acknowledged":
            # Step 2: Assess severity and decide on escalation
            severity = signal_data["tags"].get("severity", "low")
            
            if severity in ["high", "critical"] or self.state["workload"] > 5:
                # Escalate to SRE
                if self.llm_integration:
                    impact_description = self.llm_integration.generate_impact_description(
                        agent_type="SupportAgent",
                        context={"action": "escalating to SRE", "ticket_id": ticket_id, "reason": f"severity: {severity}"}
                    )
                else:
                    impact_description = f"{self.agent_id} escalated ticket {ticket_id} to SRE due to {severity} severity."
                
                return self.emit_signal(
                    signal_type="escalation_triggered",
                    tags={"actor": self.agent_id, "ticket_id": ticket_id, "target": "SREAgent", "reason": severity},
                    impact_description=impact_description,
                    confidence_score=0.95,
                )
            else:
                # Try to resolve low severity tickets
                if self.llm_integration:
                    impact_description = self.llm_integration.generate_impact_description(
                        agent_type="SupportAgent",
                        context={"action": "resolving low severity ticket", "ticket_id": ticket_id}
                    )
                else:
                    impact_description = f"{self.agent_id} resolved ticket {ticket_id} as low severity issue."
                
                return self.emit_signal(
                    signal_type="ticket_resolved",
                    tags={"actor": self.agent_id, "ticket_id": ticket_id, "resolution": "low_severity"},
                    impact_description=impact_description,
                    confidence_score=0.85,
                )
                
        elif signal_type == "customer_report_received":
            # Create a new ticket from customer report
            new_ticket_id = f"TICKET_{random.randint(100, 999)}"
            
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="SupportAgent",
                    context={"action": "creating ticket from customer report", "ticket_id": new_ticket_id}
                )
            else:
                impact_description = f"{self.agent_id} created ticket {new_ticket_id} from customer report."
            
            return self.emit_signal(
                signal_type="ticket_raised",
                tags={"actor": self.agent_id, "ticket_id": new_ticket_id, "source": "customer_report"},
                impact_description=impact_description,
                confidence_score=0.9,
            )
            
        elif signal_type in ["service_unavailable", "error_rate_spike"]:
            # Create incident ticket for system issues
            incident_id = f"INC_{random.randint(100, 999)}"
            
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="SupportAgent",
                    context={"action": "creating incident ticket", "incident_id": incident_id, "issue": signal_type}
                )
            else:
                impact_description = f"{self.agent_id} created incident {incident_id} for {signal_type}."
            
            return self.emit_signal(
                signal_type="incident_created",
                tags={"actor": self.agent_id, "incident_id": incident_id, "issue_type": signal_type},
                impact_description=impact_description,
                confidence_score=0.95,
            )
        
        # Reduce workload after processing
        self.state["workload"] = max(0, self.state["workload"] - 1)
        return None