from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.dependencies import get_current_user, get_db
from app.models import Project, Task, User, UserStory
from app.schemas import TaskCreate, TaskRead

router = APIRouter(prefix="/tasks", tags=["Tasks"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_story_or_404(story_id: int, db: Session) -> UserStory:
    """Fetch a story by ID or raise 404."""
    story = db.get(UserStory, story_id)
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Story with id {story_id} not found.",
        )
    return story


def get_task_or_404(task_id: int, db: Session) -> Task:
    """Fetch a task by ID or raise 404."""
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found.",
        )
    return task


def assert_story_owner(story: UserStory, db: Session, current_user: User) -> None:
    """Raise 403 if the current user does not own the parent project."""
    project = db.get(Project, story.project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with id {story.project_id} not found.",
        )

    if project.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to modify this project.",
        )


# ---------------------------------------------------------------------------
# GET /tasks/story/{story_id}
# ---------------------------------------------------------------------------

@router.get(
    "/story/{story_id}",
    response_model=list[TaskRead],
    status_code=status.HTTP_200_OK,
    summary="List all tasks for a story",
)
def list_story_tasks(
    story_id: int,
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Task]:
    """Return all tasks under a story in a project owned by the user."""
    story = get_story_or_404(story_id, db)
    assert_story_owner(story, db, current_user)
    tasks = db.exec(
        select(Task)
        .where(Task.story_id == story_id)
        .offset(skip)
        .limit(limit)
    ).all()
    return tasks


# ---------------------------------------------------------------------------
# POST /tasks/story/{story_id}
# ---------------------------------------------------------------------------

@router.post(
    "/story/{story_id}",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a task under a story",
)
def create_task(
    story_id: int,
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    """Create a new task in a story under the user's project."""
    story = get_story_or_404(story_id, db)
    assert_story_owner(story, db, current_user)

    task = Task(
        story_id=story_id,
        title=payload.title,
        description=payload.description,
        status=payload.status,
        assigned_to=payload.assigned_to,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


# ---------------------------------------------------------------------------
# GET /tasks/{task_id}
# ---------------------------------------------------------------------------

@router.get(
    "/{task_id}",
    response_model=TaskRead,
    status_code=status.HTTP_200_OK,
    summary="Get a task by ID",
)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    """Fetch one task and ensure it belongs to the current user's story."""
    task = get_task_or_404(task_id, db)
    story = get_story_or_404(task.story_id, db)
    assert_story_owner(story, db, current_user)
    return task


# ---------------------------------------------------------------------------
# PATCH /tasks/{task_id}
# ---------------------------------------------------------------------------

@router.patch(
    "/{task_id}",
    response_model=TaskRead,
    status_code=status.HTTP_200_OK,
    summary="Update a task",
)
def update_task(
    task_id: int,
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    """Partially update a task owned through the parent story/project."""
    task = get_task_or_404(task_id, db)
    story = get_story_or_404(task.story_id, db)
    assert_story_owner(story, db, current_user)

    if payload.title is not None:
        task.title = payload.title
    if payload.description is not None:
        task.description = payload.description
    if payload.status is not None:
        task.status = payload.status
    task.assigned_to = payload.assigned_to

    task.updated_at = datetime.now(timezone.utc)

    db.add(task)
    db.commit()
    db.refresh(task)
    return task


# ---------------------------------------------------------------------------
# DELETE /tasks/{task_id}
# ---------------------------------------------------------------------------

@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a task",
)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a task if it belongs to a project owned by the current user."""
    task = get_task_or_404(task_id, db)
    story = get_story_or_404(task.story_id, db)
    assert_story_owner(story, db, current_user)

    db.delete(task)
    db.commit()
