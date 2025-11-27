import openai
import requests
import json
from typing import Dict, Any, Optional
from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    def generate_response(self, prompt: str, max_tokens: int = 150, temperature: float = 0.7) -> str:
        """Generate a response from the LLM."""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI API provider."""
    
    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.api_key = api_key
        self.model = model
        openai.api_key = self.api_key
    
    def generate_response(self, prompt: str, max_tokens: int = 150, temperature: float = 0.7) -> str:
        try:
            response = openai.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Error generating response: {e}"


class AzureOpenAIProvider(LLMProvider):
    """Azure OpenAI provider."""
    
    def __init__(self, api_key: str, endpoint: str, deployment_name: str, model: str = "gpt-4"):
        self.api_key = api_key
        self.endpoint = endpoint
        self.deployment_name = deployment_name
        self.model = model
    
    def generate_response(self, prompt: str, max_tokens: int = 150, temperature: float = 0.7) -> str:
        try:
            # Use the endpoint directly if it's already a full URL
            if self.endpoint.startswith('https://') and '/openai/deployments/' in self.endpoint:
                api_url = self.endpoint
            else:
                # Extract the base endpoint URL (remove the full path)
                base_endpoint = self.endpoint.split('/openai/deployments/')[0]
                api_url = f"{base_endpoint}/openai/deployments/{self.deployment_name}/chat/completions"
            
            response = requests.post(
                api_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant."},
                        {"role": "user", "content": prompt}
                    ],
                    "max_tokens": max_tokens,
                    "temperature": temperature
                }
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            return f"Error generating response: {e}"


class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider."""
    
    def __init__(self, api_key: str, model: str = "claude-3-sonnet-20240229"):
        self.api_key = api_key
        self.model = model
    
    def generate_response(self, prompt: str, max_tokens: int = 150, temperature: float = 0.7) -> str:
        try:
            response = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.api_key,
                    "Content-Type": "application/json",
                    "anthropic-version": "2023-06-01"
                },
                json={
                    "model": self.model,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ]
                }
            )
            response.raise_for_status()
            return response.json()["content"][0]["text"].strip()
        except Exception as e:
            return f"Error generating response: {e}"


class GoogleProvider(LLMProvider):
    """Google Gemini provider."""
    
    def __init__(self, api_key: str, model: str = "gemini-pro"):
        self.api_key = api_key
        self.model = model
    
    def generate_response(self, prompt: str, max_tokens: int = 150, temperature: float = 0.7) -> str:
        try:
            # Gemini expects 'role': 'user' in the contents
            payload = {
                "contents": [
                    {"role": "user", "parts": [{"text": prompt}]}
                ],
                "generationConfig": {
                    "maxOutputTokens": max_tokens,
                    "temperature": temperature
                }
            }
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}",
                headers={"Content-Type": "application/json"},
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            # Gemini returns 'candidates' with 'content' and 'parts'
            if "candidates" in data and data["candidates"]:
                candidate = data["candidates"][0]
                if "content" in candidate and "parts" in candidate["content"] and candidate["content"]["parts"]:
                    return candidate["content"]["parts"][0]["text"].strip()
                elif "content" in candidate and isinstance(candidate["content"], str):
                    return candidate["content"].strip()
            # If error or unexpected format, return the error or a fallback
            if "error" in data:
                return f"Error from Gemini API: {data['error'].get('message', str(data['error']))}"
            return f"Error: Unexpected Gemini API response format: {data}"
        except Exception as e:
            return f"Error generating response: {e}"


class MockProvider(LLMProvider):
    """Mock provider for testing without API calls."""
    
    def __init__(self):
        self.response_count = 0
    
    def generate_response(self, prompt: str, max_tokens: int = 150, temperature: float = 0.7) -> str:
        self.response_count += 1
        return f"Mock response #{self.response_count}: {prompt[:50]}..."


class LLMIntegration:
    """
    A flexible wrapper for integrating multiple LLM providers to generate agent personas' outputs,
    such as impact descriptions, agent-to-agent messages, and decision-making.
    """

    def __init__(self, provider_config: Dict[str, Any]):
        """
        Initialize LLM integration with provider configuration.
        
        Args:
            provider_config: Dictionary containing provider configuration
                Example for OpenAI:
                {
                    "provider": "openai",
                    "api_key": "your-api-key",
                    "model": "gpt-4"
                }
                
                Example for Azure:
                {
                    "provider": "azure",
                    "api_key": "your-api-key", 
                    "endpoint": "https://your-resource.openai.azure.com",
                    "deployment_name": "your-deployment",
                    "model": "gpt-4"
                }
                
                Example for Anthropic:
                {
                    "provider": "anthropic",
                    "api_key": "your-api-key",
                    "model": "claude-3-sonnet-20240229"
                }
                
                Example for Google:
                {
                    "provider": "google",
                    "api_key": "your-api-key",
                    "model": "gemini-pro"
                }
                
                Example for Mock (testing):
                {
                    "provider": "mock"
                }
        """
        self.provider = self._create_provider(provider_config)
    
    def _create_provider(self, config: Dict[str, Any]) -> LLMProvider:
        """Create the appropriate provider based on configuration."""
        provider_type = config.get("provider", "openai").lower()
        
        if provider_type == "openai":
            return OpenAIProvider(
                api_key=config["api_key"],
                model=config.get("model", "gpt-4")
            )
        elif provider_type == "azure":
            return AzureOpenAIProvider(
                api_key=config["api_key"],
                endpoint=config["endpoint"],
                deployment_name=config["deployment_name"],
                model=config.get("model", "gpt-4")
            )
        elif provider_type == "anthropic":
            return AnthropicProvider(
                api_key=config["api_key"],
                model=config.get("model", "claude-3-sonnet-20240229")
            )
        elif provider_type == "google":
            return GoogleProvider(
                api_key=config["api_key"],
                model=config.get("model", "gemini-pro")
            )
        elif provider_type == "mock":
            return MockProvider()
        else:
            raise ValueError(f"Unsupported provider: {provider_type}")

    def generate_response(self, prompt: str, max_tokens: int = 150, temperature: float = 0.7) -> str:
        """
        Generate a response from the LLM based on the given prompt.
        """
        return self.provider.generate_response(prompt, max_tokens, temperature)

    def generate_impact_description(self, agent_type: str, context: Dict[str, str]) -> str:
        """
        Generate an impact description for a signal based on the agent type and context.
        """
        prompt = f"""
        You are a {agent_type}. Write an impact description for the following context:
        {context}
        """
        return self.generate_response(prompt)

    def generate_agent_message(self, sender: str, recipient: str, message: str) -> str:
        """
        Generate a realistic agent-to-agent message.
        """
        prompt = f"""
        You are {sender}. Write a message to {recipient} with the following content:
        {message}
        """
        return self.generate_response(prompt)