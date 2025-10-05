"""Agent configuration loader and model factory."""

import os
from pathlib import Path
from typing import Optional

import yaml
from agents.extensions.models.litellm_model import LitellmModel


class AgentConfig:
    """Configuration for agent models."""

    def __init__(self, config_path: Optional[str] = None):
        """Initialize agent configuration.

        Args:
            config_path: Path to YAML config file. If None, uses default config.
        """
        self.config = self._load_config(config_path)

    def _load_config(self, config_path: Optional[str] = None) -> dict:
        """Load configuration from YAML file or use defaults.

        Args:
            config_path: Path to YAML config file

        Returns:
            Configuration dictionary
        """
        if config_path and Path(config_path).exists():
            with open(config_path, "r") as f:
                return yaml.safe_load(f)

        # Default configuration - all agents use local Ollama
        return {
            "agents": {
                "orchestrator": {
                    "model": "ollama/gpt-oss:20b",
                    "base_url": "http://localhost:11434",
                },
                "fda_treats_agent": {
                    "model": "ollama/gpt-oss:20b",
                    "base_url": "http://localhost:11434",
                },
            }
        }

    def get_model(self, agent_name: str) -> LitellmModel:
        """Get configured model for an agent.

        Args:
            agent_name: Name of the agent

        Returns:
            Configured LitellmModel instance
        """
        agent_config = self.config.get("agents", {}).get(agent_name, {})

        if not agent_config:
            # Fallback to default
            agent_config = {
                "model": "ollama/gpt-oss:20b",
                "base_url": "http://localhost:11434",
            }

        model_name = agent_config["model"]
        base_url = agent_config.get("base_url")

        # Determine API key based on provider
        api_key = self._get_api_key(model_name)

        # Build model kwargs
        model_kwargs = {"model": model_name, "api_key": api_key}

        # Add base_url for Ollama or custom endpoints
        if base_url:
            model_kwargs["base_url"] = base_url

        # Note: num_ctx for Ollama needs to be set via environment variable or Modelfile
        # We cannot pass it through LitellmModel constructor
        # User should set it in their Ollama Modelfile or via OLLAMA_NUM_CTX env var

        return LitellmModel(**model_kwargs)

    def _get_api_key(self, model_name: str) -> str:
        """Get API key from environment based on model provider.

        Args:
            model_name: Model name (e.g., "openai/gpt-4o")

        Returns:
            API key string (may be empty for local models)
        """
        provider = model_name.split("/")[0].lower()

        if provider == "openai":
            return os.getenv("OPENAI_API_KEY", "")
        elif provider == "anthropic":
            return os.getenv("ANTHROPIC_API_KEY", "")
        elif provider == "ollama":
            # Ollama typically doesn't need an API key
            return ""
        else:
            # Generic fallback - try provider-specific env var
            return os.getenv(f"{provider.upper()}_API_KEY", "")


def load_agent_config(config_path: Optional[str] = None) -> AgentConfig:
    """Load agent configuration from file.

    Args:
        config_path: Path to YAML config file. If None, looks for config/agents.yaml

    Returns:
        AgentConfig instance
    """
    if config_path is None:
        # Look for config/agents.yaml relative to project root
        project_root = Path(__file__).parent.parent.parent.parent
        default_path = project_root / "config" / "agents.yaml"
        if default_path.exists():
            config_path = str(default_path)

    return AgentConfig(config_path)
