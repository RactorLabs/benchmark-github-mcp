"""Configuration management."""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""

    # API Keys
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

    # MCP Server API Keys
    GITHUB_PERSONAL_ACCESS_TOKEN = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN")

    # TaskSandbox
    TASKSANDBOX_TOKEN = os.getenv("TASKSANDBOX_TOKEN") or os.getenv("TASKSANDBOX_API_KEY")
    TASKSANDBOX_NODE_URL = (
        os.getenv("TASKSANDBOX_NODE_URL")
        or os.getenv("TASKSANDBOX_BASE_URL")
        or "https://tasksandbox.com"
    )
    TASKSANDBOX_USERNAME = os.getenv("TASKSANDBOX_USERNAME")

    # Compatibility aliases for different naming conventions
    TASKSANDBOX_API_KEY = TASKSANDBOX_TOKEN
    TASKSANDBOX_BASE_URL = TASKSANDBOX_NODE_URL

    # Inference configuration for TaskSandbox
    INFERENCE_PROVIDER = os.getenv("INFERENCE_PROVIDER", "Hyperbolic")
    INFERENCE_API_KEY = os.getenv("INFERENCE_API_KEY")
    POSITRON_API_KEY = os.getenv("POSITRON_API_KEY")
    DIGITALOCEAN_API_KEY = os.getenv("DIGITALOCEAN_API_KEY")
    INFERENCE_MODEL = os.getenv("INFERENCE_MODEL")

    # LangSmith tracing
    LANGCHAIN_TRACING_V2 = os.getenv("LANGCHAIN_TRACING_V2", "true")
    LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY") or os.getenv("LANGSMITH_API_KEY")
    LANGCHAIN_PROJECT = os.getenv("LANGCHAIN_PROJECT", "mcp-benchmark")

    # MCP Server configurations
    MCP_SERVERS = {
        "github": {
            "package": "@modelcontextprotocol/server-github",
            "env_vars": ["GITHUB_PERSONAL_ACCESS_TOKEN"],
            "description": "GitHub repository operations"
        }
    }

    # LLM Pricing (USD per million tokens)
    MODEL_PRICING = {
        # OpenAI models
        "gpt-5.1": {
            "input": float(os.getenv("GPT_5_1_INPUT_PRICE", "1.25")),
            "output": float(os.getenv("GPT_5_1_OUTPUT_PRICE", "10.0")),
        },
        "gpt-4o": {
            "input": float(os.getenv("GPT_4O_INPUT_PRICE", "2.5")),
            "output": float(os.getenv("GPT_4O_OUTPUT_PRICE", "10.0")),
        },
        "gpt-4o-mini": {
            "input": float(os.getenv("GPT_4O_MINI_INPUT_PRICE", "0.15")),
            "output": float(os.getenv("GPT_4O_MINI_OUTPUT_PRICE", "0.60")),
        },
        "gpt-4-turbo": {
            "input": float(os.getenv("GPT_4_TURBO_INPUT_PRICE", "10.0")),
            "output": float(os.getenv("GPT_4_TURBO_OUTPUT_PRICE", "30.0")),
        },
        # OpenAI reasoning models
        "o1-preview": {
            "input": float(os.getenv("O1_PREVIEW_INPUT_PRICE", "15.0")),
            "output": float(os.getenv("O1_PREVIEW_OUTPUT_PRICE", "60.0")),
        },
        "o1-mini": {
            "input": float(os.getenv("O1_MINI_INPUT_PRICE", "3.0")),
            "output": float(os.getenv("O1_MINI_OUTPUT_PRICE", "12.0")),
        },
        # Anthropic models
        "claude-sonnet-4-5-20250929": {
            "input": float(os.getenv("CLAUDE_SONNET_4_5_INPUT_PRICE", "3.0")),
            "output": float(os.getenv("CLAUDE_SONNET_4_5_OUTPUT_PRICE", "15.0")),
        },
        # Open source models via Hyperbolic
        "gpt-oss-120b": {
            "input": float(os.getenv("GPT_OSS_120B_INPUT_PRICE", "0.15")),
            "output": float(os.getenv("GPT_OSS_120B_OUTPUT_PRICE", "0.60")),
        },
        "openai/gpt-oss-120b": {  # Alias for full model name
            "input": float(os.getenv("GPT_OSS_120B_INPUT_PRICE", "0.15")),
            "output": float(os.getenv("GPT_OSS_120B_OUTPUT_PRICE", "0.60")),
        },
    }

    @staticmethod
    def get_model_cost(model_name: str, input_tokens: int, output_tokens: int) -> float:
        """
        Calculate cost for a model based on token usage.

        Args:
            model_name: Name/ID of the model
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Cost in USD
        """
        pricing = Config.MODEL_PRICING.get(model_name)
        if not pricing:
            # Default to gpt-4o pricing if model not found
            pricing = Config.MODEL_PRICING["gpt-4o"]

        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        return input_cost + output_cost


# Ensure LangSmith environment variables are set for automatic tracing
if Config.LANGCHAIN_TRACING_V2:
    os.environ["LANGCHAIN_TRACING_V2"] = Config.LANGCHAIN_TRACING_V2
if Config.LANGCHAIN_API_KEY:
    os.environ["LANGCHAIN_API_KEY"] = Config.LANGCHAIN_API_KEY
if Config.LANGCHAIN_PROJECT:
    os.environ["LANGCHAIN_PROJECT"] = Config.LANGCHAIN_PROJECT


def validate_config(mcp_type: str = None):
    """Validate required configuration.

    Args:
        mcp_type: Optional MCP server type to validate specific requirements
    """
    if not Config.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is required for LangGraph scenarios")

    # Validate MCP-specific configuration
    if mcp_type == "hubspot":
        if not Config.HUBSPOT_API_KEY:
            raise ValueError("HUBSPOT_API_KEY is required for HubSpot MCP operations")
    elif mcp_type == "github":
        if not Config.GITHUB_PERSONAL_ACCESS_TOKEN:
            raise ValueError("GITHUB_PERSONAL_ACCESS_TOKEN is required for GitHub MCP operations")

    # Warn about optional dependencies
    if not Config.TASKSANDBOX_TOKEN:
        print("[WARNING] TASKSANDBOX_TOKEN not set - Scenario 2 (TSBX) will not work")

    if not Config.INFERENCE_API_KEY and Config.INFERENCE_PROVIDER == "Hyperbolic":
        print("[WARNING] INFERENCE_API_KEY not set - TaskSandbox may not work properly")
