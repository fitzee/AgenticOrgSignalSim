import json
import random
from typing import Dict, List, Any
from llm_integration import LLMIntegration


class DynamicScenarioGenerator:
    """
    Generates dynamic, believable scenarios using LLM integration.
    Creates realistic organizational situations that agents must respond to.
    Now uses company profile for customer-facing context.
    """

    def __init__(self, llm_integration: LLMIntegration, company_profile_generator=None):
        self.llm_integration = llm_integration
        self.company_profile_generator = company_profile_generator
        self.scenario_templates = [
            "system_outage",
            "feature_rollout_issue", 
            "security_incident",
            "performance_degradation",
            "customer_complaint",
            "deployment_failure",
            "data_integrity_issue",
            "third_party_service_failure",
            "capacity_issue",
            "configuration_error",
            "waf_attack",
            "brute_force_attempt",
            "data_breach_alert",
            "malware_detection"
        ]
        # Cache for generated service names to maintain consistency
        self.service_name_cache = set()

    def generate_service_names(self, count: int = 5) -> List[str]:
        """
        Generate realistic service names using LLM or fallback to templates.
        """
        if self.llm_integration:
            prompt = f"""
            Generate {count} realistic microservice names for a modern tech company.
            Return only a JSON array of strings, like: ["user-service", "payment-gateway", "notification-api"]
            
            Make them realistic and varied - include services like:
            - Core business services (user, payment, order, inventory)
            - Infrastructure services (auth, database, cache, queue)
            - External integrations (email, sms, analytics, monitoring)
            - Internal tools (admin, reporting, dashboard)
            
            Use common naming patterns: kebab-case, descriptive, and realistic.
            """
            
            try:
                response = self.llm_integration.generate_response(prompt)
                # Handle markdown code blocks for arrays
                if "```json" in response:
                    start = response.find("```json") + 7
                    end = response.find("```", start)
                    if end == -1:
                        # Find the last complete JSON array
                        bracket_count = 0
                        end = start
                        for i, char in enumerate(response[start:], start):
                            if char == '[':
                                bracket_count += 1
                            elif char == ']':
                                bracket_count -= 1
                                if bracket_count == 0:
                                    end = i + 1
                                    break
                    json_str = response[start:end].strip()
                elif "```" in response:
                    start = response.find("```") + 3
                    end = response.find("```", start)
                    if end == -1:
                        # Find the last complete JSON array
                        bracket_count = 0
                        end = start
                        for i, char in enumerate(response[start:], start):
                            if char == '[':
                                bracket_count += 1
                            elif char == ']':
                                bracket_count -= 1
                                if bracket_count == 0:
                                    end = i + 1
                                    break
                    json_str = response[start:end].strip()
                elif "[" in response and "]" in response:
                    start = response.find("[")
                    # Find the last complete JSON array
                    bracket_count = 0
                    end = start
                    for i, char in enumerate(response[start:], start):
                        if char == '[':
                            bracket_count += 1
                        elif char == ']':
                            bracket_count -= 1
                            if bracket_count == 0:
                                end = i + 1
                                break
                    json_str = response[start:end]
                else:
                    raise Exception("No JSON array found in response")
                
                service_names = json.loads(json_str)
                # Add to cache and return
                self.service_name_cache.update(service_names)
                return service_names
            except:
                pass
        
        # Fallback service names - more varied and realistic
        fallback_services = [
            "user-management-service", "payment-processor", "order-fulfillment-api",
            "inventory-service", "notification-center", "analytics-engine",
            "authentication-service", "authorization-gateway", "session-manager",
            "email-service", "sms-gateway", "push-notification-service",
            "file-storage-service", "cdn-service", "load-balancer",
            "rate-limiter", "circuit-breaker", "service-discovery",
            "config-service", "logging-service", "monitoring-dashboard",
            "admin-panel", "reporting-service", "audit-service",
            "billing-service", "subscription-manager", "usage-tracker",
            "search-service", "recommendation-engine", "content-delivery",
            "data-pipeline", "etl-service", "data-warehouse",
            "machine-learning-api", "prediction-service", "fraud-detection"
        ]
        
        # Return random selection, ensuring we don't repeat too much
        available_services = [s for s in fallback_services if s not in self.service_name_cache]
        if len(available_services) < count:
            # Reset cache if we're running low
            self.service_name_cache.clear()
            available_services = fallback_services
        
        selected = random.sample(available_services, min(count, len(available_services)))
        self.service_name_cache.update(selected)
        return selected

    def get_random_service_name(self) -> str:
        """
        Get a random service name, generating new ones if needed.
        """
        if len(self.service_name_cache) < 3:
            self.generate_service_names(10)
        
        return random.choice(list(self.service_name_cache))

    def generate_scenario(self, tick: int) -> Dict[str, Any]:
        """
        Generate a dynamic scenario for the current tick using company profile context.
        """
        company_context = ""
        if self.company_profile_generator and self.company_profile_generator.company_profile:
            profile = self.company_profile_generator.company_profile
            company_context = f"""
            Company: {profile['company_name']} ({profile['business_type']})
            Industry: {profile['industry']}
            Headquarters: {profile['headquarters']}
            Employee Count: {profile['employee_count']}
            Target Markets: {', '.join(profile['target_markets'])}
            Customer Segments: {', '.join([seg['name'] for seg in profile.get('customer_segments', [])])}
            """
        
        if self.llm_integration:
            prompt = f"""
            Generate a realistic IT organization scenario for tick {tick}.
            
            Company Context:
            {company_context}
            
            Create a JSON object with:
            1. scenario_name: A descriptive name specific to this company
            2. description: What's happening (use customer-facing language)
            3. initial_signals: Array of 1-3 realistic signals
            4. severity: low/medium/high/critical
            5. affected_services: Array of 2-4 realistic service names
            6. customer_impact: Description of customer impact (use customer-facing language)
            
            For service names, use realistic microservice names like:
            - user-management-service, payment-processor, order-fulfillment-api
            - notification-center, analytics-engine, authentication-service
            - inventory-service, billing-service, search-service
            
            Scenario types can include:
            - System outages, performance issues, deployment failures
            - Security incidents: WAF attacks, brute force attempts, data breaches
            - Customer complaints, feature rollout issues
            - Infrastructure problems: capacity issues, configuration errors
            
            For security scenarios, use signal types like:
            - waf_rule_triggered, waf_blocked_request, security_alert
            - threat_detected, security_incident, brute_force_attempt
            - data_breach_alert, malware_detected, ip_blocked
            
            Make it realistic for this specific company's business and customer base.
            Focus on how customers would experience the issue.
            """
            try:
                response = self.llm_integration.generate_response(prompt)
                from org_structure_generator import debug_print
                debug_print(f"[DEBUG] LLM scenario response (first 200 chars): {response[:200]}...")
                # Robust code block extraction
                import re
                json_str = None
                code_blocks = re.split(r'```(?:json)?', response)
                for i, block in enumerate(code_blocks):
                    block_stripped = block.strip()
                    debug_print(f"[DEBUG] Scenario code block {i} (length: {len(block_stripped)}): {block_stripped[:100]}...")
                    if '{' in block_stripped and '}' in block_stripped and 'scenario_name' in block_stripped:
                        # Try to extract the JSON object from the first '{' to the last '}':
                        start = block_stripped.find('{')
                        end = block_stripped.rfind('}') + 1
                        json_candidate = block_stripped[start:end]
                        debug_print(f"[DEBUG] Scenario JSON candidate before cleanup (length: {len(json_candidate)}): {json_candidate[:200]}...")
                        # Clean up common JSON issues
                        json_candidate = json_candidate.replace('\n', ' ').replace('\r', ' ')
                        json_candidate = json_candidate.replace(',}', '}').replace(',]', ']')
                        try:
                            scenario = json.loads(json_candidate)
                            debug_print(f"[DEBUG] Successfully parsed scenario JSON from code block {i}.")
                            # Ensure we have service names and add them to cache
                            if "affected_services" in scenario:
                                self.service_name_cache.update(scenario["affected_services"])
                            return scenario
                        except Exception as e:
                            debug_print(f"[DEBUG] Scenario JSON parsing failed in code block {i}: {e}")
                            debug_print(f"[DEBUG] Scenario JSON string was: {json_candidate}")
                if not json_str:
                    debug_print(f"[DEBUG] No scenario code block found. Full LLM response: {response}")
                    # Fallback to previous logic
                    if '{' in response and '}' in response:
                        start = response.find('{')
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
                        debug_print(f"[DEBUG] Extracted scenario JSON from plain text (length: {len(json_str)}): {json_str[:200]}...")
                if json_str:
                    # Clean up common JSON issues
                    json_str = json_str.replace('\n', ' ').replace('\r', ' ')
                    json_str = json_str.replace('",}', '"}').replace(',}', '}').replace(',]', ']')
                    try:
                        scenario = json.loads(json_str)
                        # Ensure we have service names and add them to cache
                        if "affected_services" in scenario:
                            self.service_name_cache.update(scenario["affected_services"])
                        return scenario
                    except Exception as e:
                        debug_print(f"[DEBUG] Scenario JSON parsing failed: {e}")
                        debug_print(f"[DEBUG] Scenario JSON string was: {json_str}")
            except Exception as e:
                debug_print(f"[DEBUG] LLM scenario generation failed: {e}")
        
        # Fallback template with dynamic service names
        affected_services = self.generate_service_names(random.randint(2, 4))
        primary_service = affected_services[0]
        
        # Randomly choose scenario type including security scenarios
        scenario_types = [
            ("service_unavailable", "Service issue detected"),
            ("waf_rule_triggered", "Security threat detected"),
            ("brute_force_attempt", "Authentication attack detected"),
            ("data_breach_alert", "Data security incident"),
            ("malware_detected", "Malicious activity detected"),
            ("threat_detected", "Security threat identified")
        ]
        
        signal_type, issue_description = random.choice(scenario_types)
        
        # Use company profile to get customer-facing context
        customer_issue = issue_description
        if self.company_profile_generator and signal_type == "service_unavailable":
            customer_issue = self.company_profile_generator.get_customer_facing_issue(primary_service)
        
        # Create appropriate tags based on signal type
        tags = {
            "actor": "system_monitor",
            "service_name": primary_service,
            "severity": "high",
            "correlation_id": f"SCENARIO-{tick}"
        }
        
        # Add security-specific tags for security scenarios
        if signal_type.startswith("waf_"):
            tags.update({
                "security_type": "waf_protection",
                "rule_id": f"WAF_RULE_{random.randint(100, 999)}",
                "rule_name": "Security Rule Triggered"
            })
        elif signal_type in ["brute_force_attempt", "data_breach_alert", "malware_detected", "threat_detected"]:
            tags.update({
                "security_type": "threat_detection",
                "threat_level": random.choice(["low", "medium", "high", "critical"])
            })
        
        return {
            "scenario_name": f"Dynamic Scenario - Tick {tick}",
            "description": f"Customer-facing issue: {customer_issue}",
            "initial_signals": [
                {
                    "type": signal_type,
                    "tags": tags,
                    "impact_description": f"Customer issue: {customer_issue}",
                    "confidence_score": 0.9
                }
            ],
            "severity": "high",
            "affected_services": affected_services,
            "customer_impact": f"Customers experiencing: {customer_issue}"
        }

    def generate_background_events(self, tick: int) -> List[Dict[str, Any]]:
        """
        Generate random background events with dynamic service names.
        """
        events = []
        for i in range(random.randint(1, 3)):
            event = {
                "type": random.choice(["health_check_successful", "autoscaling_normal", "log_ingestion_status"]),
                "tags": {
                    "actor": "system_monitor",
                    "service_name": self.get_random_service_name(),
                    "severity": f"Sev{random.randint(1, 5)}",
                    "correlation_id": f"BG-{tick}-{i}"
                },
                "impact_description": f"Background system event",
                "confidence_score": random.uniform(0.7, 0.95)
            }
            events.append(event)
        return events 