import random
from typing import List, Dict, Any
from agent_base import Agent


class SREAgent(Agent):
    """
    SREAgent performs recovery actions, coordinates with other agents,
    and triggers postmortems when necessary.
    Now implements proper escalation response and investigation chains.
    """

    def __init__(self, agent_id: str, llm_integration=None):
        super().__init__(agent_id, llm_integration)
        self.personality = {
            "traits": ["risk-averse", "methodical", "technical"],
            "communication_style": "technical and direct",
            "stress_response": "calm under pressure",
            "work_style": "solo with occasional collaboration"
        }
        self.state.update({
            "workload": 0,
            "active_investigations": set(),
            "recently_handled_services": set()
        })

    def perceive_signals(self, signals: List[Dict[str, Any]]) -> None:
        """
        Process incoming signals and update internal memory or state.
        """
        for signal in signals:
            # Listen for more signal types
            if signal["type"] in ["escalation_triggered", "incident_created", "service_unavailable", 
                                "error_rate_spike", "db_connection_timeout", "autoscaling_triggered",
                                "investigation_started", "service_restarted"]:
                self.memory.append(signal)
                self.state["workload"] += 1

    def decide_action(self) -> Dict[str, Any]:
        """
        Decide the next action based on internal state and memory.
        Returns a signal to be emitted.
        """
        if not self.memory:
            # Proactive behavior: SRE agents can generate signals based on their monitoring
            if random.random() < 0.4:  # 40% chance to be proactive
                proactive_actions = [
                    ("service_monitoring", "monitoring service health"),
                    ("config_adjusted", "proactively adjusting configuration"),
                    ("autoscaling_triggered", "triggering autoscaling based on metrics"),
                    ("health_check_successful", "routine health check completed"),
                    ("incident_created", "detected potential issue during monitoring")
                ]
                action_type, action_desc = random.choice(proactive_actions)
                service_name = random.choice(["auth-api", "db-service", "payment-gateway", "user-service"])
                
                if self.llm_integration:
                    impact_description = self.llm_integration.generate_impact_description(
                        agent_type="SREAgent",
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
        ticket_id = signal_data.get("tags", {}).get("ticket_id", signal_data.get("tags", {}).get("incident_id", "UNKNOWN"))
        domain = signal_data.get("tags", {}).get("domain", "general")
        
        # Avoid duplicate handling
        if ticket_id in self.state["active_investigations"]:
            return None

        if signal_type == "escalation_triggered":
            # Step 1: Acknowledge escalation and start investigation
            self.state["active_investigations"].add(ticket_id)
            
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="SREAgent",
                    context={"action": "acknowledging escalation", "ticket_id": ticket_id, "step": "investigation_start"}
                )
            else:
                impact_description = f"{self.agent_id} acknowledged escalation for ticket {ticket_id} and began investigation."
            
            return self.emit_signal(
                signal_type="investigation_started",
                tags={"actor": self.agent_id, "ticket_id": ticket_id, "step": "investigation"},
                impact_description=impact_description,
                confidence_score=0.95,
            )
            
        elif signal_type == "incident_created":
            # Step 1: Acknowledge incident and start investigation
            self.state["active_investigations"].add(ticket_id)
            
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="SREAgent",
                    context={"action": "acknowledging incident", "incident_id": ticket_id, "step": "investigation_start"}
                )
            else:
                impact_description = f"{self.agent_id} acknowledged incident {ticket_id} and began investigation."
            
            return self.emit_signal(
                signal_type="investigation_started",
                tags={"actor": self.agent_id, "incident_id": ticket_id, "step": "investigation"},
                impact_description=impact_description,
                confidence_score=0.95,
            )
            
        elif signal_type == "investigation_started":
            # Step 2: Assess the issue and take action
            severity = signal_data["tags"].get("severity", "medium")
            issue_type = signal_data["tags"].get("issue_type", "unknown")
            
            if severity == "critical" or issue_type in ["service_unavailable", "db_connection_timeout"]:
                # Critical issue - escalate to developer
                if self.llm_integration:
                    impact_description = self.llm_integration.generate_impact_description(
                        agent_type="SREAgent",
                        context={"action": "escalating to developer", "ticket_id": ticket_id, "reason": "critical issue"}
                    )
                else:
                    impact_description = f"{self.agent_id} escalated {ticket_id} to DeveloperAgent due to critical severity."
                
                return self.emit_signal(
                    signal_type="developer_escalation",
                    tags={"actor": self.agent_id, "ticket_id": ticket_id, "target": "DeveloperAgent", "reason": "critical"},
                    impact_description=impact_description,
                    confidence_score=0.95,
                )
                
            elif severity == "high":
                # High severity - try service restart first
                if self.llm_integration:
                    impact_description = self.llm_integration.generate_impact_description(
                        agent_type="SREAgent",
                        context={"action": "restarting service", "ticket_id": ticket_id, "domain": domain}
                    )
                else:
                    impact_description = f"{self.agent_id} restarted service in domain {domain} for ticket {ticket_id}."
                
                return self.emit_signal(
                    signal_type="service_restarted",
                    tags={"actor": self.agent_id, "ticket_id": ticket_id, "domain": domain, "action": "restart"},
                    impact_description=impact_description,
                    confidence_score=0.9,
                )
                
            else:
                # Medium/low severity - try configuration fix
                if self.llm_integration:
                    impact_description = self.llm_integration.generate_impact_description(
                        agent_type="SREAgent",
                        context={"action": "adjusting configuration", "ticket_id": ticket_id, "domain": domain}
                    )
                else:
                    impact_description = f"{self.agent_id} adjusted configuration in domain {domain} for ticket {ticket_id}."
                
                return self.emit_signal(
                    signal_type="config_adjusted",
                    tags={"actor": self.agent_id, "ticket_id": ticket_id, "domain": domain, "action": "config"},
                    impact_description=impact_description,
                    confidence_score=0.85,
                )
                
        elif signal_type in ["service_unavailable", "error_rate_spike", "db_connection_timeout"]:
            # Direct system issue - create incident and investigate
            incident_id = f"INC_{random.randint(100, 999)}"
            
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="SREAgent",
                    context={"action": "creating incident for system issue", "incident_id": incident_id, "issue": signal_type}
                )
            else:
                impact_description = f"{self.agent_id} created incident {incident_id} for {signal_type}."
            
            return self.emit_signal(
                signal_type="incident_created",
                tags={"actor": self.agent_id, "incident_id": incident_id, "issue_type": signal_type, "domain": domain},
                impact_description=impact_description,
                confidence_score=0.95,
            )
            
        elif signal_type == "service_restarted":
            # Monitor restart success
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="SREAgent",
                    context={"action": "monitoring service restart", "ticket_id": ticket_id, "domain": domain}
                )
            else:
                impact_description = f"{self.agent_id} monitoring service restart in domain {domain} for ticket {ticket_id}."
            
            return self.emit_signal(
                signal_type="service_monitoring",
                tags={"actor": self.agent_id, "ticket_id": ticket_id, "domain": domain, "action": "monitoring"},
                impact_description=impact_description,
                confidence_score=0.9,
            )
        
        # Reduce workload after processing
        self.state["workload"] = max(0, self.state["workload"] - 1)
        return None