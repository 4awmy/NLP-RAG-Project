from agentic_rag.graph.prompts.generate import EXPLAIN_PROMPT


def test_explain_prompt_requires_concept_example_mistake_and_citations():
    prompt = EXPLAIN_PROMPT.lower()

    assert "concept" in prompt
    assert "short c++ example" in prompt
    assert "common mistake" in prompt
    assert "inline [n] citations" in prompt
