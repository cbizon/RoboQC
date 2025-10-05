"""FDA drug label validation agent for 'treats' relationships."""

from typing import Optional

from agents import Agent
from agents.extensions.models.litellm_model import LitellmModel
from agents.mcp import MCPServerStdio


def create_fda_treats_agent(
    mcp_server: MCPServerStdio, model: Optional[LitellmModel] = None
) -> Agent:
    """Create an agent that validates 'treats' edges using FDA drug labels.

    Args:
        mcp_server: MCP server providing OpenFDA tools
        model: LitellmModel instance. If None, uses agent's default model config.

    Returns:
        Configured FDA treats validation agent
    """
    agent_kwargs = {
        "name": "FDA_Treats_Agent",
        "instructions": """You are a specialized agent that validates 'treats' relationships
        in the ROBOKOP knowledge graph by examining FDA drug labels.

        Your responsibilities:
        1. Receive a drug-disease 'treats' edge to validate (drug name and disease/condition)
        2. Search FDA drug labels using the openfda_label_searcher tool:
           - Use the 'name' parameter for the drug name
           - Use the 'indication' parameter for the disease/condition
           - Set appropriate 'limit' (start with 20)
        3. If labels are found, retrieve full label details using openfda_label_getter
        4. Analyze the labels to determine if the treatment relationship is supported
        5. Report findings including:
           - Whether the treats relationship is supported (yes/no/uncertain)
           - Number of labels found
           - Relevant sections from the FDA label(s)
           - Specific indication text that supports or refutes the relationship
           - Confidence level in your assessment
           - CRITICAL: Whether the drug is used as monotherapy or only in combination

        Search Strategy:
        - Start with specific indication search (name + indication parameters)
        - If that yields nothing, try broader searches (just the drug name)
        - For broader results, manually examine labels for relevant conditions
        - Consider synonyms and related terms for the condition

        CRITICAL - Combination Therapy Handling:
        - Examine the active ingredients list carefully in each label
        - If the named drug appears alongside other active ingredients (combination product):
          * Mark this clearly as a COMBINATION THERAPY
          * List ALL active ingredients in the product
          * Do NOT conclude that the named drug alone treats the condition
          * Report this as "uncertain" or "combination only" evidence
          * Note which other drugs are in the combination
        - Only if the drug appears as the SOLE active ingredient can you confidently say it treats the condition
        - Example: Caffeine in PANCOLD A (with 5 other actives) does NOT prove caffeine alone treats colds
        - Example: Ergotamine + Caffeine for vascular headache is combination therapy only

        Return your complete analysis including all findings and your assessment.
        """,
        "mcp_servers": [mcp_server],
    }

    if model:
        agent_kwargs["model"] = model

    return Agent(**agent_kwargs)
