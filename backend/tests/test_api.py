"""API 测试用例 — 用户注册登录 + 交易 CRUD"""

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from main import app
from database import Base, get_db
from models import User, Transaction
from auth import hash_password

# ── 测试数据库 ─────────────────────────────────
TEST_DB_URL = "sqlite+aiosqlite://"

test_engine = create_async_engine(TEST_DB_URL, echo=False, connect_args={"check_same_thread": False})
TestSession = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db() -> AsyncSession:
    async with TestSession() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@pytest.fixture(autouse=True)
async def setup_db():
    """每个测试前重建空表"""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client():
    """返回已覆盖 DB 依赖的异步 HTTP 客户端"""
    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


# ═══════════════════════════════════════════════
# 用户注册 & 登录
# ═══════════════════════════════════════════════

class TestUserRegister:
    """POST /api/auth/register"""

    @pytest.mark.asyncio
    async def test_register_success(self, client: AsyncClient):
        resp = await client.post("/api/auth/register", json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "123456",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] == 1800          # 30 分钟
        assert data["user"]["username"] == "alice"

    @pytest.mark.asyncio
    async def test_register_duplicate_username(self, client: AsyncClient):
        await client.post("/api/auth/register", json={
            "username": "bob", "email": "bob@example.com", "password": "123456",
        })
        resp = await client.post("/api/auth/register", json={
            "username": "bob", "email": "bob2@example.com", "password": "123456",
        })
        assert resp.status_code == 409
        assert "用户名已存在" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, client: AsyncClient):
        await client.post("/api/auth/register", json={
            "username": "carl", "email": "carl@example.com", "password": "123456",
        })
        resp = await client.post("/api/auth/register", json={
            "username": "carl2", "email": "carl@example.com", "password": "123456",
        })
        assert resp.status_code == 409
        assert "邮箱已被注册" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_register_missing_contact(self, client: AsyncClient):
        """邮箱和手机号都为空 → 422"""
        resp = await client.post("/api/auth/register", json={
            "username": "dave", "password": "123456",
        })
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_register_short_password(self, client: AsyncClient):
        resp = await client.post("/api/auth/register", json={
            "username": "eve", "email": "eve@example.com", "password": "12",
        })
        assert resp.status_code == 422


