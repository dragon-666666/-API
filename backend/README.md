# CMS 后端

基于 Flask 的内容管理系统后端 API。

## 技术栈

- Flask 3.0 - Web 框架
- SQLAlchemy 2.0 - ORM
- Flask-JWT-Extended - JWT 认证
- Flask-Migrate - 数据库迁移

## 安装

```bash
# 创建虚拟环境
python -m venv .venv
.venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

## 配置

复制 `.env.example` 为 `.env` 并修改配置：

```bash
cp .env.example .env
```

## 运行

```bash
# 初始化数据库
flask db init
flask db migrate -m "Initial migration"
flask db upgrade

# 启动服务
python app/main.py
```

服务将在 `http://localhost:5000` 启动。

## API 端点

### 认证
- `POST /api/auth/login` - 登录
- `POST /api/auth/register` - 注册
- `POST /api/auth/refresh` - 刷新 Token
- `GET /api/auth/me` - 获取当前用户
- `POST /api/auth/logout` - 登出

### 文章
- `GET /api/articles` - 获取文章列表
- `GET /api/articles/<id>` - 获取文章详情
- `POST /api/articles` - 创建文章
- `PUT /api/articles/<id>` - 更新文章
- `DELETE /api/articles/<id>` - 删除文章

### 分类
- `GET /api/categories` - 获取分类列表
- `GET /api/categories/<id>` - 获取分类详情
- `POST /api/categories` - 创建分类
- `PUT /api/categories/<id>` - 更新分类
- `DELETE /api/categories/<id>` - 删除分类

### 标签
- `GET /api/tags` - 获取标签列表
- `GET /api/tags/<id>` - 获取标签详情
- `POST /api/tags` - 创建标签
- `PUT /api/tags/<id>` - 更新标签
- `DELETE /api/tags/<id>` - 删除标签

### 媒体
- `GET /api/media` - 获取媒体列表
- `POST /api/media/upload` - 上传文件
- `GET /api/media/<id>` - 获取媒体详情
- `DELETE /api/media/<id>` - 删除文件

## 创建管理员账号

使用 Python shell 创建第一个管理员：

```bash
flask shell
```

```python
from app import db
from app.models.user import User

admin = User(username='admin', email='admin@example.com', role='admin')
admin.set_password('admin123')
db.session.add(admin)
db.session.commit()
```

## 默认用户

- 用户名：`admin`
- 密码：`admin123`

（首次运行时需手动创建）
