"""Final answer delivery and hint ladder updates."""

from agentic_rag.graph.state import GraphState


def deliver_node(state: GraphState) -> dict:
    if state.get("help_mode") == "hint":
        hint_level = int(state.get("hint_level", 0)) + 1
        return {
            "hint_level": hint_level,
            "trace": [f"deliver: sent (hint level now {hint_level})"],
        }
    return {"trace": ["deliver: sent"]}
