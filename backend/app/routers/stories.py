from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.dependencies import get_current_user, get_db
from app.models import Project, Task, User, UserStory
from app.schemas import StoryCreate, StoryRead

router = APIRouter(prefix="/stories", tags=["Stories"])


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


def assert_project_owner(project_id: int, db: Session, current_user: User) -> Project:
    """Ensure the project exists and is owned by the current user."""
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with id {project_id} not found.",
        )
    if project.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to modify this project.",
        )
    return project


def assert_story_owner(story: UserStory, db: Session, current_user: User) -> Project:
    """
    Ensure story access is allowed using:
    story.project.owner_id == current_user.id
    """
    project = assert_project_owner(story.project_id, db, current_user)
    return project


# ---------------------------------------------------------------------------
# GET /stories/project/{project_id}
# ---------------------------------------------------------------------------

@router.get(
    "/project/{project_id}",
    response_model=list[StoryRead],
    status_code=status.HTTP_200_OK,
    summary="List all stories for a project",
)
def list_project_stories(
    project_id: int,
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[UserStory]:
    """Return all stories under a project owned by the authenticated user."""
    assert_project_owner(project_id, db, current_user)
    stories = db.exec(
        select(UserStory)
        .where(UserStory.project_id == project_id)
        .offset(skip)
        .limit(limit)
    ).all()
    return stories


# ---------------------------------------------------------------------------
# POST /stories/project/{project_id}
# ---------------------------------------------------------------------------

@router.post(
    "/project/{project_id}",
    response_model=StoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a story under a project",
)
def create_story(
    project_id: int,
    payload: StoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserStory:
    """Create a new story in a project owned by the authenticated user."""
    assert_project_owner(project_id, db, current_user)
    story = UserStory(
        project_id=project_id,
        title=payload.title,
        description=payload.description,
        status=payload.status,
    )
    db.add(story)
    db.commit()
    db.refresh(story)
    return story


# ---------------------------------------------------------------------------
# GET /stories/{story_id}
# ---------------------------------------------------------------------------

@router.get(
    "/{story_id}",
    response_model=StoryRead,
    status_code=status.HTTP_200_OK,
    summary="Get a story by ID",
)
def get_story(
    story_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserStory:
    """Fetch one story and ensure it belongs to the current user's project."""
    story = get_story_or_404(story_id, db)
    assert_story_owner(story, db, current_user)
    return story


# ---------------------------------------------------------------------------
# PATCH /stories/{story_id}
# ---------------------------------------------------------------------------

@router.patch(
    "/{story_id}",
    response_model=StoryRead,
    status_code=status.HTTP_200_OK,
    summary="Update a story",
)
def update_story(
    story_id: int,
    payload: StoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserStory:
    """Update story title, description, or status for authorized users."""
    story = get_story_or_404(story_id, db)
    assert_story_owner(story, db, current_user)

    if payload.title is not None:
        story.title = payload.title
    if payload.description is not None:
        story.description = payload.description
    if payload.status is not None:
        story.status = payload.status
    story.updated_at = datetime.now(timezone.utc)

    db.add(story)
    db.commit()
    db.refresh(story)
    return story


# ---------------------------------------------------------------------------
# DELETE /stories/{story_id}
# ---------------------------------------------------------------------------

@router.delete(
    "/{story_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a story",
)
def delete_story(
    story_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a story if it belongs to a project owned by the current user."""
    story = get_story_or_404(story_id, db)
    assert_story_owner(story, db, current_user)

    tasks = db.exec(
        select(Task).where(Task.story_id == story.id)
    ).all()
    for task in tasks:
        db.delete(task)

    db.delete(story)
    db.commit()
