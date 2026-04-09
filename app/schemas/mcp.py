from typing import Any, Literal

from pydantic import BaseModel


class ClientInfo(BaseModel):
    name: str = ""
    version: str = ""


class InitializeParams(BaseModel):
    protocolVersion: str = "2025-03-26"
    capabilities: dict[str, Any] = {}
    clientInfo: ClientInfo | None = None


class ServerCapabilities(BaseModel):
    tools: dict[str, Any] = {"listChanged": False}


class ServerInfo(BaseModel):
    name: str = "medium-mcp-server"
    version: str = "1.0.0"


class InitializeResult(BaseModel):
    protocolVersion: str = "2025-03-26"
    capabilities: ServerCapabilities = ServerCapabilities()
    serverInfo: ServerInfo = ServerInfo()


class ToolInputSchema(BaseModel):
    type: Literal["object"] = "object"
    properties: dict[str, Any]
    required: list[str] = []


class ToolDefinition(BaseModel):
    name: str
    description: str
    inputSchema: ToolInputSchema


class ToolsListResult(BaseModel):
    tools: list[ToolDefinition]


class ToolCallParams(BaseModel):
    name: str
    arguments: dict[str, Any] = {}


class TextContent(BaseModel):
    type: Literal["text"] = "text"
    text: str


class ToolCallResult(BaseModel):
    content: list[TextContent]
    isError: bool = False
