import asyncio
import json
import logging
import sys
from typing import AsyncGenerator

import httpx
from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse

logger = logging.getLogger(__name__)

from app.schemas.jsonrpc import JsonRpcError, JsonRpcRequest, JsonRpcResponse
from app.schemas.mcp import InitializeParams, InitializeResult, ToolCallParams
from app.services.devto import DevtoClient
from app.services.tools import TOOL_DEFINITIONS, dispatch_tool

router = APIRouter()

_PROTOCOL_VERSION = "2025-03-26"


def _json_response(data: dict, status: int = 200, headers: dict | None = None) -> JSONResponse:
    return JSONResponse(content=data, status_code=status, headers=headers or {})


def _rpc_error(req_id: int | str | None, code: int, message: str) -> JSONResponse:
    resp = JsonRpcResponse(id=req_id, error=JsonRpcError(code=code, message=message))
    return _json_response(resp.model_dump(exclude_none=False))


def _rpc_result(req_id: int | str | None, result: dict) -> JSONResponse:
    resp = JsonRpcResponse(id=req_id, result=result)
    return _json_response(resp.model_dump(exclude_none=True))


@router.post("/mcp")
async def mcp_post(request: Request) -> Response:
    session_store = request.app.state.session_store
    http_client: httpx.AsyncClient = request.app.state.http_client

    raw_body = await request.body()
    print(f"RAW BODY: {raw_body}", flush=True)
    print(f"HEADERS: {dict(request.headers)}", flush=True)
    sys.stdout.flush()
    logger.debug("POST /mcp raw body: %s", raw_body.decode("utf-8", errors="replace"))

    # Parse body
    try:
        body = json.loads(raw_body)
        rpc = JsonRpcRequest.model_validate(body)
    except Exception:
        return _rpc_error(None, -32700, "Parse error")

    is_notification = rpc.id is None

    # initialize does not require a session
    if rpc.method == "initialize":
        try:
            params = InitializeParams.model_validate(rpc.params or {})
            session = session_store.create(
                protocol_version=params.protocolVersion,
                client_info=params.clientInfo.model_dump() if params.clientInfo else {},
            )
            result = InitializeResult()
            print(f"SESSION CREATED: {session.id}", flush=True)
            return _json_response(
                JsonRpcResponse(id=rpc.id, result=result.model_dump()).model_dump(exclude_none=True),
                headers={"Mcp-Session-Id": session.id},
            )
        except Exception as e:
            print(f"INIT ERROR: {e}", flush=True)
            logger.info("initialize failed — params: %s | error: %s", rpc.params, e)
            return _rpc_error(rpc.id, -32602, "Invalid params")

    # All other methods require a valid session
    session_id = request.headers.get("mcp-session-id")
    if not session_id:
        return Response(
            content="Missing Mcp-Session-Id",
            status_code=400,
            media_type="text/plain",
        )
    if not session_store.get(session_id):
        # Session not found — server likely restarted and lost in-memory state.
        # Re-create the session with the same ID so the client can continue without
        # having to re-initialize (Claude.ai compatibility).
        logger.info("Session %s not found; auto-recreating for client compatibility", session_id)
        session_store.create(protocol_version=_PROTOCOL_VERSION, client_info={}, session_id=session_id)

    # Notifications — acknowledge without a body
    if rpc.method == "notifications/initialized" or (is_notification and rpc.id is None):
        return Response(status_code=202)

    if rpc.method == "tools/list":
        return _rpc_result(rpc.id, TOOL_DEFINITIONS.model_dump())

    if rpc.method == "tools/call":
        try:
            call_params = ToolCallParams.model_validate(rpc.params or {})
        except Exception:
            return _rpc_error(rpc.id, -32602, "Invalid params")

        devto_client = DevtoClient(http_client)
        tool_result = await dispatch_tool(call_params.name, call_params.arguments, devto_client)
        return _rpc_result(rpc.id, tool_result.model_dump())

    # Unknown method
    if is_notification:
        return Response(status_code=202)

    return _rpc_error(rpc.id, -32601, f"Method not found: {rpc.method}")


@router.get("/mcp")
async def mcp_get(request: Request) -> StreamingResponse:
    session_store = request.app.state.session_store
    session_id = request.headers.get("mcp-session-id")

    logger.debug("GET /mcp session_id=%s", session_id)

    async def event_stream() -> AsyncGenerator[str, None]:
        try:
            while True:
                if session_id and not session_store.get(session_id):
                    break
                yield ": keep-alive\n\n"
                await asyncio.sleep(15)
        except asyncio.CancelledError:
            pass

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.delete("/mcp")
async def mcp_delete(request: Request) -> Response:
    session_store = request.app.state.session_store
    session_id = request.headers.get("mcp-session-id")

    if not session_id:
        return Response(content="Missing Mcp-Session-Id", status_code=400, media_type="text/plain")

    session_store.delete(session_id)
    return Response(status_code=200)
