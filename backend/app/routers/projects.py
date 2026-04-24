# backend/app/routers/projects.py

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.dependencies import get_current_user, get_db
from app.models import Project, Task, User, UserStory
from app.schemas import ProjectCreate, ProjectFullRead, ProjectRead, StoryWithTasks, TaskRead

router = APIRouter(prefix="/projects", tags=["Projects"])


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def get_project_or_404(project_id: int, db: Session) -> Project:
    """Fetch a project by ID or raise 404."""
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with id {project_id} not found.",
        )
    return project


def assert_owner(project: Project, current_user: User) -> None:
    """Raise 403 if the current user is not the project owner."""
    if project.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to modify this project.",
        )


# ---------------------------------------------------------------------------
# GET /projects
# ---------------------------------------------------------------------------

@router.get(
    "/",
    response_model=list[ProjectRead],
    status_code=status.HTTP_200_OK,
    summary="List all projects for the current user",
)
def list_projects(
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Project]:
    """Return all projects owned by the authenticated user."""
    projects = db.exec(
        select(Project)
        .where(Project.owner_id == current_user.id)
        .offset(skip)
        .limit(limit)
    ).all()
    return projects


# ---------------------------------------------------------------------------
# POST /projects
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=ProjectRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Project:
    """Create a new project owned by the authenticated user."""
    project = Project(
        title=payload.title,
        description=payload.description,
        owner_id=current_user.id,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


# ---------------------------------------------------------------------------
# GET /projects/{id}
# ---------------------------------------------------------------------------

@router.get(
    "/{project_id}",
    response_model=ProjectRead,
    status_code=status.HTTP_200_OK,
    summary="Get a project by ID",
)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Project:
    """Fetch a single project. Only accessible by its owner."""
    project = get_project_or_404(project_id, db)
    assert_owner(project, current_user)
    return project


# ---------------------------------------------------------------------------
# GET /projects/{id}/full
# ---------------------------------------------------------------------------

@router.get(
    "/{project_id}/full",
    response_model=ProjectFullRead,
    status_code=status.HTTP_200_OK,
    summary="Get a project with stories and tasks",
)
def get_project_full(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectFullRead:
    """
    Fetch a project with all stories and nested tasks.
    Only accessible by the project owner.
    """
    project = get_project_or_404(project_id, db)
    assert_owner(project, current_user)

    stories = db.exec(
        select(UserStory).where(UserStory.project_id == project_id)
    ).all()

    story_ids = [story.id for story in stories if story.id is not None]
    tasks_by_story_id: dict[int, list[TaskRead]] = {story_id: [] for story_id in story_ids}

    if story_ids:
        tasks = db.exec(
            select(Task).where(Task.story_id.in_(story_ids))
        ).all()
        for task in tasks:
            tasks_by_story_id.setdefault(task.story_id, []).append(
                TaskRead.model_validate(task)
            )

    stories_with_tasks = [
        StoryWithTasks(
            id=story.id,
            project_id=story.project_id,
            title=story.title,
            description=story.description,
            status=story.status,
            created_at=story.created_at,
            updated_at=story.updated_at,
            tasks=tasks_by_story_id.get(story.id, []),
        )
        for story in stories
        if story.id is not None
    ]

    return ProjectFullRead(
        id=project.id,
        title=project.title,
        description=project.description,
        owner_id=project.owner_id,
        created_at=project.created_at,
        updated_at=project.updated_at,
        stories=stories_with_tasks,
    )


# ---------------------------------------------------------------------------
# PATCH /projects/{id}
# ---------------------------------------------------------------------------

@router.patch(
    "/{project_id}",
    response_model=ProjectRead,
    status_code=status.HTTP_200_OK,
    summary="Update a project",
)
def update_project(
    project_id: int,
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Project:
    """
    Partially update a project's title or description.
    Only the owner can perform this action.
    """
    project = get_project_or_404(project_id, db)
    assert_owner(project, current_user)

    if payload.title is not None:
        project.title = payload.title
    if payload.description is not None:
        project.description = payload.description

    project.updated_at = datetime.now(timezone.utc)

    db.add(project)
    db.commit()
    db.refresh(project)
    return project


# ---------------------------------------------------------------------------
# DELETE /projects/{id}
# ---------------------------------------------------------------------------

@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project",
)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Permanently delete a project.
    Only the owner can perform this action.
    """
    project = get_project_or_404(project_id, db)
    assert_owner(project, current_user)

    stories = db.exec(
        select(UserStory).where(UserStory.project_id == project.id)
    ).all()
    story_ids = [story.id for story in stories if story.id is not None]

    if story_ids:
        tasks = db.exec(
            select(Task).where(Task.story_id.in_(story_ids))
        ).all()
        for task in tasks:
            db.delete(task)

    for story in stories:
        db.delete(story)

    db.delete(project)
    db.commit()
