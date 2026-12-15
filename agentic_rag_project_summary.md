# Agentic RAG Course Project: Chat Summary

> Paste this file into a new Claude chat and say: "Continue from this summary." The repo is already scaffolded. The whole work plan (9 pipelines, who does each stage, datasets, contracts, schedule) is in `docs/PROJECT_PLAN.md`.

---

## 1. Project Specification (from the uploaded PDF)

**Goal:** Build an Agentic RAG system in Python with **LangChain + LangGraph**, for a real-world domain of the group's choice. It must be stateful, multi-step, and not a single-pass retrieve-and-generate pipeline.

**Team:** 3 students (Omar, Abdulrahman, Ziad). Shared GitHub repo, and every member commits and pushes from a personal GitHub account. Grades are individual, based on commits, PRs, reviews, and verifiable contributions. If only one person uploads the code, that person gets 100% of the implementation mark and the others do not get the full grade.

**Technical requirements**
1. **Custom domain and knowledge base:** ingest a relevant dataset into a vector store.
2. **Conditional routing:** LangGraph conditional edges that distinguish domain-specific queries (need retrieval), general conversation, and out-of-scope requests. Routing is based on intent, complexity, and data source.
3. **Iterative feedback and self-correction:** a cyclic graph with an evaluator node that assesses retrieved docs or the generated answer. If quality is below threshold, refine the query and re-retrieve, with a **max retry counter**.
4. **Human-in-the-loop (HITL):** LangGraph checkpointing plus `interrupt` to pause at key points (approval before sensitive actions, clarification before retrieval, reviewer approval before delivery).
5. **User interface:** interactive, clearly showing routing choices, refinement steps, and HITL pause/resume states.

**Deliverables**
- **A. GitHub repo:** clean modular code (ingestion, state, nodes, edges, prompts, UI separated), README with architecture diagrams, setup, `.env.example`, sample queries for each branch and the HITL interrupt, clean commit history and PRs with roughly equal contributions.
- **B. PDF technical report:**
  1. Title page and team contribution matrix (names, GitHub usernames, contributions)
  2. Problem definition and domain motivation (why single-pass RAG is inadequate)
  3. System architecture and LangGraph workflow (diagram of state, nodes, edges, loops, interrupts, design rationale)
  4. Technical challenges and solutions
  5. Experimental evaluation and case studies (retrieval relevance, faithfulness, groundedness, latency per route, screenshots of routing, self-correction, HITL)
  6. Limitations and future work

---

## 2. Chosen Domain: DSA Teaching Assistant for C++

> **A DSA teaching assistant for C++ that explains concepts, gives step-by-step hints, and only reveals full solutions after confirmation and review.**

**A TA, not a problem solver.** A plain LLM can already solve standard DSA problems. This project's value is grounded explanations with citations, hints that don't give the answer away, memory of the student's progress, and human control over full solutions. It solves **new** problems by retrieving material on the technique they need, not by looking up the 30 stored problems. Scope: data structures and algorithms in C++, plus the language features needed to implement them.

### What the student can ask

| Help mode | Example | What the assistant does |
|---|---|---|
| `explain` | "What is a dangling pointer?" | Explains the concept from retrieved material, with a short example. |
| `hint` | "Give me a hint for reversing a linked list in C++." | Gives a hint **without code**. Each further "another hint" request gives a stronger hint (hint ladder, levels 1→3). |
| `full_solution` | "Just give me the full solution." | Pauses to confirm first (academic-integrity gate), then gives a complete, commented C++ solution after a TA review. |
| `debug` | "Why does this segfault? `<code>`" | Uses the student's code and retrieved material to explain the bug and how to fix it. |

