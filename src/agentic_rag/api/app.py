"""FastAPI application and process entry point."""

import logging
from contextlib import ExitStack, asynccontextmanager
from typing import AsyncIterator
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.memory import MemorySaver

from agentic_rag import llm
from agentic_rag.config import settings
from agentic_rag.errors import IndexModelMismatchError, IndexNotFoundError
from agentic_rag.graph import builder
from agentic_rag.retrieval import store
from agentic_rag.api.fake import ScriptedFakeRuntime
from agentic_rag.api.models import HealthResponse

logger = logging.getLogger(__name__)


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

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            ok=True,
            index_loaded=app.state.index_loaded,
            fake_mode=app.state.fake_mode,
        )

    return app


app = create_app()


def main() -> None:
    import uvicorn

    uvicorn.run("agentic_rag.api.app:app", host="0.0.0.0", port=8000)
