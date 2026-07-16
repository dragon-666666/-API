"""CMS 后端应用"""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_migrate import Migrate

from .config import Config

# 初始化扩展
db = SQLAlchemy()
jwt = JWTManager()
migrate = Migrate()


def create_app(config_class=Config):
    """应用工厂函数"""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 初始化扩展
    db.init_app(app)
    jwt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    migrate.init_app(app, db)

    # 注册路由
    from .routes import auth, articles, categories, tags, media

    app.register_blueprint(auth.bp, url_prefix='/api/auth')
    app.register_blueprint(articles.bp, url_prefix='/api/articles')
    app.register_blueprint(categories.bp, url_prefix='/api/categories')
    app.register_blueprint(tags.bp, url_prefix='/api/tags')
    app.register_blueprint(media.bp, url_prefix='/api/media')

    # 健康检查端点
    @app.route('/api/health')
    def health():
        return {'status': 'ok'}

    # 错误处理
    @app.errorhandler(404)
    def not_found(error):
        return {'error': 'Not found'}, 404

    @app.errorhandler(500)
    def internal_error(error):
        return {'error': 'Internal server error'}, 500

    return app
