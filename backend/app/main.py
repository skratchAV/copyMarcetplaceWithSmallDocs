from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import api_router
from app.config import PUBLIC_STORAGE_DIR
from app.errors import install_error_handlers
from app.locale import AcceptLanguageMiddleware
from app.request_input import RejectMalformedUtf8QueryMiddleware


def create_app() -> FastAPI:
    app = FastAPI(title="Marketplace API")
    install_error_handlers(app)
    app.add_middleware(AcceptLanguageMiddleware)
    app.add_middleware(RejectMalformedUtf8QueryMiddleware)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    app.include_router(api_router, prefix="/api")

    PUBLIC_STORAGE_DIR.mkdir(exist_ok=True)
    app.mount("/storage", StaticFiles(directory=PUBLIC_STORAGE_DIR), name="storage")

    @app.get("/up", include_in_schema=False)
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
