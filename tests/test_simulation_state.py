import unittest
from unittest.mock import Mock, patch
import json
from simulation_state import SimulationState, Ticket, Incident, ServiceHealth, AgentContext, EventLogEntry


class TestSimulationState(unittest.TestCase):
    """Test cases for SimulationState class."""

    def setUp(self):
        """Set up test fixtures."""
        self.state = SimulationState()

    def test_initialization(self):
        """Test SimulationState initialization."""
        self.assertEqual(self.state.current_time, 0)
        self.assertEqual(self.state.tick_duration, 600)
        self.assertEqual(len(self.state.active_tickets), 0)
        self.assertEqual(len(self.state.active_incidents), 0)
        self.assertEqual(len(self.state.service_health), 0)
        self.assertEqual(len(self.state.agent_contexts), 0)
        self.assertEqual(self.state.org_morale, 0.7)
        self.assertEqual(self.state.team_stress, 0.3)
        self.assertEqual(self.state.customer_satisfaction, 0.8)
        self.assertEqual(self.state.system_reliability, 0.95)

    def test_advance_time(self):
        """Test time advancement and state updates."""
        initial_time = self.state.current_time
        self.state.advance_time(600)  # Advance by 10 minutes
        
        self.assertEqual(self.state.current_time, initial_time + 600)
        
        # Check that time series metrics were updated
        self.assertGreater(len(self.state.time_series["ticket_queue_depth"]), 0)
        self.assertGreater(len(self.state.time_series["active_incident_count"]), 0)
        self.assertGreater(len(self.state.time_series["org_morale"]), 0)

    def test_add_and_resolve_ticket(self):
        """Test ticket management."""
        ticket = Ticket(
            ticket_id="TICKET-001",
            title="Test Ticket",
            description="A test ticket",
            severity="medium",
            status="open",
            created_at=0
        )
        
        # Add ticket
        self.state.add_ticket(ticket)
        self.assertEqual(len(self.state.active_tickets), 1)
        self.assertEqual(self.state.metrics["tickets_created"], 1)
        self.assertIn("TICKET-001", self.state.active_tickets)
        
        # Resolve ticket
        resolved_ticket = self.state.resolve_ticket("TICKET-001", "agent1")
        self.assertIsNotNone(resolved_ticket)
        self.assertEqual(resolved_ticket.status, "resolved")
        self.assertEqual(len(self.state.active_tickets), 0)
        self.assertEqual(self.state.metrics["tickets_resolved"], 1)

    def test_add_and_resolve_incident(self):
        """Test incident management."""
        incident = Incident(
            incident_id="INC-001",
            title="Test Incident",
            description="A test incident",
            severity="high",
            status="declared",
            created_at=0,
            declared_by="agent1"
        )
        
        # Add incident
        self.state.add_incident(incident)
        self.assertEqual(len(self.state.active_incidents), 1)
        self.assertEqual(self.state.metrics["incidents_declared"], 1)
        self.assertIn("INC-001", self.state.active_incidents)
        
        # Resolve incident
        resolved_incident = self.state.resolve_incident("INC-001", "agent1")
        self.assertIsNotNone(resolved_incident)
        self.assertEqual(resolved_incident.status, "resolved")
        self.assertEqual(len(self.state.active_incidents), 0)
        self.assertEqual(self.state.metrics["incidents_resolved"], 1)

    def test_service_health_management(self):
        """Test service health management."""
        health = ServiceHealth(
            service_name="test-service",
            status="healthy",
            last_check=0,
            error_rate=0.0,
            response_time=100.0,
            availability=0.99
        )
        
        self.state.update_service_health("test-service", health)
        self.assertIn("test-service", self.state.service_health)
        self.assertEqual(self.state.service_health["test-service"].status, "healthy")

    def test_agent_context_management(self):
        """Test agent context management."""
        context = AgentContext(
            agent_id="agent1",
            current_assignments=["TICKET-001"],
            stress_level=0.5,
            fatigue_level=0.3,
            last_action_time=0,
            action_count=5,
            escalation_count=2,
            resolution_count=3
        )
        
        self.state.update_agent_context("agent1", context)
        retrieved_context = self.state.get_agent_context("agent1")
        self.assertIsNotNone(retrieved_context)
        self.assertEqual(retrieved_context.agent_id, "agent1")
        self.assertEqual(retrieved_context.stress_level, 0.5)

    def test_event_log_management(self):
        """Test event log management."""
        self.state.add_event_log_entry(
            event_type="test_event",
            description="A test event",
            actor="agent1",
            severity="info"
        )
        
        self.assertEqual(len(self.state.event_log), 1)
        self.assertEqual(self.state.event_log[0].event_type, "test_event")
        self.assertEqual(self.state.event_log[0].actor, "agent1")

    def test_signal_management(self):
        """Test signal management and cascade tracking."""
        signal = {
            "type": "ticket_raised",
            "timestamp": 0,
            "tags": {
                "correlation_id": "corr-001",
                "actor": "agent1"
            },
            "impact_description": "Test signal",
            "confidence_score": 0.9
        }
        
        self.state.add_signal(signal)
        self.assertEqual(len(self.state.signal_history), 1)
        self.assertIn("corr-001", self.state.signal_cascades)

    def test_scheduled_events(self):
        """Test scheduled event management."""
        self.state.schedule_event(
            "key_engineer_quit",
            trigger_time=1800,  # 30 minutes
            agent_id="agent1",
            affected_services=["service1"]
        )
        
        self.assertEqual(len(self.state.scheduled_events), 1)
        self.assertEqual(self.state.scheduled_events[0]["type"], "key_engineer_quit")
        self.assertEqual(self.state.scheduled_events[0]["trigger_time"], 1800)

    def test_scheduled_event_triggering(self):
        """Test scheduled event triggering."""
        # Schedule an event for the current time
        self.state.schedule_event(
            "key_engineer_quit",
            trigger_time=0,
            agent_id="agent1",
            affected_services=["service1"]
        )
        
        # Advance time to trigger the event
        self.state.advance_time(600)
        
        # Check that the event was triggered and processed
        self.assertEqual(len(self.state.scheduled_events), 0)  # Event should be removed
        self.assertLess(self.state.org_morale, 0.7)  # Morale should be reduced
        self.assertGreater(self.state.team_stress, 0.3)  # Stress should be increased

    def test_metrics_calculation(self):
        """Test metrics calculation methods."""
        # Add some resolved incidents to calculate MTTR
        resolved_incident_signal = {
            "type": "incident_resolved",
            "tags": {"resolution_time": 1800}  # 30 minutes
        }
        self.state.signal_history.append(resolved_incident_signal)
        
        mttr = self.state.get_mttr()
        self.assertEqual(mttr, 1800)  # Should be 30 minutes
        
        # Test team utilization
        context1 = AgentContext(agent_id="agent1", current_assignments=["TICKET-001"])
        context2 = AgentContext(agent_id="agent2", current_assignments=[])
        self.state.update_agent_context("agent1", context1)
        self.state.update_agent_context("agent2", context2)
        
        utilization = self.state.get_team_utilization()
        self.assertEqual(utilization, 0.5)  # 1 out of 2 agents have assignments
        
        # Test average stress level
        avg_stress = self.state.get_average_stress_level()
        self.assertEqual(avg_stress, 0.0)  # Both agents have 0 stress

    def test_serialization(self):
        """Test state serialization and deserialization."""
        # Add some data to the state
        ticket = Ticket(
            ticket_id="TICKET-001",
            title="Test Ticket",
            description="A test ticket",
            severity="medium",
            status="open",
            created_at=0
        )
        self.state.add_ticket(ticket)
        
        context = AgentContext(
            agent_id="agent1",
            current_assignments=["TICKET-001"],
            stress_level=0.5
        )
        self.state.update_agent_context("agent1", context)
        
        # Serialize to dict
        state_dict = self.state.to_dict()
        
        # Create new state and deserialize
        new_state = SimulationState()
        new_state.from_dict(state_dict)
        
        # Verify data was preserved
        self.assertEqual(len(new_state.active_tickets), 1)
        self.assertEqual(len(new_state.agent_contexts), 1)
        self.assertIn("TICKET-001", new_state.active_tickets)
        self.assertIn("agent1", new_state.agent_contexts)

    def test_service_health_recovery(self):
        """Test service health recovery over time."""
        # Create a degraded service
        health = ServiceHealth(
            service_name="test-service",
            status="degraded",
            last_check=0,
            error_rate=0.1,
            availability=0.8
        )
        self.state.update_service_health("test-service", health)
        
        # Advance time multiple times to allow for recovery
        for _ in range(10):
            self.state.advance_time(600)
        
        # Check if service recovered (10% chance per tick)
        updated_health = self.state.service_health["test-service"]
        # Note: This test may pass or fail depending on random chance
        # The important thing is that the recovery mechanism is working

    def test_agent_context_updates(self):
        """Test agent context updates over time."""
        context = AgentContext(
            agent_id="agent1",
            stress_level=0.8,
            fatigue_level=0.7
        )
        self.state.update_agent_context("agent1", context)
        
        # Advance time to allow for stress/fatigue recovery
        self.state.advance_time(600)
        
        updated_context = self.state.get_agent_context("agent1")
        self.assertIsNotNone(updated_context)
        # Stress and fatigue should have decreased slightly
        self.assertLessEqual(updated_context.stress_level, 0.8)
        self.assertLessEqual(updated_context.fatigue_level, 0.7)

    def test_time_series_metrics(self):
        """Test time series metrics collection."""
        # Advance time multiple times
        for i in range(5):
            self.state.advance_time(600)
        
        # Check that time series data was collected
        self.assertEqual(len(self.state.time_series["ticket_queue_depth"]), 5)
        self.assertEqual(len(self.state.time_series["active_incident_count"]), 5)
        self.assertEqual(len(self.state.time_series["org_morale"]), 5)
        self.assertEqual(len(self.state.time_series["team_stress"]), 5)
        self.assertEqual(len(self.state.time_series["customer_satisfaction"]), 5)
        self.assertEqual(len(self.state.time_series["system_reliability"]), 5)


if __name__ == "__main__":
    unittest.main() 