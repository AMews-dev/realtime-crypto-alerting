from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from api.dependencies.auth_dependencies import get_current_user
from config.settings import settings
from database import get_db
from repositories.refresh_token_repository import RefreshTokenRepository
from repositories.user_repository import UserRepository
from services.auth_service import AuthService, EmailAlreadyExistsError, InvalidTokenError, InvalidCredentialsError
from utils.limiter import limiter
from schemas.user_schemas import CreateUserSchema, UserLoginSchema
from sqlalchemy.orm import Session
from models.user_model import User

router = APIRouter(tags=["auth"])


def get_auth_service(db: Session = Depends(get_db)):
    user_repo = UserRepository(db, User)
    refresh_repo = RefreshTokenRepository(db)

    return AuthService(
        user_repo=user_repo,
        refresh_repo=refresh_repo,
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register_user(
        request: Request,
        user_data: CreateUserSchema,
        response: Response,
        auth_service: AuthService = Depends(get_auth_service),
):
    try:
        user, access_token, refresh_token = auth_service.register_user(
            email=str(user_data.email),
            password=user_data.password,
        )
    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=400,
            detail="Email existiert",
        ) from exc

    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=15 * 60,
        path="/",
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
        path="/api/auth/refresh",
    )

    return {
        "message": "User erfolgreich registriert",
        "is_admin": user.isAdmin,
    }


@limiter.limit("5/minute")
@router.post("/login", status_code=status.HTTP_200_OK)
def login_user(request: Request, login_data: UserLoginSchema, response: Response,
               auth_service: AuthService = Depends(get_auth_service), ):
    try:
        user, access_token,  b  = auth_service.login_user(
            email=str(login_data.email),
            password=login_data.password,
        )
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=401, detail="Email or Password incorrect.") from exc

    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=15 * 60,
        path="/",
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
        path="/api/auth/refresh",
    )

    return {
        "status": "Erfolgreich eingeloggt",
        "is_admin": user.isAdmin,
    }


@router.post("/refresh")
def refresh_token(
        request: Request,
        response: Response,
        auth_service: AuthService = Depends(get_auth_service),
):
    refresh_token_value = request.cookies.get("refresh_token")

    if not refresh_token_value:
        raise HTTPException(
            status_code=401,
            detail="Refresh token missing",
        )

    try:
        access_token, new_refresh_token = (
            auth_service.refresh_access_token(refresh_token_value)
        )

    except InvalidTokenError as exc:
        response.delete_cookie(
            "access_token",
            path="/",
        )
        response.delete_cookie(
            "refresh_token",
            path="/api/auth/refresh",
        )

        raise HTTPException(
            status_code=401,
            detail=str(exc),
        ) from exc

    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=15 * 60,
        path="/",
    )

    response.set_cookie(
        key="refresh_token",
        value=new_refresh_token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,
        path="/api/auth/refresh",
    )

    return {"message": "Token successfully refreshed"}


def logout(
        request: Request,
        response: Response,
        auth_service: AuthService = Depends(get_auth_service),
):
    refresh_token_value = request.cookies.get("refresh_token")

    auth_service.logout(refresh_token_value)

    response.delete_cookie(
        "access_token",
        path="/",
    )

    response.delete_cookie(
        "refresh_token",
        path="/api/auth/refresh",
    )

    return {"message": "Successfully logged out"}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "is_admin": current_user.isAdmin,
    }
