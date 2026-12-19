from agentic_rag.graph.prompts.generate import EXPLAIN_PROMPT
from agentic_rag.graph.prompts.generate import FULL_SOLUTION_PROMPT
from agentic_rag.graph.prompts.generate import HINT_PROMPT
from agentic_rag.graph.prompts.generate import DEBUG_PROMPT


def test_explain_prompt_requires_concept_example_mistake_and_citations():
    prompt = EXPLAIN_PROMPT.lower()

    assert "concept" in prompt
    assert "short c++ example" in prompt
    assert "common mistake" in prompt
    assert "inline [n] citations" in prompt


def test_hint_prompt_defines_progressive_levels_without_cpp_code():
    prompt = HINT_PROMPT.lower()

    assert "current hint level is {hint_level}" in prompt
    assert "concept or approach" in prompt
    assert "steps in words" in prompt
    assert "pseudocode" in prompt
    assert "never include c++ code" in prompt


def test_full_solution_prompt_requires_complete_cpp17_program_and_complexity():
    prompt = FULL_SOLUTION_PROMPT.lower()

    assert "complete, compilable c++17 program" in prompt
    assert "main" in prompt
    assert "comments" in prompt
    assert "time and space complexity" in prompt
    assert "inline [n] citations" in prompt


def test_debug_prompt_requires_bug_line_explanation_and_fixed_snippet():
    prompt = " ".join(DEBUG_PROMPT.lower().split())

    assert "{student_code}" in prompt
    assert "{error}" in prompt
    assert "identify the buggy line" in prompt
    assert "explain why it is wrong" in prompt
    assert "show the fixed snippet" in prompt
