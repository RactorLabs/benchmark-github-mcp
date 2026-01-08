"""DIRT (Data in Remote Transit) measurement core."""

from dataclasses import dataclass, field
from typing import Optional, Dict, List
import time
from src.utils.config import Config


@dataclass
class DIRTMetrics:
    """Container for DIRT measurements."""

    # Data transfer (in bytes)
    llm_request_bytes: int = 0
    llm_response_bytes: int = 0
    tool_request_bytes: int = 0
    tool_response_bytes: int = 0
    langsmith_bytes: int = 0
    file_download_bytes: int = 0

    # Token counts (orchestrator LLM)
    input_tokens: int = 0
    output_tokens: int = 0

    # TSBX internal LLM token counts
    tsbx_input_tokens: int = 0
    tsbx_output_tokens: int = 0

    # Call counts
    llm_calls: int = 0
    tool_calls: int = 0

    # Model tracking
    model_name: Optional[str] = None  # Orchestrator model (e.g., Claude)
    tsbx_model_name: Optional[str] = None  # TSBX internal model (e.g., gpt-oss-120b)

    # Timing
    start_time: Optional[float] = None
    end_time: Optional[float] = None

    # Detailed logs
    request_log: List[Dict] = field(default_factory=list)

    @property
    def total_dirt_kb(self) -> float:
        """
        Total data transferred in KB.

        Includes LangSmith monitoring overhead since observability
        is an important part of the production agent architecture.
        """
        total = (
            self.llm_request_bytes
            + self.llm_response_bytes
            + self.tool_request_bytes
            + self.tool_response_bytes
            + self.langsmith_bytes
            + self.file_download_bytes
        )
        return total / 1024

    @property
    def latency_seconds(self) -> Optional[float]:
        """Total execution time."""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return None

    @property
    def orchestrator_cost_usd(self) -> float:
        """Calculate orchestrator LLM cost in USD."""
        if self.model_name and (self.input_tokens > 0 or self.output_tokens > 0):
            return Config.get_model_cost(self.model_name, self.input_tokens, self.output_tokens)
        return 0.0

    @property
    def tsbx_cost_usd(self) -> float:
        """Calculate TSBX internal LLM cost in USD."""
        if self.tsbx_model_name and (self.tsbx_input_tokens > 0 or self.tsbx_output_tokens > 0):
            return Config.get_model_cost(self.tsbx_model_name, self.tsbx_input_tokens, self.tsbx_output_tokens)
        return 0.0

    @property
    def cost_usd(self) -> float:
        """Calculate total cost in USD (orchestrator + TSBX)."""
        return self.orchestrator_cost_usd + self.tsbx_cost_usd

    def to_dict(self) -> dict:
        """Export metrics as dictionary with per-call cost breakdown."""
        # Calculate cost per LLM call
        llm_calls_with_cost = []
        for entry in self.request_log:
            if entry["type"] == "llm":
                tokens = entry.get("tokens", {})
                input_tokens = tokens.get("input", 0)
                output_tokens = tokens.get("output", 0)

                # Calculate cost for this specific call using its model_name
                call_model = entry.get("model_name", self.model_name)
                call_cost = 0.0
                if call_model and (input_tokens > 0 or output_tokens > 0):
                    call_cost = Config.get_model_cost(call_model, input_tokens, output_tokens)

                llm_calls_with_cost.append({
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": input_tokens + output_tokens,
                    "cost_usd": round(call_cost, 6),
                    "request_bytes": entry.get("request_bytes", 0),
                    "response_bytes": entry.get("response_bytes", 0),
                    "model_name": call_model,
                    "operation": entry.get("operation")
                })

        return {
            "dirt_kb": round(self.total_dirt_kb, 2),
            "llm_request_kb": round(self.llm_request_bytes / 1024, 2),
            "llm_response_kb": round(self.llm_response_bytes / 1024, 2),
            "tool_request_kb": round(self.tool_request_bytes / 1024, 2),
            "tool_response_kb": round(self.tool_response_bytes / 1024, 2),
            "langsmith_kb": round(self.langsmith_bytes / 1024, 2),
            "file_download_kb": round(self.file_download_bytes / 1024, 2),
            # Orchestrator tokens (aggregate)
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.input_tokens + self.output_tokens + self.tsbx_input_tokens + self.tsbx_output_tokens,  # Include ALL tokens
            # TSBX tokens (aggregate)
            "tsbx_input_tokens": self.tsbx_input_tokens,
            "tsbx_output_tokens": self.tsbx_output_tokens,
            "tsbx_total_tokens": self.tsbx_input_tokens + self.tsbx_output_tokens,
            # Call counts
            "llm_calls": self.llm_calls,
            "tool_calls": self.tool_calls,
            # Per-call breakdown with costs
            "llm_calls_detail": llm_calls_with_cost,
            # Timing
            "latency_seconds": (
                round(self.latency_seconds, 2) if self.latency_seconds else None
            ),
            # Costs (separate and total)
            "orchestrator_cost_usd": round(self.orchestrator_cost_usd, 6),
            "tsbx_cost_usd": round(self.tsbx_cost_usd, 6),
            "cost_usd": round(self.cost_usd, 6),  # Total cost
            # Model names
            "model_name": self.model_name,
            "tsbx_model_name": self.tsbx_model_name,
        }


