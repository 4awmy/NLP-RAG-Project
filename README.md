# Agentic RAG

A starter project for a routed, human-reviewed retrieval-augmented generation (RAG) workflow. The scaffold separates intent routing, retrieval, answer quality checks, and human approval so each branch can be developed and evaluated independently.

## Architecture

```mermaid
flowchart TD
    U[User query] --> R[Router: intent and complexity]
    R -->|small talk / out of scope| C[Chat and safe refusal]
    R -->|ambiguous| CL[Clarify]
    CL -->|user responds| R
    R -->|knowledge question| RET[Retrieve]
    RET --> GD[Grade retrieved documents]
    GD -->|insufficient, retries remain| RW[Rewrite query]
    RW --> RET
    GD -->|sufficient| GEN[Generate grounded answer]
    GEN --> GA[Grade answer: groundedness]
    GA -->|needs repair, retries remain| RW
    GA -->|passes| H[Human review / approval]
    H -->|approve| OUT[Deliver answer]
    H -->|request changes| RW
    C --> OUT
```

The graph state and conditional edges are explicit. Configure a persistent LangGraph checkpointer and reuse a thread ID to resume after a clarification or review interrupt. Human review is a delivery gate: a generated answer is not returned as approved until a reviewer approves it.

## Setup

Requires Python 3.11 or newer. From this directory:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env  # PowerShell; use `cp` on macOS/Linux
```

Set `LLM_API_KEY` and select a model in `.env`. Never commit `.env` or private source documents. The default adapters use OpenAI-compatible chat and embedding models; change `llm.py` to use another provider.

Build a local Chroma index from files in `data/raw/`:

```bash
agentic-rag-index --source data/raw --persist-dir data/index
```

Launch the starter UI with `streamlit run src/agentic_rag/ui/app.py`. The application and graph modules are intentional extension points; wire your chosen provider, persistence, and review channel before using the scaffold for real answers.

## Example query paths

| Branch | Example | Expected behavior |
|---|---|---|
| General chat | “Hello! What can you help me with?” | Respond conversationally without retrieval. |
| Out of scope | “What will the weather be in Cairo next year?” | Explain that the project corpus cannot answer it; do not invent facts. |
| Clarification | “Can you explain the policy?” | Ask which policy or topic, then resume using the same conversation thread. |
| Retrieval / direct QA | “What is the refund window?” | Retrieve relevant source passages and answer with citations. |
| Complex retrieval | “Compare the refund and exchange rules and list their exceptions.” | Retrieve evidence for both parts, synthesize, and check groundedness. |
| Low-quality retrieval | “What does the handbook say about orbital elevators?” | Retry with a refined query up to `MAX_RETRIES`; then report insufficient evidence. |

## Human-in-the-loop (HITL)

The graph should pause at `clarify` when required details are missing and at `review` before an answer is delivered. Persist graph state with a checkpointer, assign a stable `thread_id`, and resume with the user's clarification or reviewer decision. Reviewer decisions should be explicit (`approve` or `revise`) and revisions should return to retrieval/generation with feedback. Keep the review identity and decision in state for auditability. See `src/agentic_rag/graph/nodes/clarify.py`, `review.py`, and `builder.py` for integration points.

## Evaluation

Place router examples in `data/eval/router.jsonl` and QA examples with gold answers in `data/eval/qa.jsonl`. Each JSONL row should be a JSON object; QA rows should include `question`, `gold_answer`, and optionally `source_ids`. Run `agentic-rag-eval --dataset data/eval/qa.jsonl` after implementing the runner. Track routing accuracy, retrieval recall, answer correctness/faithfulness, retry counts, human-review outcomes, and latency by path.

## Project layout

See the source tree for focused modules. Add raw documents locally under `data/raw/`; large/private data and generated indexes are ignored by Git. Keep notebooks exploratory and move reusable code into `src/agentic_rag/`.
