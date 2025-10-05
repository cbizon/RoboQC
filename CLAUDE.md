# ROBOQC

## Goal

An agentic tool to improve the ROBOKOP KG

## Basic Setup

* github: This project has a github repo at https://github.com/cbizon/RoboQC
* uv: we are using uv for package and environment management
* tests: we are using pytest, and want to maintain high code coverage

## Key Dependencies

* OpenAI Agents SDK: provides the agentic framework in a model agnostic way
* LiteLLM: provides model abstraction layer for calling different LLM providers
* MCP (Model Context Protocol) Servers: provide tools for agents
  - biomcp-python: FDA drug label validation
  - name-resolver-mcp: Entity name to CURIE lookup
  - nodenormalizer-mcp: CURIE normalization
  - biolink-mcp: Biolink model validation
  - robokop-mcp: ROBOKOP KG queries
* We will be using different models including OpenAI models, Claude, and Ollama.

## The ROBOKOP KG System

The ROBOKOP KG is a biomedical knowledge graph that is created from an ingest of many underlying data sources.  Nodes are terms from biomedical vocabularies and are represented by CURIEs (Compact URIs).  The same entity may have many curies.  Node Normalizer can take any cure and return all of the others, including the main identifier, which is the one used in the ROBOKOP KGThe types and relationships within the graph are defined by the Biolink Model.  Name Resolver can take a string (a label) and return possible ROBOKOP curies for that string.  Given a ROBOKOP CURIE, Name Resolver can also return a list of all known lexical synonyms associated with that CURIE.

## Architecture

### Multi-Agent Pattern

The project uses an **agents-as-tools** pattern (not handoffs):

1. **Orchestrator Agent**: Main coordinating agent that receives user queries
2. **Specialized Agents**: Each has specific MCP tools and expertise
   - **FDA Treats Agent**: Validates drug-disease 'treats' relationships using FDA labels
   - **Edge Finder Agent**: Retrieves edges from ROBOKOP KG using name resolution and normalization

The orchestrator converts specialized agents into tools using `.as_tool()` and delegates work to them.

### MCP Server Integration

MCP servers must be initialized in async context managers:

```python
async with MCPServerStdio(params={"command": "uv", "args": ["run", "--with", "package-name", "command", "run"]}) as server:
    agent = create_agent(mcp_servers=[server])
```

All MCP server initialization happens inside `run_query()` in orchestrator.py to ensure proper async context.

### Model Configuration

Models are configured in `config/agents.yaml`:

```yaml
agents:
  orchestrator:
    model: "ollama_chat/qwen3:14b"  # or openai/gpt-4o, anthropic/claude-3-5-sonnet
    base_url: "http://localhost:11434"  # for Ollama only
```

**IMPORTANT - Ollama Model Prefixes:**
- ❌ `ollama/modelname` - Uses `/api/generate` with prompt injection (BROKEN for tool calling)
- ✅ `ollama_chat/modelname` - Uses `/api/chat` with native tool calling (CORRECT)

Always use `ollama_chat/` prefix for Ollama models with the OpenAI Agents SDK.

**Model Recommendations:**
- ✅ OpenAI gpt-4o-mini, gpt-4o: Work perfectly
- ✅ Ollama qwen3:14b, qwen3:30b+: Work with `ollama_chat/` prefix
- ⚠️ Ollama qwen3:8b: Tool calling works but loops infinitely (not enough reasoning capacity)
- ❌ Ollama with `ollama/` prefix: Breaks tool calling entirely

## Project Structure

```
RoboQC/
├── pyproject.toml                   # uv package configuration, dependencies
├── README.md                        # Basic project description
├── CLAUDE.md                        # Project instructions (this file)
├── config/
│   └── agents.yaml                  # Model configuration per agent
├── src/
│   └── roboqc/
│       ├── __init__.py
│       ├── cli.py                   # CLI entry point (roboqc command)
│       ├── agents/
│       │   ├── __init__.py
│       │   ├── orchestrator.py      # Main coordinating agent (creates all MCP servers)
│       │   ├── fda_treats_agent.py  # FDA drug label validation agent
│       │   └── edge_finder_agent.py # ROBOKOP KG edge retrieval agent
│       └── config/
│           ├── __init__.py
│           └── agent_config.py      # Loads agents.yaml, creates LitellmModel instances
└── tests/
    ├── __init__.py
    └── test_agents/
```

### Key Files

**`src/roboqc/cli.py`**:
- CLI entry point
- Contains litellm monkey patch to inject `num_ctx=32768` for Ollama models (prevents context truncation)

**`src/roboqc/agents/orchestrator.py`**:
- Creates all MCP server instances in async context
- Passes MCP servers to specialized agents
- Converts agents to tools using `.as_tool()`
- Returns the orchestrator agent for use by CLI

**`src/roboqc/config/agent_config.py`**:
- Loads `config/agents.yaml`
- Creates LitellmModel instances with correct API keys and base URLs
- Handles API key resolution (OPENAI_API_KEY, ANTHROPIC_API_KEY, etc.)

**`config/agents.yaml`**:
- Per-agent model configuration
- Must use `ollama_chat/` prefix for Ollama models

## Usage

```bash
# Install dependencies
uv sync

# Run a query (uses models from config/agents.yaml)
uv run roboqc "Find edges between Caffeine and Spasticity"

# Run with verbose logging
uv run roboqc --verbose "Validate that Aspirin treats Headache"
```

## Known Issues

### Ollama Context Truncation
Ollama by default uses a 4096 token context window. The CLI includes a litellm monkey patch to inject `num_ctx=32768` for all Ollama requests. Do not remove this patch.

### Biolink Type Assumptions
The edge_finder_agent may make incorrect assumptions about Biolink types. For example:
- Spasticity is a PhenotypicFeature, not a Disease
- The agent may search with `biolink_type="Disease"` and get 0 results

This is a model reasoning issue, not a code bug. Better prompting or larger models help.

## RULES OF THE ROAD

- Don't use mocks. They obscure problems

- Ask clarifying questions

- Don't make classes just to group code. It is non-pythonic and hard to test.

- Do not implement bandaids - treat the root cause of problems

- Don't use try/except as a way to hide problems.  It is often good just to let something fail and figure out why.

- Once we have a test, do not delete it without explicit permission.  

- Do not return made up results if an API fails.  Let it fail.

- When changing code, don't make duplicate functions - just change the function. We can always roll back changes if needed.

- Keep the directories clean, don't leave a bunch of junk laying around.

- When making pull requests, NEVER ever mention a `co-authored-by` or similar aspects. In particular, never mention the tool used to create the commit message or PR.

- Check git status before commits
