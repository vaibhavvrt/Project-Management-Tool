# backend/app/schemas.py

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr

from app.models import StoryStatus, TaskStatus, UserRole


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: UserRole = UserRole.member


class UserRead(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: UserRole
    created_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Project
# ---------------------------------------------------------------------------

class ProjectCreate(BaseModel):
    title: str
    description: Optional[str] = None


class ProjectRead(BaseModel):
    id: int
    title: str
    description: Optional[str]
    owner_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# User Story
# ---------------------------------------------------------------------------

class StoryCreate(BaseModel):
    title: str
    description: Optional[str] = None
    status: StoryStatus = StoryStatus.todo


class StoryRead(BaseModel):
    id: int
    project_id: int
    title: str
    description: Optional[str]
    status: StoryStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Task
# ---------------------------------------------------------------------------

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.todo
    assigned_to: Optional[int] = None


class TaskRead(BaseModel):
    id: int
    story_id: int
    title: str
    description: Optional[str]
    status: TaskStatus
    assigned_to: Optional[int]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Nested Project View
# ---------------------------------------------------------------------------

class StoryWithTasks(BaseModel):
    id: int
    project_id: int
    title: str
    description: Optional[str]
    status: StoryStatus
    created_at: datetime
    updated_at: datetime
    tasks: list[TaskRead]

    class Config:
        from_attributes = True


class ProjectFullRead(BaseModel):
    id: int
    title: str
    description: Optional[str]
    owner_id: int
    created_at: datetime
    updated_at: datetime
    stories: list[StoryWithTasks]

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None
    username: Optional[str] = None
