import json

import httpx
import respx
from fastapi.testclient import TestClient

from tests.conftest import initialize_session

DEVTO_BASE = "https://dev.to/api"


def _call_tool(client: TestClient, session_id: str, name: str, arguments: dict):
    return client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        },
        headers={"Mcp-Session-Id": session_id, "Accept": "application/json, text/event-stream"},
    )


@respx.mock
def test_get_profile_success(client: TestClient, devto_profile_payload):
    respx.get(f"{DEVTO_BASE}/users/me").mock(
        return_value=httpx.Response(200, json=devto_profile_payload)
    )
    session_id = initialize_session(client)
    resp = _call_tool(client, session_id, "get_profile", {})
    assert resp.status_code == 200
    body = resp.json()
    assert body["result"]["isError"] is False
    profile = json.loads(body["result"]["content"][0]["text"])
    assert profile["id"] == 123
    assert profile["username"] == "testuser"


@respx.mock
def test_create_draft_success(client: TestClient, devto_post_payload):
    respx.post(f"{DEVTO_BASE}/articles").mock(
        return_value=httpx.Response(201, json=devto_post_payload)
    )
    session_id = initialize_session(client)
    resp = _call_tool(client, session_id, "create_draft", {"title": "Hello", "body_markdown": "# World"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["result"]["isError"] is False
    post = json.loads(body["result"]["content"][0]["text"])
    assert post["published"] is False
    assert post["slug"] == "test-post-abc123"


@respx.mock
def test_publish_post_success(client: TestClient):
    published_payload = {
        "id": 789,
        "title": "Published Post",
        "url": "https://dev.to/testuser/published-post-xyz",
        "published": True,
        "slug": "published-post-xyz",
    }
    respx.post(f"{DEVTO_BASE}/articles").mock(
        return_value=httpx.Response(201, json=published_payload)
    )
    session_id = initialize_session(client)
    resp = _call_tool(client, session_id, "publish_post", {"title": "Published Post", "body_markdown": "Content here"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["result"]["isError"] is False
    post = json.loads(body["result"]["content"][0]["text"])
    assert post["published"] is True


@respx.mock
def test_devto_401_returns_is_error(client: TestClient):
    respx.get(f"{DEVTO_BASE}/users/me").mock(
        return_value=httpx.Response(401, json={"error": "Unauthorized", "status": 401})
    )
    session_id = initialize_session(client)
    resp = _call_tool(client, session_id, "get_profile", {})
    assert resp.status_code == 200
    body = resp.json()
    assert body["result"]["isError"] is True
    assert "api key" in body["result"]["content"][0]["text"].lower()


def test_create_draft_missing_title(client: TestClient):
    session_id = initialize_session(client)
    resp = _call_tool(client, session_id, "create_draft", {"body_markdown": "No title here"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["result"]["isError"] is True
    assert "title" in body["result"]["content"][0]["text"]


def test_create_draft_missing_body(client: TestClient):
    session_id = initialize_session(client)
    resp = _call_tool(client, session_id, "create_draft", {"title": "No body here"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["result"]["isError"] is True
    assert "body_markdown" in body["result"]["content"][0]["text"]


def test_unknown_tool_returns_is_error(client: TestClient):
    session_id = initialize_session(client)
    resp = _call_tool(client, session_id, "nonexistent_tool", {})
    assert resp.status_code == 200
    body = resp.json()
    assert body["result"]["isError"] is True
    assert "nonexistent_tool" in body["result"]["content"][0]["text"]
