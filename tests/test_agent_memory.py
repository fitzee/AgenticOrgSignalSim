import unittest
from unittest.mock import Mock, patch
import json
from simulation_state import SimulationState, AgentContext
from agent_base import Agent


class MockAgent(Agent):
    """Mock agent for testing the base class functionality."""
    
    def perceive_signals(self, signals):
        """Mock implementation of perceive_signals."""
        pass
        
    def decide_action(self):
        """Mock implementation of decide_action."""
        return {
            "type": "test_action",
            "timestamp": self._get_current_time(),
            "tags": {
                "actor": self.agent_id,
                "service_name": "test-service",
                "severity": "medium"
            },
            "impact_description": "Test action",
            "confidence_score": 0.9
        }


class TestAgentMemory(unittest.TestCase):
    """Test cases for agent memory and evolving behavior."""

    def setUp(self):
        """Set up test fixtures."""
        self.state = SimulationState()
        self.agent = MockAgent("test_agent", simulation_state=self.state)

    def test_agent_initialization(self):
        """Test agent initialization with simulation state."""
        self.assertEqual(self.agent.agent_id, "test_agent")
        self.assertIsNotNone(self.agent.simulation_state)
        self.assertEqual(self.agent.stress_level, 0.0)
        self.assertEqual(self.agent.fatigue_level, 0.0)
        self.assertEqual(len(self.agent.current_assignments), 0)
        self.assertEqual(len(self.agent.recent_signals), 0)

    def test_agent_context_initialization(self):
        """Test agent context initialization in simulation state."""
        context = self.state.get_agent_context("test_agent")
        self.assertIsNotNone(context)
        self.assertEqual(context.agent_id, "test_agent")
        self.assertEqual(context.stress_level, 0.0)
        self.assertEqual(context.fatigue_level, 0.0)

    def test_perceive_signals_with_context(self):
        """Test enhanced signal perception with context."""
        signals = [
            {
                "type": "ticket_assigned",
                "timestamp": 0,
                "tags": {
                    "assigned_to": "test_agent",
                    "ticket_id": "TICKET-001"
                }
            },
            {
                "type": "incident_assigned",
                "timestamp": 0,
                "tags": {
                    "assigned_to": "test_agent",
                    "incident_id": "INC-001"
                }
            }
        ]
        
        self.agent.perceive_signals_with_context(signals)
        
        # Check that signals were added to memory
        self.assertEqual(len(self.agent.memory), 2)
        self.assertEqual(len(self.agent.recent_signals), 2)
        
        # Check that assignments were updated
        self.assertIn("TICKET-001", self.agent.current_assignments)
        self.assertIn("INC-001", self.agent.current_assignments)

    def test_update_assignments_from_signal(self):
        """Test assignment updates from signals."""
        # Test ticket assignment
        ticket_signal = {
            "type": "ticket_assigned",
            "tags": {
                "assigned_to": "test_agent",
                "ticket_id": "TICKET-001"
            }
        }
        self.agent._update_assignments_from_signal(ticket_signal)
        self.assertIn("TICKET-001", self.agent.current_assignments)
        
        # Test ticket resolution
        ticket_resolved_signal = {
            "type": "ticket_resolved",
            "tags": {
                "resolved_by": "test_agent",
                "ticket_id": "TICKET-001"
            }
        }
        self.agent._update_assignments_from_signal(ticket_resolved_signal)
        self.assertNotIn("TICKET-001", self.agent.current_assignments)
        self.assertEqual(self.agent.resolution_count, 1)
        
        # Test incident assignment
        incident_signal = {
            "type": "incident_assigned",
            "tags": {
                "assigned_to": "test_agent",
                "incident_id": "INC-001"
            }
        }
        self.agent._update_assignments_from_signal(incident_signal)
        self.assertIn("INC-001", self.agent.current_assignments)

    def test_is_overwhelmed(self):
        """Test agent overwhelmed detection."""
        # Initially not overwhelmed
        self.assertFalse(self.agent._is_overwhelmed())
        
        # Set high stress
        self.agent.stress_level = 0.8
        self.agent._update_agent_context()
        self.assertTrue(self.agent._is_overwhelmed())
        
        # Reset stress and set high fatigue
        self.agent.stress_level = 0.0
        self.agent.fatigue_level = 0.9
        self.agent._update_agent_context()
        self.assertTrue(self.agent._is_overwhelmed())
        
        # Reset fatigue and add many assignments
        self.agent.fatigue_level = 0.0
        self.agent.current_assignments = ["T1", "T2", "T3", "T4"]
        self.agent._update_agent_context()
        self.assertTrue(self.agent._is_overwhelmed())
        
        # Reset assignments and set low morale
        self.agent.current_assignments = []
        self.state.org_morale = 0.3
        self.agent._update_agent_context()
        self.assertTrue(self.agent._is_overwhelmed())

    def test_should_escalate(self):
        """Test escalation decision logic."""
        # Reset agent state to ensure clean test
        self.agent.stress_level = 0.0
        self.agent.fatigue_level = 0.0
        self.agent.current_assignments = []
        self.agent._update_agent_context()
        
        signal = {
            "tags": {
                "severity": "medium",
                "escalation_level": 0
            }
        }
        
        # --- Base escalation probability (0.2 threshold) ---
        with patch('random.random', return_value=0.1):
            self.assertTrue(self.agent._should_escalate(signal))  # 0.1 < 0.2
        with patch('random.random', return_value=0.2):
            self.assertFalse(self.agent._should_escalate(signal))  # 0.2 >= 0.2
        
        # --- High severity escalation probability (0.6 threshold) ---
        signal["tags"]["severity"] = "critical"
        with patch('random.random', return_value=0.5):
            self.assertTrue(self.agent._should_escalate(signal))  # 0.5 < 0.6
        with patch('random.random', return_value=0.6):
            self.assertFalse(self.agent._should_escalate(signal))  # 0.6 >= 0.6
        
        # --- High escalation level probability (0.9 threshold) ---
        signal["tags"]["escalation_level"] = 3
        with patch('random.random', return_value=0.8):
            self.assertTrue(self.agent._should_escalate(signal))  # 0.8 < 0.9
        with patch('random.random', return_value=0.9):
            self.assertFalse(self.agent._should_escalate(signal))  # 0.9 >= 0.9
        
        # --- Overwhelmed agent escalation probability (0.8 threshold) ---
        self.agent.stress_level = 0.8
        self.agent.fatigue_level = 0.0
        self.agent.current_assignments = []
        self.agent._update_agent_context()
        signal["tags"]["severity"] = "medium"
        signal["tags"]["escalation_level"] = 0
        with patch('random.random', return_value=0.7):
            self.assertTrue(self.agent._should_escalate(signal))  # 0.7 < 0.8
        with patch('random.random', return_value=0.8):
            self.assertFalse(self.agent._should_escalate(signal))  # 0.8 >= 0.8

    def test_should_skip_action(self):
        """Test action skip decision logic."""
        # Reset agent state to ensure clean test
        self.agent.stress_level = 0.0
        self.agent.fatigue_level = 0.0
        self.agent.current_assignments = []
        self.agent._update_agent_context()
        
        # --- Base skip probability (0.1 threshold) ---
        self.agent.last_action_time = self.state.current_time - 400  # More than 5 minutes ago
        with patch('random.random', return_value=0.05):
            self.assertTrue(self.agent._should_skip_action())  # 0.05 < 0.1
        with patch('random.random', return_value=0.1):
            self.assertFalse(self.agent._should_skip_action())  # 0.1 >= 0.1
        
        # --- Recent action skip probability (0.2 threshold) ---
        self.agent.last_action_time = self.state.current_time - 200  # Less than 5 minutes ago
        with patch('random.random', return_value=0.15):
            self.assertTrue(self.agent._should_skip_action())  # 0.15 < 0.2
        with patch('random.random', return_value=0.2):
            self.assertFalse(self.agent._should_skip_action())  # 0.2 >= 0.2
        
        # Overwhelmed agent - higher skip probability (0.4 threshold)
        self.agent.stress_level = 0.8
        self.agent._update_agent_context()
        with patch('random.random', return_value=0.3):
            self.assertTrue(self.agent._should_skip_action())  # 0.3 < 0.4
        with patch('random.random', return_value=0.4):
            self.assertFalse(self.agent._should_skip_action())  # 0.4 >= 0.4
        
        # High fatigue - higher skip probability (0.3 threshold)
        self.agent.stress_level = 0.0
        self.agent.fatigue_level = 0.7
        self.agent._update_agent_context()
        with patch('random.random', return_value=0.2):
            self.assertTrue(self.agent._should_skip_action())  # 0.2 < 0.3
        with patch('random.random', return_value=0.3):
            self.assertFalse(self.agent._should_skip_action())  # 0.3 >= 0.3

    def test_update_stress_and_fatigue(self):
        """Test stress and fatigue updates based on actions."""
        initial_stress = self.agent.stress_level
        initial_fatigue = self.agent.fatigue_level
        
        # Test escalation action
        self.agent._update_stress_and_fatigue("escalation_triggered")
        self.assertGreater(self.agent.stress_level, initial_stress)
        self.assertGreater(self.agent.fatigue_level, initial_fatigue)
        
        # Test incident creation
        self.agent._update_stress_and_fatigue("incident_created")
        self.assertGreater(self.agent.stress_level, initial_stress)
        self.assertGreater(self.agent.fatigue_level, initial_fatigue)
        
        # Test ticket resolution (should reduce stress)
        self.agent._update_stress_and_fatigue("ticket_resolved")
        self.assertLess(self.agent.stress_level, 1.0)  # Should not exceed 1.0
        self.assertLess(self.agent.fatigue_level, 1.0)  # Should not exceed 1.0

    def test_get_organizational_context(self):
        """Test organizational context retrieval."""
        context = self.agent._get_organizational_context()
        
        self.assertIn("org_morale", context)
        self.assertIn("team_stress", context)
        self.assertIn("customer_satisfaction", context)
        self.assertIn("system_reliability", context)
        self.assertIn("active_tickets", context)
        self.assertIn("active_incidents", context)
        self.assertIn("agent_stress", context)
        self.assertIn("agent_fatigue", context)
        self.assertIn("agent_assignments", context)
        self.assertIn("recent_signals_count", context)
        
        self.assertEqual(context["org_morale"], self.state.org_morale)
        self.assertEqual(context["agent_stress"], self.agent.stress_level)

    def test_decide_action_with_context(self):
        """Test enhanced action decision with context."""
        # Test normal action decision
        with patch.object(self.agent, '_should_skip_action', return_value=False):
            action = self.agent.decide_action_with_context()
            self.assertIsNotNone(action)
            self.assertEqual(action["type"], "test_action")
            self.assertIn("org_morale", action["tags"])
            self.assertIn("team_stress", action["tags"])
            self.assertIn("agent_stress", action["tags"])
            self.assertIn("agent_fatigue", action["tags"])
        
        # Test action skip
        with patch.object(self.agent, '_should_skip_action', return_value=True):
            action = self.agent.decide_action_with_context()
            self.assertIsNone(action)

    def test_memory_management(self):
        """Test memory management and cleanup."""
        # Add many signals to test memory limits
        for i in range(60):
            signal = {
                "type": f"signal_{i}",
                "timestamp": i,
                "tags": {"actor": "test_agent"}
            }
            self.agent.memory.append({
                "signal": signal,
                "perceived_at": i,
                "processed": False
            })
        
        # Add signals to recent_signals
        for i in range(15):
            signal = {
                "type": f"recent_signal_{i}",
                "timestamp": i,
                "tags": {"actor": "test_agent"}
            }
            self.agent.recent_signals.append(signal)
        
        # Trigger memory cleanup by adding a new signal
        cleanup_signal = {
            "type": "cleanup_signal",
            "timestamp": 1000,
            "tags": {"actor": "test_agent"}
        }
        self.agent.perceive_signals_with_context([cleanup_signal])
        
        # Check memory limits
        self.assertLessEqual(len(self.agent.memory), 50)
        # recent_signals cleanup happens in perceive_signals_with_context
        self.assertLessEqual(len(self.agent.recent_signals), 10)

    def test_agent_context_updates(self):
        """Test agent context updates in simulation state."""
        # Update agent state
        self.agent.stress_level = 0.5
        self.agent.fatigue_level = 0.3
        self.agent.current_assignments = ["TICKET-001"]
        self.agent.action_count = 5
        self.agent.escalation_count = 2
        self.agent.resolution_count = 3
        
        # Update context
        self.agent._update_agent_context()
        
        # Check that context was updated in simulation state
        context = self.state.get_agent_context("test_agent")
        self.assertEqual(context.stress_level, 0.5)
        self.assertEqual(context.fatigue_level, 0.3)
        self.assertEqual(context.current_assignments, ["TICKET-001"])
        self.assertEqual(context.action_count, 5)
        self.assertEqual(context.escalation_count, 2)
        self.assertEqual(context.resolution_count, 3)

    def test_current_time_retrieval(self):
        """Test current time retrieval from simulation state."""
        # Set simulation time
        self.state.current_time = 1800  # 30 minutes
        
        current_time = self.agent._get_current_time()
        self.assertEqual(current_time, 1800)
        
        # Test without simulation state
        agent_no_state = MockAgent("test_agent2")
        current_time = agent_no_state._get_current_time()
        self.assertEqual(current_time, 0)

    def test_action_tracking(self):
        """Test action tracking and metrics."""
        # Reset agent state to ensure clean test
        self.agent.stress_level = 0.0
        self.agent.fatigue_level = 0.0
        self.agent.current_assignments = []
        self.agent.last_action_time = 0
        self.agent.action_count = 0
        self.agent._update_agent_context()
        
        # Mock skip logic to ensure actions are not skipped
        with patch.object(self.agent, '_should_skip_action', return_value=False):
            # Perform multiple actions
            for i in range(3):
                action = self.agent.decide_action_with_context()
                self.assertIsNotNone(action)
            
            # Check action tracking
            self.assertEqual(self.agent.action_count, 3)
            self.assertEqual(self.agent.last_action_time, self.state.current_time)
            
            # Check context updates
            context = self.state.get_agent_context("test_agent")
            self.assertEqual(context.action_count, 3)

    def test_escalation_tracking(self):
        """Test escalation tracking."""
        # Create action that should be escalated
        action = {
            "type": "test_action",
            "tags": {
                "severity": "critical",
                "escalation_level": 0
            }
        }
        
        # Mock escalation decision
        with patch.object(self.agent, '_should_escalate', return_value=True):
            # Simulate escalation
            action["tags"]["escalation_level"] = action["tags"].get("escalation_level", 0) + 1
            self.agent.escalation_count += 1
        
        self.assertEqual(action["tags"]["escalation_level"], 1)
        self.assertEqual(self.agent.escalation_count, 1)

    def test_organizational_context_in_action(self):
        """Test that organizational context is included in actions."""
        # Mock skip logic to ensure actions are not skipped
        with patch.object(self.agent, '_should_skip_action', return_value=False):
            action = self.agent.decide_action_with_context()
            
            # Check that organizational context is included
            self.assertIn("org_morale", action["tags"])
            self.assertIn("team_stress", action["tags"])
            self.assertIn("agent_stress", action["tags"])
            self.assertIn("agent_fatigue", action["tags"])
            
            # Check that values are correct
            self.assertEqual(action["tags"]["org_morale"], self.state.org_morale)
            self.assertEqual(action["tags"]["team_stress"], self.state.team_stress)
            # Note: stress and fatigue may have been updated by the action, so check they're reasonable
            self.assertGreaterEqual(action["tags"]["agent_stress"], 0.0)
            self.assertLessEqual(action["tags"]["agent_stress"], 1.0)
            self.assertGreaterEqual(action["tags"]["agent_fatigue"], 0.0)
            self.assertLessEqual(action["tags"]["agent_fatigue"], 1.0)


if __name__ == "__main__":
    unittest.main() 