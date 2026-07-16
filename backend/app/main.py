"""Flask 应用入口"""

from app import create_app, db
from app.models import User, Article, Category, Tag, Media

app = create_app()


@app.shell_context_processor
def make_shell_context():
    """为 flask shell 添加上下文"""
    return {'db': db, 'User': User, 'Article': Article, 'Category': Category, 'Tag': Tag, 'Media': Media}


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
