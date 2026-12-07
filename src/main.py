"""App entrypoint: the FastAPI app object and its lifespan (create the database on startup).

Run:  python src/main.py
  or: uvicorn main:app --app-dir src --reload      (auto-reload while coding)
URLs are mounted in api.py; features live in modules/.
"""

from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import uvicorn  # noqa: E402
from fastapi import FastAPI, Request  # noqa: E402
from fastapi.responses import PlainTextResponse  # noqa: E402

from api import api_router  # noqa: E402
from infrastructure.config.settings import HOST, MAX_FORM_BYTES, PORT  # noqa: E402
from infrastructure.database.connection import ensure_database_initialized  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_database_initialized()
    yield


app = FastAPI(title="SaigonBite", lifespan=lifespan)
app.include_router(api_router)


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    if int(request.headers.get("content-length") or 0) > MAX_FORM_BYTES:
        return PlainTextResponse("Form too large", status_code=413)
    return await call_next(request)


if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT)
