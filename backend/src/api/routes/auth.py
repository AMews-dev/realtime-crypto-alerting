from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from database import get_db
from repositories.user_repository import UserRepository
from services.auth_service import AuthService, EmailAlreadyExistsError, InvalidTokenError, InvalidCredentialsError
from utils.limiter import limiter
from schemas.user_schemas import CreateUserSchema, UserLoginSchema
from sqlalchemy.orm import Session
from models.user_model import User

router = APIRouter(tags=["auth"])


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    user_repo = UserRepository(db, User)
    return AuthService(user_repo=user_repo)


@router.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register_user(request: Request, user_data: CreateUserSchema, response: Response,
                  auth_service: AuthService = Depends(get_auth_service)):
    try:
        _, token = auth_service.register_user(
            email=str(user_data.email),
            password=user_data.password,
        )
    except EmailAlreadyExistsError as exc:
        raise HTTPException(status_code=400, detail="Email existiert") from exc

    response.set_cookie(
        key="access_token",
        value=f"Bearer {token}",
        httponly=True,
        max_age=1800,
        samesite="lax",
    )
    return {"message": "User erfolgreich registriert"}


ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24


@limiter.limit("5/minute")
@router.post("/login", status_code=status.HTTP_200_OK)
def login_user(request: Request, login_data: UserLoginSchema, response: Response,
               auth_service: AuthService = Depends(get_auth_service), ):
    try:
        user, access_token, refresh_token = auth_service.login_user(
            email=str(login_data.email),
            password=login_data.password,
        )
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=401, detail="Email or Password incorrect.") from exc

    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        samesite="lax",
        max_age=15 * 60,
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="lax",
        path="/api/auth/refresh",
        max_age=7 * 24 * 60 * 60,
    )

    return {
        "status": "Erfolgreich eingeloggt",
        "is_admin": user.isAdmin,
    }


@router.post("/refresh")
def refresh_token(request: Request, response: Response, auth_service: AuthService = Depends(get_auth_service), ):
    # 1. Refresh-Token aus Cookie lesen
    re_token = request.cookies.get("refresh_token")
    if not re_token:
        raise HTTPException(status_code=401, detail="Kein Refresh-Token vorhanden")

    try:
        new_access_token = auth_service.refresh_access_token(re_token)
    except InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    response.set_cookie(
        key="access_token",
        value=f"Bearer {new_access_token}",
        httponly=True,
        samesite="lax",
        max_age=15 * 60,
    )

    return {"status": "Token erfolgreich erneuert"}


@router.post("logout", status_code=status.HTTP_200_OK)
def logout(response: Response):
    response.delete_cookie("access_token")
    response.delete_cookie(
        "refresh_token",
        path="/api/auth/refresh",
    )

    return {"message": "Logout erfolgreich"}
