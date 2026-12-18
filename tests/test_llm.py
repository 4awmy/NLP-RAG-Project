from types import SimpleNamespace

from agentic_rag import llm


def test_llm_roles_use_contract_models_and_temperatures(monkeypatch):
    monkeypatch.setattr(
        llm,
        "settings",
        SimpleNamespace(
            llm_api_key="test-key",
            llm_base_url=None,
            model_name="gpt-4o-mini",
            router_model="router-model",
            grader_model="grader-model",
            judge_model="judge-model",
            llm_http_retries=3,
            embed_model="text-embedding-3-small",
        ),
    )
    llm.get_llm.cache_clear()

    expected = {
        "router": ("router-model", 0.0),
        "grader": ("grader-model", 0.0),
        "generator": ("gpt-4o-mini", 0.2),
        "judge": ("judge-model", 0.0),
    }

    for role, (model, temperature) in expected.items():
        model_instance = llm.get_llm(role)
        assert model_instance.model_name == model
        assert model_instance.temperature == temperature
        assert llm.get_llm(role) is model_instance
