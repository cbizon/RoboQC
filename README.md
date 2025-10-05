# RoboQC

An agentic system for quality control and validation of the ROBOKOP knowledge graph.

## What is This?

RoboQC uses AI agents to validate and explore biomedical relationships in the ROBOKOP knowledge graph. It can:

- **Find edges** between entities (e.g., "Find edges between Caffeine and Spasticity")
- **Validate treatments** using FDA drug labels (e.g., "Does Aspirin treat Headache?")
- Work with multiple AI models (OpenAI, Claude, local Ollama models)

## Quick Start

### 1. Install Dependencies

This project uses [uv](https://github.com/astral-sh/uv) for dependency management.

```bash
# Install uv if you don't have it
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install project dependencies
uv sync
```

### 2. Configure Your Model

Edit `config/agents.yaml` to choose which AI model to use:

**Option A: Use OpenAI (Recommended for best results)**

```yaml
agents:
  orchestrator:
    model: "openai/gpt-4o-mini"

  fda_treats_agent:
    model: "openai/gpt-4o-mini"

  edge_finder_agent:
    model: "openai/gpt-4o-mini"
```

Set your API key:
```bash
export OPENAI_API_KEY="your-key-here"
```

**Option B: Use Claude**

```yaml
agents:
  orchestrator:
    model: "anthropic/claude-3-5-sonnet-20240620"

  fda_treats_agent:
    model: "anthropic/claude-3-5-sonnet-20240620"

  edge_finder_agent:
    model: "anthropic/claude-3-5-sonnet-20240620"
```

Set your API key:
```bash
export ANTHROPIC_API_KEY="your-key-here"
```

**Option C: Use Local Ollama (Free, but slower)**

First, install and run Ollama:
```bash
# Install ollama from https://ollama.com
# Then pull a model:
ollama pull qwen3:14b
```

Then configure:
```yaml
agents:
  orchestrator:
    model: "ollama_chat/qwen3:14b"
    base_url: "http://localhost:11434"

  fda_treats_agent:
    model: "ollama_chat/qwen3:14b"
    base_url: "http://localhost:11434"

  edge_finder_agent:
    model: "ollama_chat/qwen3:14b"
    base_url: "http://localhost:11434"
```

> **Important**: Always use `ollama_chat/` prefix, not `ollama/`, for Ollama models.

### 3. Run a Query

```bash
# Find edges between two entities
uv run roboqc "Find edges between Caffeine and Spasticity"

# Validate a treatment relationship
uv run roboqc "Does Aspirin treat Headache?"

# Run with verbose logging to see what's happening
uv run roboqc --verbose "Find edges between Ibuprofen and Pain"
```

## How It Works

RoboQC uses a multi-agent architecture:

1. **Orchestrator Agent** - Receives your query and delegates to specialized agents
2. **Edge Finder Agent** - Searches the ROBOKOP knowledge graph for relationships
3. **FDA Treats Agent** - Validates drug treatments using FDA drug labels

Each agent uses Model Context Protocol (MCP) servers to access external tools:
- Name resolution (entity names → CURIEs)
- Node normalization (canonical identifiers)
- Biolink model validation
- ROBOKOP knowledge graph queries
- FDA drug label search

## Examples

```bash
# Basic edge search
uv run roboqc "Find edges between Caffeine and Spasticity"

# Drug validation
uv run roboqc "Validate that Metformin treats Diabetes"

# Complex queries work too
uv run roboqc "What is the relationship between Vitamin D and Multiple Sclerosis?"
```

## Troubleshooting

### "No module named 'roboqc'"

Run `uv sync` to install dependencies.

### OpenAI/Anthropic API errors

Make sure your API key is set:
```bash
export OPENAI_API_KEY="sk-..."
# or
export ANTHROPIC_API_KEY="sk-ant-..."
```

### Ollama not connecting

Make sure Ollama is running:
```bash
ollama serve
```

And that you've pulled the model:
```bash
ollama pull qwen3:14b
```

### Query returns no results

This could be because:
- The entities don't exist in ROBOKOP
- The agent made wrong assumptions about entity types
- Try rephrasing your query or using more specific entity names

## Model Recommendations

- **Best Results**: OpenAI gpt-4o-mini or gpt-4o
- **Good Alternative**: Claude 3.5 Sonnet
- **Free/Local**: Ollama qwen3:14b or larger (14b minimum, 8b tends to loop)

## Development

See [CLAUDE.md](CLAUDE.md) for architecture details and development guidelines.

## License

MIT
