"""Main orchestrating agent for RoboQC."""

from typing import Optional

from agents import Agent
from agents.mcp import MCPServerStdio

from ..config import load_agent_config


def create_orchestrator(config_path: Optional[str] = None) -> Agent:
    """Create the main orchestrating agent.

    Args:
        config_path: Path to agent configuration file. If None, uses default config.

    Returns:
        Configured orchestrator agent
    """
    # Load agent configuration
    config = load_agent_config(config_path)

    # Import agent creators
    from .fda_treats_agent import create_fda_treats_agent
    from .edge_finder_agent import create_edge_finder_agent

    # Create MCP server connections
    # OpenFDA tools for FDA treats agent
    fda_mcp_server = MCPServerStdio(
        params={"command": "uvx", "args": ["biomcp-python"]}
    )

    # KG tools for edge finder agent
    kg_mcp_servers = [
        MCPServerStdio(params={"command": "uvx", "args": ["name-resolver-mcp"]}),
        MCPServerStdio(params={"command": "uvx", "args": ["nodenormalizer-mcp"]}),
        MCPServerStdio(params={"command": "uvx", "args": ["biolink-mcp"]}),
        MCPServerStdio(params={"command": "uvx", "args": ["robokop-mcp"]}),
    ]

    # Get models for each agent from config
    orchestrator_model = config.get_model("orchestrator")
    fda_model = config.get_model("fda_treats_agent")
    edge_finder_model = config.get_model("edge_finder_agent")

    # Create specialized agents
    fda_agent = create_fda_treats_agent(fda_mcp_server, model=fda_model)
    edge_finder_agent = create_edge_finder_agent(kg_mcp_servers, model=edge_finder_model)

    # Convert agents to tools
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

    orchestrator_kwargs = {
        "name": "Orchestrator",
        "instructions": """You are the main orchestrating agent for RoboQC, a system that improves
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
        "tools": agent_tools,
        "model": orchestrator_model,
    }

    return Agent(**orchestrator_kwargs)
