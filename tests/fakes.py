"""Reusable fake model and retriever helpers for deterministic node tests."""


class FakeLLM:
    def __init__(self, response):
        self.response = response

    def invoke(self, _input):
        return self.response


class FakeRetriever:
    def __init__(self, documents, retriever_kwargs=None):
        self.documents = documents
        self.retriever_kwargs = retriever_kwargs or {}
        self.calls = []

    def invoke(self, query):
        self.calls.append((query, self.retriever_kwargs))
        return self.documents
