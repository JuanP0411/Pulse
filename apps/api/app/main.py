import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis import RedisError
from sqlalchemy import text

from app.config import settings
from app.database import SessionLocal, engine
from app.models import Base
from app.queue import get_redis
from app.routes import router
from app.seed import seed_targets


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Wait briefly for Postgres on cold start in K8s
    for attempt in range(30):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            break
        except Exception:
            if attempt == 29:
                raise
            time.sleep(2)

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_targets(db)
    finally:
        db.close()
    yield


app = FastAPI(title="Pulse API", version="1.0.0", lifespan=lifespan)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
allow_all = origins == ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all else origins,
    allow_credentials=not allow_all,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.get("/readyz")
def readyz() -> dict:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    get_redis().ping()
    return {"status": "ready"}
