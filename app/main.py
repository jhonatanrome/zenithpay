from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.core.database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Auto-create tables in dev; production should use Alembic
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan)


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "service": settings.PROJECT_NAME}


from app.api.v1.router import router as v1_router  # noqa: E402

app.include_router(v1_router, prefix=settings.API_V1_PREFIX)
