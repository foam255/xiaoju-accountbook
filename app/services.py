"""业务服务层：封装数据库查询、汇总和校验，路由只负责 HTTP 与模板渲染。

所有查询都以当前登录用户的 user_id 作为第一过滤条件，保证不同用户的数据互相隔离。
"""
from datetime import date
from decimal import Decimal

from sqlalchemy import text

from .extensions import db
from .models import Budget, Category, Transaction, User
from .utils import (
    budget_info,
    current_month,
    date_value,
    defaults,
    month_bounds,
    months6,
    parse_amount,
    parse_month,
)


class ValidationError(ValueError):
    """表单或查询参数不合法，由路由转换成 400 提示。"""


def ensure_defaults(user):
    existing = {(c.name, c.type) for c in Category.query.filter_by(user_id=user.id).all()}
    for name, typ in defaults():
        if (name, typ) not in existing:
            db.session.add(Category(user_id=user.id, name=name, type=typ, is_default=True))


def create_user(username, password):
    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    ensure_defaults(user)
    db.session.commit()
    return user


def get_categories(user_id, typ=None):
    q = Category.query.filter_by(user_id=user_id)
    if typ and typ != 'all':
        q = q.filter_by(type=typ)
    return q.order_by(Category.id).all()


def add_category(user_id, name, typ):
    name = (name or '').strip()
    if not name or len(name) > 80 or typ not in ('income', 'expense'):
        raise ValidationError('分类名称或类型不合法')
    if Category.query.filter_by(user_id=user_id, name=name, type=typ).first():
        raise LookupError('同类型分类名称已存在')
    category = Category(user_id=user_id, name=name, type=typ)
    db.session.add(category)
    db.session.commit()
    return category


def delete_category(user_id, category_id):
    """删除自定义分类；返回 (ok, message, status_code)。"""
    category = Category.query.filter_by(id=category_id, user_id=user_id).first()
    if not category:
        return False, '分类不存在', 404
    if category.is_default:
        return False, '默认分类不能删除', 400
    if Transaction.query.filter_by(category_id=category_id, user_id=user_id).first():
        return False, '该分类已有账单引用，不能删除', 409
    db.session.delete(category)
    db.session.commit()
    return True, '分类已删除', 200


def get_owned_record(user_id, record_id):
    return Transaction.query.filter_by(id=record_id, user_id=user_id).first()


def validate_record_form(form, user_id):
    """校验账单表单；返回 (清洗后的字段字典, 错误提示或 None)。"""
    typ = form.get('type')
    raw_amount = form.get('amount', '')
    raw_date = form.get('txn_date', '')
    note = form.get('note', '')
    if typ not in ('income', 'expense'):
        return None, '请选择正确的收支类型'
    amount = parse_amount(raw_amount)
    if amount is None:
        return None, '金额需为非负数字，最多两位小数'
    txn_date = date_value(raw_date)
    if txn_date is None:
        return None, '日期格式不正确或日期不存在'
    if len(note) > 255:
        return None, '备注不能超过 255 个字符'
    try:
        category_id = int(form.get('category_id', ''))
    except (TypeError, ValueError):
        return None, '请选择分类'
    category = Category.query.filter_by(id=category_id, user_id=user_id).first()
    if not category or category.type != typ:
        return None, '请选择与类型匹配的分类'
    return {
        'type': typ,
        'category_id': category_id,
        'amount': amount,
        'txn_date': txn_date,
        'note': note,
    }, None


def _filtered_records_query(user_id, month='', typ='all', category_id=None):
    q = Transaction.query.filter_by(user_id=user_id)
    if month:
        start, end = month_bounds(month)
        q = q.filter(Transaction.txn_date.between(start, end))
    if typ != 'all':
        q = q.filter_by(type=typ)
    if category_id is not None:
        q = q.filter_by(category_id=category_id)
    return q


