import inspect

import pytest
from fakes import FakeLLM, FakeRetriever, as_text, make_chunk
from langchain_core.prompts import ChatPromptTemplate

from agentic_rag import llm
from agentic_rag.graph.schemas import DocGrade
from agentic_rag.ingestion.metadata import ChunkMetadata
from agentic_rag.retrieval import store


def test_fake_llm_returns_responses_in_order_and_records_prompts():
    fake = FakeLLM(["first", "second"])

    assert fake.invoke("prompt 1") == "first"
    assert fake.invoke("prompt 2") == "second"
    assert fake.calls == ["prompt 1", "prompt 2"]


def test_fake_llm_fails_clearly_when_out_of_responses():
    fake = FakeLLM(["only one"])
    fake.invoke("prompt 1")

    with pytest.raises(AssertionError, match="ran out of scripted responses on call 2"):
        fake.invoke("prompt 2")


def test_fake_llm_batches_and_returns_itself_for_structured_output():
    relevant = DocGrade(relevant=True, score=0.9, reason="Same algorithm.")
    irrelevant = DocGrade(relevant=False, score=0.1, reason="Different topic.")
    fake = FakeLLM([relevant, irrelevant])

    grader = fake.with_structured_output(DocGrade)

    assert grader is fake
    assert grader.batch(["doc 1", "doc 2"]) == [relevant, irrelevant]


def test_fake_llm_works_inside_a_prompt_chain():
    fake = FakeLLM(["a hint"])
    chain = ChatPromptTemplate.from_template("Give a hint about {topic}") | fake

    assert chain.invoke({"topic": "BFS"}) == "a hint"
    assert "Give a hint about BFS" in as_text(fake.calls[0])


def test_fake_retriever_records_queries_with_their_search_settings():
    fake = FakeRetriever([make_chunk("Two pointers move toward each other.")])

    documents = fake.search(k=8, exclude_sections=["solution"]).invoke("two sum")

    assert [doc.page_content for doc in documents] == ["Two pointers move toward each other."]
    assert fake.calls == [
        {
            "query": "two sum",
            "k": 8,
            "exclude_sections": ["solution"],
            "doc_types": None,
            "search_type": None,
        }
    ]


def test_fake_retriever_search_matches_the_real_get_retriever_signature():
    fake_parameters = inspect.signature(FakeRetriever().search).parameters
    real_parameters = inspect.signature(store.get_retriever).parameters

    assert fake_parameters == real_parameters


def test_make_chunk_fills_every_contract_metadata_key():
    chunk = make_chunk("Hint text", section="hint_1", chunk_index=2)

    assert ChunkMetadata.__required_keys__ <= set(chunk.metadata)
    assert chunk.metadata["section"] == "hint_1"
    assert chunk.metadata["chunk_id"] == "test-doc:2"


def test_fixtures_replace_the_factories_nodes_call(fake_llm, fake_retriever, fake_embeddings):
    assert llm.get_llm("router") is fake_llm
    assert llm.get_llm("grader") is fake_llm
    assert store.get_retriever(k=4) is fake_retriever
    assert llm.get_embeddings().embed_query("RAII") == fake_embeddings.embed_query("RAII")
