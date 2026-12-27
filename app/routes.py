"""Jinja2 服务端渲染路由。

页面统一使用 Flask Session 登录态与表单 CSRF 校验，不再提供前后端分离的 JSON API。
"""
import csv
import io
from datetime import date
from decimal import Decimal
from functools import wraps

from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .extensions import db
from .models import Category, Transaction, User
from .services import (
    ValidationError,
    add_category,
    budget_snapshot,
    build_stats,
    count_filtered_records,
    create_record,
    create_user,
    delete_category,
    delete_record,
    get_categories,
    get_owned_record,
    list_records,
    save_budget,
    summarize,
    update_record,
    validate_record_form,
)
from .utils import (
    budget_status_label,
    current_month,
    format_money,
    month_bounds,
    parse_month,
)

bp = Blueprint('web', __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get('user') is None:
            flash('请先登录', 'error')
            return redirect(url_for('web.login'))
        return view(*args, **kwargs)
    return wrapped


def _form_values():
    return {
        key: request.form.get(key, '')
        for key in ('type', 'category_id', 'amount', 'txn_date', 'note')
    }


@bp.get('/')
def index():
    endpoint = 'web.records' if g.get('user') else 'web.login'
    return redirect(url_for(endpoint))


@bp.get('/health')
def health():
    return jsonify(status='ok')


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if g.get('user'):
        return redirect(url_for('web.records'))
    username = ''
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        password = request.form.get('password') or ''
        if not username or not password:
            return render_template('auth/login.html', error='请输入用户名和密码', username=username), 400
        user = User.query.filter_by(username=username).first()
        if not user or not user.check_password(password):
            return render_template('auth/login.html', error='用户名或密码错误', username=username), 401
        session.clear()
        session['user_id'] = user.id
        session.permanent = True
        return redirect(url_for('web.records'))
    return render_template('auth/login.html', error=None, username=username)


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if g.get('user'):
        return redirect(url_for('web.records'))
    username = ''
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        password = request.form.get('password') or ''
        confirm = request.form.get('confirm_password') or ''
        error = None
        status = 400
        if not username:
            error = '请输入用户名'
        elif len(username) > 80:
            error = '用户名不能超过 80 个字符'
        elif len(password) < 6:
            error = '密码至少需要 6 位'
        elif password != confirm:
            error = '两次输入的密码不一致'
        elif User.query.filter_by(username=username).first():
            error = '用户名已存在'
            status = 409
        if error:
            return render_template('auth/register.html', error=error, username=username), status
        create_user(username, password)
        flash('注册成功，请登录', 'success')
        return redirect(url_for('web.login'))
    return render_template('auth/register.html', error=None, username=username)


@bp.post('/logout')
@login_required
def logout():
    session.clear()
    flash('已退出登录', 'success')
    return redirect(url_for('web.login'))


@bp.get('/records')
@login_required
def records():
    month = (request.args.get('month') or '').strip()
    typ = (request.args.get('type') or 'all').strip()
    cat_raw = (request.args.get('category_id') or '').strip()
    if (month and not parse_month(month)) or typ not in ('all', 'income', 'expense'):
        abort(400, description='筛选参数不合法')
    category_id = None
    if cat_raw:
        try:
            category_id = int(cat_raw)
        except ValueError:
            abort(400, description='分类参数不合法')
    try:
        page = max(int(request.args.get('page', 1)), 1)
    except (TypeError, ValueError):
        page = 1

    result = list_records(g.user.id, month, typ, category_id, page)
    summary = summarize(g.user.id, month or None)
    budget_card = budget_snapshot(g.user.id, month or current_month())
    categories = get_categories(g.user.id)
    filter_args = {}
    if month:
        filter_args['month'] = month
    if typ != 'all':
        filter_args['type'] = typ
    if category_id is not None:
        filter_args['category_id'] = category_id

    return render_template(
        'records/list.html',
        active='records',
        items=result['items'],
        page=result['page'],
        pages=result['pages'],
        total=result['total'],
        summary=summary,
        budget_card=budget_card,
        budget_title='预算' if month else '本月预算',
        categories=categories,
        category_names={c.id: c.name for c in categories},
        month=month,
        type=typ,
        category_id=category_id,
        export_url=url_for('web.records_export', **filter_args),
        prev_url=url_for('web.records', page=page - 1, **filter_args) if page > 1 else None,
        next_url=url_for('web.records', page=page + 1, **filter_args) if page < result['pages'] else None,
    )


@bp.route('/records/new', methods=['GET', 'POST'])
@login_required
def record_new():
    categories = get_categories(g.user.id)
    if request.method == 'POST':
        form = _form_values()
        data, error = validate_record_form(request.form, g.user.id)
        if error:
            return render_template(
                'records/form.html', active='records', editing=False,
                categories=categories, form=form, error=error,
            ), 400
        create_record(g.user.id, data)
        flash('账单已创建', 'success')
        return redirect(url_for('web.records'))
    form = {
        'type': 'expense',
        'category_id': '',
        'amount': '',
        'txn_date': date.today().isoformat(),
        'note': '',
    }
    return render_template(
        'records/form.html', active='records', editing=False,
        categories=categories, form=form, error=None,
    )


@bp.route('/records/<int:record_id>/edit', methods=['GET', 'POST'])
@login_required
def record_edit(record_id):
    record = get_owned_record(g.user.id, record_id)
    if not record:
        abort(404, description='账单不存在')
    categories = get_categories(g.user.id)
    if request.method == 'POST':
        form = _form_values()
        data, error = validate_record_form(request.form, g.user.id)
        if error:
            return render_template(
                'records/form.html', active='records', editing=True,
                record_id=record_id, categories=categories, form=form, error=error,
            ), 400
        update_record(record, data)
        flash('账单已保存', 'success')
        return redirect(url_for('web.records'))
    form = {
        'type': record.type,
        'category_id': str(record.category_id),
        'amount': format_money(record.amount),
        'txn_date': record.txn_date.isoformat(),
        'note': record.note or '',
    }
    return render_template(
        'records/form.html', active='records', editing=True,
        record_id=record_id, categories=categories, form=form, error=None,
    )


@bp.post('/records/<int:record_id>/delete')
@login_required
def record_delete(record_id):
    record = get_owned_record(g.user.id, record_id)
    if not record:
        abort(404, description='账单不存在')
    month = (request.form.get('month') or '').strip()
    if month and not parse_month(month):
        month = ''
    typ = request.form.get('type') or 'all'
    if typ not in ('all', 'income', 'expense'):
        typ = 'all'
    category_id = None
    cat_raw = (request.form.get('category_id') or '').strip()
    if cat_raw:
        try:
            category_id = int(cat_raw)
        except ValueError:
            category_id = None
    try:
        page = max(int(request.form.get('page', 1)), 1)
    except (TypeError, ValueError):
        page = 1

    delete_record(record)
    total = count_filtered_records(g.user.id, month, typ, category_id)
    last_page = max((total + 9) // 10, 1)
    if page > last_page:
        page = last_page
    args = {}
    if month:
        args['month'] = month
    if typ != 'all':
        args['type'] = typ
    if category_id is not None:
        args['category_id'] = category_id
    if page > 1:
        args['page'] = page
    flash('账单已删除', 'success')
    return redirect(url_for('web.records', **args))


def _csv_safe_note(note):
    """防止备注以公式起始字符开头时被 Excel 当作公式执行（CSV 注入）。"""
    s = note or ''
    return "'" + s if s[:1] in ('=', '+', '-', '@', '\t', '\r') else s


@bp.get('/records/export.csv')
@login_required
def records_export():
    """按当前筛选条件导出当前用户的全部账单（不分页），UTF-8 BOM + CSV。"""
    month = (request.args.get('month') or '').strip()
    typ = (request.args.get('type') or 'all').strip()
    cat_raw = (request.args.get('category_id') or '').strip()
    if (month and not parse_month(month)) or typ not in ('all', 'income', 'expense'):
        abort(400, description='筛选参数不合法')
    category_id = None
    if cat_raw:
        try:
            category_id = int(cat_raw)
        except ValueError:
            abort(400, description='分类参数不合法')
        if not Category.query.filter_by(id=category_id, user_id=g.user.id).first():
            abort(404, description='分类不存在')
    q = Transaction.query.filter_by(user_id=g.user.id)
    if month:
        start, end = month_bounds(month)
        q = q.filter(Transaction.txn_date.between(start, end))
    if typ != 'all':
        q = q.filter_by(type=typ)
    if category_id is not None:
        q = q.filter_by(category_id=category_id)
    rows = q.order_by(Transaction.txn_date.desc(), Transaction.id.desc()).all()
    names = {c.id: c.name for c in get_categories(g.user.id)}
    buf = io.StringIO(newline='')
    writer = csv.writer(buf)
    writer.writerow(['日期', '类型', '分类', '金额', '备注'])
    for row in rows:
        writer.writerow([
            row.txn_date.isoformat(),
            '收入' if row.type == 'income' else '支出',
            names.get(row.category_id, ''),
            f'{Decimal(row.amount):.2f}',
            _csv_safe_note(row.note),
        ])
    payload = ('\ufeff' + buf.getvalue()).encode('utf-8')
    filename = f'ledger_{month or "all"}_{date.today():%Y%m%d}.csv'
    resp = Response(payload, status=200, content_type='text/csv; charset=utf-8')
    resp.headers['Content-Disposition'] = f'attachment; filename="{filename}"'
    resp.headers['Cache-Control'] = 'no-store'
    return resp


@bp.get('/stats')
@login_required
def stats():
    month = (request.args.get('month') or '').strip() or current_month()
    typ = (request.args.get('type') or 'all').strip()
    cat_raw = (request.args.get('category_id') or '').strip()
    if not parse_month(month) or typ not in ('all', 'income', 'expense'):
        abort(400, description='统计参数不合法')
    category_id = None
    if cat_raw:
        try:
            category_id = int(cat_raw)
        except ValueError:
            abort(400, description='分类参数不合法')

    categories = get_categories(g.user.id)
    selected_category = next((c for c in categories if c.id == category_id), None)
    data = build_stats(g.user.id, month, typ, category_id)
    category_options = [c for c in categories if typ == 'all' or c.type == typ]
    type_links = {}
    for next_type in ('all', 'expense', 'income'):
        params = {'month': month, 'type': next_type}
        if selected_category and (next_type == 'all' or selected_category.type == next_type):
            params['category_id'] = selected_category.id
        type_links[next_type] = url_for('web.stats', **params)

    status = data['summary']['budget_status']
    usage = data['summary']['budget_usage']
    return render_template(
        'stats/index.html',
        active='stats',
        data=data,
        month=month,
        type=typ,
        selected_category_id=selected_category.id if selected_category else '',
        categories=category_options,
        type_links=type_links,
        status=status,
        status_label=budget_status_label(status),
        usage=usage,
        bar_width=min(max(float(usage), 0), 100),
    )


def _render_budget(month, amount_input=None, error=None, http_status=200):
    data = budget_snapshot(g.user.id, month)
    if amount_input is None:
        amount_input = format_money(data['amount']) if data['amount'] is not None else ''
    status = data['budget_status']
    usage = data['budget_usage']
    return render_template(
        'budget/index.html',
        active='budget',
        month=month,
        data=data,
        amount_input=amount_input,
        error=error,
        status=status,
        status_label=budget_status_label(status),
        usage=usage,
        bar_width=min(max(float(usage), 0), 100),
    ), http_status


@bp.route('/budget', methods=['GET', 'POST'])
@login_required
def budget():
    if request.method == 'POST':
        month = (request.form.get('month') or request.args.get('month') or '').strip() or current_month()
        if not parse_month(month):
            abort(400, description='月份参数不合法')
        raw_amount = request.form.get('amount', '')
        ok, message, _ = save_budget(g.user.id, month, raw_amount)
        if not ok:
            return _render_budget(month, amount_input=raw_amount, error=message, http_status=400)
        flash(message, 'success')
        return redirect(url_for('web.budget', month=month))
    month = (request.args.get('month') or '').strip() or current_month()
    if not parse_month(month):
        abort(400, description='月份参数不合法')
    return _render_budget(month)


@bp.get('/categories')
@login_required
def categories():
    items = get_categories(g.user.id)
    return render_template(
        'categories/index.html',
        active='categories',
        expense_categories=[c for c in items if c.type == 'expense'],
        income_categories=[c for c in items if c.type == 'income'],
    )


@bp.post('/categories')
@login_required
def category_add():
    name = request.form.get('name', '')
    typ = request.form.get('type', '')
    try:
        add_category(g.user.id, name, typ)
    except (ValidationError, LookupError) as exc:
        flash(str(exc), 'error')
        return redirect(url_for('web.categories'))
    flash('分类已创建', 'success')
    return redirect(url_for('web.categories'))


@bp.post('/categories/<int:category_id>/delete')
@login_required
def category_delete(category_id):
    ok, message, code = delete_category(g.user.id, category_id)
    if not ok and code == 404:
        abort(404, description=message)
    flash(message, 'success' if ok else 'error')
    return redirect(url_for('web.categories'))
