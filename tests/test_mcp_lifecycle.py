from fastapi.testclient import TestClient

from tests.conftest import initialize_session


def test_initialize_returns_session_id(client: TestClient):
    session_id = initialize_session(client)
    assert len(session_id) == 36  # UUID format


def test_initialize_result_structure(client: TestClient):
    resp = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1.0"},
            },
        },
        headers={"Accept": "application/json, text/event-stream"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["jsonrpc"] == "2.0"
    assert body["result"]["protocolVersion"] == "2025-03-26"
    assert body["result"]["serverInfo"]["name"] == "medium-mcp-server"
    assert "tools" in body["result"]["capabilities"]


def test_initialized_notification_returns_202(client: TestClient):
    session_id = initialize_session(client)
    resp = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "method": "notifications/initialized"},
        headers={"Mcp-Session-Id": session_id, "Accept": "application/json, text/event-stream"},
    )
    assert resp.status_code == 202
    assert resp.content == b""


def test_missing_session_id_returns_400(client: TestClient):
    resp = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        headers={"Accept": "application/json, text/event-stream"},
    )
    assert resp.status_code == 400


def test_invalid_session_id_returns_400(client: TestClient):
    resp = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        headers={"Mcp-Session-Id": "not-a-real-session", "Accept": "application/json, text/event-stream"},
    )
    assert resp.status_code == 400


def test_unknown_method_returns_32601(client: TestClient):
    session_id = initialize_session(client)
    resp = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 3, "method": "nonexistent/method"},
        headers={"Mcp-Session-Id": session_id, "Accept": "application/json, text/event-stream"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["error"]["code"] == -32601


def test_unknown_notification_returns_202(client: TestClient):
    session_id = initialize_session(client)
    resp = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "method": "notifications/unknown"},
        headers={"Mcp-Session-Id": session_id, "Accept": "application/json, text/event-stream"},
    )
    assert resp.status_code == 202


def test_tools_list_returns_three_tools(client: TestClient):
    session_id = initialize_session(client)
    resp = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        headers={"Mcp-Session-Id": session_id, "Accept": "application/json, text/event-stream"},
    )
    assert resp.status_code == 200
    body = resp.json()
    tools = body["result"]["tools"]
    tool_names = {t["name"] for t in tools}
    assert tool_names == {"get_profile", "create_draft", "publish_post"}


def test_malformed_json_returns_parse_error(client: TestClient):
    resp = client.post(
        "/mcp",
        content=b"not json at all",
        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["error"]["code"] == -32700


def test_delete_session(client: TestClient):
    session_id = initialize_session(client)
    resp = client.delete("/mcp", headers={"Mcp-Session-Id": session_id})
    assert resp.status_code == 200

    # Session is gone — tools/list should now fail
    resp2 = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        headers={"Mcp-Session-Id": session_id, "Accept": "application/json, text/event-stream"},
    )
    assert resp2.status_code == 400
