"""数据模型 - 媒体文件"""

from datetime import datetime

from app import db


class Media(db.Model):
    """媒体文件模型"""

    __tablename__ = 'media'

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(256), nullable=False)  # 存储的文件名
    original_name = db.Column(db.String(256))  # 原始文件名
    mime_type = db.Column(db.String(100))
    file_size = db.Column(db.BigInteger)  # 文件大小（字节）
    file_path = db.Column(db.String(500), nullable=False)  # 相对路径
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'filename': self.filename,
            'original_name': self.original_name,
            'mime_type': self.mime_type,
            'file_size': self.file_size,
            'file_path': self.file_path,
            'uploaded_by': self.uploaded_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<Media {self.original_name}>'
