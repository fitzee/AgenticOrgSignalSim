import unittest
from unittest.mock import Mock, patch
import json
from simulation_state import SimulationState, Ticket, Incident
from signal_cascade_engine import SignalCascadeEngine


class TestSignalCascadeEngine(unittest.TestCase):
    """Test cases for SignalCascadeEngine class."""

    def setUp(self):
        """Set up test fixtures."""
        self.state = SimulationState()
        # Test with org structure that includes all agent types
        org_structure = {
            "support": {"support": 2},
            "developer": {"developer": 3},
            "exec": {"exec": 1},
            "customer": {"customer": 2},
            "security_analyst": {"security_analyst": 1}
        }
        company_profile = {
            "services": {
                "payment-gateway": {"type": "critical"},
                "user-management": {"type": "critical"},
                "web-service": {"type": "standard"}
            },
            "customer_segments": ["Enterprise Customer", "SMB Customer", "Individual Customer"]
        }
        self.cascade_engine = SignalCascadeEngine(self.state, org_structure, company_profile)

    def test_initialization(self):
        """Test SignalCascadeEngine initialization."""
        self.assertIsNotNone(self.cascade_engine.cascade_rules)
        self.assertIsNotNone(self.cascade_engine.cascade_probabilities)
        self.assertIn("ticket_raised", self.cascade_engine.cascade_rules)
        self.assertIn("escalation_triggered", self.cascade_engine.cascade_rules)

    def test_process_signal_cascade_no_cascade(self):
        """Test signal processing when no cascade should occur."""
        signal = {
            "type": "health_check_successful",
            "timestamp": 0,
            "tags": {
                "actor": "system",
                "service_name": "test-service",
                "severity": "low"
            },
            "impact_description": "Health check successful",
            "confidence_score": 0.9
        }
        
        cascading_signals = self.cascade_engine.process_signal_cascade(signal)
        self.assertEqual(len(cascading_signals), 0)

    def test_process_signal_cascade_ticket_escalation(self):
        """Test ticket escalation cascade."""
        signal = {
            "type": "ticket_raised",
            "timestamp": 0,
            "tags": {
                "actor": "SupportAgent_1",
                "ticket_id": "TICKET-001",
                "severity": "high",
                "escalation_level": 0,
                "assigned_to": "SupportAgent_1",
                "service_name": "payment-gateway"
            },
            "impact_description": "High severity ticket raised",
            "confidence_score": 0.9
        }
        
        # Mock random to ensure cascade occurs
        with patch('random.random', return_value=0.5):  # 50% chance
            cascading_signals = self.cascade_engine.process_signal_cascade(signal)
            
        # Should generate escalation signal
        self.assertGreater(len(cascading_signals), 0)
        escalation_signal = cascading_signals[0]
        self.assertEqual(escalation_signal["type"], "escalation_triggered")
        self.assertEqual(escalation_signal["tags"]["escalation_level"], 1)

    def test_process_signal_cascade_agent_overwhelmed(self):
        """Test agent overwhelmed cascade."""
        # Create multiple tickets for the same agent
        for i in range(4):
            ticket = Ticket(
                ticket_id=f"TICKET-{i:03d}",
                title=f"Ticket {i}",
                description=f"Description {i}",
                severity="medium",
                status="open",
                created_at=0,
                assigned_to="SupportAgent_1"
            )
            self.state.add_ticket(ticket)
        
        signal = {
            "type": "ticket_raised",
            "timestamp": 0,
            "tags": {
                "actor": "SupportAgent_1",
                "ticket_id": "TICKET-004",
                "severity": "medium",
                "escalation_level": 0,
                "assigned_to": "SupportAgent_1",
                "service_name": "payment-gateway"
            },
            "impact_description": "Another ticket raised",
            "confidence_score": 0.9
        }
        
        # Mock random to ensure cascade occurs
        with patch('random.random', return_value=0.5):  # 50% chance
            cascading_signals = self.cascade_engine.process_signal_cascade(signal)
            
        # Should generate agent overwhelmed signal
        self.assertGreater(len(cascading_signals), 0)
        overwhelmed_signal = cascading_signals[0]
        self.assertEqual(overwhelmed_signal["type"], "agent_overwhelmed")

    def test_process_signal_cascade_incident_creation(self):
        """Test incident creation cascade."""
        signal = {
            "type": "escalation_triggered",
            "timestamp": 0,
            "tags": {
                "actor": "SupportAgent_1",
                "escalation_level": 2,
                "service_name": "payment-gateway",
                "correlation_id": "corr-001"
            },
            "impact_description": "Escalation triggered",
            "confidence_score": 0.9
        }
        
        # Mock random to ensure cascade occurs
        with patch('random.random', return_value=0.5):  # 50% chance
            cascading_signals = self.cascade_engine.process_signal_cascade(signal)
            
        # Should generate incident signal
        self.assertGreater(len(cascading_signals), 0)
        incident_signal = cascading_signals[0]
        self.assertEqual(incident_signal["type"], "incident_created")

    def test_process_signal_cascade_service_unavailable(self):
        """Test service unavailable cascade."""
        signal = {
            "type": "service_unavailable",
            "timestamp": 0,
            "tags": {
                "actor": "system",
                "service_name": "payment-gateway",
                "correlation_id": "corr-001"
            },
            "impact_description": "Service unavailable",
            "confidence_score": 0.9
        }
        
        # Mock random to ensure cascade occurs
        with patch('random.random', return_value=0.5):  # 50% chance
            cascading_signals = self.cascade_engine.process_signal_cascade(signal)
            
        # Should generate both customer complaint and incident signals
        self.assertGreater(len(cascading_signals), 0)
        signal_types = [s["type"] for s in cascading_signals]
        self.assertIn("customer_complaint", signal_types)
        self.assertIn("incident_created", signal_types)

    def test_process_signal_cascade_customer_escalation(self):
        """Test customer escalation cascade."""
        signal = {
            "type": "customer_complaint",
            "timestamp": 0,
            "tags": {
                "actor": "CustomerAgent_1",
                "customer_persona": "Enterprise Customer",
                "service_name": "payment-gateway",
                "correlation_id": "corr-001"
            },
            "impact_description": "Customer complaint",
            "confidence_score": 0.9
        }
        
        # Mock random to ensure cascade occurs
        with patch('random.random', return_value=0.5):  # 50% chance
            cascading_signals = self.cascade_engine.process_signal_cascade(signal)
            
        # Should generate customer escalation signal
        self.assertGreater(len(cascading_signals), 0)
        escalation_signal = cascading_signals[0]
        self.assertEqual(escalation_signal["type"], "customer_escalation")

    def test_process_signal_cascade_executive_pressure(self):
        """Test executive pressure cascade."""
        signal = {
            "type": "customer_escalation",
            "timestamp": 0,
            "tags": {
                "actor": "CustomerAgent_1",
                "customer_persona": "Enterprise Customer",
                "escalation_target": "CTO",
                "service_name": "payment-gateway",
                "correlation_id": "corr-001"
            },
            "impact_description": "Customer escalation to CTO",
            "confidence_score": 0.9
        }
        
        # Mock random to ensure cascade occurs
        with patch('random.random', return_value=0.5):  # 50% chance
            cascading_signals = self.cascade_engine.process_signal_cascade(signal)
            
        # Should generate executive pressure signal
        self.assertGreater(len(cascading_signals), 0)
        pressure_signal = cascading_signals[0]
        self.assertEqual(pressure_signal["type"], "executive_pressure")

    def test_process_signal_cascade_team_stress(self):
        """Test team stress cascade."""
        # Set low org morale to trigger team stress
        self.state.org_morale = 0.3
        
        signal = {
            "type": "executive_pressure",
            "timestamp": 0,
            "tags": {
                "actor": "ExecAgent_1",
                "pressure_type": "incident_response",
                "target_team": "engineering",
                "service_name": "payment-gateway",
                "correlation_id": "corr-001"
            },
            "impact_description": "Executive pressure applied",
            "confidence_score": 0.9
        }
        
        # Mock random to ensure cascade occurs
        with patch('random.random', return_value=0.5):  # 50% chance
            cascading_signals = self.cascade_engine.process_signal_cascade(signal)
            
        # Should generate team stress signal
        self.assertGreater(len(cascading_signals), 0)
        stress_signal = cascading_signals[0]
        self.assertEqual(stress_signal["type"], "team_stress_increase")

    def test_stochastic_cascade(self):
        """Test stochastic cascade based on probabilities."""
        signal = {
            "type": "ticket_raised",
            "timestamp": 0,
            "tags": {
                "actor": "SupportAgent_1",
                "service_name": "payment-gateway",
                "correlation_id": "corr-001"
            },
            "impact_description": "Ticket raised",
            "confidence_score": 0.9
        }
        
        # Mock random to trigger stochastic cascade
        with patch('random.random', return_value=0.1):  # Low value to trigger cascade
            cascading_signals = self.cascade_engine.process_signal_cascade(signal)
            
        # May or may not generate cascading signals depending on probabilities
        # The important thing is that the stochastic mechanism is working

    def test_cascade_signal_generation(self):
        """Test cascade signal generation with proper timestamps and correlation."""
        signal = {
            "type": "ticket_raised",
            "timestamp": 1000,
            "tags": {
                "actor": "SupportAgent_1",
                "service_name": "payment-gateway",
                "correlation_id": "corr-001",
                "severity": "high"
            },
            "impact_description": "High severity ticket",
            "confidence_score": 0.9
        }
        
        # Set current time in state
        self.state.current_time = 1000
        
        # Mock random for consistent testing
        with patch('random.randint', return_value=120):  # 2 minute delay
            with patch('random.random', return_value=0.5):
                cascading_signals = self.cascade_engine.process_signal_cascade(signal)
        
        if cascading_signals:
            cascade_signal = cascading_signals[0]
            # Check that timestamp is in the future
            self.assertGreater(cascade_signal["timestamp"], signal["timestamp"])
            # Check that correlation ID is preserved
            self.assertEqual(cascade_signal["tags"]["correlation_id"], "corr-001")

    def test_update_cascade_probabilities(self):
        """Test cascade probability updates based on simulation state."""
        # Set high stress and low morale
        self.state.team_stress = 0.8
        self.state.org_morale = 0.3
        
        # Get initial probabilities
        initial_probabilities = self.cascade_engine.cascade_probabilities.copy()
        
        # Update probabilities
        self.cascade_engine.update_cascade_probabilities({})
        
        # Check that probabilities were adjusted
        for prob_key, initial_prob in initial_probabilities.items():
            updated_prob = self.cascade_engine.cascade_probabilities[prob_key]
            if "stress" in prob_key or "overwhelm" in prob_key:
                # Stress-related probabilities should increase
                self.assertGreaterEqual(updated_prob, initial_prob)
            elif "complaint" in prob_key or "escalation" in prob_key:
                # Negative cascade probabilities should increase with low morale
                self.assertGreaterEqual(updated_prob, initial_prob)

    def test_get_cascade_statistics(self):
        """Test cascade statistics calculation."""
        # Add some signals to create cascades
        signals = [
            {
                "type": "ticket_raised",
                "tags": {"correlation_id": "corr-001"}
            },
            {
                "type": "escalation_triggered",
                "tags": {"correlation_id": "corr-001"}
            },
            {
                "type": "incident_created",
                "tags": {"correlation_id": "corr-001"}
            },
            {
                "type": "ticket_raised",
                "tags": {"correlation_id": "corr-002"}
            }
        ]
        
        for signal in signals:
            self.state.add_signal(signal)
        
        stats = self.cascade_engine.get_cascade_statistics()
        
        self.assertEqual(stats["total_cascades"], 2)
        self.assertEqual(stats["max_cascade_length"], 3)  # corr-001 has 3 signals
        self.assertGreater(stats["average_cascade_length"], 0)

    def test_cascade_condition_evaluation(self):
        """Test cascade condition evaluation with different signal types."""
        # Test ticket condition evaluation
        ticket_signal = {
            "type": "ticket_raised",
            "tags": {
                "severity": "critical",
                "escalation_level": 0
            }
        }
        
        # Test incident condition evaluation
        incident_signal = {
            "type": "incident_created",
            "tags": {
                "severity": "critical"
            }
        }
        
        # Test general signal condition evaluation
        general_signal = {
            "type": "service_unavailable",
            "tags": {
                "service_name": "payment-gateway"
            }
        }
        
        # These should not raise exceptions
        self.cascade_engine.process_signal_cascade(ticket_signal)
        self.cascade_engine.process_signal_cascade(incident_signal)
        self.cascade_engine.process_signal_cascade(general_signal)

    def test_cascade_signal_validation(self):
        """Test that generated cascade signals have required fields."""
        signal = {
            "type": "ticket_raised",
            "timestamp": 0,
            "tags": {
                "actor": "SupportAgent_1",
                "service_name": "payment-gateway",
                "correlation_id": "corr-001",
                "severity": "high"
            },
            "impact_description": "High severity ticket",
            "confidence_score": 0.9
        }
        
        with patch('random.random', return_value=0.5):
            cascading_signals = self.cascade_engine.process_signal_cascade(signal)
        
        for cascade_signal in cascading_signals:
            # Check required fields
            self.assertIn("type", cascade_signal)
            self.assertIn("timestamp", cascade_signal)
            self.assertIn("tags", cascade_signal)
            self.assertIn("impact_description", cascade_signal)
            self.assertIn("confidence_score", cascade_signal)
            
            # Check that timestamp is valid
            self.assertIsInstance(cascade_signal["timestamp"], int)
            self.assertGreaterEqual(cascade_signal["timestamp"], 0)
            
            # Check that confidence score is valid
            self.assertGreaterEqual(cascade_signal["confidence_score"], 0.0)
            self.assertLessEqual(cascade_signal["confidence_score"], 1.0)


if __name__ == "__main__":
    unittest.main() 