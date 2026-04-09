import httpx

from app.schemas.devto import CreatePostRequest, DevtoProfile, PostResponse


class DevtoAPIError(Exception):
    pass


class DevtoClient:
    def __init__(self, http_client: httpx.AsyncClient) -> None:
        self._client = http_client

    async def get_profile(self) -> DevtoProfile:
        try:
            response = await self._client.get("/users/me")
        except httpx.TimeoutException:
            raise DevtoAPIError("Request to Dev.to API timed out")

        if response.status_code == 401:
            raise DevtoAPIError("Invalid or expired Dev.to API key")
        if not response.is_success:
            raise DevtoAPIError(f"Dev.to API error {response.status_code}")

        data = response.json()
        return DevtoProfile(
            id=data["id"],
            username=data["username"],
            name=data["name"],
            profile_image=data["profile_image"],
            summary=data.get("summary"),
        )

    async def create_post(self, request: CreatePostRequest) -> PostResponse:
        payload = {"article": request.model_dump()}

        try:
            response = await self._client.post("/articles", json=payload)
        except httpx.TimeoutException:
            raise DevtoAPIError("Request to Dev.to API timed out")

        if response.status_code == 401:
            raise DevtoAPIError("Invalid or expired Dev.to API key")
        if not response.is_success:
            raise DevtoAPIError(f"Dev.to API error {response.status_code}: {response.text}")

        data = response.json()
        return PostResponse(
            id=data.get("id", ""),
            title=data.get("title", ""),
            url=data.get("url", ""),
            published=data.get("published", False),
            slug=data.get("slug", ""),
        )
