import random
from typing import Dict, Any, List
from agent_base import Agent
import json


class CustomerAgent(Agent):
    """
    CustomerAgent represents external customers who interact with the organization.
    They generate signals like complaints, escalations, feature requests, and demands.
    Now uses LLM to generate all customer complaints and escalations if available.
    """

    def __init__(self, agent_id: str, llm_integration=None, company_profile_generator=None, chaos_level: int = 5):
        super().__init__(agent_id)
        self.llm_integration = llm_integration
        self.company_profile_generator = company_profile_generator
        self.chaos_level = max(1, min(10, chaos_level))  # Ensure chaos level is 1-10
        self.customer_personas = [
            {
                "name": "Enterprise Customer",
                "tolerance": "low",
                "escalation_style": "aggressive",
                "demands": ["immediate resolution", "compensation", "SLA credits"],
                "communication_style": "formal but demanding"
            },
            {
                "name": "Startup Founder",
                "tolerance": "very low", 
                "escalation_style": "emotional",
                "demands": ["urgent fix", "personal attention", "feature priority"],
                "communication_style": "passionate and urgent"
            },
            {
                "name": "Developer Customer",
                "tolerance": "medium",
                "escalation_style": "technical",
                "demands": ["detailed explanation", "timeline", "workaround"],
                "communication_style": "analytical but frustrated"
            },
            {
                "name": "Non-Technical Customer",
                "tolerance": "very low",
                "escalation_style": "confused",
                "demands": ["simple explanation", "refund", "alternative solution"],
                "communication_style": "frustrated and overwhelmed"
            }
        ]
        self.current_persona = random.choice(self.customer_personas)
        # Start with higher frustration to test complaint generation
        self.frustration_level = random.randint(3, 6)
        self.escalation_count = 0
        self.last_complaint_tick = -1

    def get_frustration_threshold(self) -> int:
        """Get frustration threshold based on chaos level."""
        # Chaos 1: High threshold (hard to frustrate), Chaos 10: Low threshold (easy to frustrate)
        base_threshold = 8 - (self.chaos_level - 1)  # 8 at chaos 1, 1 at chaos 10
        return max(1, base_threshold)

    def perceive_signals(self, signals: List[Dict[str, Any]]) -> None:
        """Customer perceives signals and reacts emotionally to service issues."""
        # Use the enhanced perception method from base class
        super().perceive_signals_with_context(signals)
        
        # Increase frustration when seeing service issues
        for signal in signals:
            if signal.get("type") in ["service_unavailable", "error_rate_spike", "db_connection_timeout"]:
                self.frustration_level += random.randint(1, 3)
            
            # Get very frustrated when seeing incidents
            if signal.get("type") == "incident_created":
                self.frustration_level += random.randint(2, 5)
                
            # Escalate when seeing postmortems (indicates serious issues)
            if signal.get("type") == "postmortem_triggered":
                self.frustration_level += random.randint(3, 7)

    def decide_action(self) -> Dict[str, Any]:
        """Customer decides whether to complain, escalate, or make demands."""
        if not self.memory:
            return None

        frustration_threshold = self.get_frustration_threshold()
        
        # Customer behavior based on frustration level and persona
        if self.frustration_level > frustration_threshold + 2:
            return self._generate_escalation()
        elif self.frustration_level > frustration_threshold:
            return self._generate_complaint()
        elif self.frustration_level > frustration_threshold - 2:
            return self._generate_feature_request()
        elif random.random() < 0.4:
            return self._generate_general_inquiry()
        
        return None

    def _llm_generate_signal(self, signal_type: str) -> Dict[str, Any]:
        """
        Use LLM to generate a customer signal (complaint, escalation, feature request, inquiry).
        """
        persona = self.current_persona
        context_signals = [item["signal"] for item in self.memory[-5:]] if self.memory else []
        
        # Build customer-facing context from recent signals
        customer_context = []
        for signal in context_signals:
            service_name = signal.get('tags', {}).get('service_name', 'N/A')
            if self.company_profile_generator:
                feature_name = self.company_profile_generator.get_feature_name(service_name)
                customer_issue = self.company_profile_generator.get_customer_facing_issue(service_name)
                customer_context.append(f"- {signal.get('type', 'unknown')} affecting {feature_name}: {customer_issue}")
            else:
                customer_context.append(f"- {signal.get('type', 'unknown')} (service: {service_name}, desc: {signal.get('impact_description', '')})")
        
        context_summary = "\n".join(customer_context) if customer_context else "No recent issues detected"
        
        # Get company context
        company_context = ""
        if self.company_profile_generator and self.company_profile_generator.company_profile:
            company_context = f"Company: {self.company_profile_generator.company_profile['company_name']} ({self.company_profile_generator.company_profile['business_type']})"
        
        # Get a specific service to complain about
        target_service = "general"
        if context_signals:
            target_service = context_signals[-1].get('tags', {}).get('service_name', 'general')
        
        # Get customer-facing context for the target service
        customer_issue_context = ""
        if self.company_profile_generator:
            complaint_context = self.company_profile_generator.get_customer_complaint_context(target_service)
            customer_issue_context = f"""
            Customer is experiencing issues with: {complaint_context['feature_name']}
            Feature description: {complaint_context['feature_description']}
            Common issues: {', '.join(complaint_context['common_issues'])}
            """
        
        prompt = f"""
        You are simulating a customer persona in an IT organization simulation.
        
        {company_context}
        Persona: {persona['name']} (tolerance: {persona['tolerance']}, escalation style: {persona['escalation_style']}, demands: {persona['demands']}, communication style: {persona['communication_style']})
        
        Recent customer-facing issues:
        {context_summary}
        
        {customer_issue_context}
        
        Generate a realistic customer {signal_type}. The customer should complain about what they actually experience (e.g., "can't log in", "payment failed", "order stuck", "website is slow"), NOT internal service names.
        
        Return a valid JSON object with these fields:
        - type: "customer_{signal_type}"
        - tags: object with actor, customer_persona, escalation_target, escalation_type, severity, escalation_level, demand, communication_style, threat_level
        - impact_description: A realistic customer message in their style complaining about customer-facing issues
        - confidence_score: 0.95
        
        Make the impact_description sound like a real customer complaint about what they're experiencing.
        """
        
        try:
            response = self.llm_integration.generate_response(prompt)
            # Try to extract JSON from the response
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
            
            # Clean up common JSON issues
            json_str = json_str.replace('\n', ' ').replace('\r', ' ')
            json_str = json_str.replace('",}', '"}').replace(',}', '}').replace(',]', ']')
            
            signal = json.loads(json_str)
            # Ensure actor is set
            if "tags" in signal:
                signal["tags"]["actor"] = self.agent_id
            return signal
        except Exception as e:
            # Silently fall back to template - don't print errors to avoid spam
            pass
        
        # Fallback to template if LLM fails
        fallback_map = {
            "complaint": "complaint",
            "escalation": "escalation",
            "feature_request": "feature_request",
            "inquiry": "general_inquiry"
        }
        fallback_method = fallback_map.get(signal_type, signal_type)
        return getattr(self, f"_template_{fallback_method}")()

    def _generate_complaint(self) -> Dict[str, Any]:
        """Generate a customer complaint using company profile context."""
        # Skip LLM generation to avoid JSON parsing errors
        # Use template with company context instead
        
        # Fallback to template with company context
        return self._template_complaint_with_context()

    def _template_complaint_with_context(self) -> Dict[str, Any]:
        """Template complaint using company profile context."""
        if self.company_profile_generator:
            # Get a service to complain about
            target_service = "user-service"
            if self.memory:
                target_service = self.memory[-1]["signal"].get('tags', {}).get('service_name', 'user-service')
            
            complaint_context = self.company_profile_generator.get_customer_complaint_context(target_service)
            customer_issue = random.choice(complaint_context['common_issues'])
            
            self.frustration_level = max(0, self.frustration_level - 2)
            
            return {
                "type": "customer_complaint",
                "tags": {
                    "actor": self.agent_id,
                    "customer_persona": self.current_persona["name"],
                    "complaint_type": "service_issue",
                    "severity": f"Sev{random.randint(1, 4)}",
                    "escalation_level": min(3, self.escalation_count),
                    "demand": random.choice(self.current_persona["demands"]),
                    "communication_style": self.current_persona["communication_style"],
                    "feature_name": complaint_context['feature_name']
                },
                "impact_description": f"Customer complaint from {self.current_persona['name']} about {complaint_context['feature_name']}: {customer_issue}. "
                                    f"Customer is demanding {random.choice(self.current_persona['demands'])} and "
                                    f"communicating in a {self.current_persona['communication_style']} manner.",
                "confidence_score": 0.9
            }
        
        # Ultimate fallback
        return self._template_complaint()

    def _generate_escalation(self) -> Dict[str, Any]:
        if self.llm_integration:
            return self._llm_generate_signal("escalation")
        return self._template_escalation()

    def _generate_feature_request(self) -> Dict[str, Any]:
        if self.llm_integration:
            return self._llm_generate_signal("feature_request")
        return self._template_feature_request()

    def _generate_general_inquiry(self) -> Dict[str, Any]:
        if self.llm_integration:
            return self._llm_generate_signal("inquiry")
        return self._template_general_inquiry()

    # Template fallback methods (unchanged from before, renamed)
    def _template_complaint(self) -> Dict[str, Any]:
        complaint_types = [
            "service_slow", "feature_broken", "billing_issue", "support_unresponsive",
            "documentation_poor", "api_downtime", "data_loss", "security_concern"
        ]
        
        complaint_type = random.choice(complaint_types)
        self.frustration_level = max(0, self.frustration_level - 2)  # Complaining reduces frustration slightly
        
        return {
            "type": "customer_complaint",
            "tags": {
                "actor": self.agent_id,
                "customer_persona": self.current_persona["name"],
                "complaint_type": complaint_type,
                "severity": f"Sev{random.randint(1, 4)}",
                "escalation_level": min(3, self.escalation_count),
                "demand": random.choice(self.current_persona["demands"]),
                "communication_style": self.current_persona["communication_style"]
            },
            "impact_description": f"Customer complaint from {self.current_persona['name']} regarding {complaint_type}. "
                                f"Customer is demanding {random.choice(self.current_persona['demands'])} and "
                                f"communicating in a {self.current_persona['communication_style']} manner.",
            "confidence_score": 0.9
        }

    def _template_escalation(self) -> Dict[str, Any]:
        escalation_targets = ["SupportAgent", "SREAgent", "ProductManager_1", "CTO", "CEO"]
        escalation_type = random.choice(["urgent", "critical", "emergency"])
        
        self.escalation_count += 1
        self.frustration_level = max(0, self.frustration_level - 3)
        
        return {
            "type": "customer_escalation",
            "tags": {
                "actor": self.agent_id,
                "customer_persona": self.current_persona["name"],
                "escalation_target": random.choice(escalation_targets),
                "escalation_type": escalation_type,
                "severity": f"Sev{random.randint(2, 5)}",
                "escalation_level": min(3, self.escalation_count),
                "demand": random.choice(self.current_persona["demands"]),
                "communication_style": self.current_persona["communication_style"],
                "threat_level": random.choice(["refund_demand", "contract_termination", "legal_action", "social_media"])
            },
            "impact_description": f"Customer escalation from {self.current_persona['name']} to "
                                f"{random.choice(escalation_targets)}. This is a {escalation_type} escalation "
                                f"with {random.choice(['refund_demand', 'contract_termination', 'legal_action', 'social_media'])} threat. "
                                f"Customer is demanding {random.choice(self.current_persona['demands'])}.",
            "confidence_score": 0.95
        }

    def _template_feature_request(self) -> Dict[str, Any]:
        feature_types = [
            "new_integration", "performance_improvement", "ui_enhancement", 
            "api_addition", "mobile_support", "analytics_feature", "automation"
        ]
        
        return {
            "type": "customer_feature_request",
            "tags": {
                "actor": self.agent_id,
                "customer_persona": self.current_persona["name"],
                "feature_type": random.choice(feature_types),
                "priority": random.choice(["low", "medium", "high", "urgent"]),
                "business_impact": random.choice(["revenue_increase", "cost_reduction", "user_satisfaction", "competitive_advantage"]),
                "timeline": random.choice(["ASAP", "next_quarter", "next_month", "this_year"]),
                "communication_style": self.current_persona["communication_style"]
            },
            "impact_description": f"Feature request from {self.current_persona['name']} for "
                                f"{random.choice(feature_types)}. Customer indicates this would provide "
                                f"{random.choice(['revenue_increase', 'cost_reduction', 'user_satisfaction', 'competitive_advantage'])} "
                                f"and needs it {random.choice(['ASAP', 'next_quarter', 'next_month', 'this_year'])}.",
            "confidence_score": 0.85
        }

    def _template_general_inquiry(self) -> Dict[str, Any]:
        inquiry_types = [
            "pricing_question", "documentation_request", "training_request", 
            "partnership_inquiry", "roadmap_question", "support_hours"
        ]
        
        return {
            "type": "customer_inquiry",
            "tags": {
                "actor": self.agent_id,
                "customer_persona": self.current_persona["name"],
                "inquiry_type": random.choice(inquiry_types),
                "priority": random.choice(["low", "medium"]),
                "communication_style": self.current_persona["communication_style"],
                "response_urgency": random.choice(["standard", "within_24h", "within_week"])
            },
            "impact_description": f"General inquiry from {self.current_persona['name']} regarding "
                                f"{random.choice(inquiry_types)}. Customer expects response "
                                f"{random.choice(['standard', 'within_24h', 'within_week'])}.",
            "confidence_score": 0.8
        }

    def _generate_credit_demand(self) -> Dict[str, Any]:
        """Generate a customer demanding credits/compensation."""
        credit_types = [
            "SLA_credit", "downtime_compensation", "billing_adjustment", 
            "service_credit", "refund_request", "penalty_waiver"
        ]
        
        return {
            "type": "customer_credit_demand",
            "tags": {
                "actor": self.agent_id,
                "customer_persona": self.current_persona["name"],
                "credit_type": random.choice(credit_types),
                "amount": f"${random.randint(100, 10000)}",
                "justification": random.choice([
                    "service_downtime", "performance_issues", "feature_missing", 
                    "support_delays", "billing_error", "contract_violation"
                ]),
                "escalation_level": min(3, self.escalation_count),
                "threat_level": random.choice(["refund_demand", "contract_termination", "legal_action"]),
                "communication_style": self.current_persona["communication_style"]
            },
            "impact_description": f"Credit demand from {self.current_persona['name']} for "
                                f"{random.choice(credit_types)} amounting to ${random.randint(100, 10000)}. "
                                f"Customer cites {random.choice(['service_downtime', 'performance_issues', 'feature_missing', 'support_delays', 'billing_error', 'contract_violation'])} "
                                f"as justification and threatens {random.choice(['refund_demand', 'contract_termination', 'legal_action'])}.",
            "confidence_score": 0.9
        } 