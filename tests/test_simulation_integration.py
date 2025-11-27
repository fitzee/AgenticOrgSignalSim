import unittest
import sys
import os
import json
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from run_simulation import main as run_simulation_main
from org_structure_generator import OrgStructureGenerator
from company_profile_generator import CompanyProfileGenerator
from llm_integration import LLMIntegration

class TestSimulationIntegration(unittest.TestCase):
    """Integration test for the simulation pipeline with mock LLM."""

    def setUp(self):
        # Remove output file if it exists
        self.output_file = 'simulation_output.jsonl'
        if os.path.exists(self.output_file):
            os.remove(self.output_file)

        # Patch sys.argv for the simulation
        self._orig_argv = sys.argv.copy()
        sys.argv = [
            'run_simulation.py',
            '--ticks', '2',
            '--chaos', '5',
            '--org', '1',
        ]
        # Set env var to use mock config
        os.environ["AGENTIC_LLM_CONFIG"] = "tests/test_config.json"

    def tearDown(self):
        # Restore sys.argv
        sys.argv = self._orig_argv
        # Clean up output file - check for any company-named output files
        if os.path.exists(self.output_file):
            os.remove(self.output_file)
        # Also clean up any company-named output files that might have been created
        for filename in os.listdir('.'):
            if filename.endswith('_run1_output.jsonl'):
                os.remove(filename)
        # Remove env var
        if "AGENTIC_LLM_CONFIG" in os.environ:
            del os.environ["AGENTIC_LLM_CONFIG"]

    def test_simulation_pipeline_with_mock_llm(self):
        # Run the simulation (should use mock LLM by default in test config)
        try:
            run_simulation_main()
        except SystemExit:
            # run_simulation.py may call sys.exit; ignore it for test
            pass

        # Check that some output file exists (either the old name or new company-named file)
        output_files = []
        for filename in os.listdir('.'):
            if filename.endswith('_run1_output.jsonl') or filename == 'simulation_output.jsonl':
                output_files.append(filename)
        
        self.assertGreater(len(output_files), 0, "No output file was created.")
        
        # Use the first output file found
        output_file = output_files[0]

        # Check output file is not empty
        with open(output_file, 'r') as f:
            lines = f.readlines()
        self.assertGreater(len(lines), 0, "Output file is empty.")

        # Check that all lines are valid JSON
        for line in lines:
            try:
                obj = json.loads(line)
            except Exception as e:
                self.fail(f"Invalid JSON in output: {e}\nLine: {line}")

        # Check that at least one agent-generated signal exists
        agent_signals = [json.loads(line) for line in lines if 'actor' in line]
        self.assertGreater(len(agent_signals), 0, "No agent-generated signals found.")

        # Optionally, check agent count matches org structure (if available in output)
        # This could be extended to parse the org structure from the simulation printout or output

if __name__ == '__main__':
    unittest.main() 