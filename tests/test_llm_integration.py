import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os
import json

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm_integration import LLMIntegration, MockProvider


class TestLLMIntegration(unittest.TestCase):
    """Test cases for the LLM integration module."""

    def setUp(self):
        """Set up test fixtures."""
        self.mock_config = {
            "provider": "mock"
        }

    def test_mock_provider_initialization(self):
        """Test that mock provider initializes correctly."""
        provider = MockProvider()
        self.assertIsNotNone(provider)
        self.assertEqual(provider.response_count, 0)

    def test_mock_provider_generate_response(self):
        """Test that mock provider generates responses."""
        provider = MockProvider()
        prompt = "Test prompt"
        
        response = provider.generate_response(prompt)
        
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)
        self.assertIn("Mock response", response)
        self.assertEqual(provider.response_count, 1)

    def test_llm_integration_initialization(self):
        """Test that LLM integration initializes correctly."""
        integration = LLMIntegration(self.mock_config)
        self.assertIsNotNone(integration)
        self.assertIsNotNone(integration.provider)

    def test_llm_integration_generate_response(self):
        """Test that LLM integration can generate responses."""
        integration = LLMIntegration(self.mock_config)
        prompt = "Generate a test response"
        
        response = integration.generate_response(prompt)
        
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)

    @patch('llm_integration.OpenAIProvider')
    def test_openai_provider_initialization(self, mock_openai):
        """Test OpenAI provider initialization."""
        openai_config = {
            "provider": "openai",
            "api_key": "test_openai_key",
            "model": "gpt-4"
        }
        
        mock_provider = Mock()
        mock_openai.return_value = mock_provider
        
        integration = LLMIntegration(openai_config)
        
        mock_openai.assert_called_once_with(api_key="test_openai_key", model="gpt-4")
        self.assertEqual(integration.provider, mock_provider)

    @patch('llm_integration.AzureOpenAIProvider')
    def test_azure_provider_initialization(self, mock_azure):
        """Test Azure provider initialization."""
        azure_config = {
            "provider": "azure",
            "api_key": "test_azure_key",
            "endpoint": "https://test.openai.azure.com",
            "deployment_name": "test-deployment",
            "model": "gpt-4"
        }
        
        mock_provider = Mock()
        mock_azure.return_value = mock_provider
        
        integration = LLMIntegration(azure_config)
        
        mock_azure.assert_called_once_with(
            api_key="test_azure_key",
            endpoint="https://test.openai.azure.com",
            deployment_name="test-deployment",
            model="gpt-4"
        )
        self.assertEqual(integration.provider, mock_provider)

    def test_invalid_provider(self):
        """Test that invalid provider raises error."""
        invalid_config = {
            "provider": "invalid_provider",
            "api_key": "test_key"
        }
        
        with self.assertRaises(ValueError):
            LLMIntegration(invalid_config)

    def test_mock_provider_response_variety(self):
        """Test that mock provider generates varied responses."""
        provider = MockProvider()
        prompt = "Generate a company name"
        
        responses = []
        for _ in range(5):
            response = provider.generate_response(prompt)
            responses.append(response)
        
        # Mock provider should generate responses with different counts
        self.assertEqual(len(set(responses)), 5)  # All responses should be unique due to count

    def test_mock_provider_with_json_prompt(self):
        """Test that mock provider handles JSON prompts."""
        provider = MockProvider()
        prompt = "Generate a JSON object with company information"
        
        response = provider.generate_response(prompt)
        
        self.assertIsInstance(response, str)
        # Mock provider should include the prompt content
        self.assertIn("JSON object", response)


class TestMockProvider(unittest.TestCase):
    """Test cases specifically for the MockProvider."""

    def setUp(self):
        """Set up test fixtures."""
        self.provider = MockProvider()

    def test_mock_provider_initialization(self):
        """Test that mock provider initializes correctly."""
        self.assertEqual(self.provider.response_count, 0)

    def test_mock_provider_response_counting(self):
        """Test that mock provider counts responses correctly."""
        self.assertEqual(self.provider.response_count, 0)
        
        self.provider.generate_response("test1")
        self.assertEqual(self.provider.response_count, 1)
        
        self.provider.generate_response("test2")
        self.assertEqual(self.provider.response_count, 2)

    def test_mock_provider_response_structure(self):
        """Test that mock provider responses have expected structure."""
        prompt = "Test prompt"
        response = self.provider.generate_response(prompt)
        
        # Response should be a string
        self.assertIsInstance(response, str)
        
        # Response should not be empty
        self.assertGreater(len(response), 0)
        
        # Response should contain mock response pattern
        self.assertIn("Mock response", response)
        self.assertIn("test", response.lower())


if __name__ == '__main__':
    unittest.main() 