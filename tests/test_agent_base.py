import unittest
from unittest.mock import Mock, patch
import sys
import os

# Add the parent directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent_base import Agent


class TestAgent(Agent):
    """Concrete test agent for testing the base class."""
    
    def perceive_signals(self, signals):
        """Test implementation of perceive_signals."""
        self.perceived_signals = signals or []
    
    def decide_action(self):
        """Test implementation of decide_action."""
        return {"type": "test_action", "agent_id": self.agent_id}


class TestAgentBase(unittest.TestCase):
    """Test cases for the Agent base class."""

    def setUp(self):
        """Set up test fixtures."""
        self.agent = TestAgent("TestAgent_1")

    def test_agent_initialization(self):
        """Test that agent initializes correctly."""
        self.assertEqual(self.agent.agent_id, "TestAgent_1")
        self.agent.perceive_signals([])
        self.assertEqual(self.agent.perceived_signals, [])
        self.assertIsNotNone(self.agent.agent_id)

    def test_perceive_signals(self):
        """Test that agent can perceive signals."""
        test_signals = [
            {"type": "test_signal", "timestamp": 100},
            {"type": "another_signal", "timestamp": 200}
        ]
        
        self.agent.perceive_signals(test_signals)
        self.assertEqual(self.agent.perceived_signals, test_signals)

    def test_decide_action_concrete(self):
        """Test that concrete agent can decide actions."""
        action = self.agent.decide_action()
        self.assertIsInstance(action, dict)
        self.assertEqual(action["type"], "test_action")
        self.assertEqual(action["agent_id"], "TestAgent_1")

    def test_agent_id_uniqueness(self):
        """Test that different agents have different IDs."""
        agent1 = TestAgent("Agent1")
        agent2 = TestAgent("Agent2")
        
        self.assertNotEqual(agent1.agent_id, agent2.agent_id)

    def test_perceive_empty_signals(self):
        """Test that agent handles empty signal list."""
        self.agent.perceive_signals([])
        self.assertEqual(self.agent.perceived_signals, [])

    def test_perceive_none_signals(self):
        """Test that agent handles None signals gracefully."""
        self.agent.perceive_signals(None)
        self.assertEqual(self.agent.perceived_signals, [])


if __name__ == '__main__':
    unittest.main() 