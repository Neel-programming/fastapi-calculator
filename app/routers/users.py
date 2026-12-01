"""User registration, login, and current-user routes."""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import (
    DUMMY_HASH,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.database import get_db
from app.models import User
from app.schemas import Token, UserCreate, UserLogin, UserRead

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["Users"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"description": "Invalid data, or the username or email is taken"}},
)
def register(user: UserCreate, db: Session = Depends(get_db)):
    """Create an account. The password is stored only as a bcrypt hash."""
    new_user = User(
        username=user.username,
        email=user.email,
        password_hash=hash_password(user.password),
    )
    db.add(new_user)
    # EAFP: let the database enforce uniqueness rather than querying first
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.warning("Duplicate registration attempt for %s", user.username)
        raise HTTPException(status_code=400, detail="Username or email already registered.")
    db.refresh(new_user)
    logger.info("User registered: %s", user.username)
    return new_user


@router.post(
    "/login",
    response_model=Token,
    responses={401: {"description": "Wrong email or password"}},
)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """Check the email and password and return a JWT access token that lasts 30 minutes."""
    user = db.scalar(select(User).where(User.email == credentials.email))

    # Unknown emails still run a bcrypt check, and both failures get the same
    # message, so an attacker cannot tell which emails have accounts.
    stored_hash = user.password_hash if user else DUMMY_HASH
    if not verify_password(credentials.password, stored_hash) or user is None:
        logger.warning("Failed login for %s", credentials.email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    logger.info("User logged in: %s", user.username)
    return Token(access_token=create_access_token(user.id))


@router.get(
    "/me",
    response_model=UserRead,
    responses={401: {"description": "Missing, invalid, or expired token"}},
)
def read_current_user(user: User = Depends(get_current_user)):
    """Return the logged-in user. The login page calls this to check its saved token."""
    return user