"""SQLAlchemy 模型 — users / transactions / budgets"""

import json
from datetime import datetime

from sqlalchemy import (
    BigInteger, Column, String, DateTime, Date, Numeric, Text, ForeignKey,
    UniqueConstraint, Index, func,
)
from sqlalchemy.orm import relationship

from database import Base


def _now():
    return datetime.utcnow()


class User(Base):
    __tablename__ = "users"

    id            = Column(BigInteger, primary_key=True, autoincrement=True)
    username      = Column(String(50), unique=True, nullable=False, index=True)
    email         = Column(String(100), unique=True, nullable=True)
    phone         = Column(String(20), unique=True, nullable=True)
    password_hash = Column(String(255), nullable=False)
    avatar_url    = Column(String(500), nullable=True)
    is_active     = Column(String(1), nullable=False, default="1", server_default="1")
    last_login_at = Column(DateTime, nullable=True)
    created_at    = Column(DateTime, nullable=False, default=_now, server_default=func.now())
    updated_at    = Column(DateTime, nullable=False, default=_now, onupdate=_now, server_default=func.now())

    transactions = relationship("Transaction", back_populates="user", cascade="all, delete-orphan")
    budgets      = relationship("Budget", back_populates="user", cascade="all, delete-orphan")


class Transaction(Base):
    __tablename__ = "transactions"

    id               = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id          = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    type             = Column(String(10), nullable=False)   # 'income' | 'expense'
    amount           = Column(Numeric(12, 2), nullable=False)
    category         = Column(String(50), nullable=False, index=True)
    account_type     = Column(String(30), nullable=True)
    transaction_date = Column(Date, nullable=False, index=True)
    note             = Column(String(200), nullable=True)
    created_at       = Column(DateTime, nullable=False, default=_now, server_default=func.now())
    updated_at       = Column(DateTime, nullable=False, default=_now, onupdate=_now, server_default=func.now())

    user = relationship("User", back_populates="transactions")

    __table_args__ = (
        Index("idx_tx_user_date", "user_id", "transaction_date"),
        Index("idx_tx_user_cat_date", "user_id", "category", "transaction_date"),
    )


class Budget(Base):
    __tablename__ = "budgets"

    id               = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id          = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    year_month       = Column(String(7), nullable=False)   # 'YYYY-MM'
    total_budget     = Column(Numeric(12, 2), nullable=True)
    category_budgets = Column(Text, nullable=True)          # JSON: {"餐饮":1500,"交通":500}
    is_alerted       = Column(String(1), nullable=False, default="0", server_default="0")
    created_at       = Column(DateTime, nullable=False, default=_now, server_default=func.now())
    updated_at       = Column(DateTime, nullable=False, default=_now, onupdate=_now, server_default=func.now())

    user = relationship("User", back_populates="budgets")

    def get_category_budgets(self) -> dict:
        return json.loads(self.category_budgets) if self.category_budgets else {}

    def set_category_budgets(self, data: dict):
        self.category_budgets = json.dumps(data, ensure_ascii=False) if data else None

    __table_args__ = (
        UniqueConstraint("user_id", "year_month", name="uq_budget_user_month"),
        Index("idx_budget_ym", "year_month"),
    )