class DIRTTracker:
    """Singleton tracker for DIRT measurements."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.metrics = DIRTMetrics()
            cls._instance._active = False
        return cls._instance

    def start(self, model_name: Optional[str] = None):
        """
        Start measurement session.

        Args:
            model_name: Name/ID of the LLM model being used for cost calculation.
                       Defaults to Claude Sonnet 4.5 if not specified.
        """
        self.metrics = DIRTMetrics()
        self.metrics.start_time = time.time()
        # Default to Claude Sonnet 4.5 if no model specified
        self.metrics.model_name = model_name or "claude-sonnet-4-5-20250929"
        self._active = True

    def stop(self):
        """Stop measurement session."""
        self.metrics.end_time = time.time()
        self._active = False

    def set_model_name(self, model_name: str):
        """Set the orchestrator model name for cost calculation."""
        if self._active:
            self.metrics.model_name = model_name

    def set_tsbx_model_name(self, model_name: str):
        """Set the TSBX internal model name for cost calculation."""
        if self._active:
            self.metrics.tsbx_model_name = model_name

    def log_tsbx_tokens(self, input_tokens: int, output_tokens: int):
        """Log TSBX internal LLM token usage."""
        if not self._active:
            return

        self.metrics.tsbx_input_tokens += input_tokens
        self.metrics.tsbx_output_tokens += output_tokens

        self.metrics.request_log.append(
            {
                "type": "tsbx_llm",
                "tokens": {"input": input_tokens, "output": output_tokens},
            }
        )

    def log_llm_call(
        self,
        request_size: int,
        response_size: int,
        model_name: Optional[str] = None,
        operation: Optional[str] = None,
        input_tokens: int = 0,
        output_tokens: int = 0
    ):
        """Log an LLM API call.

        Args:
            request_size: Size of request in bytes
            response_size: Size of response in bytes
            model_name: Optional model name/identifier
            operation: Optional operation name for logging
            input_tokens: Optional input token count (default 0)
            output_tokens: Optional output token count (default 0)
        """
        if not self._active:
            return

        self.metrics.llm_request_bytes += request_size
        self.metrics.llm_response_bytes += response_size

        # Route tokens to correct bucket based on model
        if model_name and "gpt-oss" in model_name.lower():
            # TSBX internal tokens
            self.metrics.tsbx_input_tokens += input_tokens
            self.metrics.tsbx_output_tokens += output_tokens
            if not self.metrics.tsbx_model_name:
                self.metrics.tsbx_model_name = model_name
        else:
            # Orchestrator tokens
            self.metrics.input_tokens += input_tokens
            self.metrics.output_tokens += output_tokens

        self.metrics.llm_calls += 1

        log_entry = {
            "type": "llm",
            "request_bytes": request_size,
            "response_bytes": response_size,
            "tokens": {"input": input_tokens, "output": output_tokens},
        }

        if model_name:
            log_entry["model_name"] = model_name
        if operation:
            log_entry["operation"] = operation

        self.metrics.request_log.append(log_entry)

    def log_tool_call(self, request_size: int, response_size: int, tool_name: str):
        """Log a tool API call."""
        if not self._active:
            return

        self.metrics.tool_request_bytes += request_size
        self.metrics.tool_response_bytes += response_size
        self.metrics.tool_calls += 1

        self.metrics.request_log.append(
            {
                "type": "tool",
                "tool_name": tool_name,
                "request_bytes": request_size,
                "response_bytes": response_size,
            }
        )

    def log_file_download(self, size: int, url: str):
        """Log a file download."""
        if not self._active:
            return

        self.metrics.file_download_bytes += size

        self.metrics.request_log.append({"type": "file_download", "url": url, "bytes": size})

    def estimate_langsmith_overhead(self):
        """
        Estimate LangSmith data transfer.
        Approximately 1.5x the LLM request/response size.

        Note: Can be called after stop() to calculate final overhead.
        """
        # Don't check _active - estimation should work even after tracker is stopped
        # LangSmith sends traces with full messages + metadata
        overhead = int(
            (self.metrics.llm_request_bytes + self.metrics.llm_response_bytes) * 1.5
        )
        self.metrics.langsmith_bytes = overhead

    def get_metrics(self) -> DIRTMetrics:
        """Get current metrics."""
        return self.metrics

    def get_total_kb(self) -> float:
        """Get total DIRT in KB."""
        return self.metrics.total_dirt_kb

    def get_summary(self) -> Dict:
        """Get summary of DIRT measurements."""
        return self.metrics.to_dict()
