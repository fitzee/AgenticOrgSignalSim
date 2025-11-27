import dill
import os
import re
from typing import Any, Dict, Optional
from pathlib import Path

# Default checkpoint directory
CHECKPOINT_DIR = os.path.expanduser("~/.simcheckpoints")


def sanitize_company_name(company_name: str) -> str:
    """Sanitize company name for use in filenames (remove spaces, special chars)."""
    # Replace spaces and special characters with underscores
    sanitized = re.sub(r'[^\w\-]', '_', company_name)
    # Remove multiple consecutive underscores
    sanitized = re.sub(r'_+', '_', sanitized)
    # Remove leading/trailing underscores
    sanitized = sanitized.strip('_')
    return sanitized


def ensure_checkpoint_dir():
    """Ensure the checkpoint directory exists."""
    Path(CHECKPOINT_DIR).mkdir(parents=True, exist_ok=True)


def get_checkpoint_path(checkpoint_name: str, run_number: int, tick_number: Optional[int] = None) -> str:
    """Generate checkpoint file path with proper naming convention."""
    ensure_checkpoint_dir()
    
    # Determine tick suffix
    if tick_number is None:
        tick_suffix = "final"
    else:
        tick_suffix = str(tick_number)
    
    filename = f"{checkpoint_name}_{run_number}-{tick_suffix}.dill"
    return os.path.join(CHECKPOINT_DIR, filename)


def find_checkpoint(checkpoint_name: str, run_number: Optional[int] = None) -> Optional[tuple[str, int]]:
    """Find a specific checkpoint file for a given name and run number, or latest if run_number is None."""
    ensure_checkpoint_dir()
    
    # Pattern to match checkpoint files for this name
    pattern = re.compile(f"^{re.escape(checkpoint_name)}_(\\d+)-.*\\.dill$")
    
    if run_number is None:
        # Find latest checkpoint
        latest_run = 0
        latest_path = None
        
        for filename in os.listdir(CHECKPOINT_DIR):
            match = pattern.match(filename)
            if match:
                run_number_found = int(match.group(1))
                if run_number_found > latest_run:
                    latest_run = run_number_found
                    latest_path = os.path.join(CHECKPOINT_DIR, filename)
        
        if latest_path:
            return latest_path, latest_run
        return None
    else:
        # Find specific run number
        for filename in os.listdir(CHECKPOINT_DIR):
            match = pattern.match(filename)
            if match:
                run_number_found = int(match.group(1))
                if run_number_found == run_number:
                    return os.path.join(CHECKPOINT_DIR, filename), run_number_found
        return None


def find_latest_checkpoint(checkpoint_name: str) -> Optional[tuple[str, int]]:
    """Find the latest checkpoint file for a given name and return (path, run_number)."""
    return find_checkpoint(checkpoint_name, None)


def get_next_run_number(checkpoint_name: str) -> int:
    """Get the next run number for a checkpoint name."""
    result = find_latest_checkpoint(checkpoint_name)
    if result:
        return result[1] + 1
    return 1


def save_checkpoint(sim_engine, checkpoint_name: str, run_number: int, tick_number: Optional[int] = None) -> str:
    """
    Save a checkpoint of the simulation engine with proper naming convention.
    Returns the path to the saved checkpoint file.
    """
    # Sanitize company name if available
    if hasattr(sim_engine, 'company_profile_generator') and sim_engine.company_profile_generator.company_profile:
        company_name = sim_engine.company_profile_generator.company_profile['company_name']
        sanitized_name = sanitize_company_name(company_name)
        if checkpoint_name == "default":
            checkpoint_name = sanitized_name
    
    # Remove non-pickleable attributes
    llm_backup = getattr(sim_engine, 'llm_integration', None)
    scenario_gen = getattr(sim_engine, 'scenario_generator', None)
    scenario_llm_backup = getattr(scenario_gen, 'llm_integration', None) if scenario_gen else None
    company_gen = getattr(sim_engine, 'company_profile_generator', None)
    company_llm_backup = getattr(company_gen, 'llm_integration', None) if company_gen else None
    for agent in getattr(sim_engine, 'agents', []):
        setattr(agent, 'llm_integration', None)
    if scenario_gen:
        scenario_gen.llm_integration = None
    if company_gen:
        company_gen.llm_integration = None
    
    # Save
    checkpoint_path = get_checkpoint_path(checkpoint_name, run_number, tick_number)
    with open(checkpoint_path, 'wb') as f:
        dill.dump(sim_engine, f)
    
    # Restore
    for agent in getattr(sim_engine, 'agents', []):
        setattr(agent, 'llm_integration', llm_backup)
    if scenario_gen:
        scenario_gen.llm_integration = scenario_llm_backup
    if company_gen:
        company_gen.llm_integration = company_llm_backup
    
    return checkpoint_path


