import json
from typing import Any

from app.schemas.mcp import TextContent, ToolCallResult, ToolDefinition, ToolInputSchema, ToolsListResult
from app.schemas.devto import CreatePostRequest
from app.services.devto import DevtoAPIError, DevtoClient

TOOL_DEFINITIONS = ToolsListResult(
    tools=[
        ToolDefinition(
            name="get_profile",
            description=(
                "Get the authenticated user's Dev.to profile including their ID, "
                "username, display name, profile image URL, and summary."
            ),
            inputSchema=ToolInputSchema(properties={}, required=[]),
        ),
        ToolDefinition(
            name="create_draft",
            description=(
                "Create a draft article on Dev.to. The article is saved as a draft "
                "and not publicly visible. Returns the article ID, URL, and slug."
            ),
            inputSchema=ToolInputSchema(
                properties={
                    "title": {"type": "string", "description": "The title of the article"},
                    "body_markdown": {
                        "type": "string",
                        "description": "The body content of the article in Markdown format",
                    },
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of tags for the article (max 4)",
                        "default": [],
                    },
                },
                required=["title", "body_markdown"],
            ),
        ),
        ToolDefinition(
            name="publish_post",
            description=(
                "Publish an article publicly on Dev.to. The article will be immediately "
                "visible at the returned URL."
            ),
            inputSchema=ToolInputSchema(
                properties={
                    "title": {"type": "string", "description": "The title of the article"},
                    "body_markdown": {
                        "type": "string",
                        "description": "The body content of the article in Markdown format",
                    },
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of tags for the article (max 4)",
                        "default": [],
                    },
                },
                required=["title", "body_markdown"],
            ),
        ),
    ]
)


def _error_result(message: str) -> ToolCallResult:
    return ToolCallResult(content=[TextContent(text=message)], isError=True)


async def _handle_get_profile(
    arguments: dict[str, Any], client: DevtoClient
) -> ToolCallResult:
    profile = await client.get_profile()
    return ToolCallResult(
        content=[TextContent(text=json.dumps(profile.model_dump(), indent=2))]
    )


async def _handle_create_draft(
    arguments: dict[str, Any], client: DevtoClient
) -> ToolCallResult:
    for field in ("title", "body_markdown"):
        if field not in arguments:
            return _error_result(f"Missing required argument: {field}")

    request = CreatePostRequest(
        title=arguments["title"],
        body_markdown=arguments["body_markdown"],
        tags=arguments.get("tags", []),
        published=False,
    )
    post = await client.create_post(request)
    return ToolCallResult(
        content=[TextContent(text=json.dumps(post.model_dump(), indent=2))]
    )


async def _handle_publish_post(
    arguments: dict[str, Any], client: DevtoClient
) -> ToolCallResult:
    for field in ("title", "body_markdown"):
        if field not in arguments:
            return _error_result(f"Missing required argument: {field}")

    request = CreatePostRequest(
        title=arguments["title"],
        body_markdown=arguments["body_markdown"],
        tags=arguments.get("tags", []),
        published=True,
    )
    post = await client.create_post(request)
    return ToolCallResult(
        content=[TextContent(text=json.dumps(post.model_dump(), indent=2))]
    )


_REGISTRY = {
    "get_profile": _handle_get_profile,
    "create_draft": _handle_create_draft,
    "publish_post": _handle_publish_post,
}


async def dispatch_tool(
    name: str, arguments: dict[str, Any], client: DevtoClient
) -> ToolCallResult:
    handler = _REGISTRY.get(name)
    if handler is None:
        return _error_result(f"Unknown tool: {name}")
    try:
        return await handler(arguments, client)
    except DevtoAPIError as exc:
        return _error_result(str(exc))
