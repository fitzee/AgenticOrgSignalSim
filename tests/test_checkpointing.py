import unittest
import os
import tempfile
import shutil
from unittest.mock import patch
from checkpointing import (
    save_checkpoint, load_checkpoint, describe_checkpoint, 
    sanitize_company_name, get_checkpoint_path, find_latest_checkpoint,
    get_next_run_number, list_checkpoints, ensure_checkpoint_dir
)

class MockAgent:
    def __init__(self):
        self.llm_integration = 'mock'

class MockSimEngine:
    def __init__(self, tick=3, chaos=5, agents=2, signals=10, company_name="Test Company"):
        self.current_tick = tick
        self.max_ticks = 10
        self.chaos_level = chaos
        self.agents = [MockAgent() for _ in range(agents)]
        self.signals = [{} for _ in range(signals)]
        class State:
            org_morale = 0.7
            team_stress = 0.3
            customer_satisfaction = 0.8
            system_reliability = 0.95
        self.state = State()
        
        # Mock company profile generator
        class CompanyProfileGenerator:
            def __init__(self, name):
                self.company_profile = {'company_name': name}
        self.company_profile_generator = CompanyProfileGenerator(company_name)

class TestCheckpointing(unittest.TestCase):
    def setUp(self):
        # Create a temporary directory for testing
        self.test_dir = tempfile.mkdtemp()
        self.original_checkpoint_dir = None
        
    def tearDown(self):
        # Restore original checkpoint directory and clean up
        if self.original_checkpoint_dir:
            with patch('checkpointing.CHECKPOINT_DIR', self.original_checkpoint_dir):
                pass
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_sanitize_company_name(self):
        """Test company name sanitization."""
        self.assertEqual(sanitize_company_name("Test Company"), "Test_Company")
        self.assertEqual(sanitize_company_name("Neural Nexus Solutions"), "Neural_Nexus_Solutions")
        self.assertEqual(sanitize_company_name("Company & Co."), "Company_Co")
        self.assertEqual(sanitize_company_name("Test-Company"), "Test-Company")
        self.assertEqual(sanitize_company_name("  Test  Company  "), "Test_Company")

    def test_get_checkpoint_path(self):
        """Test checkpoint path generation."""
        with patch('checkpointing.CHECKPOINT_DIR', self.test_dir):
            path = get_checkpoint_path("test_sim", 1, 5)
            self.assertEqual(path, os.path.join(self.test_dir, "test_sim_1-5.dill"))
            
            path = get_checkpoint_path("test_sim", 2)
            self.assertEqual(path, os.path.join(self.test_dir, "test_sim_2-final.dill"))

    def test_save_and_load_checkpoint(self):
        """Test save and load checkpoint with new naming convention."""
        with patch('checkpointing.CHECKPOINT_DIR', self.test_dir):
            sim = MockSimEngine(tick=5, chaos=7, agents=3, signals=12)
            checkpoint_path = save_checkpoint(sim, "test_sim", 1, 5)
            
            # Test that file was created
            self.assertTrue(os.path.exists(checkpoint_path))
            
            # Test loading
            loaded_sim, run_number = load_checkpoint("test_sim")
            self.assertEqual(loaded_sim.current_tick, 5)
            self.assertEqual(loaded_sim.chaos_level, 7)
            self.assertEqual(len(loaded_sim.agents), 3)
            self.assertEqual(len(loaded_sim.signals), 12)
            self.assertEqual(run_number, 1)

    def test_find_latest_checkpoint(self):
        """Test finding the latest checkpoint for a name."""
        with patch('checkpointing.CHECKPOINT_DIR', self.test_dir):
            # Create multiple checkpoints
            sim1 = MockSimEngine(tick=3, chaos=5)
            sim2 = MockSimEngine(tick=7, chaos=6)
            
            save_checkpoint(sim1, "test_sim", 1, 3)
            save_checkpoint(sim2, "test_sim", 2, 7)
            
            # Should find the latest (run 2)
            result = find_latest_checkpoint("test_sim")
            self.assertIsNotNone(result)
            path, run_number = result
            self.assertEqual(run_number, 2)
            self.assertTrue("test_sim_2-7.dill" in path)

    def test_get_next_run_number(self):
        """Test getting the next run number."""
        with patch('checkpointing.CHECKPOINT_DIR', self.test_dir):
            # No existing checkpoints
            self.assertEqual(get_next_run_number("new_sim"), 1)
            
            # Create some checkpoints
            sim = MockSimEngine()
            save_checkpoint(sim, "test_sim", 1, 5)
            save_checkpoint(sim, "test_sim", 3, 10)
            
            # Should return 4 (next after 3)
            self.assertEqual(get_next_run_number("test_sim"), 4)

    def test_describe_checkpoint(self):
        """Test checkpoint description."""
        with patch('checkpointing.CHECKPOINT_DIR', self.test_dir):
            sim = MockSimEngine(tick=2, chaos=4, agents=1, signals=5)
            save_checkpoint(sim, "test_sim", 1, 2)
            
            summary = describe_checkpoint("test_sim")
            self.assertEqual(summary['checkpoint_name'], "test_sim")
            self.assertEqual(summary['run_number'], 1)
            self.assertEqual(summary['current_tick'], 2)
            self.assertEqual(summary['chaos_level'], 4)
            self.assertEqual(summary['agent_count'], 1)
            self.assertEqual(summary['signal_count'], 5)

    def test_list_checkpoints(self):
        """Test listing all checkpoints."""
        with patch('checkpointing.CHECKPOINT_DIR', self.test_dir):
            sim = MockSimEngine()
            
            # Create multiple checkpoints
            save_checkpoint(sim, "sim1", 1, 5)
            save_checkpoint(sim, "sim1", 2, 10)
            save_checkpoint(sim, "sim2", 1, 3)
            
            checkpoints = list_checkpoints()
            self.assertEqual(len(checkpoints), 3)
            
            # Check that they're sorted correctly
            names = [cp['name'] for cp in checkpoints]
            self.assertEqual(names, ['sim1', 'sim1', 'sim2'])

    def test_missing_checkpoint(self):
        """Test error handling for missing checkpoints."""
        with patch('checkpointing.CHECKPOINT_DIR', self.test_dir):
            with self.assertRaises(FileNotFoundError):
                load_checkpoint("nonexistent")
            
            with self.assertRaises(FileNotFoundError):
                describe_checkpoint("nonexistent")

    def test_company_name_sanitization_in_save(self):
        """Test that company names are sanitized when saving."""
        with patch('checkpointing.CHECKPOINT_DIR', self.test_dir):
            sim = MockSimEngine(company_name="Test Company Inc.")
            checkpoint_path = save_checkpoint(sim, "default", 1, 5)
            
            # Should use sanitized company name
            self.assertTrue("Test_Company_Inc_" in checkpoint_path)

if __name__ == '__main__':
    unittest.main() 