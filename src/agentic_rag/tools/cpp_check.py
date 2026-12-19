"""Safe C++ syntax checking helpers."""

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from agentic_rag.config import settings
from agentic_rag.graph.state import CodeCheck


_FENCE_RE = re.compile(r"```([^\n]*)\n(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_cpp_blocks(text: str) -> list[str]:
    """Extract C++/c++ labelled fences and unlabelled fences containing C++ cues."""
    blocks: list[str] = []
    for match in _FENCE_RE.finditer(text or ""):
        language = match.group(1).strip().lower()
        code = match.group(2).strip()
        if language in {"cpp", "c++"}:
            blocks.append(code)
        elif not language and ("#include" in code or "int main" in code):
            blocks.append(code)
    return blocks


def syntax_check(code: str) -> CodeCheck:
    """Run only g++ syntax checking; never execute produced code."""
    if len(code) > 20_000:
        return {
            "ran": False,
            "ok": None,
            "errors": "Code rejected: exceeds 20,000 characters",
            "blocks": 1,
        }

    compiler = shutil.which(settings.cpp_compiler)
    if compiler is None:
        return {
            "ran": False,
            "ok": None,
            "errors": f"{settings.cpp_compiler} not found",
            "blocks": 1,
        }

    with tempfile.TemporaryDirectory() as tmpdir:
        source_path = Path(tmpdir) / "answer.cpp"
        source_path.write_text(code, encoding="utf-8")
        try:
            result = subprocess.run(
                [
                    compiler,
                    f"-std={settings.cpp_std}",
                    "-fsyntax-only",
                    "-Wall",
                    str(source_path),
                ],
                capture_output=True,
                text=True,
                timeout=settings.compile_timeout,
                cwd=tmpdir,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {
                "ran": True,
                "ok": False,
                "errors": "C++ syntax check timed out",
                "blocks": 1,
            }

    errors = (result.stderr or result.stdout)[:2000]
    return {
        "ran": True,
        "ok": result.returncode == 0,
        "errors": errors,
        "blocks": 1,
    }
