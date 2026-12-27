import csv
import io
import json
import re
from datetime import date
from decimal import Decimal

import pytest

from app.extensions import db
from app.models import Budget, Category, Transaction, User
from app.utils import budget_info, date_value, defaults, parse_amount, parse_month

from conftest import get_csrf, login, post_form, register


def _cat_id(app, name='餐饮', typ='expense', username='u1'):
    with app.app_context():
        user = User.query.filter_by(username=username).first()
        return Category.query.filter_by(user_id=user.id, name=name, type=typ).first().id


def _add_record_db(app, username='u1', name='餐饮', typ='expense', amount='10.00',
                   txn_date='2026-12-01', note=''):
    with app.app_context():
        user = User.query.filter_by(username=username).first()
        category = Category.query.filter_by(user_id=user.id, name=name, type=typ).first()
        record = Transaction(
            user_id=user.id, category_id=category.id, type=typ,
            amount=Decimal(str(amount)), txn_date=date.fromisoformat(txn_date), note=note,
        )
        db.session.add(record)
        db.session.commit()
        return record.id


def _set_budget_db(app, month, amount, username='u1'):
    with app.app_context():
        user = User.query.filter_by(username=username).first()
        budget = Budget.query.filter_by(user_id=user.id, year_month=month).first()
        if budget:
            budget.amount = Decimal(str(amount))
        else:
            db.session.add(Budget(user_id=user.id, year_month=month, amount=Decimal(str(amount))))
        db.session.commit()


def _record_count(app, username='u1'):
    with app.app_context():
        user = User.query.filter_by(username=username).first()
        return Transaction.query.filter_by(user_id=user.id).count()


def _rows(resp):
    assert resp.data[:3] == b'\xef\xbb\xbf'
    return list(csv.reader(io.StringIO(resp.data.decode('utf-8-sig'), newline='')))


def _stats_json(resp):
    text = resp.get_data(as_text=True)
    match = re.search(r'<script id="stats-data" type="application/json">(.*?)</script>', text, re.S)
    assert match, '统计页应输出服务端 JSON 数据'
    return json.loads(match.group(1))


def _new_client_with_user(app, username='u2', password='abc123'):
    other = app.test_client()
    assert register(other, username, password).status_code == 302
    assert login(other, username, password).status_code == 302
    return other


# ---------- 基础、架构与认证 ----------

def test_health_and_old_api_removed(client):
    r = client.get('/health')
    assert r.status_code == 200 and r.get_json() == {'status': 'ok'}
    r = client.get('/api/records')
    assert r.status_code == 404
    assert 'text/html' in r.headers['Content-Type']
    assert '页面不存在' in r.get_data(as_text=True)


def test_root_redirects_anonymous_to_login(client):
    r = client.get('/')
    assert r.status_code == 302 and r.headers['Location'].endswith('/login')
    r = client.get('/login')
    text = r.get_data(as_text=True)
    assert r.status_code == 200
    assert '<!doctype html>' in text and '小橘记账本' in text and 'name="csrf_token"' in text
    assert 'axios' not in text.lower() and 'vue' not in text.lower()
    assert 'no-store' in r.headers.get('Cache-Control', '')
    # Windows 下 Flask 静态路由也必须显式返回正确 MIME，否则 nosniff 会拒绝执行 JS
    js = client.get('/static/js/stats.js')
    css = client.get('/static/css/main.css')
    assert js.status_code == 200 and js.headers['Content-Type'].startswith('application/javascript')
    assert css.status_code == 200 and css.headers['Content-Type'].startswith('text/css')
    assert r.headers.get('X-Content-Type-Options') == 'nosniff'


def test_register_page_and_success(client, app):
    r = client.get('/register')
    assert r.status_code == 200 and '注册账号' in r.get_data(as_text=True)
    r = register(client)
    assert r.status_code == 302 and r.headers['Location'].endswith('/login')
    text = client.get(r.headers['Location']).get_data(as_text=True)
    assert '注册成功，请登录' in text
    with app.app_context():
        user = User.query.filter_by(username='u1').first()
        assert user is not None and user.password_hash != 'abc123'
        assert user.check_password('abc123')
        cats = Category.query.filter_by(user_id=user.id).order_by(Category.id).all()
        assert len(cats) == 15
        assert len([c for c in cats if c.type == 'expense']) == 8
        assert [c.name for c in cats if c.type == 'income'] == ['生活费', '奖学金', '兼职', '理财', '工资', '奖金', '其他']
        assert all(c.is_default for c in cats)


@pytest.mark.parametrize('username,password,confirm,message', [
    ('', 'abc123', 'abc123', '请输入用户名'),
    ('a' * 81, 'abc123', 'abc123', '用户名不能超过 80 个字符'),
    ('u1', '12345', '12345', '密码至少需要 6 位'),
    ('u1', 'abc123', 'abc124', '两次输入的密码不一致'),
])
def test_register_validation(client, app, username, password, confirm, message):
    r = post_form(client, '/register', {
        'username': username, 'password': password, 'confirm_password': confirm,
    })
    assert r.status_code == 400 and message in r.get_data(as_text=True)
    with app.app_context():
        assert User.query.count() == 0


