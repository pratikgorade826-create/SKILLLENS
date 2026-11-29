"""Authentication routes: register, login, current user."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.database import repository as repo
from app.schemas.models import (
    AuthResponse,
    UserLoginRequest,
    UserPublic,
    UserRegisterRequest,
)
from app.utils.auth import (
    create_access_token,
    get_current_user_id,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegisterRequest):
    existing = await repo.get_user_by_email(payload.email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please log in instead.",
        )

    pw_hash = hash_password(payload.password)
    user_doc = await repo.create_user(payload.full_name, payload.email, pw_hash)
    token = create_access_token(user_doc["user_id"], user_doc["email"])
    return AuthResponse(
        access_token=token,
        user=repo.user_doc_to_public(user_doc),
    )


@router.post("/login", response_model=AuthResponse)
async def login(payload: UserLoginRequest):
    user_doc = await repo.get_user_by_email(payload.email)
    if user_doc is None or not verify_password(payload.password, user_doc["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(user_doc["user_id"], user_doc["email"])
    return AuthResponse(
        access_token=token,
        user=repo.user_doc_to_public(user_doc),
    )


@router.get("/me", response_model=UserPublic)
async def get_me(user_id: str = Depends(get_current_user_id)):
    user_doc = await repo.get_user_by_id(user_id)
    if user_doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return repo.user_doc_to_public(user_doc)
