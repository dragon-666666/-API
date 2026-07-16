"""分类路由"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from app import db
from app.models.category import Category

bp = Blueprint('categories', __name__)


def generate_slug(name):
    """从名称生成 slug"""
    slug = name.lower().strip()
    slug = ''.join(c if c.isalnum() or c in '-_' else '-' for c in slug)
    slug = '-'.join(filter(None, slug.split('-')))
    return slug


@bp.route('', methods=['GET'])
def get_categories():
    """获取分类列表"""
    include_children = request.args.get('include_children', 'false').lower() == 'true'

    query = Category.query.order_by(Category.sort_order, Category.created_at)
    categories = query.all()

    if include_children:
        # 构建树形结构
        result = []
        for cat in categories:
            if not cat.parent_id:
                result.append(cat.to_dict(include_children=True))
        return jsonify({'categories': result}), 200
    else:
        return jsonify({'categories': [cat.to_dict() for cat in categories]}), 200


@bp.route('/<int:category_id>', methods=['GET'])
def get_category(category_id):
    """获取单个分类"""
    category = Category.query.get(category_id)

    if not category:
        return jsonify({'error': '分类不存在'}), 404

    return jsonify({'category': category.to_dict(include_children=True)}), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_category():
    """创建分类"""
    data = request.get_json()

    if not data or not data.get('name'):
        return jsonify({'error': '分类名称不能为空'}), 400

    # 检查 slug 是否已存在
    slug = data.get('slug') or generate_slug(data['name'])
    if Category.query.filter_by(slug=slug).first():
        return jsonify({'error': '分类 slug 已存在'}), 409

    # 检查父分类是否存在
    parent_id = data.get('parent_id')
    if parent_id and not Category.query.get(parent_id):
        return jsonify({'error': '父分类不存在'}), 400

    category = Category(
        name=data['name'],
        slug=slug,
        description=data.get('description'),
        parent_id=parent_id,
        sort_order=data.get('sort_order', 0)
    )

    db.session.add(category)
    db.session.commit()

    return jsonify({'category': category.to_dict()}), 201


@bp.route('/<int:category_id>', methods=['PUT'])
@jwt_required()
def update_category(category_id):
    """更新分类"""
    category = Category.query.get(category_id)

    if not category:
        return jsonify({'error': '分类不存在'}), 404

    data = request.get_json()

    if data.get('name'):
        category.name = data['name']
    if data.get('slug'):
        # 检查 slug 是否已被其他分类使用
        existing = Category.query.filter_by(slug=data['slug']).first()
        if existing and existing.id != category_id:
            return jsonify({'error': '分类 slug 已存在'}), 409
        category.slug = data['slug']
    if data.get('description') is not None:
        category.description = data['description']
    if data.get('parent_id') is not None:
        # 不能设置自己为父分类
        if data['parent_id'] == category_id:
            return jsonify({'error': '不能将自己设为父分类'}), 400
        category.parent_id = data['parent_id']
    if data.get('sort_order') is not None:
        category.sort_order = data['sort_order']

    db.session.commit()

    return jsonify({'category': category.to_dict()}), 200


@bp.route('/<int:category_id>', methods=['DELETE'])
@jwt_required()
def delete_category(category_id):
    """删除分类"""
    category = Category.query.get(category_id)

    if not category:
        return jsonify({'error': '分类不存在'}), 404

    # 检查是否有子分类
    if category.children:
        return jsonify({'error': '请先删除或移动子分类'}), 400

    # 检查是否有文章使用该分类
    if category.articles.count() > 0:
        return jsonify({'error': '该分类下有文章，请先移动或删除文章'}), 400

    db.session.delete(category)
    db.session.commit()

    return jsonify({'message': '分类已删除'}), 200