def test_duplicate_register(client, app):
    assert register(client, 'u1', 'abc123').status_code == 302
    r = register(client, 'u1', 'abc123')
    assert r.status_code == 409 and '用户名已存在' in r.get_data(as_text=True)
    with app.app_context():
        assert User.query.filter_by(username='u1').count() == 1


def test_login_failure_and_session_cookie(client, app):
    assert register(client).status_code == 302
    r = login(client, 'u1', 'wrong-pass')
    assert r.status_code == 401 and '用户名或密码错误' in r.get_data(as_text=True)
    r = post_form(client, '/login', {'username': '', 'password': ''})
    assert r.status_code == 400 and '请输入用户名和密码' in r.get_data(as_text=True)
    r = login(client)
    assert r.status_code == 302 and r.headers['Location'].endswith('/records')
    cookie = r.headers.get('Set-Cookie', '')
    assert 'HttpOnly' in cookie and 'SameSite=Lax' in cookie
    text = client.get('/records').get_data(as_text=True)
    assert '账单明细' in text and 'u1' in text
    assert 'no-store' in client.get('/records').headers.get('Cache-Control', '')
    r = client.get('/login')
    assert r.status_code == 302 and r.headers['Location'].endswith('/records')


def test_logout_requires_csrf_and_clears_session(auth):
    r = auth.post('/logout', data={})
    assert r.status_code == 400 and '表单已失效' in r.get_data(as_text=True)
    assert auth.get('/records').status_code == 200
    r = post_form(auth, '/logout')
    assert r.status_code == 302 and r.headers['Location'].endswith('/login')
    text = auth.get(r.headers['Location']).get_data(as_text=True)
    assert '已退出登录' in text
    r = auth.get('/records')
    assert r.status_code == 302 and r.headers['Location'].endswith('/login')
    with auth.session_transaction() as sess:
        assert 'user_id' not in sess


@pytest.mark.parametrize('path', [
    '/records', '/records/new', '/records/1/edit', '/records/export.csv',
    '/stats', '/budget', '/categories',
])
def test_protected_pages_redirect_to_login(client, path):
    r = client.get(path)
    assert r.status_code == 302 and r.headers['Location'].endswith('/login')


def test_csrf_required_for_all_mutations(auth, app):
    token = get_csrf(auth, '/records')
    r = auth.post('/records/new', data={
        'type': 'expense', 'category_id': _cat_id(app), 'amount': '10', 'txn_date': '2026-12-01', 'note': 'no-csrf',
    })
    assert r.status_code == 400 and '表单已失效' in r.get_data(as_text=True)
    assert _record_count(app) == 0
    r = auth.post('/categories', data={'name': '无令牌', 'type': 'expense', 'csrf_token': 'wrong'})
    assert r.status_code == 400
    with app.app_context():
        assert Category.query.filter_by(name='无令牌').count() == 0
    r = auth.post('/budget', data={'month': '2026-12', 'amount': '100', 'csrf_token': token + 'x'})
    assert r.status_code == 400
    r = auth.post('/records/new', data={
        'type': 'expense', 'category_id': _cat_id(app), 'amount': '10', 'txn_date': '2026-12-01',
        'note': 'bad-token', 'csrf_token': 'wrong',
    })
    assert r.status_code == 400 and _record_count(app) == 0


# ---------- 分类管理 ----------

def test_default_categories_page(auth, app):
    r = auth.get('/categories')
    text = r.get_data(as_text=True)
    assert r.status_code == 200 and '支出分类' in text and '收入分类' in text
    assert text.count('<span class="badge">默认</span>') == 15
    assert all(name in text for name in ('餐饮', '工资', '奖金', '生活费', '其他'))


def test_defaults_include_salary_and_bonus():
    d = defaults()
    assert len(d) == 15 and len(set(d)) == 15
    assert ('工资', 'income') in d and ('奖金', 'income') in d


def test_category_add_duplicate_and_invalid(auth, app):
    r = post_form(auth, '/categories', {'name': '旅游', 'type': 'expense'}, follow_redirects=True)
    assert r.status_code == 200 and '分类已创建' in r.get_data(as_text=True)
    r = post_form(auth, '/categories', {'name': '旅游', 'type': 'expense'}, follow_redirects=True)
    assert '同类型分类名称已存在' in r.get_data(as_text=True)
    r = post_form(auth, '/categories', {'name': '旅游', 'type': 'income'}, follow_redirects=True)
    assert '分类已创建' in r.get_data(as_text=True)
    with app.app_context():
        assert Category.query.filter_by(name='旅游', type='expense').count() == 1
        assert Category.query.filter_by(name='旅游', type='income').count() == 1
    r = post_form(auth, '/categories', {'name': '   ', 'type': 'expense'}, follow_redirects=True)
    assert '分类名称或类型不合法' in r.get_data(as_text=True)
    r = post_form(auth, '/categories', {'name': '测试', 'type': 'bad'}, follow_redirects=True)
    assert '分类名称或类型不合法' in r.get_data(as_text=True)


