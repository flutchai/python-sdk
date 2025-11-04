"""
Reasoning chain types

Compatible with Node SDK src/messages/reasoning.ts
"""

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ReasoningStepType(str, Enum):
    """
    Types of reasoning steps

    Node SDK equivalent: type field in IReasoningStep
    """

    TEXT = "text"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    THINKING = "thinking"
    TOOL_USE = "tool_use"


class ReasoningStep(BaseModel):
    """
    Single step in a reasoning chain

    Node SDK equivalent: IReasoningStep interface

    Example:
        >>> step = ReasoningStep(
        ...     index=0,
        ...     type=ReasoningStepType.THINKING,
        ...     text="Analyzing the problem..."
        ... )
    """

    index: int = Field(..., description="Step index in the chain")
    type: ReasoningStepType = Field(..., description="Type of reasoning step")
    text: Optional[str] = Field(None, description="Step text content")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

    class Config:
        populate_by_name = True


class ReasoningChain(BaseModel):
    """
    Chain of reasoning steps

    Node SDK equivalent: IReasoningChain interface

    Represents a sequence of reasoning steps that led to a conclusion.
    Used to show the agent's thought process.

    Example:
        >>> chain = ReasoningChain()
        >>> chain.add_step(ReasoningStepType.THINKING, "Let me analyze this...")
        >>> chain.add_step(ReasoningStepType.TOOL_CALL, "Calling search tool")
        >>> chain.add_step(ReasoningStepType.TOOL_RESULT, "Found 5 results")
        >>> chain.complete()
    """

    steps: List[ReasoningStep] = Field(default_factory=list, description="List of reasoning steps")
    is_complete: bool = Field(
        default=False, alias="isComplete", description="Whether chain is complete"
    )

    class Config:
        populate_by_name = True

    def add_step(
        self,
        step_type: ReasoningStepType,
        text: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> "ReasoningChain":
        """
        Add a new step to the reasoning chain

        Args:
            step_type: Type of the reasoning step
            text: Optional text content for the step
            metadata: Optional metadata dict

        Returns:
            Self for method chaining

        Example:
            >>> chain = ReasoningChain()
            >>> chain.add_step(ReasoningStepType.THINKING, "First thought")
            >>> chain.add_step(ReasoningStepType.TOOL_CALL, "Searching...")
        """
        step = ReasoningStep(
            index=len(self.steps), type=step_type, text=text, metadata=metadata
        )
        self.steps.append(step)
        return self

    def complete(self) -> "ReasoningChain":
        """
        Mark the reasoning chain as complete

        Returns:
            Self for method chaining

        Example:
            >>> chain = ReasoningChain()
            >>> chain.add_step(ReasoningStepType.THINKING, "Done")
            >>> chain.complete()
        """
        self.is_complete = True
        return self

    def get_last_step(self) -> Optional[ReasoningStep]:
        """
        Get the last step in the chain

        Returns:
            Last ReasoningStep or None if chain is empty
        """
        return self.steps[-1] if self.steps else None

    def __len__(self) -> int:
        """Return number of steps in the chain"""
        return len(self.steps)
