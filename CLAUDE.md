# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A lightweight Web CMS (Content Management System) built with **Flask** (backend) and **Vue 3 + Element Plus** (frontend). Features article management with draft/publish workflow, multi-level categories, tags, media uploads, and role-based access (admin/editor/author). Full product spec in `docs/PRD.md`.

## Architecture

### Backend (`backend/`)

**App factory pattern** — `app/__init__.py` creates the Flask app with extensions (SQLAlchemy, JWT, CORS, Migrate), then registers five Blueprints under `/api/<prefix>`. All database access goes through SQLAlchemy ORM; no raw queries.

```
app/
├── __init__.py          # create_app() factory — registers blueprints + extensions
├── main.py              # Entry point (flask run / python main.py)
├── config.py            # Config class — reads env vars, defaults to SQLite
├── models/              # SQLAlchemy models: User, Article, Category, Tag, Media
├── routes/              # Flask Blueprints — one file per resource
├── services/            # Business logic layer (currently empty)
```

**Key patterns:**
- **Auth**: JWT tokens (access + refresh). User role stored in JWT claims (`get_jwt()`). `@jwt_required()` protects mutating endpoints.
- **Authorization**: Article mutations check `claims['role']` — authors can only edit their own, editors/admins can edit all. Not yet extracted to a reusable decorator (the `role_required` decorator in `routes/articles.py` is defined but unused within that file).
- **Models use `to_dict()`** for JSON serialization — each model has one, some take params (e.g., `Article.to_dict(include_content=True)`, `Category.to_dict(include_children=False)`).
- **Article-tag**: Many-to-many via `article_tags` association table.
- **Category**: Self-referential — `parent_id` FK to same table for multi-level nesting.
- **Media upload**: Files stored to `backend/uploads/`, accessed via `/api/media/serve/<filename>` (flask's `send_from_directory`).

### Frontend (`frontend/`)

**Vue 3 + Vite + Element Plus + Pinia + Vue Router**. Development server on port 3000 proxies `/api` to Flask on port 5000 (`vite.config.js`).

```
src/
├── main.js              # App bootstrap — registers Pinia, Router, Element Plus, icons
├── App.vue              # Root component (just <router-view>)
├── api/                 # Axios wrapper + per-resource API modules
│   └── request.js       # Axios instance with interceptor: attaches Bearer token, handles 401/403/404/500
├── router/              # Vue Router routes (not yet created)
├── stores/              # Pinia stores (not yet created)
├── views/               # Page-level components (not yet created)
├── components/          # Reusable components (not yet created)
```

**Key patterns:**
- `api/request.js` is the central HTTP layer — all API modules import it, and its response interceptor handles global errors (auto-redirect on 401, toast on others).
- Vite dev proxy means the frontend calls `/api/*` without a host, and Vite forwards to Flask.

### Data Flow

```
Browser → Vue (Element Plus UI) → axios (api/*.js) → /api/* (Vite proxy) → Flask Blueprint → SQLAlchemy → SQLite
                                                                                  ↕
                                                                              JWT auth
```

## Commands

### Backend

```bash
cd backend

# First-time setup
pip install -r requirements.txt
cp .env.example .env

# Initialize database
flask --app app.main db init
flask --app app.main db migrate -m "Initial migration"
flask --app app.main db upgrade

# Create admin user via shell
flask --app app.main shell
# >>> from app import db; from app.models.user import User
# >>> admin = User(username='admin', email='admin@example.com', role='admin')
# >>> admin.set_password('admin123')
# >>> db.session.add(admin); db.session.commit()

# Run dev server (port 5000)
python app/main.py
```

### Frontend

```bash
cd frontend

# First-time setup
npm install

# Run dev server (port 3000, proxies /api to :5000)
npm run dev

# Production build
npm run build
```

### Running fully

Start both servers (backend :5000, frontend :3000), then open `http://localhost:3000`.

## Implementation Status

| What | Status |
|------|--------|
| Backend models + routes + auth | ✅ Complete |
| Frontend API layer | ✅ Complete |
| Frontend stores, router, views, components | ❌ Not yet created |
| Tests | ❌ None |
| Database migration | ❌ Not yet run |

## Important Conventions

- **Slug generation**: Both articles and categories auto-generate URL-safe slugs from names when not provided. Articles append a random 8-char hex suffix for uniqueness.
- **API response format**: Success returns `{ "resource_name": {...} }` for single items, `{ "articles": [...], "total": N, "pages": N, "current_page": N }` for paginated lists. Errors return `{ "error": "message" }` with appropriate HTTP status codes.
- **Role values**: `admin`, `editor`, `author` — stored as strings in the User model.
- **Article status values**: `draft`, `published`, `archived`.
- **Password hashing**: Uses Werkzeug's `generate_password_hash` / `check_password_hash` (defaults to scrypt).