def test_category_delete_rules(auth, app):
    default_id = _cat_id(app, '餐饮', 'expense')
    r = post_form(auth, f'/categories/{default_id}/delete', follow_redirects=True)
    assert '默认分类不能删除' in r.get_data(as_text=True)
    assert post_form(auth, '/categories', {'name': '旅游', 'type': 'expense'}, follow_redirects=True).status_code == 200
    with app.app_context():
        user = User.query.filter_by(username='u1').first()
        travel = Category.query.filter_by(user_id=user.id, name='旅游', type='expense').first()
        travel_id = travel.id
        assert travel.is_default is False
    _add_record_db(app, name='旅游', typ='expense', note='旅游账单')
    r = post_form(auth, f'/categories/{travel_id}/delete', follow_redirects=True)
    assert '该分类已有账单引用，不能删除' in r.get_data(as_text=True)
    with app.app_context():
        assert db.session.get(Category, travel_id) is not None
    post_form(auth, '/categories', {'name': '临时', 'type': 'income'}, follow_redirects=True)
    with app.app_context():
        user = User.query.filter_by(username='u1').first()
        temp = Category.query.filter_by(user_id=user.id, name='临时', type='income').first()
        temp_id = temp.id
    r = post_form(auth, f'/categories/{temp_id}/delete', follow_redirects=True)
    assert '分类已删除' in r.get_data(as_text=True)
    with app.app_context():
        assert db.session.get(Category, temp_id) is None
    r = post_form(auth, '/categories/999999/delete')
    assert r.status_code == 404 and '分类不存在' in r.get_data(as_text=True)


def test_category_cannot_delete_other_users(auth, app):
    other = _new_client_with_user(app, 'u2')
    post_form(other, '/categories', {'name': '他人分类', 'type': 'expense'}, follow_redirects=True)
    with app.app_context():
        u2 = User.query.filter_by(username='u2').first()
        cat = Category.query.filter_by(user_id=u2.id, name='他人分类').first()
        cat_id = cat.id
    r = post_form(auth, f'/categories/{cat_id}/delete')
    assert r.status_code == 404
    with app.app_context():
        assert db.session.get(Category, cat_id) is not None


# ---------- 账单 CRUD、校验、筛选与分页 ----------

def test_record_create_list_and_summary(auth, app):
    r = post_form(auth, '/records/new', {
        'type': 'expense', 'category_id': _cat_id(app, '餐饮'), 'amount': '12.30',
        'txn_date': '2026-12-01', 'note': '午餐',
    })
    assert r.status_code == 302 and r.headers['Location'].endswith('/records')
    text = auth.get(r.headers['Location']).get_data(as_text=True)
    assert '账单已创建' in text and '午餐' in text and '餐饮' in text and '12.30' in text
    assert '收入 0.00' in text and '支出 12.30' in text and '结余 -12.30' in text
    with app.app_context():
        user = User.query.filter_by(username='u1').first()
        row = Transaction.query.filter_by(user_id=user.id).one()
        assert row.amount == Decimal('12.30') and row.type == 'expense' and row.note == '午餐'
        assert row.txn_date == date(2026, 12, 1)


@pytest.mark.parametrize('overrides,message', [
    ({'amount': '1.234'}, '金额需为非负数字'),
    ({'amount': '-1'}, '金额需为非负数字'),
    ({'amount': '100000000.00'}, '金额需为非负数字'),
    ({'amount': 'abc'}, '金额需为非负数字'),
    ({'txn_date': '2026-02-30'}, '日期格式不正确或日期不存在'),
    ({'txn_date': ''}, '日期格式不正确或日期不存在'),
    ({'type': 'bad'}, '请选择正确的收支类型'),
    ({'type': 'income'}, '请选择与类型匹配的分类'),
    ({'category_id': ''}, '请选择分类'),
    ({'note': 'x' * 256}, '备注不能超过 255 个字符'),
])
def test_record_validation_errors(auth, app, overrides, message):
    payload = {
        'type': 'expense', 'category_id': _cat_id(app, '餐饮'), 'amount': '12.30',
        'txn_date': '2026-12-01', 'note': '合法备注',
    }
    payload.update(overrides)
    r = post_form(auth, '/records/new', payload)
    assert r.status_code == 400 and message in r.get_data(as_text=True)
    assert _record_count(app) == 0


def test_record_rejects_other_users_category(auth, app):
    _new_client_with_user(app, 'u2')
    u2_dining = _cat_id(app, '餐饮', 'expense', 'u2')
    r = post_form(auth, '/records/new', {
        'type': 'expense', 'category_id': u2_dining, 'amount': '12.30',
        'txn_date': '2026-12-01', 'note': '越权',
    })
    assert r.status_code == 400 and '请选择与类型匹配的分类' in r.get_data(as_text=True)
    assert _record_count(app) == 0


