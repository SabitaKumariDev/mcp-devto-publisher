from pydantic import BaseModel


class DevtoProfile(BaseModel):
    id: int
    username: str
    name: str
    profile_image: str
    summary: str | None = None


class CreatePostRequest(BaseModel):
    title: str
    body_markdown: str
    tags: list[str] = []
    published: bool = False


class PostResponse(BaseModel):
    id: int
    title: str
    url: str
    published: bool
    slug: str
