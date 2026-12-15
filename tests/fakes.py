"""Reusable fake model and retriever helpers for deterministic node tests."""
class FakeLLM:
    def __init__(self, response): self.response = response
    def invoke(self, _input): return self.response

class FakeRetriever:
    def __init__(self, documents): self.documents = documents
    def invoke(self, _query): return self.documents