### Why single-pass RAG isn't enough here (report §2)
- **Vague questions** ("my code doesn't work") need a clarification pause to get the code or the error message before retrieval is useful.
- **Hints must not leak the answer.** A single pass can't check that, but a grader node can.
- **Generated code can be wrong.** A syntax-check node (`g++ -fsyntax-only`) plus a retry loop catches code that doesn't compile.
- **Tutoring takes several turns.** The hint level and the current problem must persist across turns, which needs checkpointed state.
- **Full solutions are a sensitive action.** The student confirms first, and a TA reviewer approves before delivery.

### Knowledge base (full table with licences in `docs/PROJECT_PLAN.md` §2)
1. **Legally free textbooks (PDF):** *Competitive Programmer's Handbook* (Laaksonen), *Principles of Algorithmic Problem Solving* (Sannemo), *Open Data Structures, C++ edition* (Morin, CC BY), *A Practical Introduction to Data Structures and Algorithm Analysis, C++ edition* (Shaffer), *How to Think Like a Computer Scientist: C++* (Downey), *Programming Fundamentals using C++* (Busbee, CC BY). Commercial books with pirated PDFs online are deliberately **not** used.
2. **cp-algorithms** (markdown on GitHub, CC BY-SA 4.0): algorithm explanations with C++ code.
3. **C++ Core Guidelines** (markdown on GitHub, isocpp/CppCoreGuidelines): best practices and common pitfalls.
4. **A team-written problem set** in `data/problems/` (committed to git): about 30 problems, 10 per member. Each has a statement, topic, difficulty, 3 graded hints and a full solution. Write your own problems or paraphrase classic ones. Don't copy LeetCode or Codeforces text, because it's copyrighted. **Plus 18 held-out problems** (6 per member) in `data/eval/heldout/`, never indexed, used to test whether the TA generalises to problems it has never seen.

**Stack:** LangChain + LangGraph (Python), **FAISS** vector store (`faiss-cpu`), a **FastAPI** backend that streams the graph's events, and a **Next.js** (TypeScript + Tailwind) frontend in `web/`. These replace the scaffold's Chroma and Streamlit. **Still to confirm:** the LLM provider (the scaffold uses OpenAI-compatible clients).

---

## 3. Folder Structure (as scaffolded, plus planned files)

```
NLP-RAG-Project/
├── README.md
├── .env.example               # LLM_API_KEY, MODEL_NAME, EMBED_MODEL, MAX_RETRIES...
├── pyproject.toml             # pinned versions
├── data/
│   ├── raw/                   # downloaded docs (gitignored)
│   ├── problems/              # team-written C++ problems (committed)
│   └── eval/                  # router.jsonl, qa.jsonl
├── scripts/download_data.py   # fetches cp-algorithms + Core Guidelines into data/raw
├── src/agentic_rag/
│   ├── config.py
│   ├── llm.py                 # get_llm(role), get_embeddings()
│   ├── ingestion/             # loaders.py, chunking.py, build_index.py
│   ├── retrieval/store.py     # get_retriever()
│   ├── tools/cpp_check.py     # g++ -fsyntax-only wrapper (no code execution)
│   ├── graph/
│   │   ├── state.py
│   │   ├── nodes/             # router, chat, clarify, solution_gate, retrieve, grade_docs,
│   │   │                      # rewrite, generate, check_code, grade_answer, review, deliver
│   │   ├── edges.py
│   │   ├── prompts.py
│   │   ├── schemas.py
│   │   ├── checkpoint.py
│   │   └── builder.py         # build_graph(), build_baseline_graph()
│   ├── api/                   # server.py (FastAPI + SSE), serialize.py
│   └── evaluation/
├── tests/
├── web/                       # Next.js frontend: app/, components/, hooks/, lib/
└── docs/                      # PROJECT_PLAN.md, decisions/ (ADRs), diagrams, screenshots, results
```

**Principle:** nodes do work, edges decide, prompts and schemas live in separate files.

---

## 4. Main Components

