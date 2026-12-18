"""Metadata contract shared by document loaders and chunking."""

from typing_extensions import NotRequired, TypedDict

from agentic_rag.graph.state import Difficulty, DocType, Section


class DocMetadata(TypedDict):
    doc_id: str
    source_id: str
    title: str
    doc_type: DocType
    url: str
    licence: str
    chapter: NotRequired[str]
    page_start: NotRequired[int]
    page_end: NotRequired[int]
    problem_id: NotRequired[str]
    topic: NotRequired[str]
    difficulty: NotRequired[Difficulty]


class ChunkMetadata(DocMetadata):
    chunk_id: str
    chunk_index: int
    section: Section
    heading: str
    n_tokens: int
    display_text: str
