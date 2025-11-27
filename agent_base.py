import json
import random
from abc import ABC, abstractmethod
from llm_integration import LLMIntegration
from typing import List, Dict, Any, Optional
from simulation_state import SimulationState, AgentContext


class Agent(ABC):
    """
    Base class for all agents in the simulation.
    Encapsulates shared behaviors like signal emission, message handling, and state management.
    Now includes memory, evolving behavior, and contextual awareness.
    """

    def __init__(self, agent_id: str, llm_integration: LLMIntegration = None, simulation_state: SimulationState = None):
        self.agent_id = agent_id
        self.memory: List[Dict[str, Any]] = []  # Stores perceived signals
        self.state: Dict[str, Any] = {}  # Internal state of the agent
        self.llm_integration = llm_integration  # Optional LLM integration for enhanced behavior
        self.simulation_state = simulation_state  # Reference to global simulation state
        
        # Agent memory and evolving behavior
        self.last_action_time: int = 0
        self.action_count: int = 0
        self.escalation_count: int = 0
        self.resolution_count: int = 0
        self.stress_level: float = 0.0  # 0.0 to 1.0
        self.fatigue_level: float = 0.0  # 0.0 to 1.0
        self.current_assignments: List[str] = []  # Active ticket/incident IDs
        self.recent_signals: List[Dict[str, Any]] = []  # Last 10 signals
        self.preferences: Dict[str, Any] = {}  # Agent preferences and biases
        
        # Initialize agent context in simulation state
        if self.simulation_state:
            self._initialize_agent_context()

    def _initialize_agent_context(self) -> None:
        """Initialize the agent's context in the simulation state."""
        context = AgentContext(
            agent_id=self.agent_id,
            current_assignments=self.current_assignments,
            stress_level=self.stress_level,
            fatigue_level=self.fatigue_level,
            last_action_time=self.last_action_time,
            action_count=self.action_count,
            escalation_count=self.escalation_count,
            resolution_count=self.resolution_count,
            recent_signals=self.recent_signals,
            preferences=self.preferences
        )
        self.simulation_state.update_agent_context(self.agent_id, context)

    def _update_agent_context(self) -> None:
        """Update the agent's context in the simulation state."""
        if self.simulation_state:
            context = AgentContext(
                agent_id=self.agent_id,
                current_assignments=self.current_assignments,
                stress_level=self.stress_level,
                fatigue_level=self.fatigue_level,
                last_action_time=self.last_action_time,
                action_count=self.action_count,
                escalation_count=self.escalation_count,
                resolution_count=self.resolution_count,
                recent_signals=self.recent_signals,
                preferences=self.preferences
            )
            self.simulation_state.update_agent_context(self.agent_id, context)

    def _get_current_time(self) -> int:
        """Get the current simulation time."""
        if self.simulation_state:
            return self.simulation_state.current_time
        return 0

    def _is_overwhelmed(self) -> bool:
        """Check if the agent is overwhelmed based on stress, fatigue, and assignments."""
        # Agent is overwhelmed if:
        # - High stress level (> 0.7)
        # - High fatigue level (> 0.8)
        # - Too many assignments (> 3)
        # - Low org morale (< 0.4)
        org_morale = self.simulation_state.org_morale if self.simulation_state else 0.7
        return (self.stress_level > 0.7 or 
                self.fatigue_level > 0.8 or 
                len(self.current_assignments) > 3 or
                org_morale < 0.4)

    def _should_escalate(self, signal: Dict[str, Any]) -> bool:
        """Determine if the agent should escalate based on current state and signal."""
        if self._is_overwhelmed():
            rand_val = random.random()
            return rand_val < 0.8
        # Check escalation level first
        escalation_level = signal.get("tags", {}).get("escalation_level", 0)
        if escalation_level >= 2:
            rand_val = random.random()
            return rand_val < 0.9
        # Then check signal severity
        severity = signal.get("tags", {}).get("severity", "medium")
        if severity in ["critical", "high"]:
            rand_val = random.random()
            return rand_val < 0.6
        # Check team stress
        if self.simulation_state and self.simulation_state.team_stress > 0.7:
            rand_val = random.random()
            return rand_val < 0.5
        # Base escalation probability
        rand_val = random.random()
        return rand_val < 0.2

    def _should_skip_action(self) -> bool:
        """Determine if the agent should skip taking action this tick."""
        if self._is_overwhelmed():
            rand_val = random.random()
            return rand_val < 0.4
        if self.fatigue_level > 0.6:
            rand_val = random.random()
            return rand_val < 0.3
        current_time = self._get_current_time()
        time_since_last_action = current_time - self.last_action_time
        if time_since_last_action < 300:  # Less than 5 minutes
            rand_val = random.random()
            return rand_val < 0.2
        rand_val = random.random()
        return rand_val < 0.1

    def _update_stress_and_fatigue(self, action_type: str) -> None:
        """Update agent stress and fatigue levels based on action taken."""
        # Different actions have different stress/fatigue impacts
        stress_impact = {
            "escalation_triggered": 0.2,
            "incident_created": 0.3,
            "customer_complaint": 0.1,
            "executive_pressure": 0.4,
            "ticket_resolved": -0.1,  # Resolving issues reduces stress
            "incident_resolved": -0.2,
            "default": 0.05
        }
        
        fatigue_impact = {
            "escalation_triggered": 0.1,
            "incident_created": 0.15,
            "customer_complaint": 0.05,
            "executive_pressure": 0.2,
            "ticket_resolved": -0.05,
            "incident_resolved": -0.1,
            "default": 0.02
        }
        
        # Apply stress impact
        stress_delta = stress_impact.get(action_type, stress_impact["default"])
        self.stress_level = max(0.0, min(1.0, self.stress_level + stress_delta))
        
        # Apply fatigue impact
        fatigue_delta = fatigue_impact.get(action_type, fatigue_impact["default"])
        self.fatigue_level = max(0.0, min(1.0, self.fatigue_level + fatigue_delta))
        
        # Update context
        self._update_agent_context()

    def _get_organizational_context(self) -> Dict[str, Any]:
        """Get organizational context for LLM prompts."""
        if not self.simulation_state:
            return {}
            
        return {
            "org_morale": self.simulation_state.org_morale,
            "team_stress": self.simulation_state.team_stress,
            "customer_satisfaction": self.simulation_state.customer_satisfaction,
            "system_reliability": self.simulation_state.system_reliability,
            "active_tickets": len(self.simulation_state.active_tickets),
            "active_incidents": len(self.simulation_state.active_incidents),
            "agent_stress": self.stress_level,
            "agent_fatigue": self.fatigue_level,
            "agent_assignments": len(self.current_assignments),
            "recent_signals_count": len(self.recent_signals)
        }

    @abstractmethod
    def perceive_signals(self, signals: List[Dict[str, Any]]) -> None:
        """
        Process incoming signals and update internal memory or state.
        """
        pass

    @abstractmethod
    def decide_action(self) -> Dict[str, Any]:
        """
        Decide the next action based on internal state and memory.
        Returns a signal to be emitted.
        """
        pass

    def perceive_signals_with_context(self, signals: List[Dict[str, Any]]) -> None:
        """
        Enhanced signal perception with organizational context and memory management.
        """
        current_time = self._get_current_time()
        
        # Process signals and update memory
        for signal in signals:
            # Add to memory
            self.memory.append({
                "signal": signal,
                "perceived_at": current_time,
                "processed": False
            })
            
            # Add to recent signals (keep last 10)
            self.recent_signals.append(signal)
            if len(self.recent_signals) > 10:
                self.recent_signals = self.recent_signals[-10:]
                
            # Update assignments if signal is relevant
            self._update_assignments_from_signal(signal)
            
        # Clean old memory (keep last 50 signals)
        if len(self.memory) > 50:
            self.memory = self.memory[-50:]
            
        # Update agent context
        self._update_agent_context()

    def _update_assignments_from_signal(self, signal: Dict[str, Any]) -> None:
        """Update agent assignments based on incoming signal."""
        signal_type = signal.get("type")
        tags = signal.get("tags", {})
        
        if signal_type == "ticket_assigned" and tags.get("assigned_to") == self.agent_id:
            ticket_id = tags.get("ticket_id")
            if ticket_id and ticket_id not in self.current_assignments:
                self.current_assignments.append(ticket_id)
                
        elif signal_type == "ticket_resolved" and tags.get("resolved_by") == self.agent_id:
            ticket_id = tags.get("ticket_id")
            if ticket_id and ticket_id in self.current_assignments:
                self.current_assignments.remove(ticket_id)
                self.resolution_count += 1
                
        elif signal_type == "incident_assigned" and tags.get("assigned_to") == self.agent_id:
            incident_id = tags.get("incident_id")
            if incident_id and incident_id not in self.current_assignments:
                self.current_assignments.append(incident_id)
                
        elif signal_type == "incident_resolved" and tags.get("resolved_by") == self.agent_id:
            incident_id = tags.get("incident_id")
            if incident_id and incident_id in self.current_assignments:
                self.current_assignments.remove(incident_id)
                self.resolution_count += 1

    def decide_action_with_context(self) -> Optional[Dict[str, Any]]:
        """
        Enhanced action decision with organizational context and evolving behavior.
        """
        current_time = self._get_current_time()
        
        # Check if agent should skip action
        if self._should_skip_action():
            return None
            
        # Get organizational context
        org_context = self._get_organizational_context()
        
        # Decide action based on agent type and context
        action = self.decide_action()
        
        if action:
            # Update action tracking
            self.last_action_time = current_time
            self.action_count += 1
            
            # Update stress and fatigue
            action_type = action.get("type", "default")
            self._update_stress_and_fatigue(action_type)
            
            # Check for escalation
            if self._should_escalate(action):
                action["tags"]["escalation_level"] = action["tags"].get("escalation_level", 0) + 1
                self.escalation_count += 1
                
            # Add organizational context to action
            action["tags"]["org_morale"] = org_context["org_morale"]
            action["tags"]["team_stress"] = org_context["team_stress"]
            action["tags"]["agent_stress"] = org_context["agent_stress"]
            action["tags"]["agent_fatigue"] = org_context["agent_fatigue"]
            
        return action

    def emit_signal(self, signal_type: str, tags: Dict[str, str], impact_description: str, confidence_score: float) -> Dict[str, Any]:
        """
        Emit a signal with the given parameters.
        """
        signal = {
            "type": signal_type,
            "timestamp": self._get_current_time(),
            "tags": tags,
            "impact_description": impact_description,
            "confidence_score": confidence_score,
        }
        return signal

    def get_current_timestamp(self) -> int:
        """
        Get the current simulation timestamp.
        """
        return self._get_current_time()

    def communicate(self, recipient_id: str, message: str) -> Dict[str, Any]:
        """
        Send a message to another agent.
        """
        return self.emit_signal(
            signal_type="agent_message_sent",
            tags={"actor": self.agent_id, "recipient": recipient_id},
            impact_description=f"{self.agent_id} sent a message to {recipient_id}: {message}",
            confidence_score=0.9,
        )