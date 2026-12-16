"""C++ syntax-checking integration point."""

from agentic_rag.graph.state import CodeCheck, GraphState


def check_code_node(state: GraphState) -> dict:
    code_check: CodeCheck = {
        "ran": False,
        "ok": None,
        "errors": "Code checking is not connected yet.",
        "blocks": 0,
    }
    return {"code_check": code_check, "trace": ["check_code: skipped (stub)"]}
