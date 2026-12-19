import os, sys, random
from decimal import Decimal
from datetime import date
from dateutil.relativedelta import relativedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import create_app
from app.extensions import db
from app.models import User, Category, Transaction, Budget
from app.utils import defaults

app = create_app()
with app.app_context():
    db.drop_all(); db.create_all()
    u = User(username='demo'); u.set_password('demo123456'); db.session.add(u); db.session.flush()
    cats = {}
    for name, typ in defaults():
        c = Category(user_id=u.id, name=name, type=typ, is_default=True)
        db.session.add(c); db.session.flush(); cats[(name, typ)] = c
    random.seed(3017); today = date.today()
    for mi in range(6):
        first = today.replace(day=1) - relativedelta(months=5-mi); exp = Decimal('0')
        for j in range(12):
            typ = 'expense' if j < 9 else 'income'
            c = cats[random.choice([k for k in cats if k[1] == typ])]
            day = min(random.randint(1, 28), today.day if first.year == today.year and first.month == today.month else 28)
            amt = round(random.uniform(20, 180), 2) if typ == 'expense' else round(random.uniform(200, 800), 2)
            db.session.add(Transaction(user_id=u.id, category_id=c.id, type=typ, amount=amt, txn_date=first.replace(day=day), note='演示数据'))
            if typ == 'expense': exp += Decimal(str(amt))
        rate = .84 if mi == 5 else (1.05 if mi == 4 else .6 + .08 * mi)
        db.session.add(Budget(user_id=u.id, year_month=first.strftime('%Y-%m'), amount=round(float(exp) / rate, 2)))
    db.session.commit(); print('seeded demo data')
