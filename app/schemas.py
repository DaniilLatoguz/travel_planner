from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import ProjectStatus


# ---------- Places ----------

class PlaceCreate(BaseModel):
    external_id: str = Field(min_length=1)


class PlaceUpdate(BaseModel):
    notes: str | None = None
    visited: bool | None = None


class PlaceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: str
    title: str | None = None
    notes: str | None = None
    visited: bool


# ---------- Projects ----------

class ProjectBase(BaseModel):
    name: str = Field(min_length=1)
    description: str | None = None
    start_date: date | None = None


class ProjectCreate(ProjectBase):
    places: list[PlaceCreate] = Field(default_factory=list, max_length=10)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    description: str | None = None
    start_date: date | None = None


class ProjectRead(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: ProjectStatus
    created_at: datetime
    places: list[PlaceRead] = []
