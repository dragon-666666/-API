"""标签路由"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app import db
from app.models.tag import Tag

bp = Blueprint('tags', __name__)


def generate_slug(name):
    """从名称生成 slug"""
    slug = name.lower().strip()
    slug = ''.join(c if c.isalnum() or c in '-_' else '-' for c in slug)
    slug = '-'.join(filter(None, slug.split('-')))
    return slug


@bp.route('', methods=['GET'])
def get_tags():
    """获取标签列表"""
    search = request.args.get('search')

    query = Tag.query.order_by(Tag.created_at.desc())

    if search:
        query = query.filter(Tag.name.ilike(f'%{search}%'))

    tags = query.all()

    return jsonify({'tags': [tag.to_dict() for tag in tags]}), 200


@bp.route('/<int:tag_id>', methods=['GET'])
def get_tag(tag_id):
    """获取单个标签"""
    tag = Tag.query.get(tag_id)

    if not tag:
        return jsonify({'error': '标签不存在'}), 404

    return jsonify({'tag': tag.to_dict()}), 200


@bp.route('', methods=['POST'])
@jwt_required()
def create_tag():
    """创建标签"""
    data = request.get_json()

    if not data or not data.get('name'):
        return jsonify({'error': '标签名称不能为空'}), 400

    # 检查名称是否已存在
    if Tag.query.filter_by(name=data['name']).first():
        return jsonify({'error': '标签名称已存在'}), 409

    slug = data.get('slug') or generate_slug(data['name'])

    # 检查 slug 是否已存在
    if Tag.query.filter_by(slug=slug).first():
        return jsonify({'error': '标签 slug 已存在'}), 409

    tag = Tag(
        name=data['name'],
        slug=slug
    )

    db.session.add(tag)
    db.session.commit()

    return jsonify({'tag': tag.to_dict()}), 201


@bp.route('/<int:tag_id>', methods=['PUT'])
@jwt_required()
def update_tag(tag_id):
    """更新标签"""
    tag = Tag.query.get(tag_id)

    if not tag:
        return jsonify({'error': '标签不存在'}), 404

    data = request.get_json()

    if data.get('name'):
        # 检查名称是否已被其他标签使用
        existing = Tag.query.filter_by(name=data['name']).first()
        if existing and existing.id != tag_id:
            return jsonify({'error': '标签名称已存在'}), 409
        tag.name = data['name']
    if data.get('slug'):
        # 检查 slug 是否已被其他标签使用
        existing = Tag.query.filter_by(slug=data['slug']).first()
        if existing and existing.id != tag_id:
            return jsonify({'error': '标签 slug 已存在'}), 409
        tag.slug = data['slug']

    db.session.commit()

    return jsonify({'tag': tag.to_dict()}), 200


@bp.route('/<int:tag_id>', methods=['DELETE'])
@jwt_required()
def delete_tag(tag_id):
    """删除标签"""
    tag = Tag.query.get(tag_id)

    if not tag:
        return jsonify({'error': '标签不存在'}), 404

    db.session.delete(tag)
    db.session.commit()

    return jsonify({'message': '标签已删除'}), 200