| Component | Responsibility |
|---|---|
| Ingestion pipeline | Load cp-algorithms, Core Guidelines and the problem set. Split code-aware (never cut a code block in half). Tag each chunk `doc_type ∈ {explanation, guideline, problem}`. Embed and save a FAISS index (`save_local` to `data/index/`). |
| State | One shared object through the graph, persisted per conversation thread (hint level, current problem). |
| Router | LLM with structured output: `route ∈ {chat, clarify, retrieve, out_of_scope}`, `help_mode ∈ {explain, hint, full_solution, debug}`, `complexity`, `is_follow_up`. Resets per-turn fields. |
| Clarify | Asks for the missing problem statement, code or error message (pause). |
| Solution gate | Before a full solution with no hints used: "Want a hint first, or the full solution?" (pause). |
| Retrieval + doc grader | FAISS top-k fetch (in hint mode, solution chunks are filtered out), then an LLM relevance score per doc. |
| Query rewriter | Reformulates the query using grader feedback. |
| Generator | Mode-specific prompts: an explanation, a hint at level N (no code), a full commented solution, or a debug explanation. |
| Code checker | Runs `g++ -std=c++17 -fsyntax-only` on any code in the answer. It only checks syntax and never runs the code. |
| Answer grader | Checks groundedness, that hints don't leak the solution, and that code compiles. |
| Review | TA approves, edits or sends back full solutions (all answers when `REVIEW_ALL_ANSWERS=true`, for the demo). |
| Checkpointer | `MemorySaver` (tests), `SqliteSaver` (app; survives restarts). |
| API | FastAPI: create a thread, send a message, resume a pause, all streamed as server-sent events. |
| UI | Next.js: chat with C++ highlighting, a live trace panel (route, help mode, hint level, retries, paused/resumed), and panels for the three pauses. |
| Eval harness | Router accuracy, retrieval, quality, hint leakage, compile rate, latency, baseline comparison. |

---

## 5. Graph Flow

**In one sentence:** the router decides what kind of question it is; C++ questions go through a *retrieval loop* (find good material) and an *answer loop* (write a good answer); the graph pauses for a human at three points.

Diamonds are decisions, ⏸ boxes are pauses where a person must act, and dashed arrows are the "try again" loops. `docs/PROJECT_PLAN.md` §3.1 also maps every box to its code file and owner.

```mermaid
flowchart TD
    Q([Student asks a question]) --> R{"<b>1. Router</b><br/>What kind of question?"}

    R -->|small talk| CHAT["Friendly reply"]
    R -->|not about C++| REF["Polite refusal"]
    R -->|too vague| CQ["Write a clarifying question"]
    R -->|"full solution wanted,<br/>no hints tried yet"| GATE[/"⏸ Student: hint first<br/>or full solution?"/]
    R -->|clear C++ question| RET

    CQ --> ASK[/"⏸ Student answers<br/>the clarifying question"/]
    ASK --> R
    GATE --> RET

    subgraph LOOP1 ["2. Retrieval loop: find good material"]
        RET["Search the C++ knowledge base"] --> GD{"Is the material<br/>relevant?"}
        RW["Rewrite the search query"]
    end

    subgraph LOOP2 ["3. Answer loop: write a good answer"]
        GEN["Write the answer<br/>(explain / hint / solution / debug)"] --> CC["Check that any code compiles<br/>(g++, never runs it)"]
        CC --> GA{"Is the answer good?<br/>grounded · hint gives nothing away · compiles"}
    end

    GD -->|"yes (or out of retries)"| GEN
    GD -.->|no, retries left| RW
    RW -.-> RET
    GA -.->|no, retries left| RW

    GA -->|"yes: hint or explanation"| DEL
    GA -->|"yes: full solution or debug"| REV[/"⏸ TA reviews the answer"/]
    REV -->|approve or edit| DEL["4. Deliver the answer<br/>(hint level +1 after a hint)"]
    REV -.->|request changes| RW

    CHAT --> E([Done])
    REF --> E
    DEL --> E
```

### The four decisions

