from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["Prepare interview demo"])
    description: str = Field(default="", max_length=2000)


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    done: bool
    created_at: datetime


class Health(BaseModel):
    status: str
    database: str
    version: str
