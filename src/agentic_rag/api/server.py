"""FastAPI server and process entry point."""

import logging
import os
from contextlib import ExitStack, asynccontextmanager
from typing import AsyncIterator
from unittest.mock import patch
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from agentic_rag import llm
from agentic_rag.config import settings
from agentic_rag.errors import IndexModelMismatchError, IndexNotFoundError
from agentic_rag.graph import builder
from agentic_rag.graph.checkpoint import get_pending, graph_config
from agentic_rag.retrieval import store
from agentic_rag.api.fake import ScriptedFakeRuntime
from agentic_rag.api.models import (
    CreateThreadResponse,
    HealthResponse,
    MessageRequest,
    ResumeRequest,
    StateResponse,
)
from agentic_rag.api.middleware import RequestLoggingMiddleware
from agentic_rag.api.serialize import to_json_safe
from agentic_rag.api.state import state_summary
from agentic_rag.api.streaming import graph_event_stream
from agentic_rag.graph.state import new_turn_input

logger = logging.getLogger(__name__)


def _snapshot(app: FastAPI, thread_id: str):
    return app.state.graph.get_state(graph_config(thread_id))


def _require_thread(app: FastAPI, thread_id: str):
    snapshot = _snapshot(app, thread_id)
    if thread_id not in app.state.threads and not (
        snapshot.values or snapshot.next or snapshot.tasks
    ):
        raise HTTPException(status_code=404, detail="Unknown thread.")
    app.state.threads.add(thread_id)
    return snapshot


def create_app(*, fake_mode: bool | None = None) -> FastAPI:
    use_fake_mode = settings.fake_mode if fake_mode is None else fake_mode

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        patch_stack = ExitStack()
        try:
            if use_fake_mode:
                runtime = ScriptedFakeRuntime()
                patch_stack.enter_context(patch.object(llm, "get_llm", runtime.get_llm))
                patch_stack.enter_context(
                    patch.object(store, "get_retriever", runtime.get_retriever)
                )
                checkpointer = MemorySaver()
                index_loaded = False
            else:
                checkpointer = None
                try:
                    store.get_vectorstore()
                except (IndexNotFoundError, IndexModelMismatchError) as error:
                    index_loaded = False
                    logger.warning("Vector index unavailable: %s", error)
                else:
                    index_loaded = True

            app.state.graph = builder.build_graph(checkpointer=checkpointer)
            app.state.fake_mode = use_fake_mode
            app.state.index_loaded = index_loaded
            app.state.threads = set()
            logger.info(
                "Tutoring graph initialized (fake_mode=%s, index_loaded=%s)",
                use_fake_mode,
                index_loaded,
            )
            yield
        finally:
            patch_stack.close()

    app = FastAPI(title="Agentic RAG API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestLoggingMiddleware)

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            ok=True,
            index_loaded=app.state.index_loaded,
            fake_mode=app.state.fake_mode,
        )

    @app.post("/threads", response_model=CreateThreadResponse)
    def create_thread() -> CreateThreadResponse:
        thread_id = str(uuid4())
        app.state.threads.add(thread_id)
        return CreateThreadResponse(thread_id=thread_id)

    @app.post("/threads/{thread_id}/messages")
    def send_message(thread_id: str, request: MessageRequest) -> StreamingResponse:
        _require_thread(app, thread_id)
        if get_pending(app.state.graph, thread_id) is not None:
            raise HTTPException(status_code=409, detail="Thread is paused; resume it first.")
        return StreamingResponse(
            graph_event_stream(
                app.state.graph,
                thread_id,
                new_turn_input(request.question),
            ),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/threads/{thread_id}/resume")
    def resume_thread(thread_id: str, request: ResumeRequest) -> StreamingResponse:
        _require_thread(app, thread_id)
        if get_pending(app.state.graph, thread_id) is None:
            raise HTTPException(status_code=409, detail="Thread has no pending pause.")
        return StreamingResponse(
            graph_event_stream(
                app.state.graph,
                thread_id,
                Command(resume=request.value),
            ),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.get("/threads/{thread_id}/state", response_model=StateResponse)
    def thread_state(thread_id: str) -> StateResponse:
        snapshot = _require_thread(app, thread_id)
        values = snapshot.values
        pending = get_pending(app.state.graph, thread_id)
        return StateResponse(
            summary=state_summary(values),
            next=list(snapshot.next),
            pending=to_json_safe(pending),
            trace=list(values.get("trace", [])),
        )

    return app


app = create_app()


def main() -> None:
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("agentic_rag.api.server:app", host="0.0.0.0", port=port)
