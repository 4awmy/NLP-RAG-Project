from agentic_rag.graph.prompts.generate import EXPLAIN_PROMPT
from agentic_rag.graph.prompts.generate import HINT_PROMPT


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
