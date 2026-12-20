import re
from datetime import date
from decimal import Decimal, InvalidOperation
from calendar import monthrange
from dateutil.relativedelta import relativedelta
MONTH_RE=re.compile(r'^\d{4}-(0[1-9]|1[0-2])$')
def parse_month(v): return v if (not v or MONTH_RE.fullmatch(v)) else None
def parse_amount(v):
    try:
        s=str(v).strip()
        if not re.fullmatch(r'\d+(\.\d{1,2})?',s): return None
        d=Decimal(s)
        return d.quantize(Decimal('0.01')) if d>=0 and d.is_finite() and d<=Decimal('99999999.99') else None
    except (InvalidOperation,ValueError,TypeError): return None
def date_value(v):
    try:
        y,m,d=map(int,str(v).split('-')); return date(y,m,d)
    except Exception:return None
def month_bounds(m):
    y,mo=map(int,m.split('-')); return date(y,mo,1),date(y,mo,monthrange(y,mo)[1])
def months6(m):
    y,mo=map(int,m.split('-')); s=date(y,mo,1); return [(s-relativedelta(months=5-i)).strftime('%Y-%m') for i in range(6)]
def defaults(): return [('餐饮','expense'),('交通','expense'),('学习','expense'),('娱乐','expense'),('购物','expense'),('居住','expense'),('医疗','expense'),('其他','expense'),('生活费','income'),('奖学金','income'),('兼职','income'),('理财','income'),('工资','income'),('奖金','income'),('其他','income')]
def budget_info(exp,budget):
    exp=Decimal(str(exp or 0)); b=Decimal(str(budget or 0))
    if b<=0:return 'unset',0.0,float(-exp)
    usage=(exp/b*100).quantize(Decimal('0.01')); status='normal' if usage<80 else ('warning' if usage<100 else 'over')
    return status,float(usage),float(b-exp)
