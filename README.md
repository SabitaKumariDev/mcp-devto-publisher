# Dev.to MCP Server

A Model Context Protocol (MCP) server that exposes Dev.to publishing capabilities as tools, letting AI assistants like Claude create and publish articles on your behalf.

## Features

- **MCP-compliant** — implements the [Model Context Protocol](https://modelcontextprotocol.io) (protocol version `2025-03-26`) over HTTP with SSE support
- **Session management** — stateful session lifecycle with auto-recovery when the server restarts and a client reconnects with a stale session ID
- **Three ready-to-use tools**
  - `get_profile` — fetch the authenticated user's Dev.to profile
  - `create_draft` — save an article as a private draft
  - `publish_post` — publish an article publicly
- **Streaming support** — GET `/mcp` endpoint streams keep-alive events for long-lived client connections
- **Tested** — pytest suite covering the MCP lifecycle, tool dispatch, and API error paths

## Tech Stack

| Layer | Library |
|---|---|
| Web framework | [FastAPI](https://fastapi.tiangolo.com) |
| ASGI server | [Uvicorn](https://www.uvicorn.org) |
| HTTP client | [HTTPX](https://www.python-httpx.org) |
| Settings | [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) |
| Testing | pytest + pytest-asyncio + respx |

## Prerequisites

- Python 3.11+
- A [Dev.to](https://dev.to) account with an API key ([Settings → Account → DEV API Keys](https://dev.to/settings/extensions))

## Installation & Setup

1. **Clone the repository**

   ```bash
   git clone <repo-url>
   cd "Medium MCP Server"
   ```

2. **Create and activate a virtual environment**

   ```bash
   python -m venv .venv

   # Windows
   .venv\Scripts\activate

   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**

   Copy the example below into a `.env` file at the project root:

   ```env
   DEVTO_API_KEY=your_devto_api_key_here
   ```

## Running Locally

```bash
uvicorn app.main:app --reload --port 8000
```

The server starts at `http://localhost:8000`. The single MCP endpoint is `/mcp`.

## Environment Variables

| Variable | Description |
|---|---|
| `DEVTO_API_KEY` | Dev.to API key used to authenticate all requests to the Dev.to REST API |

## Project Structure

```
.
├── app/
│   ├── main.py            # FastAPI app, lifespan, CORS, router registration
│   ├── config.py          # Pydantic Settings — loads .env
│   ├── session.py         # In-memory session store
│   ├── routers/
│   │   └── mcp.py         # POST/GET/DELETE /mcp — MCP protocol handling
│   ├── schemas/
│   │   ├── devto.py       # Dev.to request / response models
│   │   ├── jsonrpc.py     # JSON-RPC 2.0 envelope models
│   │   └── mcp.py         # MCP initialize, tools/list, tools/call models
│   └── services/
│       ├── devto.py       # HTTPX client wrapper for the Dev.to API
│       └── tools.py       # Tool definitions and dispatch registry
├── tests/
│   ├── conftest.py        # Shared fixtures (TestClient, session helper)
│   ├── test_mcp_lifecycle.py  # Session, initialize, tools/list tests
│   └── test_tools.py      # Tool-level unit tests with mocked HTTP
├── requirements.txt
└── .env                   # Not committed — create from the example above
```

## Usage Examples

All requests follow the [JSON-RPC 2.0](https://www.jsonrpc.org/specification) envelope over HTTP POST to `/mcp`.

### 1. Initialize a session

```bash
curl -s -D - -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
      "protocolVersion": "2025-03-26",
      "capabilities": {},
      "clientInfo": {"name": "my-client", "version": "1.0"}
    }
  }'
```

The response includes an `Mcp-Session-Id` header. Pass this header in every subsequent request.

### 2. List available tools

```bash
curl -s -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Mcp-Session-Id: <session-id>" \
  -d '{"jsonrpc": "2.0", "id": 2, "method": "tools/list"}'
```

### 3. Fetch your Dev.to profile

```bash
curl -s -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Mcp-Session-Id: <session-id>" \
  -d '{
    "jsonrpc": "2.0",
    "id": 3,
    "method": "tools/call",
    "params": {"name": "get_profile", "arguments": {}}
  }'
```

### 4. Create a draft article

```bash
curl -s -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Mcp-Session-Id: <session-id>" \
  -d '{
    "jsonrpc": "2.0",
    "id": 4,
    "method": "tools/call",
    "params": {
      "name": "create_draft",
      "arguments": {
        "title": "My Draft Article",
        "body_markdown": "## Hello\n\nThis is a draft.",
        "tags": ["python", "tutorial"]
      }
    }
  }'
```

### 5. Publish an article

Same as above but use `"name": "publish_post"`. The article goes live immediately at the URL returned in the response.

## Running Tests

```bash
pytest
```
