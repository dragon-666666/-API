"""路由模块"""

from .auth import bp as auth_bp
from .articles import bp as articles_bp
from .categories import bp as categories_bp
from .tags import bp as tags_bp
from .media import bp as media_bp

__all__ = ['auth_bp', 'articles_bp', 'categories_bp', 'tags_bp', 'media_bp']