def test_record_edit_and_missing(auth, app):
    record_id = _add_record_db(app, name='餐饮', amount='12.30', note='旧备注')
    r = auth.get(f'/records/{record_id}/edit')
    text = r.get_data(as_text=True)
    assert r.status_code == 200 and '编辑账单' in text and 'value="12.30"' in text and '旧备注' in text
    r = post_form(auth, f'/records/{record_id}/edit', {
        'type': 'income', 'category_id': _cat_id(app, '生活费', 'income'), 'amount': '20.00',
        'txn_date': '2026-12-02', 'note': '改备注',
    })
    assert r.status_code == 302
    text = auth.get(r.headers['Location']).get_data(as_text=True)
    assert '账单已保存' in text and '改备注' in text and '生活费' in text
    with app.app_context():
        row = db.session.get(Transaction, record_id)
        assert row.type == 'income' and row.amount == Decimal('20.00') and row.note == '改备注'
        assert row.txn_date == date(2026, 12, 2)
    r = auth.get('/records/999999/edit')
    assert r.status_code == 404 and '账单不存在' in r.get_data(as_text=True)
    r = post_form(auth, '/records/999999/edit', {
        'type': 'expense', 'category_id': _cat_id(app), 'amount': '1', 'txn_date': '2026-12-01', 'note': '',
    })
    assert r.status_code == 404


def test_record_edit_and_delete_only_owner(auth, app):
    other = _new_client_with_user(app, 'u2')
    other_id = _add_record_db(app, username='u2', name='餐饮', amount='8.00', note='u2私有')
    r = auth.get(f'/records/{other_id}/edit')
    assert r.status_code == 404 and '账单不存在' in r.get_data(as_text=True)
    r = post_form(auth, f'/records/{other_id}/edit', {
        'type': 'expense', 'category_id': _cat_id(app), 'amount': '99', 'txn_date': '2026-12-01', 'note': '篡改',
    })
    assert r.status_code == 404
    r = post_form(auth, f'/records/{other_id}/delete')
    assert r.status_code == 404
    with app.app_context():
        row = db.session.get(Transaction, other_id)
        assert row is not None and row.amount == Decimal('8.00') and row.note == 'u2私有'
    assert 'u2私有' not in auth.get('/records').get_data(as_text=True)


def test_record_delete_and_page_adjust(auth, app):
    ids = []
    for day in range(1, 12):
        ids.append(_add_record_db(app, name='餐饮', amount='10.00', txn_date=f'2026-12-{day:02d}', note=f'第{day}笔'))
    r = auth.get('/records?page=2')
    text = r.get_data(as_text=True)
    assert r.status_code == 200 and '第 2 / 2 页（共 11 条）' in text and '第1笔' in text
    r = post_form(auth, f'/records/{ids[0]}/delete', {
        'month': '', 'type': 'all', 'category_id': '', 'page': '2',
    })
    assert r.status_code == 302
    assert 'page=2' not in r.headers['Location']
    text = auth.get(r.headers['Location']).get_data(as_text=True)
    assert '账单已删除' in text and '第 1 / 1 页' not in text
    assert '第11笔' in text and '第1笔' not in text
    with app.app_context():
        assert db.session.get(Transaction, ids[0]) is None
    r = post_form(auth, '/records/999999/delete')
    assert r.status_code == 404


def test_records_filters_and_summary(auth, app):
    _add_record_db(app, name='餐饮', typ='expense', amount='10.00', txn_date='2026-12-01', note='午餐记录')
    _add_record_db(app, name='交通', typ='expense', amount='20.00', txn_date='2026-12-02', note='地铁记录')
    _add_record_db(app, name='生活费', typ='income', amount='100.00', txn_date='2026-12-03', note='生活费记录')
    _add_record_db(app, name='餐饮', typ='expense', amount='5.00', txn_date='2026-11-01', note='上月记录')
    dining = _cat_id(app, '餐饮', 'expense')

    text = auth.get('/records?month=2026-12&type=expense').get_data(as_text=True)
    assert '午餐记录' in text and '地铁记录' in text and '生活费记录' not in text and '上月记录' not in text
    assert '收入 100.00' in text and '支出 30.00' in text and '结余 70.00' in text

    text = auth.get(f'/records?month=2026-12&type=all&category_id={dining}').get_data(as_text=True)
    assert '午餐记录' in text and '地铁记录' not in text and '生活费记录' not in text
    assert '收入 100.00' in text and '支出 30.00' in text and '结余 70.00' in text

    text = auth.get('/records?month=2026-12&type=income').get_data(as_text=True)
    assert '生活费记录' in text and '午餐记录' not in text
    assert '收入 100.00' in text and '支出 30.00' in text and '结余 70.00' in text

    text = auth.get('/records?month=2026-11').get_data(as_text=True)
    assert '上月记录' in text and '收入 0.00' in text and '支出 5.00' in text and '结余 -5.00' in text

    text = auth.get('/records').get_data(as_text=True)
    assert '收入 100.00' in text and '支出 35.00' in text and '结余 65.00' in text


