from datetime import datetime
from pydantic import BaseModel


class Tag(BaseModel):
    name: str
    path: str = ""
    location: str = ""


class Repository(BaseModel):
    id: int
    name: str
    path: str
    location: str
    project_id: int | None = None
    created_at: datetime | None = None
    status: str | None = None
    tags: list[Tag] = []

    @property
    def tag_names(self) -> list[str]:
        return [tag.name for tag in self.tags]


class Package(BaseModel):
    id: int
    name: str
    package_type: str
    visibility: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    tags: list[str] = []


class Version(BaseModel):
    id: int
    name: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
    tags: list[str] = []
