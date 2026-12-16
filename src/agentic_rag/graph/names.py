"""Canonical graph node names used by builders and routing edges."""

ROUTER = "router"
CHAT = "chat"
MAKE_CLARIFYING_QUESTION = "make_clarifying_question"
ASK_USER = "ask_user"
SOLUTION_GATE = "solution_gate"
RETRIEVE = "retrieve"
GRADE_DOCS = "grade_docs"
REWRITE = "rewrite"
GENERATE = "generate"
CHECK_CODE = "check_code"
GRADE_ANSWER = "grade_answer"
REVIEW = "review"
DELIVER = "deliver"
BASELINE_GENERATE = "baseline_generate"

ALL_NODES = [
    ROUTER,
    CHAT,
    MAKE_CLARIFYING_QUESTION,
    ASK_USER,
    SOLUTION_GATE,
    RETRIEVE,
    GRADE_DOCS,
    REWRITE,
    GENERATE,
    CHECK_CODE,
    GRADE_ANSWER,
    REVIEW,
    DELIVER,
]
