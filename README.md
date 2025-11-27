# AgenticOrgSignalSim

## Overview

**AgenticOrgSignalSim** is a simulation framework for modeling IT organizations as networks of interacting agents. Each agent represents a role in a modern tech company and responds to signals (incidents, tickets, alerts, customer complaints, executive pressure) in a dynamic, emergent way. The simulation leverages Large Language Models (LLMs) to generate realistic scenarios and agent behaviors, producing rich, believable organizational dynamics and incident response patterns.

## Table of Contents
- [Key Features](#key-features)
- [Quick Start](#quick-start)
- [Agent Types](#agent-types)
- [Core Features](#core-features)
  - [Dynamic Organization Structure](#dynamic-organization-structure)
  - [Temporal Simulation & Advanced Features](#temporal-simulation--advanced-features)
  - [Checkpointing & Resume](#checkpointing--resume)
  - [Webhook Integration](#webhook-integration)
- [Configuration](#configuration)
- [Running Simulations](#running-simulations)
- [Output & Analysis](#output--analysis)
- [Cost Analysis](#cost-analysis)
- [Testing](#testing)
- [Use Cases](#use-cases)

## Key Features

- **Agent-based simulation**: Models real-world IT org roles (Support, SRE, Developer, Product Manager, Process, Customer, Executive)
- **Multi-provider LLM support**: Supports OpenAI, Azure OpenAI, Anthropic Claude, Google Gemini, and mock providers
- **LLM-powered scenarios**: Uses LLMs to generate dynamic, realistic incident scenarios
- [**Dynamic org structures**](#dynamic-organization-structure): LLM generates realistic organization structures based on company profiles
- **Configurable org sizes**: Explicit control over organization size (startup, midmarket, enterprise)
- **Signal-based coordination**: Agents communicate and coordinate via structured signals (JSON objects)
- **Emergent behavior**: No hardcoded scripts—agents respond to unpredictable scenarios and background events
- [**Temporal simulation**](#temporal-simulation--advanced-features): Tick-based simulation with evolving global state, agent memory, and cascading events
- **Proactive and reactive agents**: Agents can both respond to and proactively generate signals
- **Customer pressure modeling**: CustomerAgents create realistic external pressure through complaints, escalations, and demands
- **Executive influence modeling**: ExecAgents create organizational pressure through directives, priority shifts, and strategic guidance
- **Configurable chaos levels**: Control simulation intensity from stable operations to crisis mode (1-10 scale)
- [**Checkpointing & resume**](#checkpointing--resume): Save and resume simulations with organized file management
- [**Webhook integration**](#webhook-integration): Real-time signal streaming to external systems
- **Rich output**: Produces a `.jsonl` file with a detailed log of all signals and agent actions

## Quick Start

1. **Clone and install**:
   ```bash
   git clone <repository-url>
   cd AgenticOrgSignalSim
   pip install -r requirements.txt
   ```

2. **Configure LLM** (see [Configuration](#configuration)):
   ```bash
   cp config/llm_config.example.json config/llm_config.json
   # Edit with your preferred LLM provider
   ```

3. **Run your first simulation**:
   ```bash
   python run_simulation.py --ticks 5
   ```

## Agent Types

### Internal Agents
- **SupportAgent**: Handles customer tickets, escalates issues, and manages customer communication
- **SREAgent**: Monitors system health, investigates incidents, and manages infrastructure
- **DeveloperAgent**: Fixes bugs, develops features, and responds to technical issues
- **ProductManagerAgent**: Prioritizes features, manages roadmaps, and coordinates product decisions
- **ProcessAgent**: Manages postmortems, process improvements, and organizational learning
- **QAManagerAgent**: Manages quality assurance, testing processes, and quality gates
- **ReleaseManagerAgent**: Coordinates releases, manages deployment schedules, and release processes
- **SecurityAnalystAgent**: Analyzes security threats, investigates security incidents, and manages security policies

### External Agents
- **CustomerAgent**: Represents external customers with different personas (Enterprise, Startup Founder, Developer, Non-Technical) who generate complaints, escalations, feature requests, and credit demands

### Executive Agents
- **ExecAgent**: Represents executives (CTO, VP Engineering, VP Product, CEO) who create organizational pressure through directives, priority shifts, and strategic guidance

## Core Features

### Dynamic Organization Structure

The simulation uses LLM to generate realistic organization structures based on the company profile:

#### **Org Structure Generation**
- **Company-appropriate sizing**: Startup (8-12 agents) vs Enterprise (15-25 agents)
- **Industry-specific roles**: Healthcare companies get more security analysts, fintech gets more compliance roles
- **Realistic team ratios**: Proper developer:SRE:PM ratios based on company stage
- **Department organization**: Engineering, Product, Support, Security, Process, Customers, Executives

#### **Example Org Structures**
```json
// Startup SaaS Company
{
  "engineering": {"developers": 2, "sre": 1, "qa": 0},
  "product": {"product_managers": 1, "release_managers": 0},
  "support": {"support": 1},
  "security": {"security": 0},
  "customers": {"customers": 3},
  "executives": {"executives": 1}
}

// Enterprise Healthcare Company  
{
  "engineering": {"developers": 4, "sre": 2, "qa": 1},
  "product": {"product_managers": 2, "release_managers": 1},
  "support": {"support": 2},
  "security": {"security": 2},
  "customers": {"customers": 5},
  "executives": {"executives": 1}
}
```

#### **Agent Creation**
- Each role in the org structure becomes actual agent instances
- Agents are named with department and role (e.g., "Developer_Engineering_1", "Support_Support_1")
- Agent parameters are set based on role type (customers get company profile, executives get chaos level)

### Temporal Simulation & Advanced Features

AgenticOrgSignalSim supports advanced temporal simulation, enabling the modeling of evolving organizational context, agent memory, and cascading events over time.

#### **Tick-Based Simulation & Global State**
- **Tick-based loop**: The simulation advances in discrete time steps (ticks), with all agents and systems updating each tick
- **Global SimulationState**: Tracks simulation time, active tickets/incidents, agent contexts, service health, morale, event logs, and key metrics (e.g., MTTR, utilization, morale, customer satisfaction)
- **Scheduled events**: Supports delayed/cascading events and external stressor injection (e.g., sudden outages, executive mandates)

#### **Agent Memory & Evolving Behavior**
- **Agent memory**: Each agent maintains a memory of recent signals, actions, assignments, and evolving context (stress, fatigue, preferences)
- **Contextual perception**: Agents perceive signals with full organizational context (morale, stress, reliability, etc.) and update their memory accordingly
- **Evolving behavior**: Agent decisions adapt over time based on memory, stress, fatigue, and organizational state, including probabilistic escalation/skip logic

#### **Signal Cascades & Stochastic Modeling**
- **SignalCascadeEngine**: Models cascading events (e.g., ticket escalation → incident → executive pressure) using deterministic rules and stochastic probabilities
- **Cascading rules**: Includes escalation, incident creation, customer complaints, executive pressure, and team stress propagation
- **Stochastic triggers**: Cascade probabilities adapt based on org state, chaos level, and recent events

#### **External Stressors & Background Events**
- **External stressors**: Injects major events (e.g., outages, security incidents) at scheduled or random intervals
- **Background signals**: Simulates ongoing system noise, minor issues, and routine events for realism

#### **Metrics & Trend Tracking**
- **Comprehensive metrics**: Tracks MTTR, ticket/incident volume, agent utilization, morale, customer satisfaction, and more
- **Trend analysis**: Metrics are updated each tick and output at the end of the simulation for analysis

### Checkpointing & Resume

The simulation supports robust checkpointing and resume with organized file management:

#### **Key Features**
- **Automatic checkpoint naming**: Checkpoint names are automatically derived from company names
- `--checkpoint-name <name>`: **Required only for resume/info** - Use sanitized company name (e.g., "NeuralBloom_Technologies")
- `--run <number>`: **Optional** - Specify a specific run number for checkpoint operations (default: latest)
- `--resume`: Resume simulation from the latest checkpoint for the given name (or specified run)
- `--checkpoint-info`: Print a summary of the latest checkpoint for the given name (or specified run)
- `--list-checkpoints`: List all available checkpoints
- `--ticks <number>`: Optional on resume - defaults to remaining ticks, or specify additional ticks
- At the end of every simulation run, a final checkpoint is always saved
- On resume, LLM integration and generators are re-injected for compatibility
- You can override chaos level on resume with `--chaos`

#### **Checkpoint Storage**
- All checkpoints are stored in `~/.simcheckpoints/`
- Naming convention: `<company_name>_<run_number>-<tick_number|final>.dill`
- Run numbers increment automatically: first run = 1, resume = 2, resume again = 3, etc.
- Company names are automatically sanitized (spaces → underscores)

#### **Example Usage**
```bash
# List available checkpoints
python run_simulation.py --list-checkpoints

# Run new simulation (no checkpoint name needed)
python run_simulation.py --ticks 10 --chaos 3

# Check checkpoint info (use sanitized company name)
python run_simulation.py --checkpoint-name NeuralBloom_Technologies --checkpoint-info

# Check specific run info
python run_simulation.py --checkpoint-name NeuralBloom_Technologies --run 1 --checkpoint-info

# Resume with remaining ticks (use sanitized company name)
python run_simulation.py --checkpoint-name NeuralBloom_Technologies --resume

# Resume from specific run
python run_simulation.py --checkpoint-name NeuralBloom_Technologies --run 1 --resume

# Resume with additional ticks
python run_simulation.py --checkpoint-name NeuralBloom_Technologies --resume --ticks 5

# Resume with different chaos level
python run_simulation.py --checkpoint-name NeuralBloom_Technologies --resume --chaos 7
```

#### **Example Checkpoint Files**
```
~/.simcheckpoints/
├── NeuralBloom_Technologies_1-10.dill      # First run, completed at tick 10
├── NeuralBloom_Technologies_2-15.dill      # Resume, completed at tick 15
├── NeuralBloom_Technologies_3-final.dill   # Resume, completed simulation
└── CloudSync_Pro_1-5.dill                  # Different company simulation
```

### Webhook Integration

The simulation can send signals to external systems via webhooks. Each signal is sent as a JSON POST request to the specified webhook URL.

#### **Testing Webhooks**
A test webhook server is included for development:

```bash
# Terminal 1: Start the test webhook server
python test_webhook_server.py

# Terminal 2: Run simulation with webhook
python run_simulation.py --webhook http://localhost:5151/webhook
```

#### **Test Server Features**
- **Real-time signal display** - Shows each signal as it's received
- **Statistics endpoint** - `http://localhost:5151/stats` - Get signal type and actor statistics
- **All signals endpoint** - `http://localhost:5151/signals` - Retrieve all received signals
- **Webhook endpoint** - `http://localhost:5151/webhook` - Receives POST requests from simulation

#### **Webhook Payload Format**
Each webhook request contains the complete signal JSON:
```json
{
  "type": "customer_complaint",
  "tags": {
    "actor": "CustomerAgent_1",
    "customer_persona": "Enterprise Customer",
    "service_name": "payment-gateway",
    "feature_name": "Payment Processing",
    ...
  },
  "impact_description": "...",
  "confidence_score": 0.9,
  "timestamp": "05:23"
}
```

## Configuration

### LLM Configuration

The simulation supports multiple LLM providers. Configure your preferred provider in `config/llm_config.json`:

#### **OpenAI**
```json
{
    "provider": "openai",
    "api_key": "your-openai-api-key-here",
    "model": "gpt-4"
}
```

#### **Azure OpenAI**
```json
{
    "provider": "azure",
    "api_key": "your-azure-api-key-here",
    "endpoint": "https://your-resource.openai.azure.com",
    "deployment_name": "your-deployment-name",
    "model": "gpt-4"
}
```

#### **Anthropic Claude**
```json
{
    "provider": "anthropic",
    "api_key": "your-anthropic-api-key-here",
    "model": "claude-3-sonnet-20240229"
}
```

#### **Google Gemini**
```json
{
    "provider": "google",
    "api_key": "your-google-api-key-here",
    "model": "gemini-pro"
}
```

#### **Mock Provider (for testing)**
```json
{
    "provider": "mock"
}
```

See `config/llm_config_examples.md` for detailed setup instructions for each provider.

## Running Simulations

### Basic Usage
```bash
# New simulation (no checkpoint name needed)
python run_simulation.py

# With custom parameters
python run_simulation.py --ticks 20 --chaos 7 --org 2
```

### Command Line Options
- `--webhook` or `-w`: Send signals to a webhook URL in real-time
- `--ticks` or `-t`: Number of simulation ticks (default: 10 for new runs, remaining ticks for resume)
- `--chaos` or `-c`: Chaos level 1-10 (default: 5) - Controls simulation intensity
- `--org` or `-o`: Org size 1-3 (optional) - 1=startup, 2=midmarket, 3=enterprise
- `--resume`: Resume simulation from checkpoint (requires `--checkpoint-name`)
- `--checkpoint-name` or `-n`: Checkpoint name (required only for resume/info operations)
- `--run` or `-r`: Specific run number for checkpoint operations (default: latest)
- `--checkpoint-info`: Show checkpoint summary and exit
- `--list-checkpoints`: List all available checkpoints and exit

### Examples
```bash
# Basic simulation
python run_simulation.py

# Simulation with webhook
python run_simulation.py --webhook http://localhost:5151/webhook

# Short simulation with webhook
python run_simulation.py --webhook http://localhost:5151/webhook --ticks 5

# Custom number of ticks
python run_simulation.py --ticks 20

# High chaos simulation
python run_simulation.py --chaos 8

# Low chaos simulation
python run_simulation.py --chaos 2

# Startup company simulation
python run_simulation.py --org 1

# Enterprise company simulation
python run_simulation.py --org 3

# Combine options
python run_simulation.py --ticks 15 --chaos 7 --webhook http://localhost:5151/webhook --org 2

# Resume simulation (use sanitized company name)
python run_simulation.py --checkpoint-name NeuralBloom_Technologies --resume

# Resume from specific run
python run_simulation.py --checkpoint-name NeuralBloom_Technologies --run 1 --resume

# Resume with additional ticks
python run_simulation.py --checkpoint-name NeuralBloom_Technologies --resume --ticks 5

# Check specific run info
python run_simulation.py --checkpoint-name NeuralBloom_Technologies --run 1 --checkpoint-info
```

### Chaos Level
The `--chaos` parameter controls simulation intensity and affects multiple aspects:

#### **Chaos Level Ranges**
- **1-3**: Low chaos - Few events, stable operations, minimal escalations
- **4-6**: Medium chaos - Normal operational stress, balanced event density
- **7-8**: High chaos - Frequent incidents and escalations, increased pressure
- **9-10**: Extreme chaos - Crisis mode with cascading failures, maximum pressure

#### **Chaos Effects**
- **Scenario Generation**: Higher chaos increases probability of dynamic scenarios per tick
- **Background Events**: More chaos = more background system signals and events
- **Customer Behavior**: Higher chaos lowers customer frustration thresholds, making complaints and escalations more likely
- **Executive Pressure**: Higher chaos increases executive pressure probability and lowers pressure thresholds
- **Agent Actions**: Higher chaos increases probability of agents taking action in response to signals
- **Event Density**: Higher chaos results in more signals per tick and more complex cascading effects

### Org Size
The `--org` parameter controls the size and complexity of the simulated organization:

#### **Org Size Options**
- **1 (Startup)**: 8-12 agents, lean organization with minimal but essential roles
- **2 (Midmarket)**: 13-17 agents, balanced role distribution with moderate specialization
- **3 (Enterprise)**: 17-25 agents, comprehensive coverage with specialized roles and teams

#### **Org Size Effects**
- **Company Profile**: Influences employee count, business type, and company characteristics
- **Team Sizes**: Larger orgs get more developers, SREs, support agents, and specialized roles
- **Role Distribution**: Startups focus on core roles, enterprises add security, QA, and process roles
- **Customer Base**: Larger orgs simulate more customer agents for diverse customer interactions
- **Organizational Complexity**: Enterprise orgs create more complex interaction patterns and escalation chains

## Output & Analysis

### Output Files
- **Company-named JSONL files**: Output files are created in the current directory with naming convention `<company_name>_run<run_number>_output.jsonl`
- **Example**: `NeuralBloom_Technologies_run1_output.jsonl`, `CloudSync_Pro_run2_output.jsonl`

### Example Output Entries
```json
{"type": "incident_created", "timestamp": "10:00", "tags": {"actor": "SupportAgent_1", "incident_id": "INC_123", ...}, "impact_description": "...", "confidence_score": 0.95}
{"type": "customer_escalation", "timestamp": "10:05", "tags": {"actor": "CustomerAgent_1", "escalation_target": "CTO", ...}, "impact_description": "...", "confidence_score": 0.95}
{"type": "executive_directive", "timestamp": "10:10", "tags": {"actor": "ExecAgent_1", "directive_type": "all_hands_on_deck", ...}, "impact_description": "...", "confidence_score": 0.95}
```

### Interpreting the Output
- Each line in the output file is a single signal/event
- Look for escalation chains (incident → investigation → bugfix → postmortem)
- Customer pressure patterns (complaint → escalation → credit demand)
- Executive response patterns (customer escalation → executive directive → priority shift)
- Impact descriptions are LLM-generated and provide context for each action
- Use the output to study organizational dynamics, incident response, customer management, and executive decision-making

### Analysis Tools
You can analyze the output file with Python, jq, or any tool that processes JSONL/NDJSON.

## Cost Analysis

The simulation uses LLM tokens for generating realistic scenarios, agent responses, and impact descriptions.

### Token Usage per Simulation (10 ticks)

| Component | Startup (8 agents) | Midmarket (15 agents) | Enterprise (20 agents) | Percentage |
|-----------|-------------------|----------------------|----------------------|------------|
| Company Profile Generation | ~500 | ~500 | ~500 | 8% |
| Dynamic Scenarios (6 scenarios) | ~2,100 | ~2,100 | ~2,100 | 35% |
| Agent Impact Descriptions | ~3,200 | ~6,000 | ~8,000 | 67% |
| Customer/Executive Signals | ~260 | ~488 | ~650 | 5% |
| **Total** | **~6,060** | **~9,088** | **~11,250** | **100%** |

### Cost by Provider (per simulation)

| Provider | Model | Startup | Midmarket | Enterprise |
|----------|-------|---------|-----------|------------|
| Google | Gemini Pro | **~$0.006** | **~$0.009** | **~$0.011** |
| Azure OpenAI | GPT-4o | **~$0.06** | **~$0.09** | **~$0.11** |
| Anthropic | Claude-3-Sonnet | **~$0.054** | **~$0.081** | **~$0.101** |
| OpenAI | GPT-4 | **~$0.27** | **~$0.41** | **~$0.51** |

### Monthly Cost Estimates (Startup Org)

| Usage Level | Simulations/Day | Monthly Cost (Google) | Monthly Cost (Azure) | Monthly Cost (OpenAI) |
|-------------|-----------------|----------------------|---------------------|----------------------|
| Light | 1 | ~$0.18 | ~$1.80 | ~$8.10 |
| Medium | 5 | ~$0.90 | ~$9.00 | ~$40.50 |
| Heavy | 20 | ~$3.60 | ~$36.00 | ~$162.00 |

### Monthly Cost Estimates (Enterprise Org)

| Usage Level | Simulations/Day | Monthly Cost (Google) | Monthly Cost (Azure) | Monthly Cost (OpenAI) |
|-------------|-----------------|----------------------|---------------------|----------------------|
| Light | 1 | ~$0.33 | ~$3.30 | ~$15.30 |
| Medium | 5 | ~$1.65 | ~$16.50 | ~$76.50 |
| Heavy | 20 | ~$6.60 | ~$66.00 | ~$306.00 |

### Cost Optimization Tips

1. **Use Mock Provider** - Free testing without API calls
2. **Reduce Simulation Ticks** - 5 ticks = ~$0.03 with Google Gemini
3. **Cache Company Profiles** - Don't regenerate every run
4. **Use Cheaper Models** - Google Gemini offers best value
5. **Optimize Impact Descriptions** - Biggest cost driver (67% of tokens)
6. **Choose Org Size Wisely** - Startup orgs cost ~40% less than enterprise orgs
7. **Scale with Purpose** - Use smaller orgs for testing, larger orgs for production simulations

### Free Testing

For development and testing, use the mock provider:
```json
{
    "provider": "mock"
}
```

This generates realistic-looking responses without any API costs.

## Testing

The codebase includes comprehensive unit and integration tests:

### Test Coverage
- **SimulationState**: Initialization, state mutation, time advancement, event processing, metrics tracking
- **SignalCascadeEngine**: Cascade triggers, rule evaluation, stochastic modeling, delayed event scheduling
- **Agent Memory & Behavior**: Memory management, action tracking, escalation/skip logic, evolving context
- **Checkpointing**: Save/load functionality, run number tracking, company name sanitization
- **Integration tests**: Full simulation runs, agent interaction, and metrics validation

### Running Tests
```bash
# Run all tests
python run_tests.py

# Run specific test file
python -m unittest tests.test_checkpointing -v

# Run specific test
python -m unittest tests.test_simulation_integration.TestSimulationIntegration.test_simulation_pipeline_with_mock_llm -v
```

## Use Cases

### Research
Study how organizations respond to incidents, customer pressure, and executive influence. Analyze escalation patterns, response times, and organizational resilience.

### Training
Simulate incident response, customer service, and executive decision-making for teams. Create realistic scenarios for training exercises.

### Experimentation
Test new coordination strategies, agent personas, customer management approaches, or LLM prompt engineering. Iterate on organizational models.

### Organizational Modeling
Understand how customer pressure and executive influence affect organizational behavior. Model different organizational structures and their effectiveness.

## Customization

- **Agents**: Add or modify agent logic in the `agents/` directory
- **Scenarios**: The LLM generates scenarios dynamically, but you can add templates or constraints in `dynamic_scenario_generator.py`
- **Simulation parameters**: Change the number of ticks, agent types, or LLM settings in `run_simulation.py` and `config/llm_config.json`
- **LLM Providers**: Add new providers by implementing the `LLMProvider` interface in `llm_integration.py`

## License
MIT