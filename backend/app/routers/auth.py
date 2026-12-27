from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models.db_models import AuditLog, User

router = APIRouter(prefix="/auth", tags=["Autenticación"])


class AuthRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


async def _log_audit(
    db: AsyncSession,
    action: str,
    status_str: str,
    request: Request,
    user_id=None,
) -> None:
    ip = request.client.host if request.client else None
    db.add(AuditLog(user_id=user_id, action=action, ip_address=ip, status=status_str))
    await db.commit()


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: AuthRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Registra un nuevo usuario y devuelve su JWT."""
    existing = await db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El correo ya se encuentra registrado.",
        )

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    await db.flush()

    await _log_audit(db, action="register", status_str="success", request=request, user_id=user.id)
    token = create_access_token(user.id)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: AuthRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Autentica al usuario y devuelve un JWT."""
    user = await db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        await _log_audit(
            db,
            action="auth_failed",
            status_str="failure",
            request=request,
            user_id=user.id if user else None,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas.",
        )

    await _log_audit(db, action="login", status_str="success", request=request, user_id=user.id)
    token = create_access_token(user.id)
    return TokenResponse(access_token=token)
