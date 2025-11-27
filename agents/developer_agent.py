import random
from typing import List, Dict, Any
from agent_base import Agent


class DeveloperAgent(Agent):
    """
    DeveloperAgent handles ticketed bugs or feature requests,
    and performs actions like starting bug fixes or deploying fixes.
    Now implements proper escalation response and bugfix chains.
    """

    def __init__(self, agent_id: str, llm_integration=None):
        super().__init__(agent_id, llm_integration)
        self.personality = {
            "traits": ["perfectionist", "technical", "solution-focused"],
            "communication_style": "technical and detailed",
            "stress_response": "focuses on technical solutions",
            "work_style": "deep work with occasional collaboration"
        }
        self.expertise = {
            "technical": "high",
            "business_context": "low",
            "procedures": "moderate",
            "historical_awareness": "moderate"
        }
        self.state.update({
            "workload": 0,
            "stress_level": 0,
            "incident_memory": [],
            "active_bugfixes": set(),
            "completed_features": set()
        })

    def manage_stress(self):
        """
        Adjust stress level based on workload and outcomes.
        """
        if self.state["workload"] > 6:
            self.state["stress_level"] += 1
        else:
            self.state["stress_level"] = max(0, self.state["stress_level"] - 1)

    def learn_from_incident(self, incident):
        """
        Update memory and adapt behavior based on incident outcomes.
        """
        self.state["incident_memory"].append(incident)
        if len(self.state["incident_memory"]) > 12:
            self.state["incident_memory"].pop(0)  # Keep memory size manageable

    def perceive_signals(self, signals: List[Dict[str, Any]]) -> None:
        """
        Process incoming signals and update internal memory or state.
        """
        for signal in signals:
            # Listen for more signal types
            if signal["type"] in ["developer_escalation", "bugfix_started", "feature_initiated", 
                                "service_unavailable", "db_connection_timeout", "error_rate_spike",
                                "bugfix_deployed", "code_review_requested"]:
                self.memory.append(signal)
                self.state["workload"] += 1

    def decide_action(self) -> Dict[str, Any]:
        """
        Decide the next action based on internal state and memory.
        Returns a signal to be emitted.
        """
        # Check for rage quit conditions first! 😤
        if self.stress_level > 0.9 and random.random() < 0.05:  # 5% chance when super stressed
            rage_quit_reasons = [
                "excessive stress and burnout",
                "constant escalations and pressure",
                "unrealistic deadlines and expectations",
                "technical debt and legacy code",
                "lack of work-life balance"
            ]
            reason = random.choice(rage_quit_reasons)
            
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="DeveloperAgent",
                    context={"action": "rage_quit", "reason": reason, "stress_level": self.stress_level}
                )
            else:
                impact_description = f"🚨 {self.agent_id} has RAGE QUIT due to {reason}! Stress level was {self.stress_level:.2f} 😤"
            
            return self.emit_signal(
                signal_type="developer_rage_quit",
                tags={"actor": self.agent_id, "reason": reason, "stress_level": self.stress_level, "type": "rage_quit"},
                impact_description=impact_description,
                confidence_score=0.95,
            )
        
        if not self.memory:
            # Proactive behavior: Developer agents can generate signals based on their development activities
            if random.random() < 0.3:  # 30% chance to be proactive
                proactive_actions = [
                    ("bugfix_started", "noticed and started fixing a bug"),
                    ("feature_development_started", "started working on a new feature"),
                    ("code_review_requested", "requested code review for changes"),
                    ("deployment_monitoring", "monitoring recent deployment"),
                    ("bugfix_deployed", "deployed a bugfix")
                ]
                action_type, action_desc = random.choice(proactive_actions)
                service_name = random.choice(["auth-api", "db-service", "payment-gateway", "user-service"])
                
                if self.llm_integration:
                    impact_description = self.llm_integration.generate_impact_description(
                        agent_type="DeveloperAgent",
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
        
        # Avoid duplicate handling
        if ticket_id in self.state["active_bugfixes"]:
            return None

        if signal_type == "developer_escalation":
            # Step 1: Acknowledge escalation and start bugfix
            self.state["active_bugfixes"].add(ticket_id)
            
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="DeveloperAgent",
                    context={"action": "acknowledging developer escalation", "ticket_id": ticket_id, "step": "bugfix_start"}
                )
            else:
                impact_description = f"{self.agent_id} acknowledged developer escalation for ticket {ticket_id} and began bugfix."
            
            return self.emit_signal(
                signal_type="bugfix_started",
                tags={"actor": self.agent_id, "ticket_id": ticket_id, "step": "development"},
                impact_description=impact_description,
                confidence_score=0.9,
            )
            
        elif signal_type == "bugfix_started":
            # Step 2: Work on the bugfix
            severity = signal_data["tags"].get("severity", "medium")
            
            if severity == "critical":
                # Critical bug - work on it immediately
                if self.llm_integration:
                    impact_description = self.llm_integration.generate_impact_description(
                        agent_type="DeveloperAgent",
                        context={"action": "working on critical bugfix", "ticket_id": ticket_id, "priority": "immediate"}
                    )
                else:
                    impact_description = f"{self.agent_id} working on critical bugfix for ticket {ticket_id} with immediate priority."
                
                return self.emit_signal(
                    signal_type="bugfix_in_progress",
                    tags={"actor": self.agent_id, "ticket_id": ticket_id, "priority": "critical"},
                    impact_description=impact_description,
                    confidence_score=0.95,
                )
            else:
                # Normal priority - work on it
                if self.llm_integration:
                    impact_description = self.llm_integration.generate_impact_description(
                        agent_type="DeveloperAgent",
                        context={"action": "working on bugfix", "ticket_id": ticket_id, "priority": "normal"}
                    )
                else:
                    impact_description = f"{self.agent_id} working on bugfix for ticket {ticket_id}."
                
                return self.emit_signal(
                    signal_type="bugfix_in_progress",
                    tags={"actor": self.agent_id, "ticket_id": ticket_id, "priority": "normal"},
                    impact_description=impact_description,
                    confidence_score=0.9,
                )
                
        elif signal_type == "bugfix_in_progress":
            # Step 3: Complete the bugfix and request deployment
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="DeveloperAgent",
                    context={"action": "completing bugfix", "ticket_id": ticket_id, "step": "deployment_ready"}
                )
            else:
                impact_description = f"{self.agent_id} completed bugfix for ticket {ticket_id} and ready for deployment."
            
            return self.emit_signal(
                signal_type="bugfix_deployed",
                tags={"actor": self.agent_id, "ticket_id": ticket_id, "status": "ready_for_deployment"},
                impact_description=impact_description,
                confidence_score=0.9,
            )
            
        elif signal_type == "feature_initiated":
            # Handle feature development
            feature_id = f"FEATURE_{random.randint(100, 999)}"
            
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="DeveloperAgent",
                    context={"action": "starting feature development", "feature_id": feature_id, "ticket_id": ticket_id}
                )
            else:
                impact_description = f"{self.agent_id} started development of feature {feature_id} for ticket {ticket_id}."
            
            return self.emit_signal(
                signal_type="feature_development_started",
                tags={"actor": self.agent_id, "feature_id": feature_id, "ticket_id": ticket_id},
                impact_description=impact_description,
                confidence_score=0.85,
            )
            
        elif signal_type in ["service_unavailable", "db_connection_timeout", "error_rate_spike"]:
            # Direct system issue - create bugfix ticket
            bug_id = f"BUG_{random.randint(100, 999)}"
            
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="DeveloperAgent",
                    context={"action": "creating bugfix ticket", "bug_id": bug_id, "issue": signal_type}
                )
            else:
                impact_description = f"{self.agent_id} created bugfix ticket {bug_id} for {signal_type}."
            
            return self.emit_signal(
                signal_type="bugfix_started",
                tags={"actor": self.agent_id, "bug_id": bug_id, "issue_type": signal_type},
                impact_description=impact_description,
                confidence_score=0.9,
            )
            
        elif signal_type == "bugfix_deployed":
            # Monitor deployment success
            if self.llm_integration:
                impact_description = self.llm_integration.generate_impact_description(
                    agent_type="DeveloperAgent",
                    context={"action": "monitoring deployment", "ticket_id": ticket_id, "step": "post_deployment"}
                )
            else:
                impact_description = f"{self.agent_id} monitoring deployment success for ticket {ticket_id}."
            
            return self.emit_signal(
                signal_type="deployment_monitoring",
                tags={"actor": self.agent_id, "ticket_id": ticket_id, "step": "monitoring"},
                impact_description=impact_description,
                confidence_score=0.9,
            )
        
        # Reduce workload after processing
        self.state["workload"] = max(0, self.state["workload"] - 1)
        return None