@pytest.mark.parametrize('url,message', [
    ('/records?month=bad', '筛选参数不合法'),
    ('/records?type=bad', '筛选参数不合法'),
    ('/records?category_id=abc', '分类参数不合法'),
])
def test_records_invalid_filters(auth, url, message):
    r = auth.get(url)
    assert r.status_code == 400 and message in r.get_data(as_text=True)


def test_records_pagination_and_bad_page(auth, app):
    for day in range(1, 13):
        _add_record_db(app, name='餐饮', amount='1.00', txn_date=f'2026-12-{day:02d}', note=f'记账{day:02d}')
    text = auth.get('/records').get_data(as_text=True)
    assert '第 1 / 2 页（共 12 条）' in text
    assert '记账12' in text and '记账03' in text and '记账02' not in text
    text = auth.get('/records?page=2').get_data(as_text=True)
    assert '第 2 / 2 页（共 12 条）' in text and '记账02' in text and '记账01' in text and '记账12' not in text
    text = auth.get('/records?page=bad').get_data(as_text=True)
    assert '第 1 / 2 页（共 12 条）' in text and '记账12' in text
    text = auth.get('/records?page=999').get_data(as_text=True)
    assert '暂无数据' in text


def test_records_budget_card(auth, app):
    _set_budget_db(app, '2026-12', '100')
    _add_record_db(app, name='餐饮', amount='50.00', txn_date='2026-12-01')
    text = auth.get('/records?month=2026-12').get_data(as_text=True)
    assert '预算' in text and '正常 · 50.0%' in text
    text = auth.get('/records').get_data(as_text=True)
    current = date.today().strftime('%Y-%m')
    if current != '2026-12':
        assert '本月预算' in text and '未设置预算' in text
    else:
        assert '本月预算' in text and '正常 · 50.0%' in text


# ---------- CSV 导出 ----------

def test_export_requires_login(client):
    r = client.get('/records/export.csv')
    assert r.status_code == 302 and r.headers['Location'].endswith('/login')


def test_export_csv_format_and_escaping(auth, app):
    dining = _cat_id(app, '餐饮', 'expense')
    life = _cat_id(app, '生活费', 'income')
    post_form(auth, '/records/new', {'type': 'income', 'category_id': life, 'amount': '100', 'txn_date': '2026-12-02', 'note': '生活费'})
    post_form(auth, '/records/new', {'type': 'expense', 'category_id': dining, 'amount': '12.3', 'txn_date': '2026-12-01', 'note': '午餐,含"饮料"\n第二行'})
    post_form(auth, '/records/new', {'type': 'expense', 'category_id': dining, 'amount': '5', 'txn_date': '2026-12-01', 'note': '=SUM(A1:A2)'})
    r = auth.get('/records/export.csv')
    assert r.status_code == 200
    ctype = r.headers['Content-Type']
    assert 'text/csv' in ctype and 'charset=utf-8' in ctype.lower()
    disp = r.headers['Content-Disposition']
    assert disp.startswith('attachment;') and 'filename="ledger_all_' in disp and disp.endswith('.csv"')
    assert r.data[:3] == b'\xef\xbb\xbf'
    raw = r.data.decode('utf-8-sig')
    rows = _rows(r)
    assert rows[0] == ['日期', '类型', '分类', '金额', '备注']
    assert len(rows) == 4
    assert rows[1] == ['2026-12-02', '收入', '生活费', '100.00', '生活费']
    assert rows[2] == ['2026-12-01', '支出', '餐饮', '5.00', "'=SUM(A1:A2)"]
    assert rows[3] == ['2026-12-01', '支出', '餐饮', '12.30', '午餐,含"饮料"\n第二行']
    assert '"午餐,含""饮料""\n第二行"' in raw
    assert "'=SUM(A1:A2)" in raw


