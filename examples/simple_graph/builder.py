"""
Simple graph builder

Implements a basic echo graph that greets users.
"""

from typing import Any, Dict, TypedDict

from langchain_core.messages import AIMessage
from langgraph.graph import END, START, StateGraph

from flutch_sdk import AbstractGraphBuilder, GraphRequestPayload


class SimpleState(TypedDict):
    """State for simple graph"""

    messages: list
    user_name: str | None


class SimpleGraphBuilder(AbstractGraphBuilder["1.0.0"]):
    """
    Simple graph builder

    Creates a basic conversational graph that echoes user messages
    with a friendly greeting.

    Example:
        >>> builder = SimpleGraphBuilder()
        >>> graph = await builder.build_graph()
    """

    version = "1.0.0"

    async def build_graph(self, payload: GraphRequestPayload | None = None) -> Any:
        """
        Build the simple graph

        Creates a StateGraph with a single node that generates
        a friendly echo response.

        Args:
            payload: Optional request payload (unused in this simple example)

        Returns:
            Compiled StateGraph
        """
        # Create workflow
        workflow = StateGraph(SimpleState)

        # Add process node
        workflow.add_node("process", self.process_node)

        # Add edges
        workflow.add_edge(START, "process")
        workflow.add_edge("process", END)

        # Compile and return
        return workflow.compile()

    async def process_node(self, state: SimpleState) -> Dict[str, Any]:
        """
        Process node - generates echo response

        Args:
            state: Current graph state

        Returns:
            Updated state with response message
        """
        # Get last user message
        messages = state.get("messages", [])
        if not messages:
            user_content = "Hello!"
        else:
            last_message = messages[-1]
            user_content = (
                last_message.content
                if hasattr(last_message, "content")
                else str(last_message)
            )

        # Generate friendly echo response
        response_text = f"Hello! You said: '{user_content}'. How can I help you today?"

        # Create AI message
        ai_message = AIMessage(content=response_text)

        # Return updated state
        return {
            "messages": messages + [ai_message],
        }
