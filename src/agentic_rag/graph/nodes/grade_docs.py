"""Grade retrieved passages and retain the relevant documents."""

from agentic_rag import llm
from agentic_rag.config import settings
from agentic_rag.graph.prompts.grade_docs import GRADE_DOCS_PROMPT
from agentic_rag.graph.schemas import DocGrade
from agentic_rag.graph.state import GraphState


def grade_docs_node(state: GraphState) -> dict:
    documents = state.get("documents", [])
    retry_count = state.get("retry_count", 0)
    if not documents:
        return {
            "documents": [],
            "doc_grade": {
                "passed": False,
                "score": 0.0,
                "relevant": 0,
                "total": 0,
                "reason": "No documents were retrieved.",
            },
            "low_confidence": retry_count >= settings.max_retries,
            "trace": ["grade_docs: 0/0 relevant"],
        }

    question = state["question"]
    help_mode = state.get("help_mode")
    if not isinstance(help_mode, str) or not help_mode:
        raise ValueError("Document grading requires a help mode.")
    prompts = [
        GRADE_DOCS_PROMPT.format(
            question=question,
            help_mode=help_mode,
            passage=document.page_content,
        )
        for document in documents
    ]
    grades = llm.get_llm("grader").with_structured_output(DocGrade).batch(
        prompts,
        config={"max_concurrency": 8},
    )
    if len(grades) != len(documents):
        raise ValueError(
            f"Document grader returned {len(grades)} grades for {len(documents)} passages."
        )
    if any(not isinstance(grade, DocGrade) for grade in grades):
        raise TypeError("Document grader returned an invalid structured result.")

    relevant_documents = [
        document for document, grade in zip(documents, grades) if grade.relevant
    ]
    rejected_reasons = [
        grade.reason.strip()
        for grade in grades
        if not grade.relevant and grade.reason.strip()
    ]
    relevant = len(relevant_documents)
    total = len(documents)
    passed = relevant > 0
    return {
        "doc_grade": {
            "passed": passed,
            "score": relevant / total,
            "relevant": relevant,
            "total": total,
            "reason": "; ".join(rejected_reasons),
        },
        "documents": relevant_documents,
        "low_confidence": not passed and retry_count >= settings.max_retries,
        "trace": [f"grade_docs: {relevant}/{total} relevant"],
    }
