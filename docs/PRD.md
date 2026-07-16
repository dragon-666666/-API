# 产品需求文档 (PRD) - Web 内容管理系统

## 1. 产品概述

### 1.1 产品定位
一个轻量级、易用的 Web 内容管理系统 (CMS)，适用于个人博客、企业官网、新闻门户等内容驱动的网站。

### 1.2 目标用户
- 内容创作者/博主
- 小型企业内容管理员
- 需要快速搭建内容网站的开发者

## 2. 功能需求

### 2.1 核心功能模块

| 模块 | 功能 | 描述 |
|------|------|------|
| 文章管理 | 创建/编辑/删除 | 富文本编辑器，支持 Markdown |
| 文章管理 | 草稿/发布状态 | 支持保存草稿和定时发布 |
| 文章管理 | 分类和标签 | 多级分类，多标签关联 |
| 页面管理 | 静态页面 | 关于页面、联系页面等 |
| 媒体库 | 图片/文件上传 | 拖拽上传，支持常见格式 |
| 用户管理 | 角色权限 | 管理员、编辑、作者 |
| 系统设置 | 站点配置 | 站点名称、SEO 设置 |

### 2.2 用户角色

| 角色 | 权限 |
|------|------|
| 管理员 | 全部权限，包括用户管理、系统设置 |
| 编辑 | 内容审核、发布、编辑所有文章 |
| 作者 | 创建和编辑自己的文章 |

## 3. 技术栈

### 3.1 后端
- **框架**: Flask (轻量、灵活、易扩展)
- **数据库**: SQLite (开发) / PostgreSQL (生产)
- **ORM**: SQLAlchemy
- **认证**: JWT
- **API**: RESTful

### 3.2 前端
- **框架**: Vue 3
- **UI 组件**: Element Plus
- **状态管理**: Pinia
- **构建工具**: Vite

### 3.3 开发环境
- **Python**: 3.10+
- **Node.js**: 18+

## 4. 项目结构

```
PythonProject11/
├── backend/                 # 后端代码
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py         # Flask 应用入口
│   │   ├── models/         # 数据模型
│   │   ├── routes/         # API 路由
│   │   ├── services/       # 业务逻辑
│   │   └── config.py       # 配置
│   ├── requirements.txt
│   └── .env
├── frontend/               # 前端代码
│   ├── src/
│   │   ├── views/          # 页面组件
│   │   ├── components/     # 公共组件
│   │   ├── stores/         # 状态管理
│   │   └── api/            # API 调用
│   └── package.json
└── docs/
    └── PRD.md
```

## 5. API 设计

### 5.1 认证相关
- `POST /api/auth/login` - 用户登录
- `POST /api/auth/logout` - 用户登出
- `POST /api/auth/refresh` - 刷新 Token

### 5.2 文章相关
- `GET /api/articles` - 获取文章列表
- `GET /api/articles/:id` - 获取单篇文章
- `POST /api/articles` - 创建文章
- `PUT /api/articles/:id` - 更新文章
- `DELETE /api/articles/:id` - 删除文章

### 5.3 分类相关
- `GET /api/categories` - 获取分类列表
- `POST /api/categories` - 创建分类
- `PUT /api/categories/:id` - 更新分类
- `DELETE /api/categories/:id` - 删除分类

### 5.4 媒体相关
- `GET /api/media` - 获取媒体列表
- `POST /api/media/upload` - 上传文件
- `DELETE /api/media/:id` - 删除文件

## 6. 数据模型

### 6.1 User (用户)
- id (主键)
- username (用户名，唯一)
- email (邮箱，唯一)
- password_hash (密码哈希)
- role (角色：admin/editor/author)
- created_at (创建时间)
- updated_at (更新时间)

### 6.2 Article (文章)
- id (主键)
- title (标题)
- slug (URL 别名，唯一)
- content (内容)
- excerpt (摘要)
- status (状态：draft/published/archived)
- author_id (外键 -> User)
- category_id (外键 -> Category)
- created_at (创建时间)
- updated_at (更新时间)
- published_at (发布时间)

### 6.3 Category (分类)
- id (主键)
- name (名称)
- slug (URL 别名，唯一)
- parent_id (外键 -> Category，支持多级分类)
- description (描述)

### 6.4 Tag (标签)
- id (主键)
- name (名称)
- slug (URL 别名，唯一)

### 6.5 article_tags (文章 - 标签关联表)
- article_id (外键 -> Article)
- tag_id (外键 -> Tag)

### 6.6 Media (媒体)
- id (主键)
- filename (文件名)
- original_name (原始文件名)
- mime_type (MIME 类型)
- file_size (文件大小)
- uploaded_by (外键 -> User)
- created_at (创建时间)

## 7. 页面设计

### 7.1 管理后台页面
- 登录页 `/login`
- 仪表盘 `/dashboard`
- 文章列表 `/articles`
- 文章编辑 `/articles/new`、`/articles/:id/edit`
- 分类管理 `/categories`
- 媒体库 `/media`
- 系统设置 `/settings`

### 7.2 前台页面 (可选)
- 首页 `/`
- 文章列表 `/articles`
- 文章详情 `/articles/:slug`
- 分类归档 `/categories/:slug`

## 8. 验收标准

- [ ] 用户可以成功登录/登出
- [ ] 管理员可以创建、编辑、删除文章
- [ ] 支持文章分类和标签
- [ ] 支持图片上传和管理
- [ ] 不同角色权限正确隔离
- [ ] API 响应格式统一
- [ ] 错误处理完善

## 9. 后续迭代

### Phase 2
- [ ] SEO 优化 (meta 标签、sitemap)
- [ ] 评论系统
- [ ] 内容搜索
- [ ] 访问统计

### Phase 3
- [ ] 多语言支持
- [ ] 主题系统
- [ ] 插件系统
- [ ] API 限流
