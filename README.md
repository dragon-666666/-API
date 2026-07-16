# 记账 App

轻量级个人财务管理后端 API，支持收支记录、月度预算、消费统计。基于 FastAPI 构建，搭配 SQLite 零配置启动。

## 技术栈

| 层级 | 技术 |
|------|------|
| 框架 | **FastAPI** (Python 3.10+) |
| ORM | **SQLAlchemy 2.0** (async) |
| 数据库 | **SQLite** (aiosqlite 异步驱动) |
| 认证 | **JWT** (python-jose) — 30 分钟过期 |
| 密码 | **bcrypt** (passlib) |
| 校验 | **Pydantic v2** |

## 快速启动

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动服务（自动建表）
python run.py

# 3. 访问 Swagger 文档
# http://127.0.0.1:8000/docs
```

数据库文件 `finance_tracker.db` 首次启动自动创建在项目根目录。

## API 接口

### 用户认证

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/auth/register` | 注册（用户名 + 密码 + 邮箱/手机号） |
| `POST` | `/api/auth/login` | 登录（支持用户名/邮箱/手机号） |
| `GET` | `/api/auth/me` | 获取当前用户信息 |

### 交易记录

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/transactions` | 新增交易 |
| `GET` | `/api/transactions` | 交易列表（分页、筛选、搜索） |
| `GET` | `/api/transactions/{id}` | 交易详情 |
| `PUT` | `/api/transactions/{id}` | 编辑交易 |
| `DELETE` | `/api/transactions/{id}` | 删除交易 |

### 预算管理

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/budgets` | 创建月度预算 |
| `GET` | `/api/budgets` | 预算列表 |
| `PUT` | `/api/budgets/{id}` | 更新预算 |
| `DELETE` | `/api/budgets/{id}` | 删除预算 |

### 统计分析

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/stats/summary` | 月度收支汇总 + 预算对比 |
| `GET` | `/api/stats/categories` | 分类支出占比（饼图数据） |
| `GET` | `/api/stats/trend` | 近 N 月收支趋势（折线图数据） |

### 通用

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/health` | 健康检查 |

## 使用示例

```bash
# 注册
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"demo","email":"demo@example.com","password":"123456"}'

# 登录
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"account":"demo","password":"123456"}'

# 记账（替换 YOUR_TOKEN）
curl -X POST http://127.0.0.1:8000/api/transactions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"type":"expense","amount":38.00,"category":"餐饮","note":"午餐"}'
```

## 项目结构

```
├── main.py                  # FastAPI 入口
├── run.py                   # uvicorn 启动
├── config.py                # 配置（读取 .env）
├── database.py              # 异步数据库引擎
├── models.py                # ORM 模型（User/Transaction/Budget）
├── schemas.py               # Pydantic Schema
├── auth.py                  # JWT + bcrypt
├── dependencies.py          # 依赖注入（get_current_user）
├── router_user.py           # 用户路由
├── router_transactions.py   # 交易/预算/统计路由
├── requirements.txt         # Python 依赖
├── .env                     # 环境变量
├── PRD.md                   # 产品需求文档
└── database/init.sql        # 数据库 DDL（参考用）
```
