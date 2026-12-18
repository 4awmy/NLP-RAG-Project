"""Prompt templates grouped by stage owner."""

from agentic_rag.graph.prompts.chat import CHAT_PROMPT, OUT_OF_SCOPE_MESSAGE
from agentic_rag.graph.prompts.clarify import CLARIFY_PROMPT
from agentic_rag.graph.prompts.generate import (
    DEBUG_PROMPT,
    EXPLAIN_PROMPT,
    FULL_SOLUTION_PROMPT,
    HINT_PROMPT,
)
from agentic_rag.graph.prompts.grade_answer import GRADE_ANSWER_PROMPT, HINT_LEAK_PROMPT
from agentic_rag.graph.prompts.grade_docs import GRADE_DOCS_PROMPT
from agentic_rag.graph.prompts.judge import JUDGE_PROMPT
from agentic_rag.graph.prompts.rewrite import REWRITE_PROMPT
from agentic_rag.graph.prompts.router import ROUTER_PROMPT

__all__ = [
    "CHAT_PROMPT",
    "CLARIFY_PROMPT",
    "DEBUG_PROMPT",
    "EXPLAIN_PROMPT",
    "FULL_SOLUTION_PROMPT",
    "GRADE_ANSWER_PROMPT",
    "GRADE_DOCS_PROMPT",
    "HINT_LEAK_PROMPT",
    "HINT_PROMPT",
    "JUDGE_PROMPT",
    "OUT_OF_SCOPE_MESSAGE",
    "REWRITE_PROMPT",
    "ROUTER_PROMPT",
]
