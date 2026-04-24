# backend/app/dependencies.py

from collections.abc import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session, SQLModel, create_engine

from app.core.config import settings

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

connect_args = {"check_same_thread": False}  # Required for SQLite

engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    connect_args=connect_args,
)

# ---------------------------------------------------------------------------
# Table creation
# ---------------------------------------------------------------------------

def create_db_and_tables() -> None:
    """Create all tables defined in SQLModel metadata."""
    SQLModel.metadata.create_all(engine)


# ---------------------------------------------------------------------------
# Session dependency
# ---------------------------------------------------------------------------

def get_db() -> Generator[Session, None, None]:
    """Yield a database session and guarantee it is closed after use."""
    with Session(engine) as session:
        try:
            yield session
        finally:
            session.close()


# ---------------------------------------------------------------------------
# OAuth2 scheme
# ---------------------------------------------------------------------------

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ---------------------------------------------------------------------------
# Auth dependency
# ---------------------------------------------------------------------------

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    """
    Extract and validate the current user from a JWT bearer token.

    Raises:
        401 - if the token is missing, invalid, expired, or user not found.
    """
    from app.models import User
    from app.utils import decode_access_token

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Decode token
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    # Extract user id from "sub" claim
    user_id: str | None = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    # Fetch user from DB
    user = db.get(User, int(user_id))
    if user is None:
        raise credentials_exception

    return user
