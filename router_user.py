"""用户认证路由 — 注册 / 登录 / 个人信息"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import User
from schemas import UserRegister, UserLogin, UserOut, TokenOut
from auth import hash_password, verify_password, create_access_token
from dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["用户认证"])


@router.post("/register", response_model=TokenOut, status_code=201)
async def register(body: UserRegister, db: AsyncSession = Depends(get_db)):
    """注册新用户 — 邮箱或手机号至少填一个"""
    if not body.email and not body.phone:
        raise HTTPException(status_code=422, detail="邮箱和手机号至少填写一个")

    # 唯一性校验
    if (await db.execute(select(User).where(User.username == body.username))).scalar_one_or_none():
        raise HTTPException(status_code=409, detail="用户名已存在")
    if body.email and (await db.execute(select(User).where(User.email == body.email))).scalar_one_or_none():
        raise HTTPException(status_code=409, detail="邮箱已被注册")
    if body.phone and (await db.execute(select(User).where(User.phone == body.phone))).scalar_one_or_none():
        raise HTTPException(status_code=409, detail="手机号已被注册")

    user = User(
        username=body.username,
        email=body.email,
        phone=body.phone,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    token, expires = create_access_token(user.id)
    return TokenOut(access_token=token, expires_in=expires, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
async def login(body: UserLogin, db: AsyncSession = Depends(get_db)):
    """登录 — 支持用户名 / 邮箱 / 手机号"""
    account = body.account.strip()

    result = await db.execute(
        select(User).where(
            (User.username == account) | (User.email == account) | (User.phone == account)
        )
    )
    user = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="账号或密码错误")
    if user.is_active != "1":
        raise HTTPException(status_code=403, detail="账号已被禁用")

    user.last_login_at = datetime.utcnow()

    token, expires = create_access_token(user.id)
    return TokenOut(access_token=token, expires_in=expires, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    """当前登录用户信息"""
    return UserOut.model_validate(current_user)
