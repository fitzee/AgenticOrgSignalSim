import json
import random
from typing import Dict, Any, List, Optional
from llm_integration import LLMIntegration
import os
import re

def debug_print(msg):
    if os.environ.get("AGENTIC_DEBUG", "0") == "1":
        print(f"[DEBUG] {msg}")

class OrgStructureGenerator:
    """
    Generates dynamic organization structures based on company profiles using LLM.
    Creates realistic team sizes and compositions appropriate for the company type and size.
    """

    def __init__(self, llm_integration: LLMIntegration):
        self.llm_integration = llm_integration
        
        # Available agent types for the LLM to choose from
        self.available_agent_types = {
            "developers": "DeveloperAgent",
            "sre": "SREAgent", 
            "support": "SupportAgent",
            "product_managers": "ProductManagerAgent",
            "process": "ProcessAgent",
            "qa": "QAManagerAgent",
            "release_managers": "ReleaseManagerAgent",
            "security": "SecurityAnalystAgent",
            "customers": "CustomerAgent",
            "executives": "ExecAgent"
        }

    def generate_org_structure(self, company_profile: Dict[str, Any], org_size: Optional[int] = None) -> Dict[str, Any]:
        """
        Generate an organization structure based on the company profile.
        
        Args:
            company_profile: The company profile to base the org structure on
            org_size: Optional org size (1=startup, 2=midmarket, 3=enterprise)
        """
        try:
            # Use LLM to generate org structure
            org_structure = self._llm_generate_org_structure(company_profile, org_size)
            
            # Validate and clean up the structure
            org_structure = self._validate_org_structure(org_structure)
            
            return org_structure
            
        except Exception as e:
            debug_print(f"LLM org generation failed, using fallback: {e}")
            return self._fallback_org_structure(company_profile, org_size)

    def _llm_generate_org_structure(self, company_profile: Dict[str, Any], org_size: Optional[int] = None) -> Dict[str, Any]:
        """
        Use LLM to generate organization structure based on company profile.
        """
        company_name = company_profile.get('company_name', 'Unknown Company')
        business_type = company_profile.get('business_type', 'Unknown')
        industry = company_profile.get('industry', 'Unknown')
        employee_count = company_profile.get('employee_count', 'Unknown')
        customer_segments = company_profile.get('customer_segments', [])
        
        # Build org size context
        org_size_context = ""
        if org_size:
            if org_size == 1:
                org_size_context = " This is a STARTUP company (50-200 employees). Create a small, lean organization with minimal but essential roles."
            elif org_size == 2:
                org_size_context = " This is a MIDMARKET company (200-1000 employees). Create a medium-sized organization with balanced role distribution."
            elif org_size == 3:
                org_size_context = " This is an ENTERPRISE company (1000+ employees). Create a large organization with comprehensive coverage and specialized roles."
        
        prompt = f"""
        You are an organizational design expert. Given this company profile, create a realistic IT organization structure.{org_size_context}

        Company Profile:
        - Name: {company_name}
        - Business Type: {business_type}
        - Industry: {industry}
        - Employee Count: {employee_count}
        - Customer Segments: {customer_segments}

        Available roles to assign:
        {json.dumps(self.available_agent_types, indent=2)}

        Create a realistic organization structure that would exist at this type of company.
        Consider:
        - Company size and stage (startup vs enterprise)
        - Industry requirements (healthcare needs more security, fintech needs compliance)
        - Business type (SaaS vs consulting vs product company)
        - Customer segments (enterprise customers need more support)

        Return a valid JSON object with this structure:
        {{
            "org_structure": {{
                "engineering": {{
                    "developers": <number>,
                    "sre": <number>,
                    "qa": <number>
                }},
                "product": {{
                    "product_managers": <number>,
                    "release_managers": <number>
                }},
                "support": {{
                    "support": <number>
                }},
                "security": {{
                    "security": <number>
                }},
                "process": {{
                    "process": <number>
                }},
                "customers": {{
                    "customers": <number>
                }},
                "executives": {{
                    "executives": <number>
                }}
            }},
            "reasoning": "<explanation of why this structure makes sense for this company>",
            "total_agents": <total count>
        }}

        Make the numbers realistic for the company size and type. Ensure total_agents is the sum of all roles.
        """

        try:
            response = self.llm_integration.generate_response(prompt)
            
            # Robustly handle multiple markdown code blocks
            json_str = None
            code_blocks = re.split(r'```(?:json)?', response)
            for i, block in enumerate(code_blocks):
                block_stripped = block.strip()
                debug_print(f"[DEBUG] Org structure code block {i} (length: {len(block_stripped)}): {block_stripped[:100]}...")
                if '{' in block_stripped and '}' in block_stripped and 'org_structure' in block_stripped:
                    start = block_stripped.find('{')
                    end = block_stripped.rfind('}') + 1
                    json_candidate = block_stripped[start:end]
                    debug_print(f"[DEBUG] Org structure JSON candidate before cleanup (length: {len(json_candidate)}): {json_candidate[:200]}...")
                    # Clean up common JSON issues
                    json_candidate = json_candidate.replace('\n', ' ').replace('\r', ' ')
                    json_candidate = json_candidate.replace(',}', '}').replace(',]', ']')
                    try:
                        org_structure = json.loads(json_candidate)
                        debug_print(f"[DEBUG] Successfully parsed org structure JSON from code block {i}.")
                        return org_structure
                    except Exception as e:
                        debug_print(f"[DEBUG] Org structure JSON parsing failed in code block {i}: {e}")
                        debug_print(f"[DEBUG] Org structure JSON string was: {json_candidate}")
            if not json_str:
                debug_print(f"[DEBUG] No org_structure code block found. Full LLM response: {response}")
                # Fallback to previous logic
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
                    debug_print(f"[DEBUG] Extracted JSON from ```json block (length: {len(json_str)}): {json_str[:100]}...")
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
                    debug_print(f"[DEBUG] Extracted JSON from ``` block (length: {len(json_str)}): {json_str[:100]}...")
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
                    debug_print(f"[DEBUG] Extracted JSON from plain text (length: {len(json_str)}): {json_str[:100]}...")
                else:
                    raise Exception("No JSON found in response")
            
            # Clean up common JSON issues
            json_str = json_str.replace('\n', ' ').replace('\r', ' ')
            json_str = json_str.replace('",}', '"}').replace(',}', '}').replace(',]', ']')
            
            # Try to fix trailing commas and other common issues
            json_str = json_str.replace(',}', '}').replace(',]', ']')
            json_str = json_str.replace('},}', '}}').replace('],]', ']]')
            
            # Try to parse the JSON
            try:
                org_structure = json.loads(json_str)
                return org_structure
            except json.JSONDecodeError as json_error:
                debug_print(f"Initial JSON parsing failed: {json_error}")
                # Try to extract just the org_structure part
                if '"org_structure"' in json_str:
                    org_start = json_str.find('"org_structure"')
                    org_end = json_str.find('}', org_start) + 1
                    org_part = json_str[org_start-1:org_end]
                    try:
                        # Create a minimal valid JSON
                        minimal_json = f'{{"org_structure": {org_part[org_part.find("{"):org_part.rfind("}")+1]}, "reasoning": "LLM-generated structure", "total_agents": 0}}'
                        org_structure = json.loads(minimal_json)
                        return org_structure
                    except Exception as e:
                        debug_print(f"Fallback org_structure extraction failed: {e}")
                debug_print(f"JSON parsing failed: {json_error}")
                debug_print(f"Response was: {response[:200]}...")
                # Do not raise, just fall through to fallback
            except Exception as e:
                debug_print(f"Unexpected error in org structure parsing: {e}")
                debug_print(f"Response was: {response[:200]}...")
                # Do not raise, just fall through to fallback
                
        except Exception as e:
            debug_print(f"JSON parsing failed: {e}")
            debug_print(f"Response was: {response[:200]}...")
            raise

    def _validate_org_structure(self, org_structure: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and clean up the generated org structure.
        """
        if not isinstance(org_structure, dict):
            raise ValueError("Invalid org structure format")
            
        if "org_structure" not in org_structure:
            raise ValueError("Missing org_structure in response")
            
        # Ensure all required departments exist
        required_departments = ["engineering", "product", "support", "security", "process", "customers", "executives"]
        for dept in required_departments:
            if dept not in org_structure["org_structure"]:
                org_structure["org_structure"][dept] = {}
                
        # Ensure minimum viable org (at least 1 of each critical role)
        org = org_structure["org_structure"]
        if org.get("engineering", {}).get("developers", 0) == 0:
            org["engineering"]["developers"] = 1
        if org.get("support", {}).get("support", 0) == 0:
            org["support"]["support"] = 1
        if org.get("executives", {}).get("executives", 0) == 0:
            org["executives"]["executives"] = 1
        if org.get("customers", {}).get("customers", 0) == 0:
            org["customers"]["customers"] = 2  # At least 2 customers for variety
            
        # Calculate total agents
        total = 0
        for dept in org.values():
            for role_count in dept.values():
                if isinstance(role_count, int):
                    total += role_count
                    
        org_structure["total_agents"] = total
        
        return org_structure

    def _fallback_org_structure(self, company_profile: Dict[str, Any], org_size: Optional[int] = None) -> Dict[str, Any]:
        """
        Fallback org structure when LLM generation fails.
        """
        # Use org_size parameter if provided, otherwise infer from company profile
        if org_size is None:
            business_type = company_profile.get('business_type', 'Unknown').lower()
            employee_count = company_profile.get('employee_count', 'Unknown')
            
            # Simple heuristics based on business type
            if 'startup' in business_type or 'small' in str(employee_count):
                org_size = 1
            elif 'enterprise' in business_type or 'large' in str(employee_count):
                org_size = 3
            else:
                org_size = 2
        
        # Generate structure based on org size
        if org_size == 1:  # Startup
            return {
                "org_structure": {
                    "engineering": {"developers": 2, "sre": 1, "qa": 0},
                    "product": {"product_managers": 1, "release_managers": 0},
                    "support": {"support": 1},
                    "security": {"security": 0},
                    "process": {"process": 0},
                    "customers": {"customers": 3},
                    "executives": {"executives": 1}
                },
                "reasoning": "Startup-sized organization with minimal but essential roles",
                "total_agents": 8
            }
        elif org_size == 3:  # Enterprise
            return {
                "org_structure": {
                    "engineering": {"developers": 4, "sre": 2, "qa": 1},
                    "product": {"product_managers": 2, "release_managers": 1},
                    "support": {"support": 2},
                    "security": {"security": 1},
                    "process": {"process": 1},
                    "customers": {"customers": 5},
                    "executives": {"executives": 1}
                },
                "reasoning": "Enterprise-sized organization with comprehensive coverage",
                "total_agents": 17
            }
        else:  # Midmarket (org_size == 2)
            return {
                "org_structure": {
                    "engineering": {"developers": 3, "sre": 1, "qa": 1},
                    "product": {"product_managers": 1, "release_managers": 1},
                    "support": {"support": 1},
                    "security": {"security": 1},
                    "process": {"process": 1},
                    "customers": {"customers": 4},
                    "executives": {"executives": 1}
                },
                "reasoning": "Medium-sized organization with balanced role distribution",
                "total_agents": 13
            }

    def create_agents_from_structure(self, org_structure: Dict[str, Any], llm_integration, company_profile_generator, chaos_level: int) -> List[Any]:
        """
        Create agent instances based on the org structure.
        """
        agents = []
        org = org_structure["org_structure"]
        
        # Import agent classes
        from agents.support_agent import SupportAgent
        from agents.sre_agent import SREAgent
        from agents.developer_agent import DeveloperAgent
        from agents.product_manager_agent import ProductManagerAgent
        from agents.process_agent import ProcessAgent
        from agents.customer_agent import CustomerAgent
        from agents.exec_agent import ExecAgent
        from agents.qa_manager_agent import QAManagerAgent
        from agents.release_manager_agent import ReleaseManagerAgent
        from agents.security_analyst_agent import SecurityAnalystAgent
        
        agent_classes = {
            "developers": DeveloperAgent,
            "sre": SREAgent,
            "support": SupportAgent,
            "product_managers": ProductManagerAgent,
            "release_managers": ReleaseManagerAgent,
            "qa": QAManagerAgent,
            "security": SecurityAnalystAgent,
            "process": ProcessAgent,
            "customers": CustomerAgent,
            "executives": ExecAgent
        }
        
        # Create agents for each role
        for dept_name, dept_roles in org.items():
            for role_name, count in dept_roles.items():
                if count > 0 and role_name in agent_classes:
                    agent_class = agent_classes[role_name]
                    
                    for i in range(count):
                        agent_id = f"{role_name.title()}_{dept_name.title()}_{i+1}"
                        
                        # Create agent with appropriate parameters
                        if role_name == "customers":
                            agent = agent_class(agent_id, llm_integration, company_profile_generator, chaos_level)
                        elif role_name == "executives":
                            agent = agent_class(agent_id, llm_integration, chaos_level)
                        else:
                            agent = agent_class(agent_id, llm_integration)
                            
                        agents.append(agent)
        
        return agents 