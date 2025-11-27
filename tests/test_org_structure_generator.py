import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os
import json

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from org_structure_generator import OrgStructureGenerator


class TestOrgStructureGenerator(unittest.TestCase):
    """Test cases for the org structure generator."""

    def setUp(self):
        """Set up test fixtures."""
        self.mock_llm = Mock()
        self.generator = OrgStructureGenerator(self.mock_llm)
        
        self.sample_company_profile = {
            "company_name": "Test Company",
            "business_type": "SaaS",
            "industry": "Technology",
            "employee_count": "200",
            "customer_segments": ["Enterprise", "SMB"]
        }

    def test_initialization(self):
        """Test that generator initializes correctly."""
        self.assertIsNotNone(self.generator)
        self.assertEqual(self.generator.llm_integration, self.mock_llm)
        self.assertIsInstance(self.generator.available_agent_types, dict)

    def test_available_agent_types(self):
        """Test that all expected agent types are available."""
        expected_types = [
            "developers", "sre", "support", "product_managers",
            "process", "qa", "release_managers", "security",
            "customers", "executives"
        ]
        
        for agent_type in expected_types:
            self.assertIn(agent_type, self.generator.available_agent_types)

    def test_fallback_org_structure_startup(self):
        """Test fallback org structure for startup."""
        company_profile = {"business_type": "startup", "employee_count": "50"}
        org_structure = self.generator._fallback_org_structure(company_profile, 1)
        
        self.assertIn("org_structure", org_structure)
        self.assertIn("reasoning", org_structure)
        self.assertIn("total_agents", org_structure)
        
        # Startup should have minimal agents
        self.assertLessEqual(org_structure["total_agents"], 12)
        
        # Should have essential roles
        self.assertGreater(org_structure["org_structure"]["engineering"]["developers"], 0)
        self.assertGreater(org_structure["org_structure"]["support"]["support"], 0)

    def test_fallback_org_structure_enterprise(self):
        """Test fallback org structure for enterprise."""
        company_profile = {"business_type": "enterprise", "employee_count": "2000"}
        org_structure = self.generator._fallback_org_structure(company_profile, 3)
        
        self.assertIn("org_structure", org_structure)
        self.assertIn("reasoning", org_structure)
        self.assertIn("total_agents", org_structure)
        
        # Enterprise should have more agents
        self.assertGreaterEqual(org_structure["total_agents"], 15)
        
        # Should have specialized roles
        self.assertGreater(org_structure["org_structure"]["security"]["security"], 0)
        self.assertGreater(org_structure["org_structure"]["process"]["process"], 0)

    def test_fallback_org_structure_midmarket(self):
        """Test fallback org structure for midmarket."""
        company_profile = {"business_type": "midmarket", "employee_count": "500"}
        org_structure = self.generator._fallback_org_structure(company_profile, 2)
        
        self.assertIn("org_structure", org_structure)
        self.assertIn("reasoning", org_structure)
        self.assertIn("total_agents", org_structure)
        
        # Midmarket should have moderate number of agents
        self.assertGreaterEqual(org_structure["total_agents"], 10)
        self.assertLessEqual(org_structure["total_agents"], 20)

    def test_validate_org_structure(self):
        """Test org structure validation."""
        valid_structure = {
            "org_structure": {
                "engineering": {"developers": 2, "sre": 1},
                "support": {"support": 1},
                "customers": {"customers": 3},
                "executives": {"executives": 1}
            },
            "reasoning": "Test structure",
            "total_agents": 8
        }
        
        validated = self.generator._validate_org_structure(valid_structure)
        
        self.assertIn("org_structure", validated)
        self.assertIn("reasoning", validated)
        self.assertIn("total_agents", validated)
        
        # Should have all required departments
        required_depts = ["engineering", "product", "support", "security", "process", "customers", "executives"]
        for dept in required_depts:
            self.assertIn(dept, validated["org_structure"])

    def test_validate_org_structure_missing_departments(self):
        """Test that validation adds missing departments."""
        incomplete_structure = {
            "org_structure": {
                "engineering": {"developers": 2}
            },
            "reasoning": "Test structure"
        }
        
        validated = self.generator._validate_org_structure(incomplete_structure)
        
        # Should add missing departments
        required_depts = ["engineering", "product", "support", "security", "process", "customers", "executives"]
        for dept in required_depts:
            self.assertIn(dept, validated["org_structure"])

    def test_validate_org_structure_minimum_agents(self):
        """Test that validation ensures minimum viable org."""
        minimal_structure = {
            "org_structure": {
                "engineering": {"developers": 0},
                "support": {"support": 0},
                "customers": {"customers": 0},
                "executives": {"executives": 0}
            },
            "reasoning": "Test structure"
        }
        
        validated = self.generator._validate_org_structure(minimal_structure)
        
        # Should ensure minimum agents
        self.assertGreater(validated["org_structure"]["engineering"]["developers"], 0)
        self.assertGreater(validated["org_structure"]["support"]["support"], 0)
        self.assertGreater(validated["org_structure"]["executives"]["executives"], 0)
        self.assertGreater(validated["org_structure"]["customers"]["customers"], 0)

    @patch.object(OrgStructureGenerator, '_llm_generate_org_structure')
    def test_generate_org_structure_success(self, mock_llm_generate):
        """Test successful org structure generation."""
        mock_structure = {
            "org_structure": {
                "engineering": {"developers": 3, "sre": 1},
                "support": {"support": 1},
                "customers": {"customers": 4},
                "executives": {"executives": 1}
            },
            "reasoning": "LLM generated structure",
            "total_agents": 10
        }
        
        mock_llm_generate.return_value = mock_structure
        
        result = self.generator.generate_org_structure(self.sample_company_profile, 2)
        
        self.assertEqual(result, mock_structure)
        mock_llm_generate.assert_called_once_with(self.sample_company_profile, 2)

    @patch.object(OrgStructureGenerator, '_llm_generate_org_structure')
    def test_generate_org_structure_fallback(self, mock_llm_generate):
        """Test fallback when LLM generation fails."""
        mock_llm_generate.side_effect = Exception("LLM failed")
        
        result = self.generator.generate_org_structure(self.sample_company_profile, 1)
        
        self.assertIn("org_structure", result)
        self.assertIn("reasoning", result)
        self.assertIn("total_agents", result)
        
        # Should use fallback structure
        self.assertIn("Startup-sized organization", result["reasoning"])

    def test_create_agents_from_structure(self):
        """Test agent creation from org structure."""
        org_structure = {
            "org_structure": {
                "engineering": {"developers": 2, "sre": 1},
                "support": {"support": 1},
                "customers": {"customers": 2},
                "executives": {"executives": 1}
            },
            "reasoning": "Test structure",
            "total_agents": 7
        }
        
        mock_llm = Mock()
        mock_company_profile = Mock()
        
        agents = self.generator.create_agents_from_structure(
            org_structure, mock_llm, mock_company_profile, 5
        )
        
        # Should create correct number of agents
        self.assertEqual(len(agents), 7)
        
        # Should have correct agent types
        agent_types = [agent.agent_id for agent in agents]
        self.assertIn("Developers_Engineering_1", agent_types)
        self.assertIn("Developers_Engineering_2", agent_types)
        self.assertIn("Sre_Engineering_1", agent_types)
        self.assertIn("Support_Support_1", agent_types)
        self.assertIn("Customers_Customers_1", agent_types)
        self.assertIn("Customers_Customers_2", agent_types)
        self.assertIn("Executives_Executives_1", agent_types)


if __name__ == '__main__':
    unittest.main() 