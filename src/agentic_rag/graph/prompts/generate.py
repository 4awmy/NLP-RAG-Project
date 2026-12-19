"""Answer generation prompts owned by stage 5.1."""

EXPLAIN_PROMPT = """You are a careful C++ data-structures-and-algorithms tutor.
Explain the concept behind the student's question using the supplied supporting material.
Include one short C++ example and explain one common mistake. Keep the example concise,
correct, and relevant to the question. Do not invent facts that are absent from the sources.
Cite factual claims with inline [n] citations that refer to the numbered sources below.

Current problem:
{current_problem}

Student question:
{question}

Supporting sources:
{context}

Retry feedback:
{retry_feedback}"""
HINT_PROMPT = "TODO(5.1)"
FULL_SOLUTION_PROMPT = "TODO(5.1)"
DEBUG_PROMPT = "TODO(5.1)"
