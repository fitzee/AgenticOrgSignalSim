import random
import requests
from typing import List, Dict, Any, Optional
from agent_base import Agent
from signal_registry import SignalRegistry
from dynamic_scenario_generator import DynamicScenarioGenerator
from company_profile_generator import CompanyProfileGenerator
from simulation_state import SimulationState
from signal_cascade_engine import SignalCascadeEngine
import json
from tqdm import tqdm


class SimulationEngine:
    """
    A tick-based simulation engine that orchestrates agent actions asynchronously,
    manages time progression, and collects emitted signals.
    Now uses dynamic scenario generation and company profile context.
    """

    def __init__(self, agents: List[Agent], max_ticks: int, llm_integration=None, company_profile_generator=None, webhook_url: Optional[str] = None, chaos_level: int = 5, output_filename: str = "simulation_output.jsonl", org_structure: Dict[str, Any] = None):
        """
        Initialize the simulation engine with agents, configuration, and optional LLM integration.
        
        Args:
            agents: List of agent instances to participate in the simulation
            max_ticks: Maximum number of simulation ticks to run
            llm_integration: Optional LLM integration for dynamic scenario generation
            company_profile_generator: Optional company profile generator for context
            webhook_url: Optional webhook URL for real-time signal streaming
            chaos_level: Chaos level (1-10) affecting simulation intensity
            output_filename: Filename for the JSONL output file
            org_structure: Optional org structure for dynamic cascade configuration
        """
        self.agents = agents
        self.max_ticks = max_ticks
        self.current_tick = 0
        self.signals: List[Dict[str, Any]] = []
        self.signal_registry = SignalRegistry()
        self.webhook_url = webhook_url
        self.chaos_level = max(1, min(10, chaos_level))  # Ensure chaos level is 1-10
        self.output_filename = output_filename
        self.org_structure = org_structure
        
        # Initialize simulation state
        self.state = SimulationState()
        
        # Get company profile for cascade engine
        company_profile = None
        if company_profile_generator and hasattr(company_profile_generator, 'company_profile'):
            company_profile = company_profile_generator.company_profile
        
        # Initialize signal cascade engine with org structure and company profile
        self.cascade_engine = SignalCascadeEngine(self.state, org_structure, company_profile)
        
        # Use provided company profile generator or create new one
        self.company_profile_generator = company_profile_generator
        if not self.company_profile_generator and llm_integration:
            self.company_profile_generator = CompanyProfileGenerator(llm_integration)
            self.company_profile_generator.generate_company_profile()
        
        # Initialize scenario generator with company profile
        self.scenario_generator = DynamicScenarioGenerator(llm_integration, self.company_profile_generator) if llm_integration else None
        
        # Update agents with simulation state and company profile context
        for agent in self.agents:
            agent.simulation_state = self.state
            if hasattr(agent, 'company_profile_generator'):
                agent.company_profile_generator = self.company_profile_generator
        
        # Schedule external stressors based on chaos level
        self._schedule_external_stressors()

    def get_scenario_probability(self) -> float:
        """Get scenario generation probability based on chaos level."""
        # Chaos 1: 10% chance, Chaos 5: 60% chance, Chaos 10: 90% chance
        return 0.1 + (self.chaos_level - 1) * 0.1

    def get_background_event_count(self) -> int:
        """Get number of background events based on chaos level."""
        # Chaos 1: 0-1 events, Chaos 5: 1-3 events, Chaos 10: 3-6 events
        min_events = max(0, (self.chaos_level - 1) // 2)
        max_events = min_events + 2
        return random.randint(min_events, max_events)

    def get_customer_frustration_threshold(self) -> float:
        """Get customer frustration threshold based on chaos level."""
        # Chaos 1: High threshold (hard to frustrate), Chaos 10: Low threshold (easy to frustrate)
        return 0.9 - (self.chaos_level - 1) * 0.08

    def get_executive_pressure_probability(self) -> float:
        """Get executive pressure probability based on chaos level."""
        # Chaos 1: 5% chance, Chaos 5: 25% chance, Chaos 10: 50% chance
        return 0.05 + (self.chaos_level - 1) * 0.05

    def get_agent_action_probability(self) -> float:
        """Get agent action probability based on chaos level."""
        # Chaos 1: 30% chance, Chaos 5: 70% chance, Chaos 10: 90% chance
        return 0.3 + (self.chaos_level - 1) * 0.067

    def send_signal_to_webhook(self, signal: Dict[str, Any]) -> None:
        """
        Send a signal to the configured webhook URL.
        """
        if not self.webhook_url:
            return
            
        try:
            response = requests.post(
                self.webhook_url,
                json=signal,
                headers={'Content-Type': 'application/json'},
                timeout=5  # 5 second timeout
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            # Log error but don't stop simulation
            print(f"Webhook error: {e}")

    def add_signal(self, signal: Dict[str, Any]) -> None:
        """
        Add a signal to the collection, process cascades, and optionally send to webhook.
        """
        # Add to simulation state
        self.state.add_signal(signal)
        
        # Add to main signal list
        self.signals.append(signal)
        
        # Process signal cascades
        cascading_signals = self.cascade_engine.process_signal_cascade(signal)
        for cascade_signal in cascading_signals:
            # Add cascading signals with delayed timestamps
            self.state.add_signal(cascade_signal)
            self.signals.append(cascade_signal)
            
            # Send to webhook if configured
            if self.webhook_url:
                self.send_signal_to_webhook(cascade_signal)
        
        # Update cascade probabilities based on current state
        self.cascade_engine.update_cascade_probabilities({})
        
        # Send to webhook if configured
        if self.webhook_url:
            self.send_signal_to_webhook(signal)

    def run_simulation(self) -> None:
        """
        Run the simulation for the configured number of ticks with temporal progression.
        """
        print(f"Starting simulation with chaos level: {self.chaos_level}")
        print(f"Simulation will run for {self.max_ticks} ticks ({self.max_ticks * 10} minutes)")
        
        # Main progress bar for the overall simulation
        with tqdm(total=self.max_ticks, desc="🏢 Simulation Progress", unit="tick", 
                 bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]") as pbar:
            
            while self.current_tick < self.max_ticks:
                # Update progress bar description with current status
                status = self._get_tick_status()
                pbar.set_description(f"🏢 Tick {self.current_tick + 1}/{self.max_ticks} - {status}")
                
                # Advance simulation time
                self.state.advance_time(self.state.tick_duration)
                
                # Generate dynamic scenario for this tick based on chaos level
                scenario_probability = self.get_scenario_probability()
                if self.scenario_generator and random.random() < scenario_probability:
                    scenario = self.scenario_generator.generate_scenario(self.current_tick)
                    pbar.write(f"  📋 Scenario: {scenario['scenario_name']}")
                    
                    # Add scenario signals to the signal list with realistic timestamps
                    for i, signal in enumerate(scenario["initial_signals"]):
                        # Spread scenario signals across the tick time
                        signal["timestamp"] = self.state.current_time + (i * random.randint(30, 120))  # 30s to 2min apart
                        self.add_signal(signal)
                
                # Generate background events based on chaos level
                if self.scenario_generator:
                    background_count = self.get_background_event_count()
                    background_events = self.scenario_generator.generate_background_events(self.current_tick)
                    
                    # Limit background events based on chaos level
                    background_events = background_events[:background_count]
                    
                    # Spread background events across the tick
                    for i, event in enumerate(background_events):
                        event["timestamp"] = self.state.current_time + (i * random.randint(60, 300))  # 1-5min apart
                        self.add_signal(event)
                
                self.process_tick()
                self.current_tick += 1
                
                # Update progress bar
                pbar.update(1)
                
                # Print detailed metrics every few ticks or on important events
                if self.current_tick % 3 == 0 or self._has_important_events():
                    self._print_detailed_metrics()

        self.output_signals()
        self._print_final_metrics()

    def _schedule_external_stressors(self) -> None:
        """Schedule external stressors throughout the simulation."""
        # Schedule events at different times
        events = [
            ("key_engineer_quit", 3, {"agent_id": "DeveloperAgent_1", "affected_services": ["payment-gateway"]}),
            ("black_friday_spike", 5, {}),
            ("budget_cuts", 7, {}),
            ("security_breach", 4, {"affected_services": ["user-management", "payment-gateway"]}),
            ("service_outage", 6, {"service_name": "notification-service"})
        ]
        
        for event_type, tick_offset, event_data in events:
            trigger_time = (tick_offset * self.state.tick_duration) + random.randint(0, self.state.tick_duration)
            self.state.schedule_event(event_type, trigger_time, **event_data)
            
    def _get_tick_status(self) -> str:
        """Get a one-liner status update for the current tick."""
        tickets = len(self.state.active_tickets)
        incidents = len(self.state.active_incidents)
        morale = self.state.org_morale
        stress = self.state.team_stress
        satisfaction = self.state.customer_satisfaction
        reliability = self.state.system_reliability
        
        # Create status indicators
        status_parts = []
        if tickets > 0:
            status_parts.append(f"🎫{tickets}")
        if incidents > 0:
            status_parts.append(f"🚨{incidents}")
        
        # Add morale indicator
        if morale < 0.3:
            status_parts.append("😔")
        elif morale < 0.6:
            status_parts.append("😐")
        else:
            status_parts.append("😊")
            
        # Add stress indicator
        if stress > 0.7:
            status_parts.append("😰")
        elif stress > 0.4:
            status_parts.append("😟")
        else:
            status_parts.append("😌")
            
        # Add reliability indicator
        if reliability < 0.7:
            status_parts.append("🔴")
        elif reliability < 0.9:
            status_parts.append("🟡")
        else:
            status_parts.append("🟢")
            
        # Add satisfaction indicator
        if satisfaction < 0.5:
            status_parts.append("😤")
        elif satisfaction < 0.7:
            status_parts.append("😕")
        else:
            status_parts.append("😄")
        
        return f"{' '.join(status_parts)} | M:{morale:.2f} S:{stress:.2f} C:{satisfaction:.2f} R:{reliability:.2f}"
    
    def _has_important_events(self) -> bool:
        """Check if there are important events that warrant detailed output."""
        return (
            len(self.state.active_incidents) > 2 or
            self.state.org_morale < 0.4 or
            self.state.team_stress > 0.8 or
            self.state.customer_satisfaction < 0.5 or
            self.state.system_reliability < 0.8 or
            self.state.metrics.get("rage_quits", 0) > 0
        )
    
    def _print_detailed_metrics(self) -> None:
        """Print detailed metrics for important events or periodic updates."""
        print(f"\n📊 Tick {self.current_tick} Status:")
        print(f"   🎫 Active tickets: {len(self.state.active_tickets)}")
        print(f"   🚨 Active incidents: {len(self.state.active_incidents)}")
        print(f"   😊 Org morale: {self.state.org_morale:.2f}")
        print(f"   😰 Team stress: {self.state.team_stress:.2f}")
        print(f"   😄 Customer satisfaction: {self.state.customer_satisfaction:.2f}")
        print(f"   🟢 System reliability: {self.state.system_reliability:.2f}")
        
        # Show rage quits if any
        rage_quits = self.state.metrics.get("rage_quits", 0)
        if rage_quits > 0:
            print(f"   😤 Developer rage quits: {rage_quits}")
        
        # Show recent signals count
        recent_signals = len([s for s in self.signals if isinstance(s.get("timestamp", 0), int) and s.get("timestamp", 0) >= self.state.current_time - 600])
        print(f"   📡 Recent signals: {recent_signals}")
        print()
        
    def _print_final_metrics(self) -> None:
        """Print final simulation metrics."""
        print("\n=== Final Simulation Metrics ===")
        print(f"Total signals generated: {len(self.signals)}")
        print(f"Tickets created: {self.state.metrics['tickets_created']}")
        print(f"Tickets resolved: {self.state.metrics['tickets_resolved']}")
        print(f"Incidents declared: {self.state.metrics['incidents_declared']}")
        print(f"Incidents resolved: {self.state.metrics['incidents_resolved']}")
        print(f"Escalations: {self.state.metrics['escalations']}")
        print(f"Agent actions: {self.state.metrics['agent_actions']}")
        print(f"Customer complaints: {self.state.metrics['customer_complaints']}")
        print(f"Executive pressure: {self.state.metrics['executive_pressure']}")
        print(f"Developer rage quits: {self.state.metrics['rage_quits']}")
        print(f"MTTR: {self.state.get_mttr() / 60:.1f} minutes")
        print(f"Team utilization: {self.state.get_team_utilization():.2f}")
        print(f"Average stress level: {self.state.get_average_stress_level():.2f}")
        
        # Print cascade statistics
        cascade_stats = self.cascade_engine.get_cascade_statistics()
        print(f"Total cascades: {cascade_stats['total_cascades']}")
        print(f"Average cascade length: {cascade_stats['average_cascade_length']:.1f}")
        print(f"Max cascade length: {cascade_stats['max_cascade_length']}")

    def process_tick(self) -> None:
        """
        Process a single tick of the simulation with temporal progression and signal cascades.
        """
        new_signals = []
        tick_start_time = self.state.current_time
        
        # Process agents in random order to simulate realistic timing
        agent_order = list(self.agents)
        random.shuffle(agent_order)
        
        for i, agent in enumerate(agent_order):
            # Each agent perceives signals with context and decides on an action
            agent.perceive_signals_with_context(self.signals)
            
            # Use chaos-based probability for agent actions
            action_probability = self.get_agent_action_probability()
            if random.random() < action_probability:
                action_signal = agent.decide_action_with_context()
            else:
                action_signal = None

            # Enrich action_signal with realistic operational tags and timestamps
            if action_signal:
                # Get a dynamic service name if not already set
                if not action_signal["tags"].get("service_name"):
                    if self.scenario_generator:
                        action_signal["tags"]["service_name"] = self.scenario_generator.get_random_service_name()
                    else:
                        action_signal["tags"]["service_name"] = "user-management-service"  # Fallback
                
                action_signal["tags"].update({
                    "severity": f"Sev{random.randint(1, 5)}",
                    "correlation_id": action_signal["tags"].get("correlation_id", f"corr-{self.current_tick}-{agent.agent_id}"),
                    "customer": action_signal["tags"].get("customer", random.choice(["customerA", "customerB", None])),
                    "priority": action_signal["tags"].get("priority", random.choice(["low", "medium", "high"])),
                    "escalation_level": action_signal["tags"].get("escalation_level", random.randint(0, 3)),
                    "team": action_signal["tags"].get("team", random.choice(["team-alpha", "team-beta", "team-gamma"]))
                })

                # Assign realistic timestamp within the tick
                # Agents act at different times during the tick (0-10 minutes into the tick)
                agent_action_time = tick_start_time + random.randint(0, 540)  # 0-9 minutes into tick
                action_signal["timestamp"] = agent_action_time

                # Assign realistic signal types and descriptions
                signal_types = {
                    "service_unavailable": "Service {service_name} is unavailable.",
                    "db_connection_timeout": "Database connection timeout detected in {service_name}.",
                    "autoscaling_triggered": "Autoscaling triggered for {service_name}.",
                    "error_rate_spike": "Error rate spike observed in {service_name}.",
                    "service_rollback": "Rollback initiated for {service_name}.",
                    "deployment_started": "Deployment started for {service_name}.",
                    "customer_report_received": "Customer report received for {service_name}.",
                    "support_escalation_opened": "Support escalation opened for {service_name}.",
                    "postmortem_started": "Postmortem process started for {service_name}.",
                    "postmortem_concluded": "Postmortem process concluded for {service_name}.",
                    "retrospective_logged": "Retrospective logged for {service_name}.",
                    "health_check_successful": "Health check successful for {service_name}.",
                    "autoscaling_normal": "Autoscaling operating normally for {service_name}.",
                    "log_ingestion_status": "Log ingestion status normal for {service_name}."
                }

                if action_signal["type"] in signal_types:
                    action_signal["description"] = signal_types[action_signal["type"]].format(
                        service_name=action_signal["tags"]["service_name"]
                    )

                # Generate background system signals occasionally with realistic timing
                background_probability = 0.3 * (self.chaos_level / 5.0)  # Scale with chaos level
                if random.random() < background_probability:
                    background_signal_types = [
                        "health_check_successful", "autoscaling_normal", "log_ingestion_status",
                        "customer_report_received", "error_rate_spike", "service_unavailable",
                        "db_connection_timeout", "autoscaling_triggered"
                    ]
                    
                    # Use dynamic service name for background signals
                    background_service_name = self.scenario_generator.get_random_service_name() if self.scenario_generator else "user-management-service"
                    
                    # Background signals occur at random times during the tick
                    background_time = tick_start_time + random.randint(0, 600)
                    
                    background_signal = {
                        "type": random.choice(background_signal_types),
                        "tags": {
                            "service_name": background_service_name,
                            "severity": f"Sev{random.randint(1, 5)}",
                            "correlation_id": f"bg-{self.current_tick}-{random.randint(1, 100)}",
                            "team": random.choice(["team-alpha", "team-beta", "team-gamma", "team-delta"])
                        },
                        "timestamp": background_time,
                        "impact_description": f"Background system event: {random.choice(background_signal_types)}",
                        "confidence_score": random.uniform(0.7, 0.95)
                    }
                    new_signals.append(background_signal)

            # Validate and store the emitted signal
            if action_signal:
                # Validate and store the emitted signal
                if self.signal_registry.validate_signal(action_signal):
                    new_signals.append(action_signal)

        # Add new signals to the main signal list after all agents have acted
        for signal in new_signals:
            self.add_signal(signal)

    def output_signals(self) -> None:
        """
        Output all collected signals to a JSONL file.
        """
        with open(self.output_filename, "w") as file:
            # Sort signals by timestamp for realistic chronological order
            # Handle both integer and string timestamps in sorting
            def timestamp_key(signal):
                timestamp = signal.get("timestamp", 0)
                if isinstance(timestamp, int):
                    return timestamp
                elif isinstance(timestamp, str):
                    # Convert "MM:SS" format back to seconds for sorting
                    try:
                        parts = timestamp.split(":")
                        return int(parts[0]) * 60 + int(parts[1])
                    except:
                        return 0
                return 0
            
            for signal in sorted(self.signals, key=timestamp_key):
                # Convert timestamp to human-readable format (minutes:seconds) if it's an integer
                if isinstance(signal["timestamp"], int):
                    minutes = signal["timestamp"] // 60
                    seconds = signal["timestamp"] % 60
                    signal["timestamp"] = f"{minutes:02d}:{seconds:02d}"
                # Write each JSON object on its own line (strict JSONL)
                file.write(json.dumps(signal) + "\n")