# AgenticOrgSignalSim – FAQ

## 1. Why aren't you using AI frameworks like CrewAI, NMN, or LangChain?
We integrate directly with LLMs like OpenAI, Azure, Claude, and Gemini to maintain full control over prompts, outputs, and error handling. This avoids being locked into third-party abstractions and lets us support multiple providers with maximum flexibility. The architecture is modular, so frameworks like LangChain could be added if needed.

---

## 2. Are these just random signals made to look real?
No. Signals are generated using LLMs with detailed, context-aware prompts. They incorporate service health, organizational structure, agent memory, and evolving simulation state to produce causally-linked, realistic events. It's far more dynamic than simple random generation.

---

## 3. What exactly is a "tick"?
A tick represents one unit of simulated time (e.g., 10 minutes). During each tick, agents perceive signals, take actions, and update internal state. This drives the temporal evolution of the simulation and allows for cascading effects over time.

---

## 4. How does a simulation start?
Each simulation begins by generating a company profile and org structure. Initial signals—such as service incidents, customer issues, or executive requests—are created using LLMs to kick off the first wave of activity.

---

## 5. Do simulations always resolve everything?
No. Some simulations end with unresolved incidents, open tickets, or lingering stressors. Outcomes vary based on agent decisions, chaos level, and organizational dynamics.

---

## 6. How do I simulate different types of environments?
You can set the chaos level (1–10) and organization type (startup, midmarket, enterprise) via CLI flags. Higher chaos levels generate more severe or frequent issues. You can also inject custom stressors or scenarios to tailor the environment.

---

## 7. Can I import real-world RCAs and simulate from there?
No, but it's definitely on the to-do list. Support for importing real-world RCA data as input scenarios is planned for a future release.

---

## 8. Do you simulate people dynamics, like someone quitting?
Yes. Agents have morale, fatigue, and stress models. They can disengage, escalate, or leave (e.g., rage quitting) if conditions persist. These human dynamics cascade and affect the rest of the simulation.

---

## 9. I'm sending these signals to a system for correlation to detect positive adaptations. Should I include negative signals too?
Yes—you should send the full stream of signals, including both positive and negative events (complaints, escalations, resolutions, improvements, acknowledgments, etc.). The simulator reflects the full range of real-world operational dynamics. Many positive adaptations emerge in response to negative stressors, so capturing both is critical for accurate correlation, resilience tracking, and system learning.

---

## 10. How do I checkpoint and resume a simulation?
The simulation automatically saves a checkpoint at the end of every run using a required checkpoint name. Checkpoints are stored in `~/.simcheckpoints/` with the naming convention `<company_name>_<run_number>-<tick_number|final>.dill`. You can resume from the latest checkpoint using `--resume`, inspect checkpoint details with `--checkpoint-info`, and list all checkpoints with `--list-checkpoints`. Use `--run <number>` to specify a specific run number for checkpoint operations (default: latest). Run numbers increment automatically (first run = 1, resume = 2, etc.). On resume, LLM integration and generators are re-injected for compatibility, and you can override the chaos level. See the README for full usage examples.

---

## 11. Which LLM providers are supported?
The system supports OpenAI (GPT-4, GPT-3.5), Azure OpenAI, Anthropic Claude, and Google Gemini. Each provider has different capabilities and costs. Gemini Flash is typically the most cost-effective for long simulations, while GPT-4 provides the most sophisticated reasoning. You can configure providers in `config/llm_config.json` and switch between them via CLI flags.

---



## 12. How do signal cascades work?
Signal cascades create realistic ripple effects where one event triggers others. For example, a service outage might trigger customer complaints, which escalate to executives, creating pressure on the team, leading to stress and potential mistakes. The cascade engine uses conditional logic and probabilities to determine when and how signals propagate, making each simulation unique and realistic.

---

## 13. What happens if agents get overwhelmed?
Agents have stress and fatigue models that affect their behavior. When overwhelmed (high stress, fatigue, or too many assignments), they may skip actions, escalate issues more frequently, or disengage entirely. In extreme cases, they might "rage quit" and leave the organization, creating additional cascading effects.

---

## 14. Can I customize the organizational structure?
The system automatically generates org structures using LLMs based on company profile and size. You can influence the structure by setting the organization size with `--org` (1=startup, 2=midmarket, 3=enterprise). The generator ensures minimum viable organizations with essential roles (developers, support, executives, customers) and automatically adds missing departments. Currently, there's no direct way to provide custom org structures, but the LLM considers company details like industry, business type, and employee count when generating realistic structures.

---

## 15. How do I handle JSON parsing errors from LLMs?
The system includes robust JSON extraction that handles markdown-wrapped JSON, partial responses, and malformed output. Set `AGENTIC_DEBUG=true` to see detailed extraction attempts. If parsing fails, the system falls back to default values and continues the simulation.

---

## 16. What's the difference between tickets and incidents?
Tickets represent routine customer requests or minor issues, while incidents are more severe service-affecting events that require immediate attention. Both can cascade and affect organizational dynamics, but incidents typically have higher escalation probabilities and broader impact.

---

## 17. How do I analyze simulation results?
Results are saved in JSONL format with timestamps, making them easy to analyze with tools like jq, pandas, or custom scripts. Each line contains a signal with metadata about the agent, action type, and organizational context. The system also provides summary metrics including MTTR, team utilization, and cascade statistics.

---

## 18. Can I run multiple simulations in parallel?
Yes, you can run multiple simulations simultaneously by using different checkpoint names and output files. Each simulation operates independently with its own state, agents, and signal streams. This is useful for comparing different scenarios or generating larger datasets.

---

## 19. What if my simulation gets stuck or produces unrealistic results?
Try adjusting the chaos level, organization type, or LLM provider. If issues persist, check the debug output with `AGENTIC_DEBUG=true` to see what's happening. You can also resume from an earlier checkpoint or start fresh with a new company profile. The system is designed to be robust, but complex organizational dynamics can sometimes produce unexpected outcomes.
