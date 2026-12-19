"""C++ syntax-checking node."""

from agentic_rag.graph.state import CodeCheck, GraphState
from agentic_rag.tools.cpp_check import extract_cpp_blocks, syntax_check


def check_code_node(state: GraphState) -> dict:
    answer = state.get("answer", "")
    help_mode = state.get("help_mode")
    blocks = extract_cpp_blocks(answer)

    if help_mode == "hint" and blocks:
        code_check: CodeCheck = {
            "ran": False,
            "ok": False,
            "errors": "Hint mode answer unexpectedly contains C++ code",
            "blocks": len(blocks),
        }
        return {"code_check": code_check, "trace": [f"check_code: {len(blocks)} code blocks in hint"]}

    if not blocks:
        code_check = {
            "ran": False,
            "ok": None,
            "errors": "",
            "blocks": 0,
        }
        return {"code_check": code_check, "trace": ["check_code: skipped (no code)"]}

    checks = [syntax_check(block) for block in blocks]
    ran = any(check["ran"] for check in checks)
    if not ran:
        code_check = {
            "ran": False,
            "ok": None,
            "errors": ";\n".join(check["errors"] for check in checks)[:2000],
            "blocks": len(blocks),
        }
        return {"code_check": code_check, "trace": ["check_code: skipped (compiler unavailable)"]}

    successful = all(check["ok"] is True for check in checks)
    error_text = "\n".join(check["errors"] for check in checks if check["errors"])[:2000]
    code_check = {
        "ran": ran,
        "ok": successful,
        "errors": error_text,
        "blocks": len(blocks),
    }
    if successful:
        trace = "check_code: ok"
    else:
        error_count = sum(check["ok"] is False for check in checks)
        trace = f"check_code: {error_count} errors"
    return {"code_check": code_check, "trace": [trace]}
