"""Student choice before a requested full solution."""

from collections.abc import Mapping

from langgraph.types import interrupt

from agentic_rag.graph.payloads import SolutionGatePayload
from agentic_rag.graph.state import GraphState


def solution_gate_node(state: GraphState) -> dict:
    problem = state.get("current_problem")
    if not isinstance(problem, str) or not problem.strip():
        raise ValueError("The solution gate requires a current problem.")

    payload: SolutionGatePayload = {
        "kind": "solution_gate",
        "problem": problem,
        "hint_level": state.get("hint_level", 0),
    }
    response = interrupt(payload)
    choice = response.get("choice") if isinstance(response, Mapping) else None
    if choice == "full":
        help_mode = "full_solution"
        trace = "solution_gate: full solution confirmed"
    elif choice == "hint":
        help_mode = "hint"
        trace = "solution_gate: hint selected"
    else:
        help_mode = "hint"
        trace = "solution_gate: defaulted to a hint"
    return {
        "help_mode": help_mode,
        "trace": [trace],
    }
