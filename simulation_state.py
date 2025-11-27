import json
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import random


@dataclass
class Ticket:
    """Represents an active ticket in the system."""
    ticket_id: str
    title: str
    description: str
    severity: str
    status: str  # open, assigned, in_progress, resolved, closed
    created_at: int  # timestamp in seconds
    assigned_to: Optional[str] = None
    updated_at: int = field(default_factory=lambda: 0)
    priority: str = "medium"
    service_name: Optional[str] = None
    customer: Optional[str] = None
    escalation_level: int = 0
    tags: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Incident:
    """Represents an active incident in the system."""
    incident_id: str
    title: str
    description: str
    severity: str
    status: str  # declared, investigating, mitigating, resolved, closed
    created_at: int  # timestamp in seconds
    declared_by: str
    affected_services: List[str] = field(default_factory=list)
    impact_description: str = ""
    updated_at: int = field(default_factory=lambda: 0)
    resolution_time: Optional[int] = None
    tags: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ServiceHealth:
    """Represents the health status of a service."""
    service_name: str
    status: str  # healthy, degraded, down, unknown
    last_check: int  # timestamp in seconds
    error_rate: float = 0.0
    response_time: float = 0.0
    availability: float = 1.0
    tags: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentContext:
    """Represents the current context and state of an agent."""
    agent_id: str
    current_assignments: List[str] = field(default_factory=list)  # ticket/incident IDs
    stress_level: float = 0.0  # 0.0 to 1.0
    fatigue_level: float = 0.0  # 0.0 to 1.0
    last_action_time: int = 0
    action_count: int = 0
    escalation_count: int = 0
    resolution_count: int = 0
    recent_signals: List[Dict[str, Any]] = field(default_factory=list)
    preferences: Dict[str, Any] = field(default_factory=dict)
    tags: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EventLogEntry:
    """Represents an entry in the simulation event log."""
    timestamp: int
    event_type: str
    description: str
    actor: Optional[str] = None
    severity: str = "info"
    tags: Dict[str, Any] = field(default_factory=dict)


