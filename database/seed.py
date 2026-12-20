"""重灌演示数据（幂等：每次先清空四张表再按固定随机种子 3017 重建）。

数据口径：
- 演示用户 demo / demo123456；分类直接取自 app.utils.defaults()（8 支出 + 7 收入，含新增的 工资、奖金）。
- 最近 6 个自然月，每月 9 笔支出 + 3 笔收入 = 72 笔；每笔收入依次为 工资、奖金、其他非工资类收入。
- 每月一条预算，预算使用率（支出 / 预算）从早到晚依次约为 60%、68%、76%、105%、86%、72%，
  即：当前月约 72% 正常、上月约 86% 预算预警、上上月约 105% 已超预算，其余月份正常。
"""
import os
import sys
import random
from decimal import Decimal
from datetime import date
from dateutil.relativedelta import relativedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import create_app
from app.extensions import db
from app.models import User, Category, Transaction, Budget
from app.utils import defaults, budget_info

# 演示备注按分类给出，便于在账单明细里辨认每笔钱的用途
NOTES = {
    ('餐饮', 'expense'): '工作日午餐',
    ('交通', 'expense'): '地铁通勤',
    ('学习', 'expense'): '教材与资料',
    ('娱乐', 'expense'): '电影与休闲',
    ('购物', 'expense'): '日用采购',
    ('居住', 'expense'): '水电燃气',
    ('医疗', 'expense'): '常备药品',
    ('其他', 'expense'): '日常杂项',
    ('生活费', 'income'): '生活费转入',
    ('奖学金', 'income'): '校级奖学金',
    ('兼职', 'income'): '周末兼职',
    ('理财', 'income'): '基金分红',
    ('工资', 'income'): '月度工资',
    ('奖金', 'income'): '绩效奖金',
    ('其他', 'income'): '其他收入',
}

# 各月 支出 / 预算 的目标比例（mi=0 为 5 个月前，mi=5 为当前月）
BUDGET_RATES = (0.60, 0.68, 0.76, 1.05, 0.86, 0.72)

app = create_app()
with app.app_context():
    db.drop_all()
    db.create_all()
    u = User(username='demo')
    u.set_password('demo123456')
    db.session.add(u)
    db.session.flush()

    cats = {}
    for name, typ in defaults():
        c = Category(user_id=u.id, name=name, type=typ, is_default=True)
        db.session.add(c)
        db.session.flush()
        cats[(name, typ)] = c

    expense_keys = [k for k in cats if k[1] == 'expense']
    income_keys = [k for k in cats if k[1] == 'income']
    other_income_keys = [k for k in income_keys if k[0] not in ('工资', '奖金')]

    random.seed(3017)
    today = date.today()
    for mi in range(6):
        first = today.replace(day=1) - relativedelta(months=5 - mi)
        exp = Decimal('0')
        for j in range(12):
            typ = 'expense' if j < 9 else 'income'
            if typ == 'expense':
                c = cats[random.choice(expense_keys)]
            elif j == 9:
                random.choice(income_keys)  # 保持与旧种子相同的随机序列，支出金额不变
                c = cats[('工资', 'income')]
            elif j == 10:
                random.choice(income_keys)
                c = cats[('奖金', 'income')]
            else:
                c = cats[random.choice(other_income_keys)]
            day = min(random.randint(1, 28), today.day if first.year == today.year and first.month == today.month else 28)
            if typ == 'expense':
                amt = round(random.uniform(20, 180), 2)
            elif j == 9:
                amt = round(random.uniform(3800, 4800), 2)
            elif j == 10:
                amt = round(random.uniform(300, 900), 2)
            else:
                amt = round(random.uniform(200, 800), 2)
            db.session.add(Transaction(user_id=u.id, category_id=c.id, type=typ, amount=amt,
                                       txn_date=first.replace(day=day), note=NOTES.get((c.name, typ), '演示数据')))
            if typ == 'expense':
                exp += Decimal(str(amt))
        rate = BUDGET_RATES[mi]
        db.session.add(Budget(user_id=u.id, year_month=first.strftime('%Y-%m'), amount=round(float(exp) / rate, 2)))
    db.session.commit()

    print('seeded demo data')
    print(f'users=1 categories={len(cats)} transactions={Transaction.query.filter_by(user_id=u.id).count()} budgets={Budget.query.filter_by(user_id=u.id).count()}')
    for b in Budget.query.filter_by(user_id=u.id).order_by(Budget.year_month).all():
        month_exp = sum((t.amount for t in Transaction.query.filter_by(user_id=u.id, type='expense').all()
                         if t.txn_date.strftime('%Y-%m') == b.year_month), Decimal('0'))
        status, usage, remain = budget_info(month_exp, b.amount)
        print(f'{b.year_month} 预算 {b.amount} 支出 {month_exp} 使用率 {usage:.2f}% 状态 {status} 剩余 {remain:.2f}')
