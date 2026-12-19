from agentic_rag.api.fake import ScriptedFakeRuntime
from agentic_rag.graph.schemas import RouterResult
from agentic_rag.graph.prompts.router import ROUTER_PROMPT


def test_fake_runtime_routes_demo_questions_deterministically():
    runtime = ScriptedFakeRuntime()
    router = runtime.get_llm("router").with_structured_output(RouterResult)
    prompt = ROUTER_PROMPT.format(
        question="Write the full solution for a hash table.",
        code_attached="no",
        current_problem="(none)",
        hint_level=0,
        max_hint_level=3,
    )

    first = router.invoke(prompt)
    second = router.invoke(prompt)

    assert first == second
    assert first.route == "retrieve"
    assert first.help_mode == "full_solution"


def test_fake_retriever_returns_complete_demo_documents():
    documents = ScriptedFakeRuntime().get_retriever().invoke("hash tables")

    assert len(documents) == 1
    assert documents[0].metadata["source_id"] == "demo"
    assert documents[0].metadata["display_text"]
