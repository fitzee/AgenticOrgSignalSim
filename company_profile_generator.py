import json
import random
import os
from typing import Dict, Any, List, Optional
from llm_integration import LLMIntegration

def debug_print(msg):
    if os.environ.get("AGENTIC_DEBUG", "0") == "1":
        print(f"[DEBUG] {msg}")

class CompanyProfileGenerator:
    """
    Generates a fictional company profile using LLM to create realistic business context.
    This provides customer-facing features and maps them to internal services.
    """

    def __init__(self, llm_integration: LLMIntegration):
        self.llm_integration = llm_integration
        self.company_profile = None
        self.service_mappings = {}

    def generate_company_profile(self, org_size: Optional[int] = None) -> Dict[str, Any]:
        """
        Generate a complete company profile with business context and service mappings.
        
        Args:
            org_size: Optional org size (1=startup, 2=midmarket, 3=enterprise)
        """
        if self.llm_integration:
            # Build prompt based on org size if specified
            org_context = ""
            if org_size:
                if org_size == 1:
                    org_context = " This should be a startup company (50-200 employees)."
                elif org_size == 2:
                    org_context = " This should be a midmarket company (200-1000 employees)."
                elif org_size == 3:
                    org_context = " This should be an enterprise company (1000+ employees)."
            
            # Use a much simpler prompt to avoid truncation
            prompt = f"""
            Generate a fictional tech company.{org_context} Return ONLY a JSON object with:
            {{
                "company_name": "Unique company name",
                "business_type": "SaaS, e-commerce, fintech, healthcare tech, etc.",
                "industry": "specific industry",
                "headquarters": "city, country",
                "employee_count": "number between 50-5000"
            }}
            
            Be creative with the name and industry.
            """
            
            try:
                response = self.llm_integration.generate_response(prompt)
                debug_print(f"LLM Response (first 200 chars): {response[:200]}...")
                
                # Handle markdown code blocks
                if "```json" in response:
                    start = response.find("```json") + 7
                    end = response.find("```", start)
                    if end == -1:
                        end = response.rfind("}")
                    json_str = response[start:end].strip()
                elif "```" in response:
                    start = response.find("```") + 3
                    end = response.find("```", start)
                    if end == -1:
                        end = response.rfind("}")
                    json_str = response[start:end].strip()
                elif "{" in response and "}" in response:
                    start = response.find("{")
                    end = response.rfind("}") + 1
                    json_str = response[start:end]
                else:
                    raise Exception("No JSON found in response")
                
                debug_print(f"Extracted JSON (first 200 chars): {json_str[:200]}...")
                
                # Clean up common JSON issues
                json_str = json_str.replace('\n', ' ').replace('\r', ' ')
                json_str = json_str.replace('",}', '"}').replace(',}', '}').replace(',]', ']')
                
                # Try to fix incomplete JSON by finding the last complete object
                try:
                    simple_profile = json.loads(json_str)
                    # Verify we got a unique profile (not the fallback)
                    if simple_profile.get("company_name") and simple_profile.get("company_name") != "CloudSync Pro":
                        debug_print(f"[DEBUG] Successfully generated unique company: {simple_profile.get('company_name')}")
                        # Expand the simple profile into a full profile
                        self.company_profile = {
                            "company_name": simple_profile.get("company_name"),
                            "business_type": simple_profile.get("business_type", "SaaS Platform"),
                            "industry": simple_profile.get("industry", "Technology"),
                            "founded_year": "2020",
                            "headquarters": simple_profile.get("headquarters", "San Francisco, CA"),
                            "employee_count": simple_profile.get("employee_count", "200"),
                            "funding_stage": "Series A",
                            "target_markets": ["SMB", "Enterprise"],
                            "customer_facing_features": [
                                {
                                    "name": "Main Dashboard",
                                    "description": "Primary customer interface",
                                    "internal_services": ["user-service", "auth-service"],
                                    "common_issues": ["can't log in", "dashboard slow", "data not loading"]
                                },
                                {
                                    "name": "Analytics Platform",
                                    "description": "Business intelligence and reporting",
                                    "internal_services": ["analytics-engine", "data-pipeline"],
                                    "common_issues": ["reports not loading", "data outdated", "charts broken"]
                                },
                                {
                                    "name": "API Gateway",
                                    "description": "Integration and data exchange",
                                    "internal_services": ["api-gateway", "rate-limiter"],
                                    "common_issues": ["API calls failing", "rate limits exceeded", "authentication errors"]
                                }
                            ],
                            "customer_segments": [
                                {
                                    "name": "Enterprise Clients",
                                    "size": "500+ employees",
                                    "geography": "Global",
                                    "industry": "Technology, Finance, Healthcare",
                                    "typical_complaints": ["SLA violations", "integration issues", "support response time"],
                                    "communication_style": "formal and demanding",
                                    "pain_points": ["complex deployments", "compliance requirements", "enterprise security"]
                                },
                                {
                                    "name": "Small Business Owners",
                                    "size": "10-50 employees",
                                    "geography": "North America",
                                    "industry": "Retail, Services, Manufacturing",
                                    "typical_complaints": ["cost concerns", "feature requests", "ease of use"],
                                    "communication_style": "frustrated but hopeful",
                                    "pain_points": ["limited IT resources", "budget constraints", "time to value"]
                                }
                            ],
                            "internal_services": [
                                {
                                    "name": "user-service",
                                    "purpose": "User management and authentication",
                                    "customer_impact": "Customers can't access their accounts"
                                },
                                {
                                    "name": "analytics-engine",
                                    "purpose": "Processes business analytics and reporting",
                                    "customer_impact": "Customers can't view their business data and reports"
                                },
                                {
                                    "name": "api-gateway",
                                    "purpose": "Manages API requests and integrations",
                                    "customer_impact": "Customers can't integrate with the platform or access data"
                                }
                            ],
                            "business_metrics": {
                                "monthly_active_users": "15,000",
                                "annual_revenue": "$8M-$12M",
                                "customer_satisfaction_score": "8.2"
                            },
                            "competitive_landscape": {
                                "main_competitors": ["Competitor A", "Competitor B", "Competitor C"],
                                "differentiators": ["Innovation", "Customer service", "Ease of use"]
                            }
                        }
                        
                        # Build service mappings
                        self._build_service_mappings()
                        return self.company_profile
                    else:
                        raise Exception("Invalid company name in response")
                        
                except json.JSONDecodeError as e:
                    debug_print(f"[DEBUG] JSON decode error: {e}")
                    # Try to extract just the company name and create a minimal profile
                    if '"company_name"' in json_str:
                        # Find the company name more robustly
                        name_pattern = '"company_name":'
                        name_start = json_str.find(name_pattern)
                        if name_start != -1:
                            name_start += len(name_pattern)
                            # Skip whitespace and quotes
                            while name_start < len(json_str) and json_str[name_start] in ' \t\n\r"':
                                name_start += 1
                            # Find the end of the company name
                            name_end = name_start
                            while name_end < len(json_str) and json_str[name_end] not in '",\n\r}':
                                name_end += 1
                            
                            company_name = json_str[name_start:name_end].strip()
                            if company_name:
                                debug_print(f"[DEBUG] Extracted company name from fallback: {company_name}")
                            else:
                                debug_print(f"[DEBUG] Invalid company name extracted: '{company_name}'")
                        else:
                            debug_print("[DEBUG] Could not find company_name in response")
                    else:
                        debug_print("[DEBUG] No company name found in response")
            except Exception as e:
                debug_print(f"[DEBUG] LLM company profile generation failed: {e}")
                debug_print(f"[DEBUG] Full response was: {response}")
            # Do not raise, just fall through to fallback
        
        # Simple fallback profile - only used if LLM completely fails
        debug_print("Using fallback company profile due to LLM failure")
        self.company_profile = {
            "company_name": "CloudSync Pro",
            "business_type": "SaaS Platform",
            "industry": "Cloud Storage & Collaboration",
            "founded_year": "2019",
            "headquarters": "Austin, TX",
            "employee_count": "180",
            "funding_stage": "Series A",
            "target_markets": ["SMB", "Enterprise"],
            "customer_facing_features": [
                {
                    "name": "File Sync Dashboard",
                    "description": "Main interface for file management and synchronization",
                    "internal_services": ["file-sync-engine", "user-management-service"],
                    "common_issues": ["files not syncing", "can't upload", "sync conflicts"]
                },
                {
                    "name": "Team Collaboration",
                    "description": "Real-time document editing and team workspaces",
                    "internal_services": ["collaboration-engine", "real-time-sync"],
                    "common_issues": ["can't edit together", "changes lost", "conflicts not resolved"]
                }
            ],
            "customer_segments": [
                {
                    "name": "Small Business Teams",
                    "size": "10-100 employees",
                    "geography": "North America",
                    "industry": "Technology, Services, Creative",
                    "typical_complaints": ["storage limits", "sync speed", "mobile access"],
                    "communication_style": "friendly but frustrated",
                    "pain_points": ["budget constraints", "team coordination", "file organization"]
                }
            ],
            "internal_services": [
                {
                    "name": "file-sync-engine",
                    "purpose": "Synchronizes files across devices",
                    "customer_impact": "Customers can't access or sync their files"
                },
                {
                    "name": "collaboration-engine",
                    "purpose": "Enables real-time document collaboration",
                    "customer_impact": "Teams can't work together on documents"
                }
            ],
            "business_metrics": {
                "monthly_active_users": "12,000",
                "annual_revenue": "$5M-$8M",
                "customer_satisfaction_score": "8.5"
            },
            "competitive_landscape": {
                "main_competitors": ["Dropbox", "Google Drive", "OneDrive"],
                "differentiators": ["real-time collaboration", "enterprise security", "affordable pricing"]
            }
        }
        self._build_service_mappings()
        return self.company_profile

    def _build_service_mappings(self):
        """Build comprehensive mappings from internal services to customer-facing features."""
        # Keep the hardcoded mappings for known services
        self.service_to_feature = {
            # Core user services
            "user-service": {
                "feature_name": "User Dashboard",
                "common_issues": ["can't log in", "profile not loading", "settings not saving", "account locked"]
            },
            "auth-service": {
                "feature_name": "Authentication System", 
                "common_issues": ["login failed", "password reset not working", "2FA issues", "session expired"]
            },
            "user-auth-service": {
                "feature_name": "User Authentication",
                "common_issues": ["can't sign up", "verification email not sent", "account activation failed"]
            },
            
            # Payment and billing
            "payment-gateway": {
                "feature_name": "Payment Processing",
                "common_issues": ["payment declined", "transaction failed", "billing error", "refund not processed"]
            },
            "billing-service": {
                "feature_name": "Billing & Invoicing",
                "common_issues": ["invoice not generated", "wrong amount charged", "subscription not updated"]
            },
            
            # Communication services
            "email-sender": {
                "feature_name": "Email Notifications",
                "common_issues": ["emails not sending", "notifications delayed", "spam folder issues"]
            },
            "email-notification": {
                "feature_name": "Email Alerts",
                "common_issues": ["alerts not received", "wrong email address", "unsubscribe not working"]
            },
            "email-notification-service": {
                "feature_name": "Email System",
                "common_issues": ["email delivery failed", "templates broken", "scheduling issues"]
            },
            "email-notification-api": {
                "feature_name": "Email API",
                "common_issues": ["API calls failing", "rate limits exceeded", "authentication errors"]
            },
            
            # Order and inventory management
            "order-management": {
                "feature_name": "Order Processing",
                "common_issues": ["order not created", "status not updated", "tracking missing"]
            },
            "order-management-service": {
                "feature_name": "Order Management System",
                "common_issues": ["orders stuck", "inventory mismatch", "shipping delays"]
            },
            "order-management-api": {
                "feature_name": "Order API",
                "common_issues": ["API timeout", "order sync failed", "webhook not working"]
            },
            "inventory-manager": {
                "feature_name": "Inventory Tracking",
                "common_issues": ["stock levels wrong", "items not found", "inventory sync failed"]
            },
            "inventory-service": {
                "feature_name": "Inventory Management",
                "common_issues": ["stock not updated", "items out of stock", "inventory sync failed"]
            },
            
            # Analytics and data
            "analytics-engine": {
                "feature_name": "Analytics Dashboard",
                "common_issues": ["reports not loading", "data outdated", "metrics incorrect"]
            },
            "analytics-api": {
                "feature_name": "Analytics API",
                "common_issues": ["data not available", "queries failing", "export errors"]
            },
            "data-pipeline": {
                "feature_name": "Data Processing",
                "common_issues": ["data not updated", "processing delayed", "exports failed"]
            },
            
            # API and integration
            "api-gateway": {
                "feature_name": "API Access",
                "common_issues": ["API calls failing", "rate limits exceeded", "authentication errors"]
            },
            "rate-limiter": {
                "feature_name": "API Rate Limiting",
                "common_issues": ["too many requests", "quota exceeded", "throttling issues"]
            },
            
            # Infrastructure and background services
            "queue-worker": {
                "feature_name": "Background Processing",
                "common_issues": ["tasks stuck", "processing delayed", "jobs not completing"]
            },
            "cache-service": {
                "feature_name": "Performance Cache",
                "common_issues": ["slow loading", "data not cached", "cache misses"]
            },
            
            # File and storage
            "file-sync-engine": {
                "feature_name": "File Synchronization",
                "common_issues": ["files not syncing", "upload failed", "sync conflicts"]
            },
            "user-management-service": {
                "feature_name": "User Management",
                "common_issues": ["user not created", "permissions wrong", "team access issues"]
            },
            "collaboration-engine": {
                "feature_name": "Team Collaboration",
                "common_issues": ["can't edit together", "changes lost", "conflicts not resolved"]
            },
            "real-time-sync": {
                "feature_name": "Real-time Updates",
                "common_issues": ["updates not showing", "sync delayed", "conflicts detected"]
            }
        }

    def _generate_feature_name_from_service(self, service_name: str) -> str:
        """Generate a reasonable feature name from a service name using pattern matching."""
        service_lower = service_name.lower()
        
        # Pattern-based feature name generation
        if "auth" in service_lower or "login" in service_lower:
            return "Authentication System"
        elif "payment" in service_lower or "billing" in service_lower or "pay" in service_lower:
            return "Payment Processing"
        elif "email" in service_lower or "mail" in service_lower:
            return "Email System"
        elif "order" in service_lower:
            return "Order Management"
        elif "inventory" in service_lower or "stock" in service_lower:
            return "Inventory Management"
        elif "analytics" in service_lower or "report" in service_lower:
            return "Analytics Dashboard"
        elif "api" in service_lower:
            return "API Service"
        elif "user" in service_lower:
            return "User Management"
        elif "queue" in service_lower or "worker" in service_lower:
            return "Background Processing"
        elif "cache" in service_lower:
            return "Performance Cache"
        elif "file" in service_lower or "storage" in service_lower:
            return "File Management"
        elif "collaboration" in service_lower or "team" in service_lower:
            return "Team Collaboration"
        elif "sync" in service_lower:
            return "Data Synchronization"
        elif "notification" in service_lower or "alert" in service_lower:
            return "Notification System"
        elif "data" in service_lower or "pipeline" in service_lower:
            return "Data Processing"
        elif "gateway" in service_lower:
            return "API Gateway"
        elif "rate" in service_lower or "limit" in service_lower:
            return "Rate Limiting"
        else:
            # Convert service name to a readable feature name
            # Remove common suffixes and convert to title case
            clean_name = service_lower.replace("-service", "").replace("-api", "").replace("-worker", "")
            clean_name = clean_name.replace("-", " ").replace("_", " ")
            return clean_name.title() + " Service"

    def _generate_common_issues_for_service(self, service_name: str) -> list:
        """Generate common issues for a service based on its type."""
        service_lower = service_name.lower()
        
        # Pattern-based issue generation
        if "auth" in service_lower or "login" in service_lower:
            return ["login failed", "authentication error", "session expired", "access denied"]
        elif "payment" in service_lower or "billing" in service_lower:
            return ["payment failed", "transaction error", "billing issue", "refund not processed"]
        elif "email" in service_lower or "mail" in service_lower:
            return ["email not sent", "delivery failed", "notification delayed", "spam folder issue"]
        elif "order" in service_lower:
            return ["order not created", "status not updated", "processing failed", "tracking missing"]
        elif "inventory" in service_lower or "stock" in service_lower:
            return ["stock not updated", "inventory sync failed", "items not found", "quantity wrong"]
        elif "analytics" in service_lower or "report" in service_lower:
            return ["reports not loading", "data not available", "metrics incorrect", "export failed"]
        elif "api" in service_lower:
            return ["API calls failing", "rate limit exceeded", "authentication error", "timeout"]
        elif "user" in service_lower:
            return ["user not created", "profile not loading", "settings not saved", "access denied"]
        elif "queue" in service_lower or "worker" in service_lower:
            return ["tasks stuck", "processing delayed", "jobs not completing", "queue full"]
        elif "cache" in service_lower:
            return ["cache miss", "slow loading", "data not cached", "performance issue"]
        elif "file" in service_lower or "storage" in service_lower:
            return ["file not found", "upload failed", "download error", "storage full"]
        elif "sync" in service_lower:
            return ["sync failed", "data not updated", "conflicts detected", "sync delayed"]
        elif "notification" in service_lower or "alert" in service_lower:
            return ["alerts not received", "notification failed", "delivery delayed", "settings wrong"]
        else:
            # Generic issues for unknown services
            return ["service unavailable", "performance issue", "error occurred", "not responding"]

    def get_customer_facing_issue(self, internal_service: str) -> str:
        """Convert internal service issues to customer-facing problems."""
        if internal_service in self.service_to_feature:
            mapping = self.service_to_feature[internal_service]
            return random.choice(mapping["common_issues"])
        else:
            # Use smart fallback for unknown services
            issues = self._generate_common_issues_for_service(internal_service)
            return random.choice(issues)

    def get_feature_name(self, internal_service: str) -> str:
        """Get the customer-facing feature name for an internal service."""
        if internal_service in self.service_to_feature:
            return self.service_to_feature[internal_service]["feature_name"]
        else:
            # Use smart fallback for unknown services
            return self._generate_feature_name_from_service(internal_service)

    def get_company_context(self) -> str:
        """Get company context for scenario generation."""
        return f"{self.company_profile['company_name']} ({self.company_profile['business_type']})"

    def get_customer_complaint_context(self, internal_service: str) -> Dict[str, Any]:
        """Get context for generating customer complaints about a specific service."""
        if internal_service in self.service_to_feature:
            mapping = self.service_to_feature[internal_service]
            return {
                "feature_name": mapping["feature_name"],
                "feature_description": "a service we provide",
                "common_issues": mapping["common_issues"],
                "company_name": self.company_profile["company_name"]
            }
        else:
            # Use smart fallback for unknown services
            feature_name = self._generate_feature_name_from_service(internal_service)
            common_issues = self._generate_common_issues_for_service(internal_service)
            return {
                "feature_name": feature_name,
                "feature_description": "a service we provide",
                "common_issues": common_issues,
                "company_name": self.company_profile["company_name"]
            } 