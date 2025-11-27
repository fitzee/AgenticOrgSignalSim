import json
import argparse
import os
from simulation_engine import SimulationEngine
from llm_integration import LLMIntegration
from company_profile_generator import CompanyProfileGenerator
from org_structure_generator import OrgStructureGenerator
from checkpointing import save_checkpoint, load_checkpoint, describe_checkpoint, list_checkpoints, get_next_run_number, sanitize_company_name


def load_scenario(file_path):
    """
    Load a scenario file and return its contents.
    """
    with open(file_path, "r") as file:
        return json.load(file)


def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Run the AgenticOrgSignalSim simulation')
    parser.add_argument('--webhook', '-w', type=str, help='Webhook URL to send signals to (optional)')
    parser.add_argument('--ticks', '-t', type=int, help='Number of simulation ticks (default: 10 for new runs, remaining ticks for resume)')
    parser.add_argument('--chaos', '-c', type=int, default=5, choices=range(1, 11), help='Chaos level 1-10 (default: 5)')
    parser.add_argument('--org', '-o', type=int, default=None, choices=[1, 2, 3], help='Org size: 1=startup, 2=midmarket, 3=enterprise (optional, auto-detected if not specified)')
    parser.add_argument('--resume', action='store_true', help='Resume simulation from checkpoint')
    parser.add_argument('--checkpoint-name', '-n', type=str, help='Checkpoint name (required for resume/info operations)')
    parser.add_argument('--run', '-r', type=int, help='Specific run number for checkpoint operations (default: latest)')
    parser.add_argument('--checkpoint-info', action='store_true', help='Show checkpoint summary and exit')
    parser.add_argument('--list-checkpoints', action='store_true', help='List all available checkpoints and exit')
    args = parser.parse_args()

    if args.list_checkpoints:
        try:
            checkpoints = list_checkpoints()
            if not checkpoints:
                print("No checkpoints found.")
                return
            
            print("\nAvailable checkpoints:")
            current_name = None
            for cp in checkpoints:
                if cp['name'] != current_name:
                    current_name = cp['name']
                    print(f"\n{current_name}:")
                print(f"  Run {cp['run_number']}: {cp['tick_info']} ({cp['filename']})")
        except Exception as e:
            print(f"Error listing checkpoints: {e}")
        return

    # Validate checkpoint name is provided for operations that need it
    if not args.checkpoint_name and (args.resume or args.checkpoint_info):
        parser.error("--checkpoint-name is required for --resume and --checkpoint-info operations")

    if args.checkpoint_info:
        try:
            summary = describe_checkpoint(args.checkpoint_name, args.run)
            run_display = f" (run {args.run})" if args.run else ""
            print(f"\nCheckpoint summary for '{args.checkpoint_name}'{run_display}:")
            for k, v in summary.items():
                if k not in ['checkpoint_name', 'checkpoint_path']:
                    print(f"  {k}: {v}")
            print(f"  file: {summary['checkpoint_path']}")
        except Exception as e:
            print(f"Error reading checkpoint: {e}")
        return

    # Load LLM configuration (allow override via env var for testing)
    llm_config_path = os.environ.get("AGENTIC_LLM_CONFIG", "config/llm_config.json")
    with open(llm_config_path, "r") as config_file:
        llm_config = json.load(config_file)
    llm_integration = LLMIntegration(llm_config)
    company_profile_generator = CompanyProfileGenerator(llm_integration)
    org_structure_generator = OrgStructureGenerator(llm_integration)

    if args.resume:
        run_display = f" (run {args.run})" if args.run else ""
        print(f"Resuming simulation from checkpoint: {args.checkpoint_name}{run_display}")
        sim_engine, current_run = load_checkpoint(args.checkpoint_name, args.run)
        
        # Calculate remaining ticks if not specified
        if args.ticks is None:
            remaining_ticks = sim_engine.max_ticks - sim_engine.current_tick
            if remaining_ticks <= 0:
                print(f"Simulation already completed ({sim_engine.current_tick}/{sim_engine.max_ticks} ticks)")
                print("Use --ticks to specify additional ticks or start a new simulation")
                return
            sim_engine.max_ticks = sim_engine.current_tick + remaining_ticks
            print(f"Resuming for {remaining_ticks} remaining ticks (tick {sim_engine.current_tick + 1} to {sim_engine.max_ticks})")
        else:
            # Override with specified ticks
            sim_engine.max_ticks = sim_engine.current_tick + args.ticks
            print(f"Resuming for {args.ticks} additional ticks (tick {sim_engine.current_tick + 1} to {sim_engine.max_ticks})")
        
        # Re-inject LLMIntegration and generators
        sim_engine.llm_integration = llm_integration
        if hasattr(sim_engine, 'company_profile_generator'):
            sim_engine.company_profile_generator.llm_integration = llm_integration
        if hasattr(sim_engine, 'scenario_generator') and sim_engine.scenario_generator:
            sim_engine.scenario_generator.llm_integration = llm_integration
        for agent in getattr(sim_engine, 'agents', []):
            agent.llm_integration = llm_integration
            # Re-inject company_profile_generator into agents
            if hasattr(agent, 'company_profile_generator'):
                agent.company_profile_generator = sim_engine.company_profile_generator
        # Allow chaos override
        if args.chaos:
            sim_engine.chaos_level = args.chaos
            print(f"Chaos level overridden to {args.chaos}")
        
        # Set output filename for resume
        if hasattr(sim_engine, 'company_profile_generator') and sim_engine.company_profile_generator.company_profile:
            company_name = sim_engine.company_profile_generator.company_profile['company_name']
            sanitized_name = sanitize_company_name(company_name)
            output_filename = f"{sanitized_name}_run{current_run + 1}_output.jsonl"
            sim_engine.output_filename = output_filename
        
        sim_engine.run_simulation()
        
        # Save checkpoint with incremented run number
        next_run = current_run + 1
        checkpoint_path = save_checkpoint(sim_engine, args.checkpoint_name, next_run, sim_engine.current_tick)
        print(f"Checkpoint saved: {checkpoint_path}")
        print(f"Output saved: {sim_engine.output_filename}")
        return

    # Normal fresh run - use default ticks if not specified
    if args.ticks is None:
        args.ticks = 10
        print(f"Using default {args.ticks} ticks for new simulation")
    
    company_profile = company_profile_generator.generate_company_profile(args.org)
    print(f"Generated company profile: {company_profile['company_name']} ({company_profile['business_type']})")
    org_structure = org_structure_generator.generate_org_structure(company_profile, args.org)
    print(f"\n🏢 Company: {company_profile['company_name']}")
    print(f"📊 Business Type: {company_profile['business_type']}")
    print(f"🏭 Industry: {company_profile['industry']}")
    print(f"👥 Employee Count: {company_profile['employee_count']}")
    customer_segments = company_profile['customer_segments']
    if customer_segments and isinstance(customer_segments[0], dict):
        segment_names = [seg.get('name', 'Unknown') for seg in customer_segments]
    else:
        segment_names = customer_segments
    print(f"🎯 Customer Segments: {', '.join(segment_names)}")
    print(f"\n🏗️  Generated Organization Structure:")
    print(f"   Total Agents: {org_structure['total_agents']}")
    print(f"   Reasoning: {org_structure['reasoning']}")
    print(f"\n📋 Department Breakdown:")
    for dept_name, dept_roles in org_structure['org_structure'].items():
        if dept_roles:
            dept_total = sum(count for count in dept_roles.values() if isinstance(count, int))
            print(f"   {dept_name.title()}: {dept_total} agents")
            for role_name, count in dept_roles.items():
                if isinstance(count, int) and count > 0:
                    print(f"     - {role_name.title()}: {count}")
    agents = org_structure_generator.create_agents_from_structure(
        org_structure, llm_integration, company_profile_generator, args.chaos
    )
    print(f"\n✅ Created {len(agents)} agents")
    
    # Generate output filename from company name
    sanitized_company_name = sanitize_company_name(company_profile['company_name'])
    output_filename = f"{sanitized_company_name}_run1_output.jsonl"
    
    simulation_engine = SimulationEngine(
        agents, 
        max_ticks=args.ticks, 
        llm_integration=llm_integration, 
        company_profile_generator=company_profile_generator,
        webhook_url=args.webhook,
        chaos_level=args.chaos,
        output_filename=output_filename,
        org_structure=org_structure
    )
    simulation_engine.run_simulation()
    
    # Save checkpoint with run number 1 for new simulation (use company name as checkpoint name)
    checkpoint_path = save_checkpoint(simulation_engine, "default", 1, simulation_engine.current_tick)
    print(f"Checkpoint saved: {checkpoint_path}")
    print(f"Output saved: {output_filename}")


if __name__ == "__main__":
    main()