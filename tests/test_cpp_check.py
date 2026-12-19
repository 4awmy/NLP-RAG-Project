import shutil
import subprocess

import pytest

from agentic_rag.config import settings
from agentic_rag.graph.nodes.check_code import check_code_node
from agentic_rag.tools.cpp_check import extract_cpp_blocks, syntax_check


@pytest.mark.skipif(shutil.which(settings.cpp_compiler) is None, reason="C++ compiler unavailable")
def test_valid_cpp_is_ok():
    code = "int main() { int value = 1; return value == 1 ? 0 : 1; }\n"
    result = syntax_check(code)
    assert result["ran"] is True
    assert result["ok"] is True


@pytest.mark.skipif(shutil.which(settings.cpp_compiler) is None, reason="C++ compiler unavailable")
def test_missing_semicolon_returns_errors():
    result = syntax_check("int main() { int value = 1 return 0; }\n")
    assert result["ran"] is True
    assert result["ok"] is False
    assert result["errors"]


def test_extract_cpp_fences():
    text = """
```cpp
int main() { return 0; }
```

```
#include <iostream>
int main() { return 0; }
```
"""
    assert len(extract_cpp_blocks(text)) == 2


def test_no_code_node_is_skipped():
    update = check_code_node({"answer": "Use a stack.", "help_mode": "explain"})
    assert update["code_check"] == {
        "ran": False,
        "ok": None,
        "errors": "",
        "blocks": 0,
    }
    assert update["trace"] == ["check_code: skipped (no code)"]


def test_missing_compiler(monkeypatch):
    monkeypatch.setattr("agentic_rag.tools.cpp_check.shutil.which", lambda _name: None)
    result = syntax_check("int main() { return 0; }")
    assert result["ran"] is False
    assert result["ok"] is None
    assert "not found" in result["errors"]


def test_timeout(monkeypatch):
    monkeypatch.setattr("agentic_rag.tools.cpp_check.shutil.which", lambda _name: "g++")

    def timeout(*_args, **_kwargs):
        raise subprocess.TimeoutExpired(cmd="g++", timeout=1)

    monkeypatch.setattr("agentic_rag.tools.cpp_check.subprocess.run", timeout)
    result = syntax_check("int main() { return 0; }")
    assert result["ran"] is True
    assert result["ok"] is False
    assert "timed out" in result["errors"]


def test_hint_with_code_is_reported():
    answer = "```cpp\nint main() { return 0; }\n```"
    update = check_code_node({"answer": answer, "help_mode": "hint"})
    assert update["code_check"]["blocks"] == 1
    assert update["code_check"]["ok"] is False
    assert "Hint mode" in update["code_check"]["errors"]
