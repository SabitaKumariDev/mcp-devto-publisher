from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers.mcp import router as mcp_router
from app.session import SessionStore


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.session_store = SessionStore()
    app.state.http_client = httpx.AsyncClient(
        base_url="https://dev.to/api",
        headers={
            "api-key": settings.devto_api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        timeout=httpx.Timeout(10.0),
    )
    yield
    await app.state.http_client.aclose()


app = FastAPI(title="Dev.to MCP Server", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id"],
)

app.include_router(mcp_router)
