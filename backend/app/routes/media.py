"""媒体文件路由"""

import os
import uuid
from werkzeug.utils import secure_filename
from flask import Blueprint, request, jsonify, current_app, send_from_directory
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.media import Media

bp = Blueprint('media', __name__)


def allowed_file(filename, app):
    """检查文件扩展名是否允许"""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in app.config['ALLOWED_EXTENSIONS']


@bp.route('', methods=['GET'])
def get_media():
    """获取媒体文件列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    mime_type = request.args.get('mime_type')  # 按类型筛选

    query = Media.query.order_by(Media.created_at.desc())

    if mime_type:
        if mime_type.startswith('image/'):
            query = query.filter(Media.mime_type.like('image/%'))
        elif mime_type.startswith('video/'):
            query = query.filter(Media.mime_type.like('video/%'))
        else:
            query = query.filter(Media.mime_type == mime_type)

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    media_items = pagination.items

    return jsonify({
        'media': [item.to_dict() for item in media_items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }), 200


@bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_file():
    """上传文件"""
    if 'file' not in request.files:
        return jsonify({'error': '没有文件'}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({'error': '文件名为空'}), 400

    if not allowed_file(file.filename, current_app):
        return jsonify({'error': '不支持的文件类型'}), 400

    # 生成唯一文件名
    original_name = secure_filename(file.filename)
    ext = original_name.rsplit('.', 1)[1].lower() if '.' in original_name else ''
    filename = f"{uuid.uuid4().hex}.{ext}" if ext else uuid.uuid4().hex

    # 确保上传目录存在
    upload_folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_folder, exist_ok=True)

    # 保存文件
    file_path = os.path.join(upload_folder, filename)
    file.save(file_path)

    # 获取文件大小
    file_size = os.path.getsize(file_path)

    # 获取 MIME 类型
    mime_type = file.content_type or 'application/octet-stream'

    # 创建媒体记录
    media = Media(
        filename=filename,
        original_name=original_name,
        mime_type=mime_type,
        file_size=file_size,
        file_path=f'uploads/{filename}',
        uploaded_by=get_jwt_identity()
    )

    db.session.add(media)
    db.session.commit()

    return jsonify({'media': media.to_dict()}), 201


@bp.route('/<int:media_id>', methods=['GET'])
def get_media_file(media_id):
    """获取媒体文件详情"""
    media = Media.query.get(media_id)

    if not media:
        return jsonify({'error': '文件不存在'}), 404

    return jsonify({'media': media.to_dict()}), 200


@bp.route('/<int:media_id>', methods=['DELETE'])
@jwt_required()
def delete_file(media_id):
    """删除文件"""
    media = Media.query.get(media_id)

    if not media:
        return jsonify({'error': '文件不存在'}), 404

    # 删除物理文件
    file_path = os.path.join(current_app.root_path, '..', media.file_path)
    if os.path.exists(file_path):
        os.remove(file_path)

    db.session.delete(media)
    db.session.commit()

    return jsonify({'message': '文件已删除'}), 200


@bp.route('/serve/<path:filename>')
def serve_file(filename):
    """提供文件下载/访问"""
    upload_folder = current_app.config['UPLOAD_FOLDER']
    return send_from_directory(upload_folder, filename)
