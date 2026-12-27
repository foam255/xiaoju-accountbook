import html
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import create_app
from app.extensions import db

CSRF_RE = re.compile(r'name="csrf_token" value="([^"]+)"')


def extract_csrf(resp):
    text = resp.get_data(as_text=True)
    match = CSRF_RE.search(text)
    assert match, '页面中应包含 csrf_token 隐藏字段'
    return html.unescape(match.group(1))


def get_csrf(client, path='/login'):
    resp = client.get(path)
    assert resp.status_code == 200
    return extract_csrf(resp)


def current_csrf(client):
    with client.session_transaction() as sess:
        logged_in = 'user_id' in sess
    return get_csrf(client, '/records' if logged_in else '/login')


def post_form(client, path, data=None, token=None, token_path=None, follow_redirects=False):
    if token is None:
        token = get_csrf(client, token_path) if token_path else current_csrf(client)
    payload = dict(data or {})
    payload['csrf_token'] = token
    return client.post(path, data=payload, follow_redirects=follow_redirects)


def register(client, username='u1', password='abc123', follow_redirects=False):
    return post_form(client, '/register', {
        'username': username,
        'password': password,
        'confirm_password': password,
    }, follow_redirects=follow_redirects)


def login(client, username='u1', password='abc123', follow_redirects=False):
    return post_form(client, '/login', {
        'username': username,
        'password': password,
    }, follow_redirects=follow_redirects)


@pytest.fixture()
def app():
    application = create_app({
        'TESTING': True,
        'SECRET_KEY': 'test-secret',
        # 每个用例一个独立的内存 SQLite 库：不读写 MySQL，也不依赖系统临时目录权限
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SESSION_COOKIE_SECURE': False,
    })
    with application.app_context():
        db.create_all()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth(client):
    assert register(client).status_code == 302
    assert login(client).status_code == 302
    return client