class SimulationState:
    """
    Global simulation state that tracks time, active entities, and organizational context.
    """
    
    def __init__(self, start_time: int = 0):
        # Time management
        self.current_time = start_time  # seconds since simulation start
        self.tick_duration = 600  # 10 minutes per tick in seconds
        
        # Active entities
        self.active_tickets: Dict[str, Ticket] = {}
        self.active_incidents: Dict[str, Incident] = {}
        self.service_health: Dict[str, ServiceHealth] = {}
        self.agent_contexts: Dict[str, AgentContext] = {}
        
        # Organizational metrics
        self.org_morale: float = 0.7  # 0.0 to 1.0
        self.team_stress: float = 0.3  # 0.0 to 1.0
        self.customer_satisfaction: float = 0.8  # 0.0 to 1.0
        self.system_reliability: float = 0.95  # 0.0 to 1.0
        
        # Event tracking
        self.event_log: List[EventLogEntry] = []
        self.signal_history: List[Dict[str, Any]] = []
        
        # Metrics tracking
        self.metrics = {
            "tickets_created": 0,
            "tickets_resolved": 0,
            "incidents_declared": 0,
            "incidents_resolved": 0,
            "escalations": 0,
            "agent_actions": 0,
            "service_outages": 0,
            "customer_complaints": 0,
            "executive_pressure": 0,
            "rage_quits": 0
        }
        
        # Time series data
        self.time_series = {
            "ticket_queue_depth": [],
            "active_incident_count": [],
            "org_morale": [],
            "team_stress": [],
            "customer_satisfaction": [],
            "system_reliability": []
        }
        
        # External stressors
        self.scheduled_events: List[Dict[str, Any]] = []
        self.active_stressors: List[Dict[str, Any]] = []
        
        # Signal cascade tracking
        self.signal_cascades: Dict[str, List[str]] = {}  # correlation_id -> signal_ids
        
    def advance_time(self, delta_seconds: int) -> None:
        """Advance the simulation clock by the specified number of seconds."""
        self.current_time += delta_seconds
        
        # Update time series metrics
        self._update_time_series_metrics()
        
        # Process scheduled events
        self._process_scheduled_events()
        
        # Update service health (decay over time)
        self._update_service_health()
        
        # Update agent contexts (fatigue, stress)
        self._update_agent_contexts()
        
    def _update_time_series_metrics(self) -> None:
        """Update time series metrics with current values."""
        self.time_series["ticket_queue_depth"].append(len(self.active_tickets))
        self.time_series["active_incident_count"].append(len(self.active_incidents))
        self.time_series["org_morale"].append(self.org_morale)
        self.time_series["team_stress"].append(self.team_stress)
        self.time_series["customer_satisfaction"].append(self.customer_satisfaction)
        self.time_series["system_reliability"].append(self.system_reliability)
        
    def _process_scheduled_events(self) -> None:
        """Process any scheduled events that should occur at the current time."""
        events_to_remove = []
        
        for event in self.scheduled_events:
            if event["trigger_time"] <= self.current_time:
                self._trigger_scheduled_event(event)
                events_to_remove.append(event)
                
        for event in events_to_remove:
            self.scheduled_events.remove(event)
            
    def _trigger_scheduled_event(self, event: Dict[str, Any]) -> None:
        """Trigger a scheduled event and update simulation state."""
        event_type = event["type"]
        
        if event_type == "key_engineer_quit":
            self._handle_key_engineer_quit(event)
        elif event_type == "black_friday_spike":
            self._handle_black_friday_spike(event)
        elif event_type == "budget_cuts":
            self._handle_budget_cuts(event)
        elif event_type == "security_breach":
            self._handle_security_breach(event)
        elif event_type == "service_outage":
            self._handle_service_outage(event)
            
        # Log the event
        self.add_event_log_entry(
            event_type="scheduled_event_triggered",
            description=f"Scheduled event '{event_type}' triggered",
            severity="warning",
            tags=event
        )
        
    def _handle_key_engineer_quit(self, event: Dict[str, Any]) -> None:
        """Handle the departure of a key engineer."""
        affected_agent = event.get("agent_id")
        if affected_agent and affected_agent in self.agent_contexts:
            # Remove agent context
            del self.agent_contexts[affected_agent]
            
        # Impact on org morale and stress
        self.org_morale = max(0.0, self.org_morale - 0.2)
        self.team_stress = min(1.0, self.team_stress + 0.3)
        
        # Create incident for knowledge transfer
        incident_id = f"inc_knowledge_transfer_{self.current_time}"
        incident = Incident(
            incident_id=incident_id,
            title="Key Engineer Departure - Knowledge Transfer Required",
            description="Critical knowledge transfer needed due to key engineer departure",
            severity="high",
            status="declared",
            created_at=self.current_time,
            declared_by="system",
            affected_services=event.get("affected_services", []),
            impact_description="Knowledge transfer and role reassignment required"
        )
        self.active_incidents[incident_id] = incident
        
    def _handle_black_friday_spike(self, event: Dict[str, Any]) -> None:
        """Handle increased load during Black Friday."""
        # Increase system load
        for service_name in self.service_health:
            health = self.service_health[service_name]
            health.error_rate = min(1.0, health.error_rate + 0.1)
            health.response_time = health.response_time * 1.5
            health.availability = max(0.5, health.availability - 0.1)
            
        # Increase customer complaints
        self.customer_satisfaction = max(0.0, self.customer_satisfaction - 0.15)
        
        # Create high-priority incident
        incident_id = f"inc_black_friday_{self.current_time}"
        incident = Incident(
            incident_id=incident_id,
            title="Black Friday Traffic Spike",
            description="Increased traffic causing performance degradation",
            severity="high",
            status="declared",
            created_at=self.current_time,
            declared_by="system",
            affected_services=list(self.service_health.keys()),
            impact_description="Performance degradation due to traffic spike"
        )
        self.active_incidents[incident_id] = incident
        
    def _handle_budget_cuts(self, event: Dict[str, Any]) -> None:
        """Handle budget cuts and resource constraints."""
        # Reduce org morale
        self.org_morale = max(0.0, self.org_morale - 0.3)
        
        # Increase team stress
        self.team_stress = min(1.0, self.team_stress + 0.4)
        
        # Reduce system reliability (less resources for maintenance)
        self.system_reliability = max(0.5, self.system_reliability - 0.1)
        
    def _handle_security_breach(self, event: Dict[str, Any]) -> None:
        """Handle a security breach event."""
        # Create high-priority security incident
        incident_id = f"inc_security_breach_{self.current_time}"
        incident = Incident(
            incident_id=incident_id,
            title="Security Breach Detected",
            description="Unauthorized access detected in system",
            severity="critical",
            status="declared",
            created_at=self.current_time,
            declared_by="system",
            affected_services=event.get("affected_services", []),
            impact_description="Security incident requiring immediate response"
        )
        self.active_incidents[incident_id] = incident
        
        # Impact on customer satisfaction and system reliability
        self.customer_satisfaction = max(0.0, self.customer_satisfaction - 0.25)
        self.system_reliability = max(0.3, self.system_reliability - 0.2)
        
    def _handle_service_outage(self, event: Dict[str, Any]) -> None:
        """Handle a scheduled service outage."""
        service_name = event.get("service_name", "unknown-service")
        
        # Update service health
        if service_name in self.service_health:
            self.service_health[service_name].status = "down"
            self.service_health[service_name].availability = 0.0
        else:
            self.service_health[service_name] = ServiceHealth(
                service_name=service_name,
                status="down",
                last_check=self.current_time,
                availability=0.0
            )
            
        # Create incident
        incident_id = f"inc_outage_{service_name}_{self.current_time}"
        incident = Incident(
            incident_id=incident_id,
            title=f"Scheduled Outage: {service_name}",
            description=f"Scheduled maintenance outage for {service_name}",
            severity="medium",
            status="declared",
            created_at=self.current_time,
            declared_by="system",
            affected_services=[service_name],
            impact_description=f"Scheduled maintenance outage affecting {service_name}"
        )
        self.active_incidents[incident_id] = incident
        
    def _update_service_health(self) -> None:
        """Update service health status over time."""
        for service_name, health in self.service_health.items():
            # Gradual recovery for degraded services
            if health.status == "degraded":
                if random.random() < 0.1:  # 10% chance of recovery per tick
                    health.status = "healthy"
                    health.error_rate = max(0.0, health.error_rate - 0.05)
                    health.availability = min(1.0, health.availability + 0.05)
                    
    def _update_agent_contexts(self) -> None:
        """Update agent contexts over time (fatigue, stress recovery)."""
        for agent_id, context in self.agent_contexts.items():
            # Gradual stress recovery
            if context.stress_level > 0.0:
                context.stress_level = max(0.0, context.stress_level - 0.02)
                
            # Gradual fatigue recovery
            if context.fatigue_level > 0.0:
                context.fatigue_level = max(0.0, context.fatigue_level - 0.01)
                
            # Limit recent signals history
            if len(context.recent_signals) > 10:
                context.recent_signals = context.recent_signals[-10:]
                
    def add_ticket(self, ticket: Ticket) -> None:
        """Add a new ticket to the active tickets."""
        self.active_tickets[ticket.ticket_id] = ticket
        self.metrics["tickets_created"] += 1
        
    def resolve_ticket(self, ticket_id: str, resolved_by: str) -> Optional[Ticket]:
        """Resolve a ticket and remove it from active tickets."""
        if ticket_id in self.active_tickets:
            ticket = self.active_tickets[ticket_id]
            ticket.status = "resolved"
            ticket.updated_at = self.current_time
            del self.active_tickets[ticket_id]
            self.metrics["tickets_resolved"] += 1
            return ticket
        return None
        
    def add_incident(self, incident: Incident) -> None:
        """Add a new incident to the active incidents."""
        self.active_incidents[incident.incident_id] = incident
        self.metrics["incidents_declared"] += 1
        
    def resolve_incident(self, incident_id: str, resolved_by: str) -> Optional[Incident]:
        """Resolve an incident and remove it from active incidents."""
        if incident_id in self.active_incidents:
            incident = self.active_incidents[incident_id]
            incident.status = "resolved"
            incident.updated_at = self.current_time
            incident.resolution_time = self.current_time - incident.created_at
            del self.active_incidents[incident_id]
            self.metrics["incidents_resolved"] += 1
            return incident
        return None
        
    def update_service_health(self, service_name: str, health: ServiceHealth) -> None:
        """Update the health status of a service."""
        self.service_health[service_name] = health
        
    def get_agent_context(self, agent_id: str) -> Optional[AgentContext]:
        """Get the context for a specific agent."""
        return self.agent_contexts.get(agent_id)
        
    def update_agent_context(self, agent_id: str, context: AgentContext) -> None:
        """Update the context for a specific agent."""
        self.agent_contexts[agent_id] = context
        
    def add_event_log_entry(self, event_type: str, description: str, 
                           actor: Optional[str] = None, severity: str = "info",
                           tags: Optional[Dict[str, Any]] = None) -> None:
        """Add an entry to the event log."""
        entry = EventLogEntry(
            timestamp=self.current_time,
            event_type=event_type,
            description=description,
            actor=actor,
            severity=severity,
            tags=tags or {}
        )
        self.event_log.append(entry)
        
    def add_signal(self, signal: Dict[str, Any]) -> None:
        """Add a signal to the signal history."""
        self.signal_history.append(signal)
        
        # Track signal cascades
        correlation_id = signal.get("tags", {}).get("correlation_id")
        if correlation_id:
            if correlation_id not in self.signal_cascades:
                self.signal_cascades[correlation_id] = []
            self.signal_cascades[correlation_id].append(signal.get("type", "unknown"))
        
        # Update metrics based on signal type
        signal_type = signal.get("type")
        if signal_type == "ticket_raised":
            self.metrics["tickets_created"] += 1
        elif signal_type == "ticket_resolved":
            self.metrics["tickets_resolved"] += 1
        elif signal_type == "incident_created":
            self.metrics["incidents_declared"] += 1
        elif signal_type == "incident_resolved":
            self.metrics["incidents_resolved"] += 1
        elif signal_type == "escalation_triggered":
            self.metrics["escalations"] += 1
        elif signal_type == "customer_complaint":
            self.metrics["customer_complaints"] += 1
        elif signal_type == "executive_pressure":
            self.metrics["executive_pressure"] += 1
        elif signal_type == "developer_rage_quit":
            self.metrics["rage_quits"] += 1
            self._handle_rage_quit_signal(signal)
        elif signal_type == "team_morale_decrease":
            self._handle_morale_decrease_signal(signal)
        elif signal_type == "other_developers_stressed":
            self._handle_other_developers_stressed_signal(signal)
        
        # Count agent actions (any signal with an actor tag)
        if signal.get("tags", {}).get("actor") and signal_type not in ["customer_complaint", "executive_pressure"]:
            self.metrics["agent_actions"] += 1
            
    def schedule_event(self, event_type: str, trigger_time: int, **kwargs) -> None:
        """Schedule an event to occur at a specific time."""
        event = {
            "type": event_type,
            "trigger_time": trigger_time,
            **kwargs
        }
        self.scheduled_events.append(event)
        
    def get_mttr(self) -> float:
        """Calculate Mean Time To Resolution for resolved incidents."""
        resolved_incidents = [inc for inc in self.signal_history 
                            if inc.get("type") == "incident_resolved" and 
                            inc.get("tags", {}).get("resolution_time")]
        
        if not resolved_incidents:
            return 0.0
            
        total_time = sum(inc["tags"]["resolution_time"] for inc in resolved_incidents)
        return total_time / len(resolved_incidents)
        
    def get_team_utilization(self) -> float:
        """Calculate team utilization based on active assignments."""
        total_agents = len(self.agent_contexts)
        if total_agents == 0:
            return 0.0
            
        agents_with_assignments = sum(1 for context in self.agent_contexts.values() 
                                    if len(context.current_assignments) > 0)
        return agents_with_assignments / total_agents
        
    def get_average_stress_level(self) -> float:
        """Calculate average stress level across all agents."""
        if not self.agent_contexts:
            return 0.0
            
        total_stress = sum(context.stress_level for context in self.agent_contexts.values())
        return total_stress / len(self.agent_contexts)
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert simulation state to dictionary for serialization."""
        return {
            "current_time": self.current_time,
            "active_tickets": {tid: ticket.__dict__ for tid, ticket in self.active_tickets.items()},
            "active_incidents": {iid: incident.__dict__ for iid, incident in self.active_incidents.items()},
            "service_health": {sname: health.__dict__ for sname, health in self.service_health.items()},
            "agent_contexts": {aid: context.__dict__ for aid, context in self.agent_contexts.items()},
            "org_morale": self.org_morale,
            "team_stress": self.team_stress,
            "customer_satisfaction": self.customer_satisfaction,
            "system_reliability": self.system_reliability,
            "metrics": self.metrics,
            "time_series": self.time_series,
            "scheduled_events": self.scheduled_events,
            "active_stressors": self.active_stressors
        }
        
    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load simulation state from dictionary."""
        self.current_time = data.get("current_time", 0)
        self.org_morale = data.get("org_morale", 0.7)
        self.team_stress = data.get("team_stress", 0.3)
        self.customer_satisfaction = data.get("customer_satisfaction", 0.8)
        self.system_reliability = data.get("system_reliability", 0.95)
        self.metrics = data.get("metrics", {})
        self.time_series = data.get("time_series", {})
        self.scheduled_events = data.get("scheduled_events", [])
        self.active_stressors = data.get("active_stressors", [])
        
        # Reconstruct objects from dictionaries
        self.active_tickets = {tid: Ticket(**ticket_data) 
                              for tid, ticket_data in data.get("active_tickets", {}).items()}
        self.active_incidents = {iid: Incident(**incident_data) 
                                for iid, incident_data in data.get("active_incidents", {}).items()}
        self.service_health = {sname: ServiceHealth(**health_data) 
                              for sname, health_data in data.get("service_health", {}).items()}
        self.agent_contexts = {aid: AgentContext(**context_data) 
                              for aid, context_data in data.get("agent_contexts", {}).items()}
    
    def _handle_rage_quit_signal(self, signal: Dict[str, Any]) -> None:
        """Handle a developer rage quit signal and its immediate effects."""
        tags = signal.get("tags", {})
        rage_quit_agent = tags.get("actor")
        reason = tags.get("reason", "unknown")
        
        # Immediate morale impact
        self.org_morale = max(0.0, self.org_morale - 0.3)  # Significant morale hit
        
        # Increase team stress
        self.team_stress = min(1.0, self.team_stress + 0.4)  # Big stress increase
        
        # Log the event
        self.add_event_log_entry(
            event_type="developer_rage_quit",
            description=f"Developer {rage_quit_agent} rage quit due to {reason}",
            actor=rage_quit_agent,
            severity="critical",
            tags={"reason": reason, "stress_level": tags.get("stress_level")}
        )
        
        # Remove agent from contexts if they exist
        if rage_quit_agent in self.agent_contexts:
            del self.agent_contexts[rage_quit_agent]
    
    def _handle_morale_decrease_signal(self, signal: Dict[str, Any]) -> None:
        """Handle team morale decrease due to rage quit."""
        tags = signal.get("tags", {})
        rage_quit_agent = tags.get("rage_quit_agent")
        
        # Additional morale decrease
        self.org_morale = max(0.0, self.org_morale - 0.1)
        
        # Log the event
        self.add_event_log_entry(
            event_type="team_morale_decrease",
            description=f"Team morale decreased after {rage_quit_agent} rage quit",
            severity="warning",
            tags={"rage_quit_agent": rage_quit_agent}
        )
    
    def _handle_other_developers_stressed_signal(self, signal: Dict[str, Any]) -> None:
        """Handle other developers getting stressed after a rage quit."""
        tags = signal.get("tags", {})
        departed_developer = tags.get("departed_developer")
        
        # Increase stress for remaining developers
        for agent_id, context in self.agent_contexts.items():
            if "Developer" in agent_id and agent_id != departed_developer:
                context.stress_level = min(1.0, context.stress_level + 0.2)
        
        # Increase overall team stress
        self.team_stress = min(1.0, self.team_stress + 0.2)
        
        # Log the event
        self.add_event_log_entry(
            event_type="other_developers_stressed",
            description=f"Other developers stressed after {departed_developer} rage quit",
            severity="warning",
            tags={"departed_developer": departed_developer}
        ) 