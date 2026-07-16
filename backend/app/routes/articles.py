"""文章路由"""

import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app import db
from app.models.article import Article
from app.models.user import User

bp = Blueprint('articles', __name__)


def generate_slug(title):
    """从标题生成 slug"""
    slug = title.lower().strip()
    slug = ''.join(c if c.isalnum() or c in '-_' else '-' for c in slug)
    slug = '-'.join(filter(None, slug.split('-')))
    return f"{slug}-{uuid.uuid4().hex[:8]}"


def role_required(*roles):
    """角色权限装饰器"""
    def decorator(f):
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            if claims.get('role') not in roles:
                return jsonify({'error': '权限不足'}), 403
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator


@bp.route('', methods=['GET'])
def get_articles():
    """获取文章列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    status = request.args.get('status')  # 筛选状态
    category_id = request.args.get('category_id', type=int)
    tag_id = request.args.get('tag_id', type=int)
    search = request.args.get('search')  # 搜索关键词

    query = Article.query

    # 权限控制：非管理员只能查看已发布文章
    claims = get_jwt() if request.headers.get('Authorization') else {}
    if claims.get('role') not in ['admin', 'editor']:
        query = query.filter_by(status='published')

    if status:
        query = query.filter_by(status=status)
    if category_id:
        query = query.filter_by(category_id=category_id)
    if tag_id:
        query = query.filter(Article.tags.any(id=tag_id))
    if search:
        query = query.filter(
            db.or_(
                Article.title.ilike(f'%{search}%'),
                Article.content.ilike(f'%{search}%')
            )
        )

    # 按发布时间排序
    query = query.order_by(Article.published_at.desc() if Article.published_at else Article.created_at.desc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    articles = pagination.items

    return jsonify({
        'articles': [article.to_dict() for article in articles],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }), 200


@bp.route('/<int:article_id>', methods=['GET'])
def get_article(article_id):
    """获取单篇文章"""
    article = Article.query.get(article_id)

    if not article:
        return jsonify({'error': '文章不存在'}), 404

    # 权限控制
    claims = get_jwt() if request.headers.get('Authorization') else {}
    if article.status != 'published' and claims.get('role') not in ['admin', 'editor']:
        if not claims or article.author_id != get_jwt_identity():
            return jsonify({'error': '无权查看'}), 403

    # 增加阅读量
    article.view_count += 1
    db.session.commit()

    return jsonify({'article': article.to_dict()}), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_article():
    """创建文章"""
    data = request.get_json()

    if not data or not data.get('title'):
        return jsonify({'error': '标题不能为空'}), 400

    current_user_id = get_jwt_identity()
    claims = get_jwt()

    # 创建文章
    article = Article(
        title=data['title'],
        slug=data.get('slug') or generate_slug(data['title']),
        content=data.get('content', ''),
        excerpt=data.get('excerpt'),
        status=data.get('status', 'draft'),
        author_id=current_user_id,
        category_id=data.get('category_id'),
        is_featured=data.get('is_featured', False)
    )

    if data.get('status') == 'published':
        article.published_at = datetime.utcnow()

    # 添加标签
    if data.get('tag_ids'):
        from app.models.tag import Tag
        tags = Tag.query.filter(Tag.id.in_(data['tag_ids'])).all()
        article.tags = tags

    db.session.add(article)
    db.session.commit()

    return jsonify({'article': article.to_dict()}), 201


@bp.route('/<int:article_id>', methods=['PUT'])
@jwt_required()
def update_article(article_id):
    """更新文章"""
    article = Article.query.get(article_id)

    if not article:
        return jsonify({'error': '文章不存在'}), 404

    current_user_id = get_jwt_identity()
    claims = get_jwt()

    # 权限检查
    if claims.get('role') == 'author' and article.author_id != current_user_id:
        return jsonify({'error': '只能编辑自己的文章'}), 403

    data = request.get_json()

    if data.get('title'):
        article.title = data['title']
    if data.get('slug'):
        article.slug = data['slug']
    if data.get('content') is not None:
        article.content = data['content']
    if data.get('excerpt') is not None:
        article.excerpt = data['excerpt']
    if data.get('status'):
        article.status = data['status']
        if data['status'] == 'published' and not article.published_at:
            article.published_at = datetime.utcnow()
    if data.get('category_id') is not None:
        article.category_id = data['category_id']
    if data.get('is_featured') is not None:
        article.is_featured = data['is_featured']

    # 更新标签
    if 'tag_ids' in data:
        from app.models.tag import Tag
        tags = Tag.query.filter(Tag.id.in_(data['tag_ids'])).all()
        article.tags = tags

    db.session.commit()

    return jsonify({'article': article.to_dict()}), 200


@bp.route('/<int:article_id>', methods=['DELETE'])
@jwt_required()
def delete_article(article_id):
    """删除文章"""
    article = Article.query.get(article_id)

    if not article:
        return jsonify({'error': '文章不存在'}), 404

    current_user_id = get_jwt_identity()
    claims = get_jwt()

    # 权限检查
    if claims.get('role') == 'author' and article.author_id != current_user_id:
        return jsonify({'error': '只能删除自己的文章'}), 403

    db.session.delete(article)
    db.session.commit()

    return jsonify({'message': '文章已删除'}), 200