def test_export_filters_and_no_pagination(auth, app):
    dining = _cat_id(app, '餐饮', 'expense')
    transport = _cat_id(app, '交通', 'expense')
    for day in range(1, 13):
        _add_record_db(app, name='餐饮', typ='expense', amount='10', txn_date=f'2026-12-{day:02d}', note=f'餐{day}')
    for day in (3, 4):
        _add_record_db(app, name='餐饮', typ='expense', amount='20', txn_date=f'2026-11-{day:02d}', note=f'上月餐{day}')
    _add_record_db(app, name='交通', typ='expense', amount='8.5', txn_date='2026-12-20', note='地铁')
    _add_record_db(app, name='生活费', typ='income', amount='500', txn_date='2026-12-21', note='生活费')
    page = auth.get(f'/records?month=2026-12&type=expense&category_id={dining}').get_data(as_text=True)
    assert '第 1 / 2 页（共 12 条）' in page
    r = auth.get(f'/records/export.csv?month=2026-12&type=expense&category_id={dining}')
    assert r.status_code == 200
    assert 'filename="ledger_2026-12_' in r.headers['Content-Disposition']
    rows = _rows(r)
    assert len(rows) == 13
    assert [row[0] for row in rows[1:]] == [f'2026-12-{d:02d}' for d in range(12, 0, -1)]
    assert all(row[1] == '支出' and row[2] == '餐饮' and row[3] == '10.00' for row in rows[1:])
    inc = _rows(auth.get('/records/export.csv?month=2026-12&type=income'))
    assert len(inc) == 2 and inc[1][:4] == ['2026-12-21', '收入', '生活费', '500.00']
    nov = _rows(auth.get('/records/export.csv?month=2026-11'))
    assert len(nov) == 3 and all(row[0].startswith('2026-11') for row in nov[1:])
    only_transport = _rows(auth.get('/records/export.csv?category_id=' + str(transport)))
    assert len(only_transport) == 2 and only_transport[1][2] == '交通' and only_transport[1][3] == '8.50'
    all_expense = _rows(auth.get('/records/export.csv?type=expense'))
    assert len(all_expense) == 16


def test_export_only_current_user(auth, app):
    dining = _cat_id(app, '餐饮', 'expense')
    _add_record_db(app, name='餐饮', typ='expense', amount='1', txn_date='2026-12-01', note='u1-private')
    other = _new_client_with_user(app, 'u2')
    dining2 = _cat_id(app, '餐饮', 'expense', 'u2')
    _add_record_db(app, username='u2', name='餐饮', typ='expense', amount='2', txn_date='2026-12-02', note='u2-secret')
    rows1 = _rows(auth.get('/records/export.csv'))
    assert len(rows1) == 2 and rows1[1][4] == 'u1-private'
    rows2 = _rows(other.get('/records/export.csv'))
    assert len(rows2) == 2 and rows2[1][4] == 'u2-secret'
    r = auth.get('/records/export.csv?category_id=' + str(dining2))
    assert r.status_code == 404 and '分类不存在' in r.get_data(as_text=True)
    assert 'u2-secret' not in auth.get('/records/export.csv').get_data(as_text=True)


def test_export_invalid_params(auth):
    for url, code in (
        ('/records/export.csv?month=bad', 400),
        ('/records/export.csv?type=bad', 400),
        ('/records/export.csv?category_id=abc', 400),
        ('/records/export.csv?category_id=99999', 404),
    ):
        r = auth.get(url)
        assert r.status_code == code and 'text/html' in r.headers['Content-Type']


def test_export_empty_has_header_only(auth):
    r = auth.get('/records/export.csv')
    assert r.status_code == 200
    assert _rows(r) == [['日期', '类型', '分类', '金额', '备注']]


# ---------- 统计图表 ----------

def test_stats_default_page(auth):
    r = auth.get('/stats')
    text = r.get_data(as_text=True)
    assert r.status_code == 200 and '统计图表' in text
    assert 'id="pie-chart"' in text and 'id="bar-chart"' in text and 'id="line-chart"' in text
    assert 'vendor/echarts.min.js' in text and 'js/stats.js' in text
    data = _stats_json(r)
    current = date.today()
    assert data['month'] == current.strftime('%Y-%m')
    assert data['focus_type'] == 'expense'
    assert len(data['bar']['months']) == 6 and data['bar']['months'][-1] == data['month']
    assert data['bar']['visible_types'] == ['income', 'expense']
    import calendar
    assert len(data['line']['days']) == calendar.monthrange(current.year, current.month)[1]
    assert len(data['line']['values']) == len(data['line']['days'])
    assert 'aria-pressed="true"' in text


def test_stats_income_salary_and_bonus(auth, app):
    salary = _cat_id(app, '工资', 'income')
    bonus = _cat_id(app, '奖金', 'income')
    for name, amount, day in (('工资', '4200.50', '2026-12-05'), ('奖金', '800.00', '2026-12-20')):
        r = post_form(auth, '/records/new', {
            'type': 'income', 'category_id': salary if name == '工资' else bonus,
            'amount': amount, 'txn_date': day, 'note': name,
        })
        assert r.status_code == 302
    r = auth.get('/stats?month=2026-12&type=income')
    text = r.get_data(as_text=True)
    data = _stats_json(r)
    pie = {x['name']: x['value'] for x in data['pie']['items']}
    assert pie['工资'] == 4200.5 and pie['奖金'] == 800.0
    assert data['focus_type'] == 'income'
    assert data['bar']['visible_types'] == ['income']
    assert sum(x['value'] for x in data['pie']['items']) == 5000.5
    assert abs(sum(data['line']['values']) - 5000.5) < 1e-6
    assert data['summary']['income'] == 5000.5 and data['summary']['expense'] == 0.0
    assert data['summary']['balance'] == 5000.5
    assert '收入 5000.50' in text and '支出 0.00' in text and '结余 5000.50' in text
    assert 'aria-pressed="true"' in text


