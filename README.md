<div align="center">

# 🧠 Agentic RAG — C++ DSA Teaching Assistant

**A Stateful, Multi-Step, Human-Reviewed RAG Tutor for Data Structures & Algorithms in C++**
*LangGraph Orchestration, Code-Aware FAISS Retrieval, 3-Gate Human-in-the-Loop (HITL), `g++` Syntax Verification & Next.js Interactive Trace UI*

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2.74-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![LangChain](https://img.shields.io/badge/LangChain-0.3.19-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://www.langchain.com/)
[![FAISS](https://img.shields.io/badge/Vector%20Store-FAISS%20CPU-0467DF?style=for-the-badge)](https://github.com/facebookresearch/faiss)
[![FastAPI](https://img.shields.io/badge/API-FastAPI%20%2B%20SSE-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Frontend-Next.js%2016.5-000000?style=for-the-badge&logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19.3-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![C++17](https://img.shields.io/badge/Syntax%20Check-g%2B%2B%20C%2B%2B17-00599C?style=for-the-badge&logo=cplusplus&logoColor=white)](https://isocpp.org/)
[![CI](https://img.shields.io/badge/CI-Pytest%20%2B%20Ruff%20%2B%20Playwright-2EA44F?style=for-the-badge&logo=githubactions&logoColor=white)](.github/workflows/ci.yml)

[Overview](#-overview) • [Team](#-team) • [Start Here](#start-here) • [Architecture](#️-system-architecture) • [Execution & Data Flows](#-execution--data-flows) • [File-by-File Deep Dive](#-file-by-file-deep-dive) • [API & SSE Reference](#-http--sse-api-reference) • [Evaluation & Checks](#-evaluation--automated-checks)

</div>

---

## 📖 Overview

**Agentic RAG** is a stateful **Data Structures & Algorithms (DSA) Teaching Assistant for C++** built with **LangChain**, **LangGraph**, **FAISS**, **FastAPI**, and **Next.js**. Unlike a single-pass retrieve-and-generate pipeline, it acts as a **TA rather than a problem solver**: it routes intent, asks clarifying questions when a prompt is ambiguous, gives progressive hints without leaking full solutions, verifies generated C++ code syntax with `g++ -fsyntax-only`, and pauses for human confirmation or TA review before delivering sensitive answers.

Every subsystem is designed around groundedness, academic integrity, and observability:

1. **Conditional Routing & Cyclic Self-Correction ([`src/agentic_rag/graph/`](src/agentic_rag/graph/))** — A LangGraph `StateGraph` routes queries into `chat`, `out_of_scope`, `clarify`, or `retrieve` branches. Knowledge queries pass through a **retrieval loop** (`retrieve` → `grade_docs` → `rewrite`) and an **answer loop** (`generate` → `check_code` → `grade_answer` → `rewrite`), bounded by `MAX_RETRIES`.
2. **Three-Gate Human-in-the-Loop (HITL) & Persistent Memory ([`checkpoint.py`](src/agentic_rag/graph/checkpoint.py))** — Uses `SqliteSaver` (`data/checkpoints.sqlite`) to persist `current_problem` and `hint_level` across turns and pause via LangGraph `interrupt` at three points: **Clarification** (`ask_user`), **Academic-Integrity Solution Gate** (`solution_gate`), and **TA Review** (`review`).
3. **Code-Aware Ingestion & Filtered FAISS Retrieval ([`ingestion/`](src/agentic_rag/ingestion/), [`retrieval/`](src/agentic_rag/retrieval/))** — Chunks markdown, PDFs, and team-written problems without splitting fenced C++ code blocks, caches embeddings on disk, saves an atomic FAISS index with `index_meta.json`, and filters out `section="solution"` chunks during `hint` mode to prevent solution leakage.
4. **Safe C++17 Syntax Verification ([`cpp_check.py`](src/agentic_rag/tools/cpp_check.py))** — Extracts C++ code blocks from generated answers and runs `g++ -std=c++17 -fsyntax-only -Wall` inside a temporary directory with a timeout, catching compile errors before delivery without ever executing untrusted code.
5. **FastAPI SSE Server & Next.js Trace UI ([`api/`](src/agentic_rag/api/), [`web/`](web/))** — Streams node updates and HITL interrupt payloads over Server-Sent Events (`POST /threads/{thread_id}/messages` and `/resume`) to a Next.js 16 + Tailwind + GSAP interface featuring syntax-highlighted C++, `[n]` source citations, a live `TracePanel`, Student/TA role toggle, and accessible pause panels. Includes `FAKE_MODE=true` for zero-cost local development and E2E testing.

---

## 👥 Team

| # | Name | Role / Areas |
| --- | --- | --- |
| 1 | Omar | CI & test fakes, ingestion/chunking/FAISS indexing, router, query rewriter, evaluation |
| 2 | Abdulrahman | State contract & graph skeleton, filtered retriever & baseline, chat/refusal, C++ syntax checker, serving & web app |
| 3 | Ziad | Config & LLM factory, data download & PDF parsing, clarify & solution-gate pauses, document & answer graders, generator |

> [!IMPORTANT]
> Keep `LLM_API_KEY` and any private data strictly in your local, git-ignored `.env` (copied from `.env.example`). Never commit `.env`, `data/raw/`, `data/index/`, or `data/checkpoints.sqlite`.

---

## Start here

### Choose your starting point

| If you need to… | Start with… |
| --- | --- |
| Run the full app with real LLMs and FAISS index | [Prepare a fresh checkout](#prepare-a-fresh-checkout), build the index, then run the API and Next.js web app. |
| Run the app or UI without an API key or index | Start the API with `FAKE_MODE=true` and launch `web/`. |
| Inspect how queries flow through the graph | Read [Flow 1: LangGraph State Machine](#flow-1-langgraph-state-machine--conditional-routing) and [Choose a help mode](#choose-a-help-mode). |
| Run evaluation against `agentic` vs `baseline` | See [Evaluation & Automated Checks](#-evaluation--automated-checks). |
| Modify nodes, prompts, or UI components | Use [Software map](#software-map) and [File-by-File Deep Dive](#-file-by-file-deep-dive). |

### Prepare a fresh checkout

1. **Clone the repository and create a Python 3.11–3.12 virtual environment:**

   ```bash
   git clone <your-repo-url>
   cd NLP-RAG-Project
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

2. **Install Python dependencies (including dev tools):**

   ```bash
   python -m pip install --upgrade pip
   pip install -e ".[dev]"
   ```

3. **Configure environment variables:**

   ```powershell
   Copy-Item .env.example .env   # PowerShell (use `cp .env.example .env` on macOS/Linux)
   ```

   Edit `.env` and set `LLM_API_KEY` (defaults to NVIDIA's hosted API `https://integrate.api.nvidia.com/v1` with `nvidia/nemotron-3.5-super-vl-120b-a12b` and `nvidia/nemotron-3.5-embed-1b`; also supports `LLM_PROVIDER=openai`).

4. **Download the corpus and build the FAISS index:**

   ```bash
   python scripts/download_data.py
   agentic-rag-index
   ```

   This loads `cp-algorithms`, `C++ Core Guidelines`, free PDF textbooks in `data/raw/`, and the 30 team-written problems in `data/problems/`, cleans and chunks them, and writes `data/index/` (`index.faiss`, `index.pkl`, `index_meta.json`).

5. **Start the FastAPI backend and Next.js frontend (two terminals):**

   ```bash
   # Terminal 1 (from repo root)
   agentic-rag-api
   # Or without an API key / index:
   # PowerShell: $env:FAKE_MODE="true"; agentic-rag-api
   # bash:       FAKE_MODE=true agentic-rag-api
   ```

   ```bash
   # Terminal 2 (from web/)
   cd web
   Copy-Item .env.example .env.local   # PowerShell (or `cp .env.example .env.local`)
   npm install
   npm run dev                         # http://localhost:3000
   ```

### Connect and verify

1. **Check LLM & embedding connectivity** (when using real keys):
   ```bash
   python scripts/check_llm_connection.py
   python scripts/check_llm_connection.py --list-models
   ```
2. **Verify the API health endpoint:**
   Open `http://localhost:8000/health` and expect `{"ok": true, "index_loaded": true, "fake_mode": false}` (or `fake_mode: true` when running scripted fakes).
3. **Run the retrieval smoke test:**
   ```bash
   python scripts/smoke_test.py
   ```
4. **Open the web UI** at `http://localhost:3000`. Note that with `REVIEW_ALL_ANSWERS=true` (default), every generated answer pauses at `review` until approved in the **TA** view (`Student / TA` toggle). Set `REVIEW_ALL_ANSWERS=false` in `.env` to deliver `explain` and `hint` answers directly while still reviewing `full_solution` and `debug`.

### Choose a help mode

| Help Mode | Example Query | What the Assistant Does |
| --- | --- | --- |
| `explain` | *"What is a dangling pointer in C++?"* | Explains the concept grounded in retrieved material with `[n]` citations and a short example. |
| `hint` | *"Give me a hint for reversing a linked list in C++."* | Gives a conceptual hint **without code** (`section="solution"` chunks excluded). Follow-ups advance `hint_level` (`1 → 2 → 3`). |
| `full_solution` | *"Just give me the full solution."* | Pauses at `solution_gate` if `hint_level == 0` to confirm; generates commented C++17 code, verifies syntax with `g++`, and requires TA `review`. |
| `debug` | *"Why does this segfault? `<code>`"* | Inspects `student_code` (or asks via `clarify` if missing), retrieves relevant pitfalls/docs, explains the bug, and routes through TA `review`. |

### Example query paths

| Branch | Example | Expected Graph Behavior |
| --- | --- | --- |
| General chat | *"Hello! What can you help me with?"* | `router` → `chat` → `END` (conversational reply, no retrieval). |
| Out of scope | *"What will the weather be in Cairo next year?"* | `router` → `chat` (template refusal; never invents facts). |
| Clarification | *"My code doesn't work."* | `router` → `make_clarifying_question` → `ask_user` (⏸ pauses for missing code/error) → resumes back to `router`. |
| Direct / complex retrieval | *"Compare Dijkstra and Bellman-Ford."* | `router` → `retrieve` → `grade_docs` → `generate` → `check_code` → `grade_answer` → (`review` →) `deliver`. |
| Low-quality retrieval | *"What does the handbook say about orbital elevators?"* | `grade_docs` fails → `rewrite` → `retrieve` up to `MAX_RETRIES`, then marks `low_confidence=True` / reports insufficient evidence. |

---

## Software map

| Feature | Follow the code | State to inspect | Automated check |
| --- | --- | --- | --- |
| Configuration & LLM factory | `config.py` → `llm.py` (`get_llm(role)`, `get_embeddings()`) | `Settings` fields | `test_llm.py` |
| Ingestion & FAISS indexing | `loaders.py` → `pdf.py` → `clean.py` → `chunking.py` → `build_index.py` | `index_meta.json`, `CleaningReport` | `test_loaders.py`, `test_pdf.py`, `test_clean.py`, `test_chunking.py`, `test_build_index.py`, `test_pipeline2.py` |
| Filtered retrieval & baseline | `retrieval/store.py` → `nodes/baseline.py` | `exclude_sections`, `doc_types`, `search_type` | `test_store.py`, `test_retrieve_node.py` |
| Routing & HITL gates | `nodes/router.py` → `edges.py` → `nodes/clarify.py`, `nodes/solution_gate.py`, `nodes/chat.py` | `route`, `help_mode`, `route_confidence`, `clarification` | `test_router.py`, `test_pipeline3.py` |
| Retrieval self-correction | `nodes/retrieve.py` → `nodes/grade_docs.py` → `nodes/rewrite.py` | `documents`, `doc_grade`, `search_query`, `retry_count` | `test_grade_docs.py`, `test_rewrite.py`, `test_pipeline4.py` |
| Generation & C++ verification | `nodes/generate.py` → `tools/cpp_check.py` → `nodes/check_code.py` → `nodes/grade_answer.py` | `answer`, `sources`, `code_check`, `answer_grade` | `test_generate.py`, `test_cpp_check.py`, `test_grade_answer.py`, `test_pipeline5.py` |
| Persistence & TA review | `graph/checkpoint.py` → `nodes/review.py` → `nodes/deliver.py` | `current_problem`, `hint_level`, `review_decision` | `test_checkpoint.py`, `test_review_deliver.py`, `test_graph_hitl.py`, `test_pipeline6.py` |
| FastAPI SSE & Next.js UI | `api/server.py`, `api/streaming.py` → `web/lib/sse.ts`, `web/hooks/useTutor.ts` | `/threads/{id}/state`, SSE `node` / `interrupt` events | `test_api.py`, `test_api_fake.py`, `test_api_serialization.py`, `web/e2e/*.spec.ts` |
| Evaluation harness | `evaluation/harness.py`, `evaluation/run_eval.py` | `docs/results/runs/<run_id>.jsonl` | `test_evaluation_harness.py`, `test_run_eval_cli.py`, `test_eval_datasets.py` |

## Troubleshooting

| Symptom | Where to look |
| --- | --- |
| `IndexNotFoundError` or `IndexModelMismatchError` | Run `agentic-rag-index` to build `data/index/`. If `EMBED_MODEL` changed in `.env`, you must rebuild the index so `index_meta.json` matches. |
| `409 Conflict: Thread is paused; resume it first.` | The thread hit a LangGraph `interrupt` (`clarification`, `solution_gate`, or `review`). Call `POST /threads/{id}/resume` or use the pause panel in the UI. |
| Answers wait for TA approval on every question | `REVIEW_ALL_ANSWERS=true` is enabled by default for demos. Toggle to **TA** in the web UI to approve/revise, or set `REVIEW_ALL_ANSWERS=false` in `.env`. |
| `code_check` reports `g++ not found` | Install `g++` (MinGW/MSYS2 on Windows, `build-essential` on Linux, Xcode CLT on macOS) or adjust `CPP_COMPILER` in `.env`. |
| `403 Forbidden` logs from LangSmith | Keep `LANGSMITH_TRACING=false` in `.env` unless you have a valid `LANGSMITH_API_KEY`. |
| Want to test UI/API without spending API credits | Run the API with `FAKE_MODE=true` (`ScriptedFakeRuntime`) and `MemorySaver`—no `LLM_API_KEY` or FAISS index required. |

---

## 🗂️ Table of Contents

- [Start here](#start-here)
- [Software map](#software-map)
- [Troubleshooting](#troubleshooting)

1. [System Architecture](#️-system-architecture)
   - [High-Level Topology](#1-high-level-topology)
   - [Knowledge Base & Corpus Composition](#2-knowledge-base--corpus-composition)
   - [Configuration & Environment Variables](#3-configuration--environment-variables)
2. [Execution & Data Flows](#-execution--data-flows)
   - [Flow 1: LangGraph State Machine & Conditional Routing](#flow-1-langgraph-state-machine--conditional-routing)
   - [Flow 2: Human-in-the-Loop (HITL) Interrupt & SSE Resume](#flow-2-human-in-the-loop-hitl-interrupt--sse-resume)
   - [Flow 3: Code-Aware Ingestion & Filtered Retrieval](#flow-3-code-aware-ingestion--filtered-retrieval)
3. [File-by-File Deep Dive](#-file-by-file-deep-dive)
   - [Repository Map](#repository-map)
   - [Core Package (`src/agentic_rag/`)](#core-package-srcagentic_rag)
   - [Next.js Frontend (`web/`)](#nextjs-frontend-web)
   - [Scripts, Docs & Tests](#scripts-docs--tests)
4. [HTTP & SSE API Reference](#-http--sse-api-reference)
5. [Evaluation & Automated Checks](#-evaluation--automated-checks)

---

## 🏗️ System Architecture

### 1. High-Level Topology

```mermaid
flowchart LR
    subgraph Client["Next.js 16 Frontend (web/, Port 3000)"]
        UI["Chat.tsx + TracePanel.tsx"]
        PANELS["ClarifyBox / SolutionGate / ReviewPanel"]
        HOOK["useTutor.ts + sse.ts (POST SSE)"]
    end

    subgraph API["FastAPI Server (src/agentic_rag/api/, Port 8000)"]
        ROUTES["/health, /threads, /messages, /resume, /state"]
        STREAM["graph_event_stream() -> SSE (node, interrupt)"]
        FAKE["ScriptedFakeRuntime (FAKE_MODE=true)"]
    end

    subgraph Graph["LangGraph Orchestrator (src/agentic_rag/graph/)"]
        STATE["GraphState + SqliteSaver (data/checkpoints.sqlite)"]
        NODES["13 Nodes: Router, Clarify, Gate, Retrieve, Grade, Rewrite, Generate, CheckCode, Review, Deliver"]
    end

    subgraph Infra["External & Local Backends"]
        LLM["NVIDIA API / OpenAI (Chat & Embeddings)"]
        FAISS["FAISS Index (data/index/)"]
        GPP["g++ -std=c++17 -fsyntax-only"]
    end

    UI <--> HOOK
    PANELS <--> HOOK
    HOOK -- "HTTP + SSE" --> ROUTES
    ROUTES <--> STREAM
    STREAM <--> NODES
    API -. "FAKE_MODE=true" .-> FAKE
    NODES <--> STATE
    NODES <--> LLM
    NODES <--> FAISS
    NODES --> GPP
```

### 2. Knowledge Base & Corpus Composition

The corpus combines legally free C++ / DSA references with team-authored problems and a strictly isolated held-out evaluation split (`scripts/check_heldout_leakage.py` enforces zero leakage into the index):

| Source | Format | `doc_type` | Notes |
| --- | --- | --- | --- |
| **cp-algorithms** (`data/raw/cpalgo/`) | Markdown | `explanation` | Algorithm explanations & C++ implementations (CC BY-SA 4.0) |
| **C++ Core Guidelines** (`data/raw/guidelines/`) | Markdown | `guideline` | Modern C++ best practices and pitfalls (`isocpp/CppCoreGuidelines`) |
| **Free DSA / C++ Textbooks** (`data/raw/cph/`, `ods/`, etc.) | PDF | `book` | *Competitive Programmer's Handbook*, *Open Data Structures (C++)*, etc. |
| **Team-Written Problem Set** (`data/problems/`) | Markdown | `problem` | **30** problems with statement, topic, difficulty, 3 graded hints (`hint_1..3`), and `solution` |
| **Evaluation Datasets** (`data/eval/`) | JSONL / JSON | — | `router.jsonl`, `qa.jsonl`, `retrieval_queries.json` (includes `in_corpus` & `held_out` splits) |

### 3. Configuration & Environment Variables

All runtime settings are centralized in [`src/agentic_rag/config.py`](src/agentic_rag/config.py) and loaded from `.env`:

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLM_PROVIDER` | `nvidia` | `nvidia` (`https://integrate.api.nvidia.com/v1`) or `openai` |
| `LLM_API_KEY` | `""` | API key for chat & embedding calls |
| `MODEL_NAME` / `ROUTER_MODEL` / `GRADER_MODEL` / `JUDGE_MODEL` | `nvidia/nemotron-3.5-super-vl-120b-a12b` | Per-role LLM selection |
| `EMBED_MODEL` | `nvidia/nemotron-3.5-embed-1b` | Embedding model (must match `index_meta.json`) |
| `MAX_RETRIES` | `2` | Shared retry budget across retrieval and answer loops |
| `MAX_HINT_LEVEL` | `3` | Maximum progressive hint depth (`1 → 3`) |
| `REVIEW_ALL_ANSWERS` | `true` | If `true`, all answers route through `review`; if `false`, only `full_solution` and `debug` do |
| `ROUTER_CONFIDENCE_THRESHOLD` | `0.70` | Minimum confidence before requesting clarification |
| `ANSWER_GROUNDEDNESS_THRESHOLD` | `0.70` | Minimum groundedness score to pass `grade_answer` |
| `TOP_K` / `FETCH_K` / `SEARCH_TYPE` | `4` / `40` / `similarity` | FAISS retrieval count, candidate pool, and `similarity` vs `mmr` |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `1000` / `150` | Code-aware splitter parameters |
| `INDEX_DIR` / `CHECKPOINT_PATH` | `data/index` / `data/checkpoints.sqlite` | Local FAISS directory and SQLite checkpointer path |
| `CPP_COMPILER` / `CPP_STD` / `COMPILE_TIMEOUT` | `g++` / `c++17` / `10` | Syntax-only C++ verification settings |
| `FAKE_MODE` | `false` | Enables `ScriptedFakeRuntime` + `MemorySaver` in FastAPI |

---

## 🔄 Execution & Data Flows

### Flow 1: LangGraph State Machine & Conditional Routing

Per-turn fields reset via `new_turn_input()` while `current_problem` and `hint_level` persist in `GraphState` across turns within the same `thread_id`.

```mermaid
flowchart TD
    START([START]) --> ROUTER[router]

    ROUTER -->|chat / out_of_scope| CHAT[chat]
    CHAT --> END1([END])

    ROUTER -->|clarify| MCQ[make_clarifying_question]
    MCQ --> ASK["ask_user (⏸ HITL interrupt)"]
    ASK --> ROUTER

    ROUTER -->|"full_solution & hint_level == 0"| GATE["solution_gate (⏸ HITL interrupt)"]
    GATE --> RET[retrieve]
    ROUTER -->|clear C++ query| RET

    RET --> GD[grade_docs]
    GD -->|passed| GEN[generate]
    GD -->|"failed & retry_count < MAX_RETRIES"| RW[rewrite]
    GD -->|"failed & retries exhausted"| GEN
    RW --> RET

    GEN --> CC[check_code]
    CC --> GA[grade_answer]
    GA -->|"failed & retry_count < MAX_RETRIES"| RW
    GA -->|"passed & (full_solution / debug / REVIEW_ALL_ANSWERS)"| REV["review (⏸ HITL interrupt)"]
    GA -->|"passed & no review required"| DEL[deliver]

    REV -->|revise| RW
    REV -->|approve / edit| DEL
    DEL --> END2([END])
```

### Flow 2: Human-in-the-Loop (HITL) Interrupt & SSE Resume

```mermaid
sequenceDiagram
    autonumber
    actor User as Student / TA (web/)
    participant API as FastAPI (server.py)
    participant Graph as LangGraph + SqliteSaver

    User->>API: POST /threads
    API-->>User: 200 OK { thread_id }

    User->>API: POST /threads/{id}/messages { question }
    API->>Graph: graph.stream(new_turn_input(question), stream_mode="updates")
    loop Each completed node
        Graph-->>API: node update + trace line
        API-->>User: SSE event: node { node, trace, summary, update }
    end

    alt Graph hits interrupt() (clarification / solution_gate / review)
        Graph-->>API: __interrupt__
        API-->>User: SSE event: interrupt { kind, ...payload }
        Note over User,API: Thread is paused; sending /messages returns 409 Conflict
        User->>API: POST /threads/{id}/resume { value }
        API->>Graph: graph.stream(Command(resume=value), ...)
        Graph-->>API: SSE node events -> END
    end
```

### Flow 3: Code-Aware Ingestion & Filtered Retrieval

1. **Load (`loaders.py`, `pdf.py`)**: Reads markdown (`cp-algorithms`, `CppCoreGuidelines`, `data/problems/`) and PDFs (detecting monospace code blocks), attaching `ChunkMetadata` (`chunk_id`, `doc_id`, `source_id`, `title`, `heading`, `section`, `doc_type`, `page_start`).
2. **Clean & Chunk (`clean.py`, `chunking.py`)**: Normalizes text and splits into ~`1000`-char chunks (`150` overlap) while keeping fenced C++ code blocks intact.
3. **Embed & Save (`build_index.py`)**: Wraps embeddings in `CacheBackedEmbeddings` (`data/cache/embeddings/`), retries transient API errors with exponential backoff, verifies unit-length vectors, and atomically writes `index.faiss`, `index.pkl`, and `index_meta.json`.
4. **Filtered Retrieval (`store.py`, `retrieve.py`)**: Loads FAISS with model-mismatch protection (`IndexModelMismatchError`), fetches `FETCH_K=40` candidates, and post-filters metadata (notably excluding `section="solution"` in `hint` mode).

---

## 📁 File-by-File Deep Dive

### Repository Map

```text
NLP-RAG-Project/
├── .env.example                 # Environment template (NVIDIA / OpenAI, thresholds, paths)
├── .github/workflows/ci.yml     # CI: Python (ruff + pytest), Web (lint + build), E2E (Playwright)
├── pyproject.toml               # Dependencies & CLI entry points (agentic-rag-index/eval/api)
├── data/
│   ├── problems/                # 30 team-written C++ DSA problems (committed)
│   ├── eval/                    # router.jsonl, qa.jsonl, retrieval_queries.json
│   ├── raw/                     # Downloaded textbooks, cp-algorithms, Core Guidelines (gitignored)
│   ├── cache/                   # Cached embedding vectors (gitignored)
│   └── index/                   # Built FAISS index + index_meta.json (gitignored)
├── docs/
│   ├── CONTRACT.md              # Shared schemas, node rules, API & TypeScript contract
│   ├── PROJECT_PLAN.md          # 9-pipeline project plan & progress tracker
│   ├── adr/                     # Architecture Decision Records (0001–0007)
│   ├── decisions/               # Stage-level technical decision logs
│   └── results/                 # Chunking, normalization, search-type & baseline benchmarks
├── scripts/                     # Data download, LLM check, smoke test, leakage & retrieval comparisons
├── src/agentic_rag/             # Core Python package
├── tests/                       # Unit, node, pipeline integration, API & live tests
└── web/                         # Next.js 16 + React 19 + TypeScript + Tailwind + GSAP frontend
```

### Core Package (`src/agentic_rag/`)

| Module | Key Files | Responsibility |
| --- | --- | --- |
| **Root** | [`config.py`](src/agentic_rag/config.py), [`llm.py`](src/agentic_rag/llm.py), [`errors.py`](src/agentic_rag/errors.py) | `Settings` dataclass, `get_llm(role)` / `get_embeddings()`, custom index/config errors |
| **Ingestion** | [`loaders.py`](src/agentic_rag/ingestion/loaders.py), [`pdf.py`](src/agentic_rag/ingestion/pdf.py), [`clean.py`](src/agentic_rag/ingestion/clean.py), [`chunking.py`](src/agentic_rag/ingestion/chunking.py), [`build_index.py`](src/agentic_rag/ingestion/build_index.py) | Document loading, PDF monospace code detection, cleaning, code-aware chunking, cached FAISS build (`agentic-rag-index`) |
| **Retrieval** | [`store.py`](src/agentic_rag/retrieval/store.py) | FAISS loader, `IndexModelMismatchError` guard, metadata post-filtering (`exclude_sections`, `doc_types`) |
| **Tools** | [`cpp_check.py`](src/agentic_rag/tools/cpp_check.py) | `extract_cpp_blocks()` + `syntax_check()` (`g++ -std=c++17 -fsyntax-only -Wall`, 20k char cap, no execution) |
| **Graph Core** | [`state.py`](src/agentic_rag/graph/state.py), [`schemas.py`](src/agentic_rag/graph/schemas.py), [`edges.py`](src/agentic_rag/graph/edges.py), [`builder.py`](src/agentic_rag/graph/builder.py), [`checkpoint.py`](src/agentic_rag/graph/checkpoint.py), [`payloads.py`](src/agentic_rag/graph/payloads.py) | `GraphState`, Pydantic structured outputs, conditional routing, `build_graph()` & `build_baseline_graph()`, SQLite/Memory checkpointers |
| **Graph Nodes** | [`nodes/`](src/agentic_rag/graph/nodes/) (`router.py`, `chat.py`, `clarify.py`, `solution_gate.py`, `retrieve.py`, `grade_docs.py`, `rewrite.py`, `generate.py`, `check_code.py`, `grade_answer.py`, `review.py`, `deliver.py`, `baseline.py`) | Single-purpose graph nodes; paired with role-specific prompts in [`prompts/`](src/agentic_rag/graph/prompts/) |
| **API** | [`server.py`](src/agentic_rag/api/server.py), [`streaming.py`](src/agentic_rag/api/streaming.py), [`models.py`](src/agentic_rag/api/models.py), [`state.py`](src/agentic_rag/api/state.py), [`serialize.py`](src/agentic_rag/api/serialize.py), [`middleware.py`](src/agentic_rag/api/middleware.py), [`fake.py`](src/agentic_rag/api/fake.py) | FastAPI app (`agentic-rag-api`), SSE framing, request-ID logging, `ScriptedFakeRuntime` |
| **Evaluation** | [`harness.py`](src/agentic_rag/evaluation/harness.py), [`run_eval.py`](src/agentic_rag/evaluation/run_eval.py), [`records.py`](src/agentic_rag/evaluation/records.py), [`metrics.py`](src/agentic_rag/evaluation/metrics.py) | Deterministic evaluation runner (`agentic-rag-eval`), JSONL `RunRecord` output in `docs/results/runs/` |

### Next.js Frontend (`web/`)

| File | Responsibility |
| --- | --- |
| [`app/page.tsx`](web/app/page.tsx), [`app/layout.tsx`](web/app/layout.tsx) | Main split-pane layout, **Student / TA** mode toggle, pause panel slots |
| [`hooks/useTutor.ts`](web/hooks/useTutor.ts) | Client state machine (`ask`, `resume`, `newProblem`, active thread & trace) |
| [`lib/api.ts`](web/lib/api.ts), [`lib/sse.ts`](web/lib/sse.ts), [`lib/types.ts`](web/lib/types.ts) | Typed API client, `POST` SSE stream parser, TypeScript mirror of `docs/CONTRACT.md` |
| [`components/Chat.tsx`](web/components/Chat.tsx), [`components/TracePanel.tsx`](web/components/TracePanel.tsx) | Markdown + `highlight.js` C++ rendering, `[n]` citations, live node trace & badges |
| [`components/ClarifyBox.tsx`](web/components/ClarifyBox.tsx), [`components/SolutionGate.tsx`](web/components/SolutionGate.tsx), [`components/ReviewPanel.tsx`](web/components/ReviewPanel.tsx) | Accessible HITL pause panels for clarification, hint-vs-solution gate, and TA review (`approve` / `edit` / `revise`) |
| [`e2e/`](web/e2e/) (`clarification.spec.ts`, `solution-gate.spec.ts`, `review.spec.ts`) | Playwright E2E tests running against the API in `FAKE_MODE=true` |

### Scripts, Docs & Tests

- **`scripts/`**: [`download_data.py`](scripts/download_data.py), [`check_llm_connection.py`](scripts/check_llm_connection.py), [`smoke_test.py`](scripts/smoke_test.py), [`ingest_report.py`](scripts/ingest_report.py), [`compare_retrieval.py`](scripts/compare_retrieval.py), [`compare_search_types.py`](scripts/compare_search_types.py), [`validate_eval_datasets.py`](scripts/validate_eval_datasets.py), [`check_heldout_leakage.py`](scripts/check_heldout_leakage.py).
- **`docs/`**: [`CONTRACT.md`](docs/CONTRACT.md), [`PROJECT_PLAN.md`](docs/PROJECT_PLAN.md), [`evaluation.md`](docs/evaluation.md), [`hitl.md`](docs/hitl.md), [`prompt_injection.md`](docs/prompt_injection.md), plus ADRs in `docs/adr/`, stage decisions in `docs/decisions/`, and benchmark plots/CSVs in `docs/results/`.
- **`tests/`**: 39 test modules covering unit tests, node tests with [`fakes.py`](tests/fakes.py) (`FakeLLM`, `FakeRetriever`), pipeline integration tests (`test_pipeline1.py`–`test_pipeline6.py`), API tests, and `@pytest.mark.live` checks.

---

## 🌐 HTTP & SSE API Reference

Defined in [`src/agentic_rag/api/server.py`](src/agentic_rag/api/server.py) and [`src/agentic_rag/api/models.py`](src/agentic_rag/api/models.py).

| Method & Path | Request Body | Response | Notes |
| --- | --- | --- | --- |
| `GET /health` | — | `{ ok, index_loaded, fake_mode }` | Health & index readiness check |
| `POST /threads` | — | `{ thread_id }` | Allocates a new UUID conversation thread |
| `POST /threads/{thread_id}/messages` | `{ question }` | `text/event-stream` (`node`, `interrupt`) | Starts a new turn; returns `409` if thread is paused |
| `POST /threads/{thread_id}/resume` | `{ value }` | `text/event-stream` (`node`, `interrupt`) | Resumes a pending HITL interrupt (`clarification`, `solution_gate`, or `review`); returns `409` if not paused |
| `GET /threads/{thread_id}/state` | — | `{ summary, next, pending, trace }` | Inspects current thread summary, next nodes, pending interrupt payload, and trace |

---

## 📊 Evaluation & Automated Checks

### Running Evaluations

```bash
# Validate evaluation JSONL datasets and ensure zero held-out leakage
python scripts/validate_eval_datasets.py
python scripts/check_heldout_leakage.py

# Run deterministic evaluation harness (outputs docs/results/runs/<run_id>.jsonl)
agentic-rag-eval run --graph agentic --dataset data/eval/qa.jsonl
agentic-rag-eval run --graph baseline --dataset data/eval/qa.jsonl --split held_out
```

### Automated Test & Lint Suites (Matching [`.github/workflows/ci.yml`](.github/workflows/ci.yml))

| Suite | Command | What It Verifies |
| --- | --- | --- |
| **Python Lint** | `ruff check .` | Formatting, imports, and lint rules across `src/`, `tests/`, `scripts/` |
| **Python Unit & Integration** | `pytest -m "not live and not e2e"` | Ingestion, retrieval, graph nodes, `g++` syntax checks, HITL interrupts, FastAPI & SSE (uses `tests/fakes.py`) |
| **Live LLM Check** *(manual)* | `pytest -m live` | Real API routing smoke tests (requires `LLM_API_KEY`) |
| **Web Lint & Build** | `cd web && npm run lint && npm run build` | ESLint, TypeScript types, and Next.js production bundle |
| **Playwright E2E** | `cd web && npm run e2e` | Chromium tests exercising `clarification`, `solution-gate`, and `review` panels against `FAKE_MODE=true` |
