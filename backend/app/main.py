from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.seed import init_db, seed_existing_schema


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    if settings.bootstrap_schema:
        init_db(create_tables=True)
    else:
        seed_existing_schema()
    yield


settings = get_settings()
app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/health")
def healthcheck() -> dict:
    return {"status": "ok"}