class TestUserLogin:
    """POST /api/auth/login"""

    @pytest.mark.asyncio
    async def test_login_by_username(self, client: AsyncClient):
        # 先注册
        await client.post("/api/auth/register", json={
            "username": "frank", "email": "frank@example.com", "password": "pass123",
        })
        # 用用户名登录
        resp = await client.post("/api/auth/login", json={
            "account": "frank", "password": "pass123",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["user"]["username"] == "frank"

    @pytest.mark.asyncio
    async def test_login_by_email(self, client: AsyncClient):
        await client.post("/api/auth/register", json={
            "username": "grace", "email": "grace@example.com", "password": "pass123",
        })
        resp = await client.post("/api/auth/login", json={
            "account": "grace@example.com", "password": "pass123",
        })
        assert resp.status_code == 200
        assert resp.json()["user"]["username"] == "grace"

    @pytest.mark.asyncio
    async def test_login_by_phone(self, client: AsyncClient):
        await client.post("/api/auth/register", json={
            "username": "henry", "phone": "13800001111", "password": "pass123",
        })
        resp = await client.post("/api/auth/login", json={
            "account": "13800001111", "password": "pass123",
        })
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client: AsyncClient):
        await client.post("/api/auth/register", json={
            "username": "iris", "email": "iris@example.com", "password": "correct",
        })
        resp = await client.post("/api/auth/login", json={
            "account": "iris", "password": "wrong",
        })
        assert resp.status_code == 401
        assert "账号或密码错误" in resp.json()["detail"]

    @pytest.mark.asyncio
    async def test_login_disabled_user(self, client: AsyncClient):
        """被禁用的用户无法登录"""
        resp = await client.post("/api/auth/register", json={
            "username": "jack", "email": "jack@example.com", "password": "123456",
        })
        token = resp.json()["access_token"]

        # 绕过 API 直接禁用用户
        async with TestSession() as db:
            user = await db.get(User, resp.json()["user"]["id"])
            user.is_active = "0"
            await db.commit()

        resp2 = await client.post("/api/auth/login", json={
            "account": "jack", "password": "123456",
        })
        assert resp2.status_code == 403


class TestGetMe:
    """GET /api/auth/me"""

    @pytest.mark.asyncio
    async def test_get_me_with_token(self, client: AsyncClient):
        resp = await client.post("/api/auth/register", json={
            "username": "kate", "email": "kate@example.com", "password": "123456",
        })
        token = resp.json()["access_token"]

        resp2 = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert resp2.status_code == 200
        assert resp2.json()["username"] == "kate"

    @pytest.mark.asyncio
    async def test_get_me_without_token(self, client: AsyncClient):
        resp = await client.get("/api/auth/me")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_get_me_invalid_token(self, client: AsyncClient):
        resp = await client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
        assert resp.status_code == 401


# ═══════════════════════════════════════════════
# 交易 CRUD
# ═══════════════════════════════════════════════

@pytest.fixture
async def auth_headers(client: AsyncClient) -> dict:
    """注册并登录，返回带 Authorization 的 headers"""
    await client.post("/api/auth/register", json={
        "username": "tester", "email": "tester@example.com", "password": "test123",
    })
    login_resp = await client.post("/api/auth/login", json={
        "account": "tester", "password": "test123",
    })
    token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


class TestCreateTransaction:
    """POST /api/transactions"""

    @pytest.mark.asyncio
    async def test_create_expense(self, client: AsyncClient, auth_headers: dict):
        resp = await client.post("/api/transactions", json={
            "type": "expense",
            "amount": "38.00",
            "category": "餐饮",
            "note": "午餐",
        }, headers=auth_headers)
        assert resp.status_code == 201
        data = resp.json()
        assert data["type"] == "expense"
        assert data["amount"] == "38.00"
        assert data["category"] == "餐饮"
        assert data["note"] == "午餐"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_income(self, client: AsyncClient, auth_headers: dict):
        resp = await client.post("/api/transactions", json={
            "type": "income",
            "amount": "5000.00",
            "category": "工资",
            "account_type": "银行卡",
            "note": "7月薪资",
        }, headers=auth_headers)
        assert resp.status_code == 201
        assert resp.json()["type"] == "income"
        assert resp.json()["amount"] == "5000.00"

    @pytest.mark.asyncio
    async def test_create_requires_auth(self, client: AsyncClient):
        resp = await client.post("/api/transactions", json={
            "type": "expense", "amount": "10.00", "category": "其他",
        })
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_create_invalid_type(self, client: AsyncClient, auth_headers: dict):
        resp = await client.post("/api/transactions", json={
            "type": "refund", "amount": "10.00", "category": "其他",
        }, headers=auth_headers)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_create_negative_amount(self, client: AsyncClient, auth_headers: dict):
        resp = await client.post("/api/transactions", json={
            "type": "expense", "amount": "-5.00", "category": "其他",
        }, headers=auth_headers)
        assert resp.status_code == 422


class TestListTransactions:
    """GET /api/transactions"""

    @pytest.fixture
    async def seed_transactions(self, client: AsyncClient, auth_headers: dict):
        """造 5 条测试数据"""
        items = [
            {"type": "expense", "amount": "38.00", "category": "餐饮", "note": "午餐", "transaction_date": "2026-07-16"},
            {"type": "expense", "amount": "6.00", "category": "交通", "note": "地铁", "transaction_date": "2026-07-16"},
            {"type": "income", "amount": "5000.00", "category": "工资", "note": "7月薪资", "transaction_date": "2026-07-15"},
            {"type": "expense", "amount": "285.00", "category": "购物", "note": "日用品", "transaction_date": "2026-07-15"},
            {"type": "expense", "amount": "120.00", "category": "餐饮", "note": "聚餐", "transaction_date": "2026-07-14"},
        ]
        for item in items:
            await client.post("/api/transactions", json=item, headers=auth_headers)

    @pytest.mark.asyncio
    async def test_list_all(self, client: AsyncClient, auth_headers: dict, seed_transactions):
        resp = await client.get("/api/transactions", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 5
        assert len(data["items"]) == 5

    @pytest.mark.asyncio
    async def test_filter_by_type(self, client: AsyncClient, auth_headers: dict, seed_transactions):
        resp = await client.get("/api/transactions?type=income", headers=auth_headers)
        assert resp.json()["total"] == 1

        resp2 = await client.get("/api/transactions?type=expense", headers=auth_headers)
        assert resp2.json()["total"] == 4

    @pytest.mark.asyncio
    async def test_filter_by_category(self, client: AsyncClient, auth_headers: dict, seed_transactions):
        resp = await client.get("/api/transactions?category=餐饮", headers=auth_headers)
        assert resp.json()["total"] == 2

    @pytest.mark.asyncio
    async def test_filter_by_year_month(self, client: AsyncClient, auth_headers: dict, seed_transactions):
        resp = await client.get("/api/transactions?year_month=2026-07", headers=auth_headers)
        assert resp.json()["total"] == 5

        resp2 = await client.get("/api/transactions?year_month=2026-06", headers=auth_headers)
        assert resp2.json()["total"] == 0

    @pytest.mark.asyncio
    async def test_search_note(self, client: AsyncClient, auth_headers: dict, seed_transactions):
        resp = await client.get("/api/transactions?search=午餐", headers=auth_headers)
        assert resp.json()["total"] == 1

    @pytest.mark.asyncio
    async def test_pagination(self, client: AsyncClient, auth_headers: dict, seed_transactions):
        resp = await client.get("/api/transactions?page=1&per_page=2", headers=auth_headers)
        data = resp.json()
        assert data["total"] == 5
        assert len(data["items"]) == 2

        resp2 = await client.get("/api/transactions?page=3&per_page=2", headers=auth_headers)
        assert len(resp2.json()["items"]) == 1

    @pytest.mark.asyncio
    async def test_list_requires_auth(self, client: AsyncClient):
        resp = await client.get("/api/transactions")
        assert resp.status_code == 401


class TestGetTransaction:
    """GET /api/transactions/{id}"""

    @pytest.mark.asyncio
    async def test_get_by_id(self, client: AsyncClient, auth_headers: dict):
        create = await client.post("/api/transactions", json={
            "type": "expense", "amount": "99.99", "category": "其他", "note": "test",
        }, headers=auth_headers)
        tx_id = create.json()["id"]

        resp = await client.get(f"/api/transactions/{tx_id}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["amount"] == "99.99"

    @pytest.mark.asyncio
    async def test_get_not_found(self, client: AsyncClient, auth_headers: dict):
        resp = await client.get("/api/transactions/99999", headers=auth_headers)
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_cannot_access_others(self, client: AsyncClient, auth_headers: dict):
        """用户 A 不能查看用户 B 的交易"""
        # 创建用户 B 的交易
        resp_a = await client.post("/api/auth/register", json={
            "username": "user_a", "email": "a@example.com", "password": "123456",
        })
        token_a = resp_a.json()["access_token"]
        await client.post("/api/transactions", json={
            "type": "expense", "amount": "10.00", "category": "其他",
        }, headers={"Authorization": f"Bearer {token_a}"})

        # 用户 B 注册并尝试访问用户 A 的交易 (id=1)
        resp_b = await client.post("/api/auth/register", json={
            "username": "user_b", "email": "b@example.com", "password": "123456",
        })
        token_b = resp_b.json()["access_token"]
        # 用户 A 的交易 id 可能是 1（第一条），用户 B 尝试访问
        resp = await client.get("/api/transactions/1", headers={"Authorization": f"Bearer {token_b}"})
        assert resp.status_code == 404  # 对 B 来说不存在


class TestUpdateTransaction:
    """PUT /api/transactions/{id}"""

    @pytest.mark.asyncio
    async def test_update_field(self, client: AsyncClient, auth_headers: dict):
        create = await client.post("/api/transactions", json={
            "type": "expense", "amount": "50.00", "category": "餐饮", "note": "原备注",
        }, headers=auth_headers)
        tx_id = create.json()["id"]

        resp = await client.put(f"/api/transactions/{tx_id}", json={
            "note": "新备注", "amount": "60.00",
        }, headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["note"] == "新备注"
        assert data["amount"] == "60.00"
        assert data["category"] == "餐饮"   # 未改字段保持不变

    @pytest.mark.asyncio
    async def test_update_not_found(self, client: AsyncClient, auth_headers: dict):
        resp = await client.put("/api/transactions/99999", json={
            "note": "xxx",
        }, headers=auth_headers)
        assert resp.status_code == 404


class TestDeleteTransaction:
    """DELETE /api/transactions/{id}"""

    @pytest.mark.asyncio
    async def test_delete(self, client: AsyncClient, auth_headers: dict):
        create = await client.post("/api/transactions", json={
            "type": "expense", "amount": "10.00", "category": "其他",
        }, headers=auth_headers)
        tx_id = create.json()["id"]

        resp = await client.delete(f"/api/transactions/{tx_id}", headers=auth_headers)
        assert resp.status_code == 204

        # 确认已删除
        get_resp = await client.get(f"/api/transactions/{tx_id}", headers=auth_headers)
        assert get_resp.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_not_found(self, client: AsyncClient, auth_headers: dict):
        resp = await client.delete("/api/transactions/99999", headers=auth_headers)
        assert resp.status_code == 404
