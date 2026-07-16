"""交易 / 预算 / 统计路由"""

import json
from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func, and_, extract
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import User, Transaction, Budget
from schemas import (
    TransactionCreate, TransactionUpdate, TransactionOut, TransactionList,
    BudgetCreate, BudgetUpdate, BudgetOut,
    MonthlySummary, CategoryStat, MonthlyTrend,
)
from dependencies import get_current_user

router = APIRouter(tags=["交易 / 预算 / 统计"])


# ═══════════════════════════════════════════════
# 交易 CRUD
# ═══════════════════════════════════════════════

@router.post("/transactions", response_model=TransactionOut, status_code=201)
async def create_transaction(
    body: TransactionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """新增一笔交易"""
    tx = Transaction(user_id=current_user.id, **body.model_dump())
    db.add(tx)
    await db.flush()
    await db.refresh(tx)
    return TransactionOut.model_validate(tx)


@router.get("/transactions", response_model=TransactionList)
async def list_transactions(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    type: str | None = Query(None, pattern="^(income|expense)$"),
    category: str | None = Query(None),
    year_month: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    search: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """交易列表 — 分页 + 筛选 + 搜索"""
    conds = [Transaction.user_id == current_user.id]

    if type:
        conds.append(Transaction.type == type)
    if category:
        conds.append(Transaction.category == category)
    if year_month:
        y, m = year_month.split("-")
        conds.append(extract("year", Transaction.transaction_date) == int(y))
        conds.append(extract("month", Transaction.transaction_date) == int(m))
    if search:
        conds.append(Transaction.note.ilike(f"%{search}%"))

    total = (await db.execute(select(func.count()).where(and_(*conds)))).scalar_one()

    rows = (
        await db.execute(
            select(Transaction)
            .where(and_(*conds))
            .order_by(Transaction.transaction_date.desc(), Transaction.created_at.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
    ).scalars().all()

    return TransactionList(
        total=total,
        items=[TransactionOut.model_validate(t) for t in rows],
    )


@router.get("/transactions/{tx_id}", response_model=TransactionOut)
async def get_transaction(
    tx_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取单笔交易"""
    tx = await db.get(Transaction, tx_id)
    if not tx or tx.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="交易记录不存在")
    return TransactionOut.model_validate(tx)


@router.put("/transactions/{tx_id}", response_model=TransactionOut)
async def update_transaction(
    tx_id: int,
    body: TransactionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """编辑交易"""
    tx = await db.get(Transaction, tx_id)
    if not tx or tx.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="交易记录不存在")

    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(tx, k, v)

    await db.flush()
    await db.refresh(tx)
    return TransactionOut.model_validate(tx)


@router.delete("/transactions/{tx_id}", status_code=204)
async def delete_transaction(
    tx_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除交易"""
    tx = await db.get(Transaction, tx_id)
    if not tx or tx.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="交易记录不存在")
    await db.delete(tx)


# ═══════════════════════════════════════════════
# 预算 CRUD
# ═══════════════════════════════════════════════

@router.post("/budgets", response_model=BudgetOut, status_code=201)
async def create_budget(
    body: BudgetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建月度预算（同一用户 + 月份唯一）"""
    exists = (
        await db.execute(
            select(Budget).where(
                Budget.user_id == current_user.id,
                Budget.year_month == body.year_month,
            )
        )
    ).scalar_one_or_none()
    if exists:
        raise HTTPException(status_code=409, detail=f"{body.year_month} 的预算已存在，请用 PUT 更新")

    b = Budget(user_id=current_user.id, year_month=body.year_month, total_budget=body.total_budget)
    if body.category_budgets:
        b.set_category_budgets({k: str(v) for k, v in body.category_budgets.items()})

    db.add(b)
    await db.flush()
    await db.refresh(b)
    return _budget_to_out(b)


@router.get("/budgets", response_model=list[BudgetOut])
async def list_budgets(
    year_month: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取当前用户的预算列表"""
    q = select(Budget).where(Budget.user_id == current_user.id)
    if year_month:
        q = q.where(Budget.year_month == year_month)
    q = q.order_by(Budget.year_month.desc())

    return [_budget_to_out(b) for b in (await db.execute(q)).scalars().all()]


@router.put("/budgets/{budget_id}", response_model=BudgetOut)
async def update_budget(
    budget_id: int,
    body: BudgetUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新预算"""
    b = await db.get(Budget, budget_id)
    if not b or b.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="预算不存在")

    if body.total_budget is not None:
        b.total_budget = body.total_budget
    if body.category_budgets is not None:
        b.set_category_budgets({k: str(v) for k, v in body.category_budgets.items()})

    await db.flush()
    await db.refresh(b)
    return _budget_to_out(b)


@router.delete("/budgets/{budget_id}", status_code=204)
async def delete_budget(
    budget_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除预算"""
    b = await db.get(Budget, budget_id)
    if not b or b.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="预算不存在")
    await db.delete(b)


# ═══════════════════════════════════════════════
# 统计
# ═══════════════════════════════════════════════

@router.get("/stats/summary", response_model=list[MonthlySummary])
async def monthly_summary(
    year_month: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """月度收支汇总 + 预算对比"""
    agg_q = (
        select(
            func.strftime("%Y-%m", Transaction.transaction_date).label("ym"),
            func.sum(func.case((Transaction.type == "income", Transaction.amount), else_=0)).label("income"),
            func.sum(func.case((Transaction.type == "expense", Transaction.amount), else_=0)).label("expense"),
        )
        .where(Transaction.user_id == current_user.id)
        .group_by("ym")
    )
    if year_month:
        agg_q = agg_q.having(func.strftime("%Y-%m", Transaction.transaction_date) == year_month)
    agg_q = agg_q.order_by("ym")

    agg_rows = (await db.execute(agg_q)).all()
    months = [r.ym for r in agg_rows]

    budget_map: dict[str, Budget] = {}
    if months:
        b_rows = (
            await db.execute(
                select(Budget).where(Budget.user_id == current_user.id, Budget.year_month.in_(months))
            )
        ).scalars().all()
        budget_map = {b.year_month: b for b in b_rows}

    result = []
    for r in agg_rows:
        income = r.income or Decimal("0")
        expense = r.expense or Decimal("0")
        bud = budget_map.get(r.ym)
        b_total = bud.total_budget if bud else None
        remaining = (b_total - expense) if b_total is not None else None
        pct = (round(float(expense / b_total * 100), 1)) if b_total and b_total > 0 else None

        result.append(MonthlySummary(
            year_month=r.ym, total_income=income, total_expense=expense,
            balance=income - expense, budget_total=b_total,
            budget_remaining=remaining, budget_percent=pct,
        ))

    return result


@router.get("/stats/categories", response_model=list[CategoryStat])
async def category_stats(
    year_month: str = Query(..., pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    type: str = Query("expense", pattern="^(income|expense)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """某月分类占比（饼图数据）"""
    y, m = year_month.split("-")
    rows = (
        await db.execute(
            select(Transaction.category, func.sum(Transaction.amount).label("total"))
            .where(
                Transaction.user_id == current_user.id,
                Transaction.type == type,
                extract("year", Transaction.transaction_date) == int(y),
                extract("month", Transaction.transaction_date) == int(m),
            )
            .group_by(Transaction.category)
            .order_by(func.sum(Transaction.amount).desc())
        )
    ).all()

    grand = sum((r.total or Decimal("0")) for r in rows)
    return [
        CategoryStat(
            category=r.category, amount=r.total,
            percent=round(float(r.total / grand * 100), 1) if grand > 0 else 0.0,
        )
        for r in rows
    ]


@router.get("/stats/trend", response_model=list[MonthlyTrend])
async def monthly_trend(
    months: int = Query(6, ge=1, le=24),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """近 N 个月收支趋势（折线图数据）"""
    start = (date.today().replace(day=1) - timedelta(days=months * 31)).replace(day=1)

    rows = (
        await db.execute(
            select(
                func.strftime("%Y-%m", Transaction.transaction_date).label("ym"),
                func.sum(func.case((Transaction.type == "income", Transaction.amount), else_=0)).label("income"),
                func.sum(func.case((Transaction.type == "expense", Transaction.amount), else_=0)).label("expense"),
            )
            .where(Transaction.user_id == current_user.id, Transaction.transaction_date >= start)
            .group_by("ym")
            .order_by("ym")
        )
    ).all()

    return [
        MonthlyTrend(year_month=r.ym, income=r.income or Decimal("0"), expense=r.expense or Decimal("0"))
        for r in rows
    ]


# ── 辅助 ──────────────────────────────────────
def _budget_to_out(b: Budget) -> BudgetOut:
    return BudgetOut(
        id=b.id, user_id=b.user_id, year_month=b.year_month,
        total_budget=b.total_budget,
        category_budgets=b.get_category_budgets() or None,
        is_alerted=b.is_alerted,
        created_at=b.created_at, updated_at=b.updated_at,
    )
