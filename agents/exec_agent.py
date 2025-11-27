import random
from typing import Dict, Any, List
from agent_base import Agent
import json


class ExecAgent(Agent):
    """
    ExecAgent represents executives who create organizational pressure and influence.
    They use the LLM to generate all executive signals if available.
    """

    def __init__(self, agent_id: str, llm_integration=None, chaos_level: int = 5):
        super().__init__(agent_id)
        self.llm_integration = llm_integration
        self.chaos_level = max(1, min(10, chaos_level))  # Ensure chaos level is 1-10
        self.exec_personas = [
            {
                "name": "CTO",
                "focus": "technical_excellence",
                "pressure_style": "data_driven",
                "priorities": ["system_reliability", "technical_debt", "innovation"],
                "communication_style": "direct_and_analytical"
            },
            {
                "name": "VP_Engineering",
                "focus": "delivery_speed",
                "pressure_style": "deadline_driven",
                "priorities": ["feature_delivery", "team_velocity", "customer_satisfaction"],
                "communication_style": "urgent_and_demanding"
            },
            {
                "name": "VP_Product",
                "focus": "customer_experience",
                "pressure_style": "customer_centric",
                "priorities": ["user_satisfaction", "market_position", "revenue_impact"],
                "communication_style": "passionate_and_empathetic"
            },
            {
                "name": "CEO",
                "focus": "business_growth",
                "pressure_style": "results_oriented",
                "priorities": ["revenue", "market_share", "investor_satisfaction"],
                "communication_style": "visionary_and_pressuring"
            }
        ]
        self.current_persona = random.choice(self.exec_personas)
        self.pressure_level = 0
        self.customer_escalation_count = 0
        self.last_pressure_tick = -1
        self.affected_agents = set()  # Track which agents are under pressure

    def get_pressure_threshold(self) -> int:
        """Get pressure threshold based on chaos level."""
        # Chaos 1: High threshold (hard to pressure), Chaos 10: Low threshold (easy to pressure)
        base_threshold = 12 - (self.chaos_level - 1)  # 12 at chaos 1, 3 at chaos 10
        return max(3, base_threshold)

    def perceive_signals(self, signals: List[Dict[str, Any]]) -> None:
        """Executive perceives signals and reacts to customer escalations and business impacts."""
        # Use the enhanced signal perception from base class
        super().perceive_signals_with_context(signals)
        
        # Increase pressure when seeing customer escalations
        for signal in signals:
            if signal.get("type") == "customer_escalation":
                self.pressure_level += random.randint(3, 7)
                self.customer_escalation_count += 1
                
            # High pressure when customers demand credits
            if signal.get("type") == "customer_credit_demand":
                self.pressure_level += random.randint(5, 10)
                
            # Pressure increases with service issues
            if signal.get("type") in ["service_unavailable", "incident_created"]:
                self.pressure_level += random.randint(2, 5)
                
            # Very high pressure when customers threaten legal action
            if signal.get("tags", {}).get("threat_level") == "legal_action":
                self.pressure_level += random.randint(8, 15)

    def decide_action(self) -> Dict[str, Any]:
        """Executive decides whether to apply pressure or change priorities."""
        if not self.memory:
            return None

        pressure_threshold = self.get_pressure_threshold()
        
        # Executive behavior based on pressure level and persona
        if self.pressure_level > pressure_threshold:
            return self._generate_urgent_directive()
        elif self.pressure_level > pressure_threshold - 4:
            return self._generate_priority_shift()
        elif self.pressure_level > pressure_threshold - 8:
            return self._generate_pressure_signal()
        elif random.random() < 0.2:  # 20% chance of proactive executive action
            return self._generate_strategic_directive()
        
        return None

    def _llm_generate_signal(self, signal_type: str) -> Dict[str, Any]:
        persona = self.current_persona
        context_signals = [item["signal"] for item in self.memory[-7:]] if self.memory else []
        context_summary = "\n".join([
            f"- {s.get('type', 'unknown')} (actor: {s.get('tags', {}).get('actor', 'N/A')}, service: {s.get('tags', {}).get('service_name', 'N/A')}, desc: {s.get('impact_description', '')})"
            for s in context_signals
        ])
        prompt = f"""
        You are simulating an executive persona in an IT organization simulation.
        Persona: {persona['name']} (focus: {persona['focus']}, pressure style: {persona['pressure_style']}, priorities: {persona['priorities']}, communication style: {persona['communication_style']})
        Recent signals:
        {context_summary}
        
        Generate a JSON object for an executive {signal_type} signal. Include:
        - type: (e.g. executive_directive, priority_shift, executive_pressure, strategic_directive)
        - tags: (actor, exec_persona, relevant details, severity, pressure_level, affected_agents/target_agents, communication_style, urgency, business_impact, etc.)
        - impact_description: a realistic, detailed message from the executive in their style
        - confidence_score: float between 0.8 and 0.99
        """
        try:
            response = self.llm_integration.generate_response(prompt)
            # Handle markdown code blocks
            if "```json" in response:
                start = response.find("```json") + 7
                end = response.find("```", start)
                if end == -1:
                    # Find the last complete JSON object
                    brace_count = 0
                    end = start
                    for i, char in enumerate(response[start:], start):
                        if char == '{':
                            brace_count += 1
                        elif char == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                end = i + 1
                                break
                json_str = response[start:end].strip()
            elif "```" in response:
                start = response.find("```") + 3
                end = response.find("```", start)
                if end == -1:
                    # Find the last complete JSON object
                    brace_count = 0
                    end = start
                    for i, char in enumerate(response[start:], start):
                        if char == '{':
                            brace_count += 1
                        elif char == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                end = i + 1
                                break
                json_str = response[start:end].strip()
            elif "{" in response and "}" in response:
                start = response.find("{")
                # Find the last complete JSON object
                brace_count = 0
                end = start
                for i, char in enumerate(response[start:], start):
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            end = i + 1
                            break
                json_str = response[start:end]
            else:
                raise Exception("No JSON found in response")
            
            signal = json.loads(json_str)
            # Ensure actor is set
            if "tags" in signal:
                signal["tags"]["actor"] = self.agent_id
            return signal
        except Exception as e:
            pass
        # Fallback to template if LLM fails
        return getattr(self, f"_template_{signal_type}")()

    def _generate_urgent_directive(self) -> Dict[str, Any]:
        if self.llm_integration:
            return self._llm_generate_signal("urgent_directive")
        return self._template_urgent_directive()

    def _generate_priority_shift(self) -> Dict[str, Any]:
        if self.llm_integration:
            return self._llm_generate_signal("priority_shift")
        return self._template_priority_shift()

    def _generate_pressure_signal(self) -> Dict[str, Any]:
        if self.llm_integration:
            return self._llm_generate_signal("pressure_signal")
        return self._template_pressure_signal()

    def _generate_strategic_directive(self) -> Dict[str, Any]:
        if self.llm_integration:
            return self._llm_generate_signal("strategic_directive")
        return self._template_strategic_directive()

    # Template fallback methods (unchanged from before, renamed)
    def _template_urgent_directive(self) -> Dict[str, Any]:
        directive_types = [
            "all_hands_on_deck", "customer_priority_override", "emergency_response_mode",
            "immediate_escalation", "executive_oversight", "crisis_management"
        ]
        
        directive_type = random.choice(directive_types)
        self.pressure_level = max(0, self.pressure_level - 5)  # Directive reduces pressure
        
        # Apply pressure to all agents
        self.affected_agents.update(["SupportAgent_1", "SREAgent_1", "DeveloperAgent_1", "ProductManager_1"])
        
        return {
            "type": "executive_directive",
            "tags": {
                "actor": self.agent_id,
                "exec_persona": self.current_persona["name"],
                "directive_type": directive_type,
                "severity": f"Sev{random.randint(3, 5)}",
                "pressure_level": self.pressure_level,
                "affected_agents": list(self.affected_agents),
                "communication_style": self.current_persona["communication_style"],
                "urgency": "immediate",
                "business_impact": random.choice(["revenue_at_risk", "customer_churn", "reputation_damage", "legal_liability"])
            },
            "impact_description": f"Executive directive from {self.current_persona['name']} for {directive_type}. "
                                f"This creates immediate pressure on {list(self.affected_agents)} to prioritize "
                                f"{random.choice(['revenue_at_risk', 'customer_churn', 'reputation_damage', 'legal_liability'])} "
                                f"over normal operations. Communication style is {self.current_persona['communication_style']}.",
            "confidence_score": 0.95
        }

    def _template_priority_shift(self) -> Dict[str, Any]:
        priority_shifts = [
            "customer_support_priority", "bugfix_over_feature", "reliability_over_speed",
            "security_over_convenience", "compliance_over_innovation"
        ]
        
        shift_type = random.choice(priority_shifts)
        target_agents = random.sample(["SupportAgent_1", "SREAgent_1", "DeveloperAgent_1", "ProductManager_1"], 
                                    random.randint(1, 3))
        
        self.affected_agents.update(target_agents)
        self.pressure_level = max(0, self.pressure_level - 3)
        
        return {
            "type": "priority_shift",
            "tags": {
                "actor": self.agent_id,
                "exec_persona": self.current_persona["name"],
                "shift_type": shift_type,
                "severity": f"Sev{random.randint(2, 4)}",
                "pressure_level": self.pressure_level,
                "target_agents": target_agents,
                "communication_style": self.current_persona["communication_style"],
                "urgency": "high",
                "business_justification": random.choice([
                    "customer_escalation", "revenue_impact", "compliance_requirement", 
                    "competitive_pressure", "investor_expectation"
                ])
            },
            "impact_description": f"Priority shift from {self.current_persona['name']} for {shift_type}. "
                                f"Target agents {target_agents} must now prioritize this over their current work. "
                                f"Justified by {random.choice(['customer_escalation', 'revenue_impact', 'compliance_requirement', 'competitive_pressure', 'investor_expectation'])}.",
            "confidence_score": 0.9
        }

    def _template_pressure_signal(self) -> Dict[str, Any]:
        pressure_types = [
            "deadline_pressure", "quality_pressure", "cost_pressure", "performance_pressure",
            "customer_satisfaction_pressure", "innovation_pressure"
        ]
        
        pressure_type = random.choice(pressure_types)
        target_agent = random.choice(["SupportAgent_1", "SREAgent_1", "DeveloperAgent_1", "ProductManager_1"])
        
        self.affected_agents.add(target_agent)
        
        return {
            "type": "executive_pressure",
            "tags": {
                "actor": self.agent_id,
                "exec_persona": self.current_persona["name"],
                "pressure_type": pressure_type,
                "severity": f"Sev{random.randint(1, 3)}",
                "pressure_level": self.pressure_level,
                "target_agent": target_agent,
                "communication_style": self.current_persona["communication_style"],
                "urgency": "medium",
                "pressure_method": random.choice([
                    "direct_communication", "through_manager", "all_hands_meeting", 
                    "email_blast", "one_on_one", "team_meeting"
                ])
            },
            "impact_description": f"Executive pressure from {self.current_persona['name']} on {target_agent} "
                                f"regarding {pressure_type}. Applied through {random.choice(['direct_communication', 'through_manager', 'all_hands_meeting', 'email_blast', 'one_on_one', 'team_meeting'])}. "
                                f"Communication style is {self.current_persona['communication_style']}.",
            "confidence_score": 0.85
        }

    def _template_strategic_directive(self) -> Dict[str, Any]:
        strategic_focuses = [
            "technical_excellence", "customer_centricity", "operational_efficiency",
            "innovation_leadership", "cost_optimization", "quality_first"
        ]
        
        focus = random.choice(strategic_focuses)
        
        return {
            "type": "strategic_directive",
            "tags": {
                "actor": self.agent_id,
                "exec_persona": self.current_persona["name"],
                "strategic_focus": focus,
                "severity": f"Sev{random.randint(1, 2)}",
                "pressure_level": self.pressure_level,
                "communication_style": self.current_persona["communication_style"],
                "urgency": "low",
                "timeline": random.choice(["immediate", "this_quarter", "this_year", "ongoing"]),
                "success_metrics": random.choice([
                    "customer_satisfaction", "system_reliability", "development_velocity", 
                    "cost_efficiency", "innovation_output", "team_morale"
                ])
            },
            "impact_description": f"Strategic directive from {self.current_persona['name']} focusing on {focus}. "
                                f"This sets the organizational direction with success measured by "
                                f"{random.choice(['customer_satisfaction', 'system_reliability', 'development_velocity', 'cost_efficiency', 'innovation_output', 'team_morale'])}. "
                                f"Timeline is {random.choice(['immediate', 'this_quarter', 'this_year', 'ongoing'])}.",
            "confidence_score": 0.8
        }

    def apply_pressure_to_agent(self, agent_id: str) -> Dict[str, Any]:
        """Apply direct pressure to a specific agent."""
        pressure_methods = [
            "urgent_meeting", "direct_call", "escalation_email", "performance_review",
            "resource_reallocation", "deadline_imposition"
        ]
        
        return {
            "type": "agent_pressure",
            "tags": {
                "actor": self.agent_id,
                "exec_persona": self.current_persona["name"],
                "target_agent": agent_id,
                "pressure_method": random.choice(pressure_methods),
                "severity": f"Sev{random.randint(2, 4)}",
                "pressure_level": self.pressure_level,
                "communication_style": self.current_persona["communication_style"],
                "urgency": "high",
                "consequence": random.choice([
                    "performance_impact", "career_implication", "resource_reduction", 
                    "responsibility_increase", "deadline_acceleration"
                ])
            },
            "impact_description": f"Direct pressure from {self.current_persona['name']} on {agent_id} "
                                f"via {random.choice(pressure_methods)}. This may result in "
                                f"{random.choice(['performance_impact', 'career_implication', 'resource_reduction', 'responsibility_increase', 'deadline_acceleration'])}.",
            "confidence_score": 0.9
        } 