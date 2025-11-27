import random
from typing import List, Dict, Any
from agent_base import Agent


class ProductManagerAgent(Agent):
    """
    ProductManagerAgent initiates roadmap features, balances bugs vs. features,
    and can close tickets as "won't fix."
    Now implements proactive product management activities.
    """

    def __init__(self, agent_id: str, llm_integration=None):
        super().__init__(agent_id, llm_integration)
        self.personality = {
            "traits": ["customer-focused", "strategic", "data-driven"],
            "communication_style": "business and clear",
            "stress_response": "prioritizes based on business impact",
            "work_style": "collaborative and analytical"
        }
        self.state.update({
            "workload": 0,
            "active_features": set(),
            "roadmap_items": []
        })

    def perceive_signals(self, signals: List[Dict[str, Any]]) -> None:
        """
        Process incoming signals and update internal memory or state.
        """
        for signal in signals:
            # Listen for more signal types
            if signal["type"] in ["ticket_assigned", "feature_initiated", "bugfix_deployed", 
                                "customer_report_received", "service_unavailable", "error_rate_spike",
                                "feature_development_started", "postmortem_triggered"]:
                self.memory.append(signal)
                self.state["workload"] += 1

    def decide_action(self) -> Dict[str, Any]:
        """
        Decide the next action based on internal state and memory.
        Returns a signal to be emitted.
        """
        if not self.memory:
            # Proactive behavior: Product managers can generate signals based on their product activities
            if random.random() < 0.25:  # 25% chance to be proactive
                proactive_actions = [
                    ("feature_initiated", "initiated a new feature based on roadmap"),
                    ("customer_report_received", "received customer feedback"),
                    ("postmortem_triggered", "triggered postmortem for recent incident"),
                    ("roadmap_updated", "updated product roadmap"),
                    ("feature_prioritized", "prioritized feature development")
                ]
                action_type, action_desc = random.choice(proactive_actions)
                service_name = random.choice(["auth-api", "db-service", "payment-gateway", "user-service"])
                
                if self.llm_integration:
                    impact_description = self.llm_integration.generate_impact_description(
                        agent_type="ProductManagerAgent",
                        context={"action": action_desc, "service": service_name, "type": "proactive"}
                    )
                else:
                    impact_description = f"{self.agent_id} {action_desc} for {service_name}."
                
                return self.emit_signal(
                    signal_type=action_type,
                    tags={"actor": self.agent_id, "service_name": service_name, "type": "proactive"},
                    impact_description=impact_description,
                    confidence_score=0.9,
                )
            return None
            
        signal = self.memory.pop(0)  # Process the first signal in memory
        signal_data = signal.get("signal", signal)  # Handle both old and new memory format
        signal_type = signal_data.get("type")
        if not signal_type:
            return None  # Skip signals without type
        ticket_id = signal_data.get("tags", {}).get("ticket_id", signal_data.get("tags", {}).get("feature_id", "UNKNOWN"))
        
        # Avoid duplicate handling
        if ticket_id in self.state["active_features"]:
            return None

        if signal_type == "feature_initiated":
            # Handle feature prioritization and planning
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="ProductManagerAgent",
                    context={"action": "prioritizing feature", "ticket_id": ticket_id, "step": "planning"}
                )
            else:
                impact_description = f"{self.agent_id} prioritized feature development for ticket {ticket_id}."
            
            return self.emit_signal(
                signal_type="feature_prioritized",
                tags={"actor": self.agent_id, "ticket_id": ticket_id, "step": "planning"},
                impact_description=impact_description,
                confidence_score=0.9,
            )
            
        elif signal_type == "bugfix_deployed":
            # Monitor bugfix impact and customer satisfaction
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="ProductManagerAgent",
                    context={"action": "monitoring bugfix impact", "ticket_id": ticket_id, "step": "post_deployment"}
                )
            else:
                impact_description = f"{self.agent_id} monitoring customer impact of bugfix for ticket {ticket_id}."
            
            return self.emit_signal(
                signal_type="customer_impact_monitoring",
                tags={"actor": self.agent_id, "ticket_id": ticket_id, "step": "monitoring"},
                impact_description=impact_description,
                confidence_score=0.85,
            )
            
        elif signal_type == "customer_report_received":
            # Process customer feedback and create feature request
            feature_id = f"FEATURE_{random.randint(100, 999)}"
            
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="ProductManagerAgent",
                    context={"action": "creating feature request from customer feedback", "feature_id": feature_id}
                )
            else:
                impact_description = f"{self.agent_id} created feature request {feature_id} based on customer feedback."
            
            return self.emit_signal(
                signal_type="feature_initiated",
                tags={"actor": self.agent_id, "feature_id": feature_id, "source": "customer_feedback"},
                impact_description=impact_description,
                confidence_score=0.9,
            )
            
        elif signal_type in ["service_unavailable", "error_rate_spike"]:
            # Customer-impacting issues - trigger postmortem
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="ProductManagerAgent",
                    context={"action": "triggering postmortem for customer impact", "issue": signal_type}
                )
            else:
                impact_description = f"{self.agent_id} triggered postmortem due to customer impact from {signal_type}."
            
            return self.emit_signal(
                signal_type="postmortem_triggered",
                tags={"actor": self.agent_id, "issue_type": signal_type, "reason": "customer_impact"},
                impact_description=impact_description,
                confidence_score=0.95,
            )
            
        elif signal_type == "feature_development_started":
            # Monitor feature development progress
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="ProductManagerAgent",
                    context={"action": "monitoring feature development", "ticket_id": ticket_id, "step": "development"}
                )
            else:
                impact_description = f"{self.agent_id} monitoring development progress for ticket {ticket_id}."
            
            return self.emit_signal(
                signal_type="feature_progress_monitoring",
                tags={"actor": self.agent_id, "ticket_id": ticket_id, "step": "monitoring"},
                impact_description=impact_description,
                confidence_score=0.85,
            )
        
        # Reduce workload after processing
        self.state["workload"] = max(0, self.state["workload"] - 1)
        return None