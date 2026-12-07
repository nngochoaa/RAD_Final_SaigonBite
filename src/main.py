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
from fastapi import FastAPI  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from starlette.exceptions import HTTPException  # noqa: E402

from api import api_router  # noqa: E402
from infrastructure.config.settings import HOST, PORT  # noqa: E402
from infrastructure.database.connection import ensure_database_initialized  # noqa: E402
from infrastructure.web.middleware import limit_body_size  # noqa: E402
from modules.auth.handlers import access_denied_page  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_database_initialized()
    yield


app = FastAPI(title="SaigonBite", lifespan=lifespan)
app.include_router(api_router)
app.mount("/static", StaticFiles(directory=SRC_DIR / "shared" / "static"), name="static")  # CSS for the templates
app.middleware("http")(limit_body_size)
app.add_exception_handler(HTTPException, access_denied_page)


if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT)