def test_stats_empty_month(auth):
    r = auth.get('/stats?month=2000-01')
    assert r.status_code == 200
    data = _stats_json(r)
    assert data['pie']['items'] == []
    assert all(v == 0 for v in data['bar']['income']) and all(v == 0 for v in data['bar']['expense'])
    assert len(data['line']['days']) == 31 and all(v == 0 for v in data['line']['values'])
    assert data['summary']['budget_status'] == 'unset'
    assert '未设置预算' in r.get_data(as_text=True)


@pytest.mark.parametrize('url,message', [
    ('/stats?month=bad', '统计参数不合法'),
    ('/stats?month=2026-12&type=bad', '统计参数不合法'),
    ('/stats?month=2026-12&category_id=abc', '分类参数不合法'),
])
def test_stats_invalid_params(auth, url, message):
    r = auth.get(url)
    assert r.status_code == 400 and message in r.get_data(as_text=True)


def test_stats_category_filter_keeps_summary(auth, app):
    _add_record_db(app, name='餐饮', typ='expense', amount='10', txn_date='2026-12-01', note='午餐')
    _add_record_db(app, name='交通', typ='expense', amount='20', txn_date='2026-12-02', note='地铁')
    _add_record_db(app, name='生活费', typ='income', amount='100', txn_date='2026-12-03', note='生活费')
    dining = _cat_id(app, '餐饮', 'expense')
    r = auth.get(f'/stats?month=2026-12&type=all&category_id={dining}')
    data = _stats_json(r)
    assert [x['name'] for x in data['pie']['items']] == ['餐饮']
    assert data['pie']['items'][0]['value'] == 10.0
    assert data['bar']['expense'][-1] == 10.0 and data['bar']['income'][-1] == 0.0
    assert abs(sum(data['line']['values']) - 10.0) < 1e-6
    assert data['summary']['income'] == 100.0 and data['summary']['expense'] == 30.0
    assert data['summary']['balance'] == 70.0
    text = r.get_data(as_text=True)
    assert '收入 100.00' in text and '支出 30.00' in text and '结余 70.00' in text


# ---------- 预算管理 ----------

def test_budget_get_set_update_clear(auth, app):
    r = auth.get('/budget?month=2026-12')
    text = r.get_data(as_text=True)
    assert r.status_code == 200 and '预算管理' in text and '未设置预算' in text and '当月支出：0.00 元' in text
    r = post_form(auth, '/budget', {'month': '2026-12', 'amount': '1000'})
    assert r.status_code == 302 and 'month=2026-12' in r.headers['Location']
    text = auth.get(r.headers['Location']).get_data(as_text=True)
    assert '保存成功' in text and '预算金额：1000.00 元' in text and '正常' in text
    assert 'value="1000.00"' in text
    with app.app_context():
        user = User.query.filter_by(username='u1').first()
        budget = Budget.query.filter_by(user_id=user.id, year_month='2026-12').one()
        assert budget.amount == Decimal('1000.00')
    r = post_form(auth, '/budget', {'month': '2026-12', 'amount': '1500.50'}, follow_redirects=True)
    text = r.get_data(as_text=True)
    assert '保存成功' in text and '预算金额：1500.50 元' in text
    with app.app_context():
        user = User.query.filter_by(username='u1').first()
        assert Budget.query.filter_by(user_id=user.id, year_month='2026-12').one().amount == Decimal('1500.50')
    r = post_form(auth, '/budget', {'month': '2026-12', 'amount': '0'}, follow_redirects=True)
    text = r.get_data(as_text=True)
    assert '已清除当月预算' in text and '未设置预算' in text
    with app.app_context():
        user = User.query.filter_by(username='u1').first()
        assert Budget.query.filter_by(user_id=user.id, year_month='2026-12').count() == 0
    _set_budget_db(app, '2026-12', '100')
    r = post_form(auth, '/budget', {'month': '2026-12', 'amount': ''}, follow_redirects=True)
    assert '已清除当月预算' in r.get_data(as_text=True)
    with app.app_context():
        user = User.query.filter_by(username='u1').first()
        assert Budget.query.filter_by(user_id=user.id, year_month='2026-12').count() == 0


def test_budget_validation(auth, app):
    for amount, message in (('abc', '预算金额需为非负数字'), ('-5', '预算金额需为非负数字'), ('1.234', '预算金额需为非负数字'), ('100000000', '预算金额需为非负数字')):
        r = post_form(auth, '/budget', {'month': '2026-12', 'amount': amount})
        assert r.status_code == 400 and message in r.get_data(as_text=True)
    r = post_form(auth, '/budget', {'month': 'bad', 'amount': '1'})
    assert r.status_code == 400 and '月份参数不合法' in r.get_data(as_text=True)
    r = auth.get('/budget?month=bad')
    assert r.status_code == 400 and '月份参数不合法' in r.get_data(as_text=True)
    with app.app_context():
        assert Budget.query.count() == 0


