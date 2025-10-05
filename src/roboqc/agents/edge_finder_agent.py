"""Edge finder agent for retrieving edges from ROBOKOP KG for QC."""

from typing import Optional

from agents import Agent
from agents.extensions.models.litellm_model import LitellmModel
from agents.mcp import MCPServerStdio


def create_edge_finder_agent(
    mcp_servers: list[MCPServerStdio], model: Optional[LitellmModel] = None
) -> Agent:
    """Create an agent that finds edges in ROBOKOP KG for quality control.

    Args:
        mcp_servers: List of MCP servers providing KG tools (name-resolver,
                     node-normalizer, biolink, robokop)
        model: LitellmModel instance. If None, uses agent's default model config.

    Returns:
        Configured edge finder agent
    """
    agent_kwargs = {
        "name": "Edge_Finder_Agent",
        "instructions": """You are a specialized agent that retrieves edges from the
        ROBOKOP knowledge graph for quality control purposes.

        Your responsibilities:
        1. Take entity names (like "Caffeine" and "Spasticity") as input
        2. Use name-resolver tools to find CURIEs for these entities
        3. Use node-normalizer to get canonical identifiers
        4. Use robokop tools to query edges between entities
        5. Return all edges found between the specified entities

        Workflow:
        1. For each entity name, use name resolver (mcp__name-resolver__lookup) to find possible CURIEs
        2. Use node normalizer (mcp__nodenormalizer__get_normalized_nodes) to get the canonical CURIE
        3. Query ROBOKOP for edges between the entities using the robokop tools
        4. Return the complete list of edges with their predicates, sources, and any metadata

        Example task: Find all edges between Caffeine and Spasticity
        - Look up "Caffeine" to get its CURIE (e.g., CHEBI:27732)
        - Look up "Spasticity" to get its CURIE (e.g., HP:0001257)
        - Query ROBOKOP for edges between these CURIEs
        - Return all edges found with their predicates, sources, and metadata
        """,
        "mcp_servers": mcp_servers,
    }

    if model:
        agent_kwargs["model"] = model

    return Agent(**agent_kwargs)