def list_records(user_id, month='', typ='all', category_id=None, page=1):
    q = _filtered_records_query(user_id, month, typ, category_id)
    total = q.count()
    pages = max((total + 9) // 10, 1)
    items = q.order_by(Transaction.txn_date.desc(), Transaction.id.desc()).offset((page - 1) * 10).limit(10).all()
    return {
        'items': items,
        'page': page,
        'pages': pages,
        'total': total,
    }


def count_filtered_records(user_id, month='', typ='all', category_id=None):
    return _filtered_records_query(user_id, month, typ, category_id).count()


def create_record(user_id, data):
    record = Transaction(
        user_id=user_id,
        category_id=data['category_id'],
        type=data['type'],
        amount=data['amount'],
        txn_date=data['txn_date'],
        note=data['note'],
    )
    db.session.add(record)
    db.session.commit()
    return record


def update_record(record, data):
    record.type = data['type']
    record.category_id = data['category_id']
    record.amount = data['amount']
    record.txn_date = data['txn_date']
    record.note = data['note']
    db.session.commit()
    return record


def delete_record(record):
    db.session.delete(record)
    db.session.commit()


def summarize(user_id, month=None):
    """按月（或全部时间）聚合收支，并在指定月份时附带预算状态。"""
    params = {'uid': user_id}
    where = 't.user_id=:uid'
    if month:
        start, end = month_bounds(month)
        where += ' AND t.txn_date BETWEEN :start AND :end'
        params.update(start=start, end=end)
    row = db.session.execute(text(f'''
        SELECT COALESCE(SUM(CASE WHEN t.type='income' THEN t.amount ELSE 0 END),0) AS income,
               COALESCE(SUM(CASE WHEN t.type='expense' THEN t.amount ELSE 0 END),0) AS expense
        FROM transactions t WHERE {where}
    '''), params).mappings().one()
    income = Decimal(str(row['income'] or 0))
    expense = Decimal(str(row['expense'] or 0))
    budget = Budget.query.filter_by(user_id=user_id, year_month=month).first() if month else None
    status, usage, remaining = budget_info(expense, budget.amount if budget else 0)
    return {
        'income': float(income),
        'expense': float(expense),
        'balance': float(income - expense),
        'budget': float(budget.amount) if budget else None,
        'budget_usage': usage,
        'budget_status': status,
        'budget_remaining': remaining,
    }


def budget_snapshot(user_id, month):
    totals = summarize(user_id, month)
    amount = totals['budget']
    return {
        'month': month,
        'amount': amount,
        'budget': amount,
        'expense': totals['expense'],
        'budget_usage': totals['budget_usage'],
        'budget_remaining': totals['budget_remaining'],
        'budget_status': totals['budget_status'],
    }


def save_budget(user_id, month, raw_amount):
    """保存或清除月度预算；raw_amount 为空或 0 时清除。返回 (ok, message, status_code)。"""
    raw = '' if raw_amount is None else str(raw_amount).strip()
    amount = Decimal('0') if raw == '' else parse_amount(raw)
    if amount is None:
        return False, '预算金额需为非负数字，最多两位小数', 400
    budget = Budget.query.filter_by(user_id=user_id, year_month=month).first()
    if amount == 0:
        if budget:
            db.session.delete(budget)
            db.session.commit()
        return True, '已清除当月预算', 200
    if budget:
        budget.amount = amount
    else:
        db.session.add(Budget(user_id=user_id, year_month=month, amount=amount))
    db.session.commit()
    return True, '保存成功', 200


def build_stats(user_id, month, typ='all', category_id=None):
    focus = 'income' if typ == 'income' else 'expense'
    start, end = month_bounds(month)
    params = {'uid': user_id, 'focus': focus, 'start': start, 'end': end}
    category_clause = ''
    if category_id is not None:
        category_clause = ' AND t.category_id=:category_id'
        params['category_id'] = category_id

    pie_rows = db.session.execute(text(f'''
        SELECT c.id AS category_id, c.name AS name, COALESCE(SUM(t.amount),0) AS value
        FROM transactions t JOIN categories c ON c.id=t.category_id
        WHERE t.user_id=:uid AND t.type=:focus AND t.txn_date BETWEEN :start AND :end{category_clause}
        GROUP BY c.id, c.name ORDER BY value DESC
    '''), params).mappings().all()
    pie = [{'name': r['name'], 'value': float(r['value'] or 0)} for r in pie_rows]

    month_list = months6(month)
    window_start = month_bounds(month_list[0])[0]
    if db.engine.dialect.name == 'sqlite':
        month_expr = "strftime('%Y-%m', t.txn_date)"
        day_expr = "CAST(strftime('%d', t.txn_date) AS INTEGER)"
    else:
        month_expr = "DATE_FORMAT(t.txn_date, :month_fmt)"
        day_expr = 'DAY(t.txn_date)'
    bar_rows = db.session.execute(text(f'''
        SELECT {month_expr} AS ym_label, t.type, COALESCE(SUM(t.amount),0) AS total
        FROM transactions t
        WHERE t.user_id=:uid AND t.txn_date BETWEEN :window_start AND :end{category_clause}
        GROUP BY {month_expr}, t.type
    '''), {**params, 'window_start': window_start, 'month_fmt': '%Y-%m'}).mappings().all()
    bar_map = {(r['ym_label'], r['type']): float(r['total'] or 0) for r in bar_rows}
    income_series = [bar_map.get((m, 'income'), 0.0) for m in month_list]
    expense_series = [bar_map.get((m, 'expense'), 0.0) for m in month_list]

    line_rows = db.session.execute(text(f'''
        SELECT {day_expr} AS day, COALESCE(SUM(t.amount),0) AS total
        FROM transactions t
        WHERE t.user_id=:uid AND t.type=:focus AND t.txn_date BETWEEN :start AND :end{category_clause}
        GROUP BY {day_expr} ORDER BY day
    '''), params).mappings().all()
    line_map = {int(r['day']): float(r['total'] or 0) for r in line_rows}
    day_count = (end - start).days + 1
    days = [f'{i:02d}' for i in range(1, day_count + 1)]
    values = [line_map.get(i, 0.0) for i in range(1, day_count + 1)]
    visible = ['income', 'expense'] if typ == 'all' else [typ]

    return {
        'month': month,
        'focus_type': focus,
        'summary': summarize(user_id, month),
        'pie': {'type': focus, 'items': pie},
        'bar': {
            'months': month_list,
            'income': income_series,
            'expense': expense_series,
            'visible_types': visible,
        },
        'line': {'type': focus, 'days': days, 'values': values},
    }
