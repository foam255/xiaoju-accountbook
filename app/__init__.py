"""Flask 应用工厂：Jinja2 服务端渲染 + Session 认证 + SQLAlchemy。

旧版的前后端分离入口（CORS、JWT、frontend/dist 托管与 SPA 回退）已全部移除。
"""
import hmac
import mimetypes
import os
import secrets
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, g, render_template, request, session

from .extensions import db
from .models import User
from .utils import budget_status_label, format_money, format_percent

# Windows 注册表可能把 .js 映射为 text/plain；在应用启动时显式校正静态资源 MIME，
# 避免 nosniff 下浏览器拒绝执行 ECharts 与页面增强脚本（与旧版 BUG-005 同类问题）。
mimetypes.add_type('application/javascript', '.js')
mimetypes.add_type('application/javascript', '.mjs')
mimetypes.add_type('text/css', '.css')
mimetypes.add_type('image/svg+xml', '.svg')
mimetypes.add_type('application/json', '.json')


def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.getenv('SECRET_KEY', 'dev-secret'),
        SQLALCHEMY_DATABASE_URI=os.getenv('DATABASE_URL', 'sqlite:///ledger.db'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        TESTING=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.getenv('SESSION_COOKIE_SECURE', 'false').lower() in ('1', 'true', 'yes', 'on'),
        PERMANENT_SESSION_LIFETIME=timedelta(hours=24),
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)

    from .routes import bp
    app.register_blueprint(bp)

    @app.before_request
    def load_logged_in_user():
        uid = session.get('user_id')
        user = db.session.get(User, uid) if uid is not None else None
        if uid is not None and user is None:
            session.pop('user_id', None)
        g.user = user

    @app.before_request
    def csrf_protect():
        if request.method != 'POST':
            return None
        token = request.form.get('csrf_token') or request.headers.get('X-CSRF-Token')
        expected = session.get('_csrf_token')
        if not token or not expected or not hmac.compare_digest(str(token), str(expected)):
            return render_template('error.html', code=400, message='表单已失效，请刷新页面后重试'), 400
        return None

    @app.context_processor
    def inject_globals():
        if '_csrf_token' not in session:
            session['_csrf_token'] = secrets.token_urlsafe(32)
        return {
            'current_user': g.get('user'),
            'csrf_token': session['_csrf_token'],
            'budget_status_label': budget_status_label,
        }

    app.jinja_env.filters['money'] = format_money
    app.jinja_env.filters['percent'] = format_percent

    @app.after_request
    def set_security_headers(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'SAMEORIGIN')
        response.headers.setdefault('Referrer-Policy', 'same-origin')
        # 服务端渲染页面包含登录后的账目信息，禁止浏览器缓存 HTML，退出后返回键需重新向服务端鉴权
        if response.mimetype == 'text/html':
            response.headers.setdefault('Cache-Control', 'no-store')
        return response

    @app.errorhandler(400)
    def bad_request(error):
        message = getattr(error, 'description', None)
        if not message or message.startswith('The browser'):
            message = '请求参数不合法'
        return render_template('error.html', code=400, message=message), 400

    @app.errorhandler(403)
    def forbidden(error):
        message = getattr(error, 'description', None)
        if not message or message.startswith('You don'):
            message = '没有权限访问该资源'
        return render_template('error.html', code=403, message=message), 403

    @app.errorhandler(404)
    def not_found(error):
        message = getattr(error, 'description', None)
        if not message or message.startswith('The requested URL'):
            message = '页面不存在'
        return render_template('error.html', code=404, message=message), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return render_template('error.html', code=405, message='请求方法不允许'), 405

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template('error.html', code=500, message='服务器内部错误'), 500

    return app
