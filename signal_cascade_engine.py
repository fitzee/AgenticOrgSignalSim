import random
from typing import Dict, List, Any, Optional, Tuple
from simulation_state import SimulationState, Ticket, Incident, ServiceHealth


class SignalCascadeEngine:
    """
    Handles cascading events based on simulation state and prior signals.
    Uses both deterministic rules and stochastic modeling for signal propagation.
    Now dynamically configurable based on org structure and company profile.
    """
    
    def __init__(self, state: SimulationState, org_structure: Dict[str, Any] = None, company_profile: Dict[str, Any] = None):
        self.state = state
        self.org_structure = org_structure or {}
        self.company_profile = company_profile or {}
        self.cascade_rules = self._initialize_cascade_rules()
        self.cascade_probabilities = self._initialize_cascade_probabilities()
        
    def _initialize_cascade_rules(self) -> Dict[str, List[Dict[str, Any]]]:
        """Initialize dynamic cascade rules based on org structure and company profile."""
        rules = {}
        
        # Get available agent types from org structure
        agent_types = self._get_available_agent_types()
        services = self._get_available_services()
        customer_types = self._get_customer_types()
        
        # Core signal cascades that work with any org structure
        rules.update(self._get_core_cascade_rules(agent_types, services))
        
        # Agent-specific cascades (only if those agents exist)
        rules.update(self._get_agent_specific_cascade_rules(agent_types))
        
        # Service-specific cascades
        rules.update(self._get_service_specific_cascade_rules(services))
        
        # Customer-specific cascades
        rules.update(self._get_customer_specific_cascade_rules(customer_types))
        
        return rules
    
    def _get_available_agent_types(self) -> List[str]:
        """Get list of agent types that actually exist in the org structure."""
        agent_types = []
        if not self.org_structure:
            return ["support", "developer", "exec"]  # Default fallback
            
        for role, details in self.org_structure.items():
            if isinstance(details, dict) and "agents" in details:
                agent_types.append(role)
        return agent_types
    
    def _get_available_services(self) -> List[str]:
        """Get list of services from company profile or use defaults."""
        if self.company_profile and "services" in self.company_profile:
            return list(self.company_profile["services"].keys())
        return ["web-service", "database", "api-gateway"]  # Default fallback
    
    def _get_customer_types(self) -> List[str]:
        """Get customer types from company profile or use defaults."""
        if self.company_profile and "customer_segments" in self.company_profile:
            segments = self.company_profile["customer_segments"]
            if isinstance(segments, dict):
                return list(segments.keys())
            elif isinstance(segments, list):
                # If list of dicts with 'name', extract names
                if segments and isinstance(segments[0], dict) and 'name' in segments[0]:
                    return [seg['name'] for seg in segments]
                # Otherwise, assume list of strings
                return segments
        return ["Enterprise Customer", "SMB Customer", "Individual Customer"]  # Default fallback
    
    def _get_core_cascade_rules(self, agent_types: List[str], services: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """Core cascade rules that work with any org structure."""
        return {
            "ticket_raised": [
                {
                    "condition": lambda ticket: ticket.severity in ["high", "critical"] and ticket.escalation_level == 0,
                    "action": "escalation_triggered",
                    "probability": 0.8,
                    "delay_seconds": (60, 300)  # 1-5 minutes
                },
                {
                    "condition": lambda ticket: len([t for t in self.state.active_tickets.values() if t.assigned_to == ticket.assigned_to]) > 3,
                    "action": "agent_overwhelmed",
                    "probability": 0.6,
                    "delay_seconds": (120, 600)  # 2-10 minutes
                }
            ],
            "escalation_triggered": [
                {
                    "condition": lambda signal: signal.get("tags", {}).get("escalation_level", 0) >= 2,
                    "action": "incident_created",
                    "probability": 0.9,
                    "delay_seconds": (180, 900)  # 3-15 minutes
                }
            ],
            "incident_created": [
                {
                    "condition": lambda incident: incident.severity == "critical",
                    "action": "executive_pressure" if "exec" in agent_types else "team_stress_increase",
                    "probability": 0.7,
                    "delay_seconds": (300, 1200)  # 5-20 minutes
                },
                {
                    "condition": lambda incident: len(self.state.active_incidents) > 2,
                    "action": "team_overwhelmed",
                    "probability": 0.8,
                    "delay_seconds": (600, 1800)  # 10-30 minutes
                }
            ],
            "service_unavailable": [
                {
                    "condition": lambda signal: True,  # Always check
                    "action": "customer_complaint",
                    "probability": 0.9,
                    "delay_seconds": (60, 300)  # 1-5 minutes
                },
                {
                    "condition": lambda signal: signal.get("tags", {}).get("service_name") in services,
                    "action": "incident_created",
                    "probability": 0.8,
                    "delay_seconds": (120, 600)  # 2-10 minutes
                }
            ],
            "customer_complaint": [
                {
                    "condition": lambda signal: signal.get("tags", {}).get("customer_persona") in self._get_customer_types(),
                    "action": "customer_escalation",
                    "probability": 0.6,
                    "delay_seconds": (300, 900)  # 5-15 minutes
                }
            ],
            "customer_escalation": [
                {
                    "condition": lambda signal: True,
                    "action": "executive_pressure",
                    "probability": 0.8,
                    "delay_seconds": (600, 1800)  # 10-30 minutes
                }
            ],
            "error_rate_spike": [
                {
                    "condition": lambda signal: signal.get("tags", {}).get("error_rate", 0) > 0.1,
                    "action": "incident_created",
                    "probability": 0.7,
                    "delay_seconds": (180, 600)  # 3-10 minutes
                }
            ],
            "db_connection_timeout": [
                {
                    "condition": lambda signal: True,
                    "action": "service_unavailable",
                    "probability": 0.8,
                    "delay_seconds": (30, 120)  # 30 seconds to 2 minutes
                }
            ]
        }
    
    def _get_agent_specific_cascade_rules(self, agent_types: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """Agent-specific cascade rules (only if those agents exist)."""
        rules = {}
        
        # Customer agent cascades
        if "customer" in agent_types:
            rules.update({
                "customer_complaint": [
                    {
                        "condition": lambda signal: signal.get("tags", {}).get("customer_persona") in self._get_customer_types(),
                        "action": "customer_escalation",
                        "probability": 0.6,
                        "delay_seconds": (300, 900)  # 5-15 minutes
                    }
                ],
                "customer_escalation": [
                    {
                        "condition": lambda signal: True,
                        "action": "executive_pressure" if "exec" in agent_types else "team_stress_increase",
                        "probability": 0.8,
                        "delay_seconds": (600, 1800)  # 10-30 minutes
                    }
                ]
            })
        
        # Executive agent cascades
        if "exec" in agent_types:
            rules.update({
                "executive_pressure": [
                    {
                        "condition": lambda signal: self.state.org_morale < 0.5,
                        "action": "team_stress_increase",
                        "probability": 0.9,
                        "delay_seconds": (300, 900)  # 5-15 minutes
                    }
                ]
            })
        
        # Developer agent cascades
        if "developer" in agent_types:
            rules.update({
                "developer_rage_quit": [
                    {
                        "condition": lambda signal: True,
                        "action": "team_morale_decrease",
                        "probability": 0.95,
                        "delay_seconds": (60, 300)  # 1-5 minutes
                    },
                    {
                        "condition": lambda signal: True,
                        "action": "knowledge_transfer_needed",
                        "probability": 0.8,
                        "delay_seconds": (300, 900)  # 5-15 minutes
                    },
                    {
                        "condition": lambda signal: self.state.org_morale < 0.4,
                        "action": "other_developers_stressed",
                        "probability": 0.7,
                        "delay_seconds": (600, 1800)  # 10-30 minutes
                    }
                ]
            })
        
        # Security agent cascades
        if "security_analyst" in agent_types:
            rules.update({
                "security_alert": [
                    {
                        "condition": lambda signal: signal.get("tags", {}).get("threat_level") == "high",
                        "action": "incident_created",
                        "probability": 0.9,
                        "delay_seconds": (60, 300)  # 1-5 minutes
                    }
                ],
                "waf_rule_triggered": [
                    {
                        "condition": lambda signal: signal.get("tags", {}).get("blocked_requests", 0) > 100,
                        "action": "security_alert",
                        "probability": 0.7,
                        "delay_seconds": (120, 600)  # 2-10 minutes
                    }
                ]
            })
        
        return rules
    
    def _get_service_specific_cascade_rules(self, services: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """Service-specific cascade rules."""
        rules = {}
        
        # Add service-specific cascades for each service
        for service in services:
            rules[f"{service}_error"] = [
                {
                    "condition": lambda signal: True,
                    "action": "service_unavailable",
                    "probability": 0.6,
                    "delay_seconds": (30, 180)  # 30 seconds to 3 minutes
                }
            ]
        
        return rules
    
    def _get_customer_specific_cascade_rules(self, customer_types: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """Customer-specific cascade rules."""
        rules = {}
        
        # Add customer-specific cascades for each customer type
        for customer_type in customer_types:
            rules[f"{customer_type.lower().replace(' ', '_')}_complaint"] = [
                {
                    "condition": lambda signal: True,
                    "action": "customer_escalation",
                    "probability": 0.5,
                    "delay_seconds": (300, 900)  # 5-15 minutes
                }
            ]
        
        return rules
        
    def _initialize_cascade_probabilities(self) -> Dict[str, float]:
        """Initialize stochastic cascade probabilities."""
        return {
            "ticket_to_escalation": 0.3,
            "escalation_to_incident": 0.4,
            "incident_to_executive": 0.2,
            "service_outage_to_complaint": 0.8,
            "complaint_to_escalation": 0.3,
            "escalation_to_executive": 0.5,
            "executive_to_stress": 0.7,
            "stress_to_more_issues": 0.4,
            "security_alert_to_incident": 0.6,
            "error_spike_to_incident": 0.5
        }
        
    def process_signal_cascade(self, signal: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Process a signal and generate any cascading signals based on rules and probabilities.
        Returns a list of new signals to be added to the simulation.
        """
        cascading_signals = []
        signal_type = signal.get("type")
        
        # Check deterministic cascade rules
        if signal_type in self.cascade_rules:
            for rule in self.cascade_rules[signal_type]:
                if self._evaluate_cascade_condition(rule, signal):
                    if random.random() < rule["probability"]:
                        new_signal = self._generate_cascade_signal(rule, signal)
                        if new_signal:
                            cascading_signals.append(new_signal)
                            
        # Check stochastic cascade probabilities
        stochastic_signal = self._check_stochastic_cascade(signal)
        if stochastic_signal:
            cascading_signals.append(stochastic_signal)
            
        return cascading_signals
        
    def _evaluate_cascade_condition(self, rule: Dict[str, Any], signal: Dict[str, Any]) -> bool:
        """Evaluate if a cascade condition is met."""
        try:
            condition_func = rule["condition"]
            
            # Handle different signal types
            if signal.get("type") == "ticket_raised":
                # Create a ticket object for condition evaluation
                ticket = self._create_ticket_from_signal(signal)
                return condition_func(ticket)
            elif signal.get("type") == "incident_created":
                # Create an incident object for condition evaluation
                incident = self._create_incident_from_signal(signal)
                return condition_func(incident)
            else:
                # For other signal types, pass the signal directly
                return condition_func(signal)
        except Exception as e:
            print(f"Error evaluating cascade condition: {e}")
            return False
            
    def _create_ticket_from_signal(self, signal: Dict[str, Any]) -> Ticket:
        """Create a Ticket object from a signal for condition evaluation."""
        tags = signal.get("tags", {})
        return Ticket(
            ticket_id=tags.get("ticket_id", "unknown"),
            title=signal.get("impact_description", "Unknown ticket"),
            description=signal.get("impact_description", ""),
            severity=tags.get("severity", "medium"),
            status=tags.get("status", "open"),
            created_at=signal.get("timestamp", 0),
            assigned_to=tags.get("assigned_to"),
            priority=tags.get("priority", "medium"),
            service_name=tags.get("service_name"),
            customer=tags.get("customer"),
            escalation_level=tags.get("escalation_level", 0)
        )
        
    def _create_incident_from_signal(self, signal: Dict[str, Any]) -> Incident:
        """Create an Incident object from a signal for condition evaluation."""
        tags = signal.get("tags", {})
        return Incident(
            incident_id=tags.get("incident_id", "unknown"),
            title=signal.get("impact_description", "Unknown incident"),
            description=signal.get("impact_description", ""),
            severity=tags.get("severity", "medium"),
            status=tags.get("status", "declared"),
            created_at=signal.get("timestamp", 0),
            declared_by=tags.get("actor", "unknown"),
            affected_services=tags.get("affected_services", []),
            impact_description=signal.get("impact_description", "")
        )
        
    def _generate_cascade_signal(self, rule: Dict[str, Any], original_signal: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Generate a new signal based on a cascade rule."""
        action = rule["action"]
        delay_range = rule["delay_seconds"]
        delay = random.randint(delay_range[0], delay_range[1])
        
        # Generate signal based on action type
        if action == "escalation_triggered":
            return self._generate_escalation_signal(original_signal, delay)
        elif action == "incident_created":
            return self._generate_incident_signal(original_signal, delay)
        elif action == "executive_pressure":
            return self._generate_executive_pressure_signal(original_signal, delay)
        elif action == "customer_complaint":
            return self._generate_customer_complaint_signal(original_signal, delay)
        elif action == "team_morale_decrease":
            return self._generate_team_morale_decrease_signal(original_signal, delay)
        elif action == "knowledge_transfer_needed":
            return self._generate_knowledge_transfer_signal(original_signal, delay)
        elif action == "other_developers_stressed":
            return self._generate_other_developers_stressed_signal(original_signal, delay)
        elif action == "customer_escalation":
            return self._generate_customer_escalation_signal(original_signal, delay)
        elif action == "agent_overwhelmed":
            return self._generate_agent_overwhelmed_signal(original_signal, delay)
        elif action == "team_overwhelmed":
            return self._generate_team_overwhelmed_signal(original_signal, delay)
        elif action == "team_stress_increase":
            return self._generate_team_stress_signal(original_signal, delay)
            
        return None
        
    def _generate_escalation_signal(self, original_signal: Dict[str, Any], delay: int) -> Dict[str, Any]:
        """Generate an escalation signal."""
        tags = original_signal.get("tags", {})
        current_level = tags.get("escalation_level", 0)
        
        return {
            "type": "escalation_triggered",
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": tags.get("actor", "system"),
                "escalation_level": current_level + 1,
                "original_signal_type": original_signal.get("type"),
                "correlation_id": tags.get("correlation_id", f"escalation_{self.state.current_time}"),
                "service_name": tags.get("service_name"),
                "severity": tags.get("severity", "medium"),
                "priority": "high" if current_level + 1 >= 2 else "medium"
            },
            "impact_description": f"Escalation triggered due to {original_signal.get('type')} - Level {current_level + 1}",
            "confidence_score": 0.9
        }
        
    def _generate_incident_signal(self, original_signal: Dict[str, Any], delay: int) -> Dict[str, Any]:
        """Generate an incident signal."""
        tags = original_signal.get("tags", {})
        
        return {
            "type": "incident_created",
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": tags.get("actor", "system"),
                "incident_id": f"inc_{self.state.current_time}_{random.randint(1000, 9999)}",
                "severity": tags.get("severity", "medium"),
                "status": "declared",
                "correlation_id": tags.get("correlation_id", f"incident_{self.state.current_time}"),
                "service_name": tags.get("service_name"),
                "affected_services": [tags.get("service_name")] if tags.get("service_name") else [],
                "escalation_level": tags.get("escalation_level", 0)
            },
            "impact_description": f"Incident declared due to {original_signal.get('type')}",
            "confidence_score": 0.9
        }
        
    def _generate_executive_pressure_signal(self, original_signal: Dict[str, Any], delay: int) -> Dict[str, Any]:
        """Generate an executive pressure signal."""
        tags = original_signal.get("tags", {})
        
        return {
            "type": "executive_pressure",
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": "ExecAgent_1",
                "pressure_type": "incident_response",
                "target_team": tags.get("team", "engineering"),
                "correlation_id": tags.get("correlation_id", f"exec_pressure_{self.state.current_time}"),
                "service_name": tags.get("service_name"),
                "severity": "high"
            },
            "impact_description": f"Executive pressure applied due to {original_signal.get('type')}",
            "confidence_score": 0.9
        }
        
    def _generate_customer_complaint_signal(self, original_signal: Dict[str, Any], delay: int) -> Dict[str, Any]:
        """Generate a customer complaint signal."""
        tags = original_signal.get("tags", {})
        
        return {
            "type": "customer_complaint",
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": "CustomerAgent_1",
                "customer_persona": "Enterprise Customer",
                "service_name": tags.get("service_name"),
                "correlation_id": tags.get("correlation_id", f"complaint_{self.state.current_time}"),
                "severity": "medium",
                "priority": "high"
            },
            "impact_description": f"Customer complaint due to {original_signal.get('type')} affecting {tags.get('service_name', 'service')}",
            "confidence_score": 0.9
        }
        
    def _generate_customer_escalation_signal(self, original_signal: Dict[str, Any], delay: int) -> Dict[str, Any]:
        """Generate a customer escalation signal."""
        tags = original_signal.get("tags", {})
        
        return {
            "type": "customer_escalation",
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": "CustomerAgent_1",
                "customer_persona": "Enterprise Customer",
                "escalation_target": "CTO",
                "service_name": tags.get("service_name"),
                "correlation_id": tags.get("correlation_id", f"escalation_{self.state.current_time}"),
                "severity": "high",
                "priority": "critical"
            },
            "impact_description": f"Customer escalation to CTO due to {original_signal.get('type')}",
            "confidence_score": 0.9
        }
        
    def _generate_agent_overwhelmed_signal(self, original_signal: Dict[str, Any], delay: int) -> Dict[str, Any]:
        """Generate an agent overwhelmed signal."""
        tags = original_signal.get("tags", {})
        
        return {
            "type": "agent_overwhelmed",
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": tags.get("assigned_to", "unknown"),
                "agent_type": "SupportAgent",
                "overwhelm_reason": "too_many_tickets",
                "correlation_id": tags.get("correlation_id", f"overwhelm_{self.state.current_time}"),
                "service_name": tags.get("service_name"),
                "severity": "medium"
            },
            "impact_description": f"Agent {tags.get('assigned_to', 'unknown')} overwhelmed with too many tickets",
            "confidence_score": 0.8
        }
        
    def _generate_team_overwhelmed_signal(self, original_signal: Dict[str, Any], delay: int) -> Dict[str, Any]:
        """Generate a team overwhelmed signal."""
        tags = original_signal.get("tags", {})
        
        return {
            "type": "team_overwhelmed",
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": "system",
                "team": tags.get("team", "engineering"),
                "overwhelm_reason": "too_many_incidents",
                "correlation_id": tags.get("correlation_id", f"team_overwhelm_{self.state.current_time}"),
                "service_name": tags.get("service_name"),
                "severity": "high"
            },
            "impact_description": f"Team {tags.get('team', 'engineering')} overwhelmed with too many incidents",
            "confidence_score": 0.8
        }
        
    def _generate_team_stress_signal(self, original_signal: Dict[str, Any], delay: int) -> Dict[str, Any]:
        """Generate a team stress signal."""
        tags = original_signal.get("tags", {})
        
        return {
            "type": "team_stress_increase",
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": "system",
                "team": tags.get("target_team", "engineering"),
                "stress_reason": "executive_pressure",
                "correlation_id": tags.get("correlation_id", f"stress_{self.state.current_time}"),
                "severity": "medium"
            },
            "impact_description": f"Team stress increased due to executive pressure",
            "confidence_score": 0.8
        }
        
    def _generate_team_morale_decrease_signal(self, original_signal: Dict[str, Any], delay: int) -> Dict[str, Any]:
        """Generate a team morale decrease signal due to rage quit."""
        tags = original_signal.get("tags", {})
        
        return {
            "type": "team_morale_decrease",
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": "system",
                "team": "engineering",
                "reason": "developer_rage_quit",
                "rage_quit_agent": tags.get("actor"),
                "correlation_id": tags.get("correlation_id", f"morale_decrease_{self.state.current_time}"),
                "severity": "high"
            },
            "impact_description": f"Team morale decreased after {tags.get('actor')} rage quit due to {tags.get('reason')} 😔",
            "confidence_score": 0.9
        }
        
    def _generate_knowledge_transfer_signal(self, original_signal: Dict[str, Any], delay: int) -> Dict[str, Any]:
        """Generate a knowledge transfer needed signal after rage quit."""
        tags = original_signal.get("tags", {})
        
        return {
            "type": "knowledge_transfer_needed",
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": "system",
                "departed_developer": tags.get("actor"),
                "priority": "critical",
                "correlation_id": tags.get("correlation_id", f"knowledge_transfer_{self.state.current_time}"),
                "severity": "high"
            },
            "impact_description": f"Critical knowledge transfer needed after {tags.get('actor')} rage quit! 📚",
            "confidence_score": 0.95
        }
        
    def _generate_other_developers_stressed_signal(self, original_signal: Dict[str, Any], delay: int) -> Dict[str, Any]:
        """Generate a signal that other developers are stressed after a rage quit."""
        tags = original_signal.get("tags", {})
        
        return {
            "type": "other_developers_stressed",
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": "system",
                "team": "engineering",
                "reason": "colleague_rage_quit",
                "departed_developer": tags.get("actor"),
                "correlation_id": tags.get("correlation_id", f"dev_stress_{self.state.current_time}"),
                "severity": "medium"
            },
            "impact_description": f"Other developers stressed after {tags.get('actor')} rage quit - considering their options 😰",
            "confidence_score": 0.8
        }
        
    def _check_stochastic_cascade(self, signal: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check for stochastic cascade based on probabilities."""
        signal_type = signal.get("type")
        
        # Define stochastic cascade patterns
        cascade_patterns = [
            ("ticket_raised", "escalation_triggered", "ticket_to_escalation"),
            ("escalation_triggered", "incident_created", "escalation_to_incident"),
            ("incident_created", "executive_pressure", "incident_to_executive"),
            ("service_unavailable", "customer_complaint", "service_outage_to_complaint"),
            ("customer_complaint", "customer_escalation", "complaint_to_escalation"),
            ("customer_escalation", "executive_pressure", "escalation_to_executive"),
            ("executive_pressure", "team_stress_increase", "executive_to_stress"),
            ("team_stress_increase", "agent_overwhelmed", "stress_to_more_issues")
        ]
        
        for source_type, target_type, prob_key in cascade_patterns:
            if signal_type == source_type:
                probability = self.cascade_probabilities.get(prob_key, 0.0)
                if random.random() < probability:
                    return self._generate_stochastic_signal(target_type, signal)
                    
        return None
        
    def _generate_stochastic_signal(self, target_type: str, original_signal: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a stochastic cascade signal."""
        tags = original_signal.get("tags", {})
        delay = random.randint(60, 600)  # 1-10 minutes
        
        if target_type == "escalation_triggered":
            return self._generate_escalation_signal(original_signal, delay)
        elif target_type == "incident_created":
            return self._generate_incident_signal(original_signal, delay)
        elif target_type == "executive_pressure":
            return self._generate_executive_pressure_signal(original_signal, delay)
        elif target_type == "customer_complaint":
            return self._generate_customer_complaint_signal(original_signal, delay)
        elif target_type == "customer_escalation":
            return self._generate_customer_escalation_signal(original_signal, delay)
        elif target_type == "team_stress_increase":
            return self._generate_team_stress_signal(original_signal, delay)
        elif target_type == "agent_overwhelmed":
            return self._generate_agent_overwhelmed_signal(original_signal, delay)
            
        # Default fallback
        return {
            "type": target_type,
            "timestamp": self.state.current_time + delay,
            "tags": {
                "actor": "system",
                "correlation_id": tags.get("correlation_id", f"stochastic_{self.state.current_time}"),
                "service_name": tags.get("service_name"),
                "severity": "medium"
            },
            "impact_description": f"Stochastic cascade: {target_type} triggered by {original_signal.get('type')}",
            "confidence_score": 0.7
        }
        
    def update_cascade_probabilities(self, new_probabilities: Dict[str, float]) -> None:
        """Update cascade probabilities based on simulation state."""
        # Adjust probabilities based on org morale and stress
        morale_factor = self.state.org_morale
        stress_factor = self.state.team_stress
        
        for prob_key in self.cascade_probabilities:
            base_prob = self.cascade_probabilities[prob_key]
            
            # Higher stress increases cascade probability
            if "stress" in prob_key or "overwhelm" in prob_key:
                adjusted_prob = min(1.0, base_prob * (1 + stress_factor))
            # Lower morale increases negative cascade probability
            elif "complaint" in prob_key or "escalation" in prob_key:
                adjusted_prob = min(1.0, base_prob * (1 + (1 - morale_factor)))
            else:
                adjusted_prob = base_prob
                
            self.cascade_probabilities[prob_key] = adjusted_prob
            
    def get_cascade_statistics(self) -> Dict[str, Any]:
        """Get statistics about signal cascades."""
        cascade_counts = {}
        total_cascades = 0
        
        for correlation_id, signal_types in self.state.signal_cascades.items():
            cascade_length = len(signal_types)
            total_cascades += 1
            
            if cascade_length not in cascade_counts:
                cascade_counts[cascade_length] = 0
            cascade_counts[cascade_length] += 1
            
        return {
            "total_cascades": total_cascades,
            "cascade_length_distribution": cascade_counts,
            "average_cascade_length": sum(len(signals) for signals in self.state.signal_cascades.values()) / max(1, total_cascades),
            "max_cascade_length": max(len(signals) for signals in self.state.signal_cascades.values()) if self.state.signal_cascades else 0
        } 