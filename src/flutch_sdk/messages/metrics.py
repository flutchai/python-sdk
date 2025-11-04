"""
Usage metrics types

Compatible with Node SDK src/messages/metrics.ts
"""

from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class UsageMetrics(BaseModel):
    """
    Token usage metrics for a single LLM call

    Node SDK equivalent: IUsageMetrics interface

    Example:
        >>> metrics = UsageMetrics(
        ...     prompt_tokens=100,
        ...     completion_tokens=50,
        ...     total_tokens=150
        ... )
    """

    prompt_tokens: Optional[int] = Field(
        None, alias="promptTokens", description="Number of prompt tokens used"
    )
    completion_tokens: Optional[int] = Field(
        None, alias="completionTokens", description="Number of completion tokens used"
    )
    total_tokens: Optional[int] = Field(
        None, alias="totalTokens", description="Total tokens used (prompt + completion)"
    )

    class Config:
        populate_by_name = True
        extra = "allow"  # Allow additional fields


class ModelCallMetrics(BaseModel):
    """
    Metrics for a single model call

    Extends UsageMetrics with model-specific information

    Example:
        >>> metrics = ModelCallMetrics(
        ...     model="gpt-4",
        ...     prompt_tokens=100,
        ...     completion_tokens=50,
        ...     total_tokens=150,
        ...     duration_ms=1500
        ... )
    """

    model: str = Field(..., description="Model identifier")
    prompt_tokens: Optional[int] = Field(
        None, alias="promptTokens", description="Number of prompt tokens"
    )
    completion_tokens: Optional[int] = Field(
        None, alias="completionTokens", description="Number of completion tokens"
    )
    total_tokens: Optional[int] = Field(None, alias="totalTokens", description="Total tokens")
    duration_ms: Optional[float] = Field(
        None, alias="durationMs", description="Call duration in milliseconds"
    )
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

    class Config:
        populate_by_name = True
        extra = "allow"


class AggregatedUsageMetrics(BaseModel):
    """
    Aggregated usage metrics across multiple calls

    Combines metrics from multiple model calls

    Example:
        >>> metrics = AggregatedUsageMetrics(
        ...     total_prompt_tokens=500,
        ...     total_completion_tokens=300,
        ...     total_tokens=800,
        ...     call_count=5
        ... )
    """

    total_prompt_tokens: int = Field(
        0, alias="totalPromptTokens", description="Total prompt tokens across all calls"
    )
    total_completion_tokens: int = Field(
        0, alias="totalCompletionTokens", description="Total completion tokens across all calls"
    )
    total_tokens: int = Field(0, alias="totalTokens", description="Total tokens across all calls")
    call_count: int = Field(0, alias="callCount", description="Number of model calls")
    total_duration_ms: Optional[float] = Field(
        None, alias="totalDurationMs", description="Total duration in milliseconds"
    )

    class Config:
        populate_by_name = True

    def add_metrics(self, metrics: UsageMetrics) -> "AggregatedUsageMetrics":
        """
        Add metrics from a single call to the aggregate

        Args:
            metrics: UsageMetrics to add

        Returns:
            Self for method chaining
        """
        if metrics.prompt_tokens:
            self.total_prompt_tokens += metrics.prompt_tokens
        if metrics.completion_tokens:
            self.total_completion_tokens += metrics.completion_tokens
        if metrics.total_tokens:
            self.total_tokens += metrics.total_tokens
        self.call_count += 1
        return self

    def add_model_call(self, metrics: ModelCallMetrics) -> "AggregatedUsageMetrics":
        """
        Add metrics from a model call to the aggregate

        Args:
            metrics: ModelCallMetrics to add

        Returns:
            Self for method chaining
        """
        if metrics.prompt_tokens:
            self.total_prompt_tokens += metrics.prompt_tokens
        if metrics.completion_tokens:
            self.total_completion_tokens += metrics.completion_tokens
        if metrics.total_tokens:
            self.total_tokens += metrics.total_tokens
        if metrics.duration_ms:
            if self.total_duration_ms is None:
                self.total_duration_ms = 0
            self.total_duration_ms += metrics.duration_ms
        self.call_count += 1
        return self
