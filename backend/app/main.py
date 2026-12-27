from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute

from app.contracts.common import HealthRead
from app.core.config import get_settings
from app.core.errors import install_error_handlers
from app.modules.auth.router import router as auth_router
from app.modules.content.router import router as content_router
from app.modules.gamification.router import router as gamification_router
from app.modules.practice import worker
from app.modules.practice.router import router as practice_router
from app.modules.srs.router import router as srs_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    get_settings()  # fail at startup, not on the first request, if configuration is invalid
    worker.start()
    yield
    worker.stop()


def operation_id(route: APIRoute) -> str:
    return route.name  # function names become the client's operation names


def create_app() -> FastAPI:
    app = FastAPI(
        title="Pronunciation API",
        version="0.1.0",
        lifespan=lifespan,
        generate_unique_id_function=operation_id,
    )
    install_error_handlers(app)

    api = APIRouter(prefix="/api/v1")

    @api.get("/health", tags=["system"])
    def get_health() -> HealthRead:
        return HealthRead()

    for router in (
        auth_router,
        content_router,
        practice_router,
        srs_router,
        gamification_router,
    ):
        api.include_router(router)
    app.include_router(api)
    return app


app = create_app()
