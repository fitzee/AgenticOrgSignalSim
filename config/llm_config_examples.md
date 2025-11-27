# LLM Provider Configuration Examples

This document provides example configurations for different LLM providers that can be used with the AgenticOrgSignalSim.

## Configuration File Format

The `config/llm_config.json` file should contain a dictionary with provider-specific configuration. The `provider` field determines which LLM service to use.

## OpenAI

```json
{
    "provider": "openai",
    "api_key": "your-openai-api-key-here",
    "model": "gpt-4"
}
```

## Azure OpenAI

```json
{
    "provider": "azure",
    "api_key": "your-azure-api-key-here",
    "endpoint": "https://your-resource.openai.azure.com",
    "deployment_name": "your-deployment-name",
    "model": "gpt-4"
}
```

## Anthropic Claude

```json
{
    "provider": "anthropic",
    "api_key": "your-anthropic-api-key-here",
    "model": "claude-3-sonnet-20240229"
}
```

## Google Gemini

```json
{
    "provider": "google",
    "api_key": "your-google-api-key-here",
    "model": "gemini-pro"
}
```

## Mock Provider (for testing)

```json
{
    "provider": "mock"
}
```

## Getting API Keys

### OpenAI
1. Go to https://platform.openai.com/
2. Sign up or log in
3. Navigate to API Keys section
4. Create a new API key

### Azure OpenAI
1. Go to https://portal.azure.com/
2. Create or use an existing Azure OpenAI resource
3. Navigate to Keys and Endpoint
4. Copy the endpoint URL and key

### Anthropic
1. Go to https://console.anthropic.com/
2. Sign up or log in
3. Navigate to API Keys
4. Create a new API key

### Google Gemini
1. Go to https://makersuite.google.com/app/apikey
2. Sign in with your Google account
3. Create a new API key

## Security Note

⚠️ **Important**: Never commit your `config/llm_config.json` file to version control. It contains sensitive API keys. The file is already included in `.gitignore` to prevent accidental commits.

## Testing Without API Keys

If you want to test the simulation without using real API keys, use the mock provider:

```json
{
    "provider": "mock"
}
```

This will generate mock responses for all LLM calls, allowing you to test the simulation logic without incurring API costs. 