| Decision | Goes to | When |
|---|---|---|
| **Router** | `chat` | small talk, or not about C++ (`route` = `chat` / `out_of_scope`) |
| | `make_clarifying_question` | too vague (`route` = `clarify`), and the student hasn't already clarified |
| | `solution_gate` | `help_mode` = `full_solution` and `hint_level` = 0 |
| | `retrieve` | any other C++ question |
| **Is the material relevant?** | `generate` | at least one relevant document, **or** `retry_count` ≥ `MAX_RETRIES` (then the answer gets a low-confidence warning) |
| | `rewrite` | nothing relevant and retries left |
| **Is the answer good?** | `rewrite` | it fails a check and retries are left |
| | `review` | it passes (or retries ran out) and `help_mode` is `full_solution`/`debug`, or `REVIEW_ALL_ANSWERS=true` |
| | `deliver` | it passes (or retries ran out), and it's a hint or an explanation |
| **TA review** | `deliver` | approve or edit |
| | `rewrite` | request changes (the TA's feedback goes into the rewrite) |

Both loops share **one** `retry_count` (max 2), so a question can never loop more than twice in total.

### Four example journeys

1. **"What is a dangling pointer?"**: Router (C++ question, explain) → Search → relevant ✓ → Write answer → Check code ✓ → Good ✓ → Deliver.
2. **"Give me a hint for the pair-sum problem"**, then **"another hint"**: the first turn goes Router (hint) → Search (solutions filtered out) → Write hint 1 → Good ✓ (no code leaked) → Deliver (hint level 0 → 1). On the second turn the router sees a follow-up on the same problem, so the same path gives hint 2.
3. **"Just give me the full solution"** with no hints tried: Router → ⏸ *Hint first or full solution?* → student picks full → Search → Write solution → Check code ✗ (doesn't compile) → Good? no → Rewrite → Search → Write solution → Check code ✓ → Good ✓ → ⏸ *TA reviews* → approve → Deliver.
4. **"My code doesn't work"** with no code pasted: Router (too vague) → Write a clarifying question → ⏸ *Student answers* (pastes the code and the error) → back to Router (now debug) → Search → … → ⏸ *TA reviews* → Deliver.

**Design decisions to document in the report**
- One shared retry counter across both loops, which bounds worst-case latency.
- When retries run out, generate with a "low confidence" caveat or return "not found in knowledge base".
- When the TA reviewer sends an answer back, the graph goes to `rewrite` with the reviewer's feedback, so HITL is part of the loop.
- The hint ladder and current problem are kept in checkpointed state, so "another hint" works across turns. A new question resets only the per-turn fields.
- The code checker never executes student or generated code. It only checks syntax, which keeps it safe.

---

## 6. Core Code Skeletons

**State (`graph/state.py`)**: the full field list is in `docs/PROJECT_PLAN.md` §3.2. The C++-specific fields are:
```python
help_mode: Literal["explain", "hint", "full_solution", "debug"]
hint_level: int              # persists across turns; deliver adds 1 after a hint
current_problem: str         # persists across turns; router replaces it on a new problem
student_code: str            # code the student pasted (debug mode)
code_check: dict             # {"ran": bool, "ok": bool, "errors": str}
trace: Annotated[list[str], operator.add]
```

**HITL node pattern**
```python
from langgraph.types import interrupt

def review_node(state):
    decision = interrupt({"kind": "review", "answer": state["answer"], "sources": state["sources"]})
    ...
```

**Run and resume (inside the FastAPI server)**
```python
graph = build_graph(checkpointer=get_checkpointer())
cfg = {"configurable": {"thread_id": thread_id}}
for chunk in graph.stream(new_turn_input(q), cfg, stream_mode="updates"):
    ...   # each node update → SSE "node" event; "__interrupt__" → SSE "interrupt" event
graph.stream(Command(resume={"action": "approve"}), cfg, stream_mode="updates")
```

The Next.js app calls `POST /threads/{id}/messages` and `POST /threads/{id}/resume` and reads the SSE stream. The full contract is in `docs/PROJECT_PLAN.md` §3.5.

**Gotchas:**
- `interrupt()` requires a checkpointer and a `thread_id`.
- On resume, the node **re-runs from its first line**, so never call an LLM in the same node as `interrupt()`.
- Nodes return only the fields they change. Returning `{**state, ...}` would duplicate the `trace` list on every step.

---

## 7. Implementation Plan

- **Phase 0, setup:** CI, branch protection, PR template, the state contract, and writing the problem set.
- **Phase 1, baseline RAG:** ingest cp-algorithms, the Core Guidelines and the problem set, then a 2-node `retrieve → generate` graph. This is the single-pass baseline for the report.
- **Phase 2, routing:** a router with `route` + `help_mode`, the chat/refusal node, the clarify pause, and the labelled router set (60 queries).
- **Phase 3, self-correction:** `grade_docs` + `rewrite` loop, then generate → `check_code` → `grade_answer` loop.
- **Phase 4, HITL:** checkpointer, solution gate, TA review, hint ladder across turns, tests including a restart with SQLite.
- **Phase 5, web app:** a FastAPI server that streams graph events, then a Next.js frontend with chat, the trace panel, help-mode and hint-level badges, panels for the clarify, solution-gate and review pauses, and C++ syntax highlighting.
- **Phase 6, evaluation and report** (every metric reported separately for in-corpus and **held-out** problems; held-out is the headline):
  - Baseline vs agentic comparison.
  - Router accuracy for `route` and `help_mode`.
  - Retrieval relevance.
  - Faithfulness.
  - Hint usefulness (LLM judge, validated against human labels).
  - Hint-leakage rate.
  - Compile rate of full solutions.
  - Latency per path.

---

## 8. Team Split (3 people)

**Omar**, **Abdulrahman** and **Ziad** (assigned at random). The work is split into **9 pipelines** (Foundation, Knowledge base, Routing, Retrieval loop, Answer loop, HITL and memory, Serving and web app, Evaluation, Ship). Each pipeline has a first, middle and last stage, done by a different person each, so nobody builds a whole pipeline alone. See `docs/PROJECT_PLAN.md`.

---

## 9. Setup, Testing, Deployment Notes

**Setup**
- Python 3.11+, venv, `pip install -e ".[dev]"`, copy `.env.example` to `.env`.
- **`g++` must be on PATH** for the code checker. On Windows, install it with MSYS2 or MinGW-w64. If it's missing, `check_code` skips with a trace line instead of failing.
- Node.js 20 LTS for the frontend: `cd web && npm install`.
- Run `python scripts/download_data.py`, then `agentic-rag-index` (builds the FAISS index in `data/index/`).
- Start the app in two terminals: `uvicorn agentic_rag.api.server:app --reload --port 8000` and `cd web && npm run dev`, then open http://localhost:3000.
- `FAISS.load_local` needs `allow_dangerous_deserialization=True` because the index metadata is a pickle. Only ever load an index you built yourself.
- Set `LANGSMITH_TRACING=true` for debugging and report screenshots.

**Testing**
- Fake LLM and retriever (`tests/fakes.py`) for deterministic node and edge tests.
- API tests with FastAPI's `TestClient`. The frontend is checked with `npm run lint` and `npm run build` in CI.
- Graph-level tests with `MemorySaver`: pause, resume, a multi-turn hint ladder, and a restart with SQLite.
- Live-LLM tests are marked `pytest -m live` and kept out of CI.
- Use `temperature=0` for the router and graders.

**Cost:** use a cheaper model for the router and graders and a stronger one for generation. Keep `MAX_RETRIES` at 2.

---

## 10. Next Step

Day 1 kickoff (see `docs/PROJECT_PLAN.md` §4): environment check, confirm the dataset licences, agree the state contract, and assign the 10 problems each person will write.
