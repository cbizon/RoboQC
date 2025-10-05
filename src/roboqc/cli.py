"""Command-line interface for RoboQC."""

import argparse
import asyncio
import sys
import os
import logging
from pathlib import Path
from typing import Optional

from agents import Runner

from .agents.orchestrator import create_orchestrator


async def run_query(query: str, config_path: Optional[str] = None, verbose: bool = False) -> str:
    """Run a query through the RoboQC orchestrator.

    Args:
        query: The query to execute
        config_path: Optional path to agent configuration file
        verbose: If True, print debug information

    Returns:
        The final output from the orchestrator
    """
    # Patch litellm to always include num_ctx for Ollama calls
    # This is needed because default context is 2048-4096 which truncates our MCP tool prompts
    import litellm
    original_completion = litellm.acompletion

    async def patched_completion(*args, **kwargs):
        # If using Ollama and num_ctx not already set, add it
        model = kwargs.get('model', '')
        if 'ollama' in model.lower() and 'num_ctx' not in kwargs:
            kwargs['num_ctx'] = 32768
        return await original_completion(*args, **kwargs)

    litellm.acompletion = patched_completion

    if verbose:
        print(f"Query: {query}", file=sys.stderr)
        print(f"Config path: {config_path}", file=sys.stderr)
        print(f"Patched litellm.acompletion to set num_ctx=32768 for Ollama", file=sys.stderr)
        # Enable litellm debug logging
        os.environ['LITELLM_LOG'] = 'DEBUG'
        logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    # Import here to avoid circular imports
    from agents.mcp import MCPServerStdio
    from .config import load_agent_config
    from .agents.fda_treats_agent import create_fda_treats_agent
    from .agents.edge_finder_agent import create_edge_finder_agent

    # Load configuration
    config = load_agent_config(config_path)

    # Get models for each agent from config
    orchestrator_model = config.get_model("orchestrator")
    fda_model = config.get_model("fda_treats_agent")
    edge_finder_model = config.get_model("edge_finder_agent")

    # Create MCP servers and agents within async context managers
    async with MCPServerStdio(
        params={"command": "uv", "args": ["run", "--with", "biomcp-python", "biomcp", "run"]}
    ) as fda_mcp_server, \
    MCPServerStdio(
        params={"command": "uv", "args": ["run", "--with", "name-resolver-mcp", "name-resolver-mcp", "run"]}
    ) as name_resolver_server, \
    MCPServerStdio(
        params={"command": "uv", "args": ["run", "--with", "nodenormalizer-mcp", "nodenormalizer-mcp", "run"]}
    ) as nodenormalizer_server, \
    MCPServerStdio(
        params={"command": "uv", "args": ["run", "--with", "biolink-mcp", "biolink-mcp", "run"]}
    ) as biolink_server, \
    MCPServerStdio(
        params={"command": "uv", "args": ["run", "--with", "robokop-mcp", "robokop-mcp", "run"]}
    ) as robokop_server:

        if verbose:
            print("MCP servers connected", file=sys.stderr)
            print("Creating agents...", file=sys.stderr)

        # Create specialized agents with connected MCP servers
        kg_mcp_servers = [name_resolver_server, nodenormalizer_server, biolink_server, robokop_server]
        fda_agent = create_fda_treats_agent(fda_mcp_server, model=fda_model)
        edge_finder_agent = create_edge_finder_agent(kg_mcp_servers, model=edge_finder_model)

        # Create orchestrator with agent tools
        from agents import Agent

        agent_tools = [
            fda_agent.as_tool(
                tool_name="validate_treats_edge",
                tool_description="Validate 'treats' relationships by checking FDA drug labels. Use this when the user asks about validating drug treatment relationships.",
            ),
            edge_finder_agent.as_tool(
                tool_name="find_edges",
                tool_description="Find edges between entities in the ROBOKOP knowledge graph. Use this when the user asks about finding or retrieving edges.",
            ),
        ]

        orchestrator = Agent(
            name="Orchestrator",
            instructions="""You are the main orchestrating agent for RoboQC, a system that improves
            the ROBOKOP knowledge graph by validating and enriching biomedical relationships.

            Your role is to:
            1. Understand user requests about knowledge graph quality checks
            2. Use the appropriate specialized tool to handle the request
            3. Receive results from the tools
            4. Present findings back to the user in a clear, organized manner

            Available tools:
            - validate_treats_edge: Validates 'treats' edges by checking FDA drug labels
            - find_edges: Retrieves edges from ROBOKOP KG for quality control

            When a user asks about:
            - Validating drug treatment relationships: use the validate_treats_edge tool
            - Finding or retrieving edges from ROBOKOP: use the find_edges tool

            Always present the results from the tools in a clear and helpful manner.
            """,
            tools=agent_tools,
            model=orchestrator_model,
        )

        if verbose:
            print(f"Orchestrator created: {orchestrator.name}", file=sys.stderr)
            print("Running query...", file=sys.stderr)

        # Run the query through the orchestrator
        result = await Runner.run(orchestrator, query)

        if verbose:
            print(f"Result type: {type(result)}", file=sys.stderr)
            print(f"Result has final_output: {hasattr(result, 'final_output')}", file=sys.stderr)
            print(f"Final output value: '{result.final_output}'", file=sys.stderr)
            print(f"New items count: {len(result.new_items) if result.new_items else 0}", file=sys.stderr)
            if result.new_items:
                print(f"New items: {result.new_items}", file=sys.stderr)
            print(f"Raw responses count: {len(result.raw_responses) if result.raw_responses else 0}", file=sys.stderr)
            if result.raw_responses:
                for i, resp in enumerate(result.raw_responses):
                    print(f"Raw response {i}: {resp}", file=sys.stderr)

        # Return the final output or the last response if final_output is empty
        if result.final_output:
            return result.final_output
        elif result.new_items:
            # Try to extract meaningful output from new_items
            return str(result.new_items)
        else:
            return "No output generated. The agent may not have produced a response."


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="RoboQC - Quality control for ROBOKOP knowledge graph",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  roboqc "Find edges between Caffeine and Spasticity"
  roboqc "Validate if Aspirin treats headache"
  roboqc --config custom.yaml "Find edges between CHEBI:27732 and HP:0001257"
        """,
    )

    parser.add_argument(
        "query",
        type=str,
        help="The query to execute (e.g., 'Find edges between Caffeine and Spasticity')",
    )

    parser.add_argument(
        "--config",
        "-c",
        type=str,
        default=None,
        help="Path to agent configuration file (default: config/agents.yaml)",
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose output for debugging",
    )

    args = parser.parse_args()

    try:
        # Run the query
        result = asyncio.run(run_query(args.query, args.config, args.verbose))

        # Print the result
        print(result)

    except KeyboardInterrupt:
        print("\nInterrupted by user", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