def test_budget_thresholds():
    assert budget_info(0, 0)[0] == 'unset'
    assert budget_info(100, 0)[0] == 'unset'
    assert budget_info(79.99, 100)[0] == 'normal'
    assert budget_info(80, 100)[0] == 'warning'
    assert budget_info(99.99, 100)[0] == 'warning'
    assert budget_info(100, 100)[0] == 'over'
    assert budget_info(105, 100)[0] == 'over'
    status, usage, remain = budget_info(86, 100)
    assert (status, usage, remain) == ('warning', 86.0, 14.0)


def test_budget_status_pages_and_stats_warning(auth, app):
    _add_record_db(app, name='餐饮', amount='50', txn_date='2026-10-01', note='正常月')
    _add_record_db(app, name='餐饮', amount='80', txn_date='2026-12-01', note='预警月')
    _add_record_db(app, name='餐饮', amount='105', txn_date='2026-11-01', note='超支月')
    _set_budget_db(app, '2026-10', '100')
    _set_budget_db(app, '2026-12', '100')
    _set_budget_db(app, '2026-11', '100')
    text = auth.get('/budget?month=2026-10').get_data(as_text=True)
    assert '正常' in text and 'tip-normal' in text and '50.0%' in text and '剩余 50.00 元' in text
    text = auth.get('/budget?month=2026-12').get_data(as_text=True)
    assert '预算预警' in text and 'tip-warning' in text and '80.0%' in text and '剩余 20.00 元' in text
    text = auth.get('/budget?month=2026-11').get_data(as_text=True)
    assert '已超预算' in text and 'tip-over' in text and '105.0%' in text and '已超出 5.00 元' in text
    text = auth.get('/stats?month=2026-12').get_data(as_text=True)
    assert '预算预警' in text and 'tip-warning' in text and '80.0%' in text
    data = _stats_json(auth.get('/stats?month=2026-12'))
    assert data['summary']['budget_status'] == 'warning'
    assert data['summary']['budget_usage'] == 80.0 and data['summary']['budget_remaining'] == 20.0


def test_budget_user_isolation(auth, app):
    _set_budget_db(app, '2026-12', '1000', 'u1')
    other = _new_client_with_user(app, 'u2')
    text = other.get('/budget?month=2026-12').get_data(as_text=True)
    assert '未设置预算' in text and '1000.00' not in text
    post_form(other, '/budget', {'month': '2026-12', 'amount': '200'}, follow_redirects=True)
    with app.app_context():
        u1 = User.query.filter_by(username='u1').first()
        u2 = User.query.filter_by(username='u2').first()
        assert Budget.query.filter_by(user_id=u1.id, year_month='2026-12').one().amount == Decimal('1000.00')
        assert Budget.query.filter_by(user_id=u2.id, year_month='2026-12').one().amount == Decimal('200.00')


# ---------- 安全、错误页与工具函数 ----------

def test_template_autoescaping(auth, app):
    post_form(auth, '/categories', {'name': '<b>危险分类</b>', 'type': 'expense'}, follow_redirects=True)
    _add_record_db(app, name='<b>危险分类</b>', typ='expense', amount='1', txn_date='2026-12-01', note='<script>alert(1)</script>')
    text = auth.get('/records').get_data(as_text=True)
    assert '&lt;script&gt;alert(1)&lt;/script&gt;' in text and '<script>alert(1)</script>' not in text
    assert '&lt;b&gt;危险分类&lt;/b&gt;' in text and '<b>危险分类</b>' not in text
    text = auth.get('/categories').get_data(as_text=True)
    assert '&lt;b&gt;危险分类&lt;/b&gt;' in text and '<b>危险分类</b>' not in text
    r = auth.get('/stats?month=2026-12')
    raw = r.get_data(as_text=True)
    assert '<b>危险分类</b>' not in raw
    data = _stats_json(r)
    assert any(x['name'] == '<b>危险分类</b>' for x in data['pie']['items'])


def test_error_pages(client):
    r = client.get('/not-exist')
    assert r.status_code == 404 and '页面不存在' in r.get_data(as_text=True)
    r = client.get('/logout')
    assert r.status_code == 405 and '请求方法不允许' in r.get_data(as_text=True)
    r = client.post('/login', data={})
    assert r.status_code == 400 and '表单已失效' in r.get_data(as_text=True)


def test_utils_validation_helpers():
    assert parse_month('2026-12') == '2026-12' and parse_month('') == ''
    assert parse_month('2026-13') is None and parse_month('bad') is None
    assert parse_amount('12.30') == Decimal('12.30')
    assert parse_amount('99999999.99') == Decimal('99999999.99')
    assert parse_amount('100000000') is None and parse_amount('1.234') is None
    assert parse_amount('-1') is None and parse_amount('abc') is None
    assert date_value('2026-02-30') is None and date_value('2026-12-01') == date(2026, 12, 1)
