import os

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

os.environ.setdefault("DEVTO_API_KEY", "test-api-key")

from app.main import app  # noqa: E402


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def devto_profile_payload():
    return {
        "id": 123,
        "username": "testuser",
        "name": "Test User",
        "profile_image": "https://dev.to/assets/testuser.png",
        "summary": "A test user",
    }


@pytest.fixture
def devto_post_payload():
    return {
        "id": 456,
        "title": "Test Post",
        "url": "https://dev.to/testuser/test-post-abc123",
        "published": False,
        "slug": "test-post-abc123",
    }


def initialize_session(client: TestClient) -> str:
    """Helper: run MCP initialize handshake and return the session ID."""
    resp = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "test-client", "version": "1.0"},
            },
        },
        headers={"Accept": "application/json, text/event-stream"},
    )
    assert resp.status_code == 200
    session_id = resp.headers["mcp-session-id"]
    assert session_id
    return session_id
