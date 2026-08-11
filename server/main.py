from contextlib import asynccontextmanager
from pathlib import Path
import sys

# Ensure project root is on sys.path when running as script / frozen
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.config import ensure_data_dirs, settings
from server.database import Base, SessionLocal, engine
from server.routers import auth, cost, dictionaries, permissions, users
from server.schema_migrate import ensure_schema
from server.seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_data_dirs()
    Base.metadata.create_all(bind=engine)
    ensure_schema(engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(permissions.router)
app.include_router(dictionaries.router)
app.include_router(cost.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name}


def main() -> None:
    uvicorn.run(
        "server.main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
    )


if __name__ == "__main__":
    main()