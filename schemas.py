"""Pydantic 请求 / 响应 Schema"""

from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, Field


# ── 用户 / 认证 ────────────────────────────────
class UserRegister(BaseModel):
    username: str = Field(..., min_length=2, max_length=50, examples=["zhangsan"])
    email: str | None = Field(None, max_length=100, examples=["user@example.com"])
    phone: str | None = Field(None, max_length=20, examples=["13800138000"])
    password: str = Field(..., min_length=6, max_length=128)

class UserLogin(BaseModel):
    account: str = Field(..., max_length=100, examples=["zhangsan / user@example.com / 13800138000"])
    password: str = Field(..., min_length=1)

class UserOut(BaseModel):
    id: int
    username: str
    email: str | None = None
    phone: str | None = None
    avatar_url: str | None = None
    is_active: str = "1"
    last_login_at: datetime | None = None
    created_at: datetime | None = None
    model_config = {"from_attributes": True}

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


# ── 交易 ───────────────────────────────────────
class TransactionCreate(BaseModel):
    type: str = Field(..., pattern="^(income|expense)$", examples=["expense"])
    amount: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2, examples=["38.00"])
    category: str = Field(..., min_length=1, max_length=50, examples=["餐饮"])
    account_type: str | None = Field(None, max_length=30, examples=["微信"])
    transaction_date: date = Field(default_factory=date.today, examples=["2026-07-16"])
    note: str | None = Field(None, max_length=200, examples=["午餐"])

class TransactionUpdate(BaseModel):
    type: str | None = Field(None, pattern="^(income|expense)$")
    amount: Decimal | None = Field(None, gt=0, max_digits=12, decimal_places=2)
    category: str | None = Field(None, min_length=1, max_length=50)
    account_type: str | None = Field(None, max_length=30)
    transaction_date: date | None = None
    note: str | None = Field(None, max_length=200)

class TransactionOut(BaseModel):
    id: int
    user_id: int
    type: str
    amount: Decimal
    category: str
    account_type: str | None = None
    transaction_date: date
    note: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = {"from_attributes": True}

class TransactionList(BaseModel):
    total: int
    items: list[TransactionOut]


# ── 预算 ───────────────────────────────────────
class BudgetCreate(BaseModel):
    year_month: str = Field(..., pattern=r"^\d{4}-(0[1-9]|1[0-2])$", examples=["2026-07"])
    total_budget: Decimal | None = Field(None, gt=0, max_digits=12, decimal_places=2, examples=["5000.00"])
    category_budgets: dict[str, Decimal] | None = Field(None, examples=[{"餐饮": 1500, "交通": 500}])

class BudgetUpdate(BaseModel):
    total_budget: Decimal | None = Field(None, gt=0, max_digits=12, decimal_places=2)
    category_budgets: dict[str, Decimal] | None = None

class BudgetOut(BaseModel):
    id: int
    user_id: int
    year_month: str
    total_budget: Decimal | None = None
    category_budgets: dict | None = None
    is_alerted: str = "0"
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = {"from_attributes": True}


# ── 统计 ───────────────────────────────────────
class MonthlySummary(BaseModel):
    year_month: str
    total_income: Decimal
    total_expense: Decimal
    balance: Decimal
    budget_total: Decimal | None = None
    budget_remaining: Decimal | None = None
    budget_percent: float | None = None

class CategoryStat(BaseModel):
    category: str
    amount: Decimal
    percent: float

class MonthlyTrend(BaseModel):
    year_month: str
    income: Decimal
    expense: Decimal