def load_checkpoint(checkpoint_name: str, run_number: Optional[int] = None) -> tuple[Any, int]:
    """
    Load a checkpoint for a given name and run number, or latest if run_number is None.
    Returns (simulation_engine, run_number).
    """
    result = find_checkpoint(checkpoint_name, run_number)
    if not result:
        if run_number is None:
            raise FileNotFoundError(f"No checkpoint found for name: {checkpoint_name}")
        else:
            raise FileNotFoundError(f"No checkpoint found for name: {checkpoint_name}, run: {run_number}")
    
    checkpoint_path, run_number = result
    with open(checkpoint_path, 'rb') as f:
        sim_engine = dill.load(f)
    
    return sim_engine, run_number


def describe_checkpoint(checkpoint_name: str, run_number: Optional[int] = None) -> Dict[str, Any]:
    """
    Return a summary of a checkpoint for a given name and run number, or latest if run_number is None.
    """
    result = find_checkpoint(checkpoint_name, run_number)
    if not result:
        if run_number is None:
            raise FileNotFoundError(f"No checkpoint found for name: {checkpoint_name}")
        else:
            raise FileNotFoundError(f"No checkpoint found for name: {checkpoint_name}, run: {run_number}")
    
    checkpoint_path, run_number = result
    with open(checkpoint_path, 'rb') as f:
        sim_engine = dill.load(f)
    
    summary = {
        'checkpoint_name': checkpoint_name,
        'run_number': run_number,
        'checkpoint_path': checkpoint_path,
        'current_tick': getattr(sim_engine, 'current_tick', None),
        'max_ticks': getattr(sim_engine, 'max_ticks', None),
        'chaos_level': getattr(sim_engine, 'chaos_level', None),
        'agent_count': len(getattr(sim_engine, 'agents', [])),
        'signal_count': len(getattr(sim_engine, 'signals', [])),
        'org_morale': getattr(getattr(sim_engine, 'state', None), 'org_morale', None),
        'team_stress': getattr(getattr(sim_engine, 'state', None), 'team_stress', None),
        'customer_satisfaction': getattr(getattr(sim_engine, 'state', None), 'customer_satisfaction', None),
        'system_reliability': getattr(getattr(sim_engine, 'state', None), 'system_reliability', None),
    }
    return summary


def list_checkpoints() -> list[Dict[str, Any]]:
    """List all available checkpoints."""
    ensure_checkpoint_dir()
    
    checkpoints = []
    for filename in os.listdir(CHECKPOINT_DIR):
        if filename.endswith('.dill'):
            # Parse filename: name_run-tick.dill
            parts = filename[:-5].split('_')  # Remove .dill
            if len(parts) >= 2:
                checkpoint_name = '_'.join(parts[:-1])  # Everything except the last part
                run_tick = parts[-1].split('-')
                if len(run_tick) == 2:
                    run_number = int(run_tick[0])
                    tick_info = run_tick[1]
                    
                    checkpoints.append({
                        'name': checkpoint_name,
                        'run_number': run_number,
                        'tick_info': tick_info,
                        'filename': filename,
                        'path': os.path.join(CHECKPOINT_DIR, filename)
                    })
    
    # Sort by name, then by run number
    checkpoints.sort(key=lambda x: (x['name'], x['run_number']))
    return checkpoints 