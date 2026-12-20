import csv
import io
from flask import Blueprint, request, jsonify, Response
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from sqlalchemy import text
from datetime import date
from decimal import Decimal
from .extensions import db
from .models import User, Category, Transaction, Budget
from .utils import defaults, parse_amount, parse_month, date_value, month_bounds, months6, budget_info
bp=Blueprint('api',__name__)
def ok(data,msg='ok',status=200): return jsonify(code=0,msg=msg,data=data),status
def err(msg,status=400): return jsonify(code=status,msg=msg,data=None),status
def uid(): return int(get_jwt_identity())
def user(): return db.session.get(User,uid())
def ensure_defaults(u):
    for n,t in defaults():
        if not Category.query.filter_by(user_id=u.id,name=n,type=t).first(): db.session.add(Category(user_id=u.id,name=n,type=t,is_default=True))
@bp.get('/health')
def health(): return ok({'status':'ok'})
@bp.post('/auth/register')
def register():
    d=request.get_json(silent=True) or {}; n=str(d.get('username','')).strip(); p=d.get('password','')
    if not n or len(n)>80 or len(p)<6 or p!=d.get('confirm_password'): return err('用户名或密码不合法，且两次密码需一致')
    if User.query.filter_by(username=n).first(): return err('用户名已存在',409)
    u=User(username=n); u.set_password(p); db.session.add(u); db.session.flush(); ensure_defaults(u); db.session.commit(); return ok({'id':u.id,'username':u.username},'注册成功',201)
@bp.post('/auth/login')
def login():
    d=request.get_json(silent=True) or {}; u=User.query.filter_by(username=d.get('username')).first()
    if not u or not u.check_password(d.get('password','')): return err('用户名或密码错误',401)
    return ok({'access_token':create_access_token(identity=str(u.id)),'user':{'id':u.id,'username':u.username}})
@bp.get('/auth/me')
@jwt_required()
def me(): u=user(); return ok({'id':u.id,'username':u.username})
@bp.route('/auth/logout',methods=['POST'])
@jwt_required()
def logout():
    # 本项目使用 Authorization 头携带 JWT，服务端并不下发认证 Cookie；
    # 这里仍显式过期常见认证 Cookie 名，确保浏览器端若曾存在同名 Cookie 会被一并清除。
    resp,status=ok({'logged_out':True})
    for name in ('access_token_cookie','refresh_token_cookie','session','csrf_access_token','csrf_refresh_token'):
        resp.set_cookie(name,'',expires=0,max_age=0,path='/',samesite='Lax')
    return resp,status
@bp.get('/categories')
@jwt_required()
def categories():
    q=Category.query.filter_by(user_id=uid()); typ=request.args.get('type','all')
    if typ not in ('all','income','expense'): return err('类型参数不合法')
    if typ!='all': q=q.filter_by(type=typ)
    return ok([{'id':c.id,'name':c.name,'type':c.type,'is_default':bool(c.is_default)} for c in q.order_by(Category.type,Category.id)])
@bp.post('/categories')
@jwt_required()
def category_add():
    d=request.get_json(silent=True) or {}; n=str(d.get('name','')).strip(); t=d.get('type')
    if not n or len(n)>80 or t not in ('income','expense'): return err('分类名称或类型不合法')
    if Category.query.filter_by(user_id=uid(),name=n,type=t).first(): return err('同类型分类名称已存在',409)
    c=Category(user_id=uid(),name=n,type=t); db.session.add(c); db.session.commit(); return ok({'id':c.id,'name':n,'type':t,'is_default':False},'创建成功',201)
@bp.delete('/categories/<int:cid>')
@jwt_required()
def category_del(cid):
    c=Category.query.filter_by(id=cid,user_id=uid()).first()
    if not c:return err('分类不存在',404)
    if c.is_default:return err('默认分类不能删除',400)
    if Transaction.query.filter_by(category_id=cid,user_id=uid()).first():return err('该分类已有账单引用，不能删除',409)
    db.session.delete(c); db.session.commit(); return ok({'deleted':True})

def tx_json(t):
    return {'id':t.id,'type':t.type,'amount':float(t.amount),'category_id':t.category_id,'category_name':Category.query.get(t.category_id).name,'txn_date':t.txn_date.isoformat(),'note':t.note or '', 'created_at':t.created_at.isoformat(),'updated_at':t.updated_at.isoformat()}

def validate_tx(d):
    typ=d.get('type'); cat=d.get('category_id'); amount=parse_amount(d.get('amount')); dt=date_value(d.get('txn_date')); note=str(d.get('note',''))
    if typ not in ('income','expense') or amount is None or dt is None or len(note)>255:return None,'账单参数不合法'
    try: cat=int(cat)
    except: return None,'分类参数不合法'
    c=Category.query.filter_by(id=cat,user_id=uid()).first()
    if not c or c.type!=typ:return None,'分类不存在或类型不匹配'
    return (typ,cat,amount,dt,note),None

@bp.get('/records')
@jwt_required()
def records():
    month=request.args.get('month',''); typ=request.args.get('type','all'); cat=request.args.get('category_id');
    if (month and not parse_month(month)) or typ not in ('all','income','expense'): return err('筛选参数不合法')
    try: page=max(int(request.args.get('page',1)),1)
    except: page=1
    q=Transaction.query.filter_by(user_id=uid())
    if month:
        s,e=month_bounds(month); q=q.filter(Transaction.txn_date.between(s,e))
    if typ!='all': q=q.filter_by(type=typ)
    if cat:
        try: q=q.filter_by(category_id=int(cat))
        except: return err('分类参数不合法')
    total=q.count(); items=q.order_by(Transaction.txn_date.desc(),Transaction.id.desc()).offset((page-1)*10).limit(10).all()
    agg=summary(month or None)
    return ok({'items':[tx_json(x) for x in items],'pagination':{'page':page,'per_page':10,'total':total,'pages':(total+9)//10},'summary':{'income':agg['income'],'expense':agg['expense'],'balance':agg['balance'],'month':month or ''}})

@bp.post('/records')
@jwt_required()
def record_add():
    v,e=validate_tx(request.get_json(silent=True) or {});
    if e:return err(e)
    typ,cat,amount,dt,note=v; t=Transaction(user_id=uid(),category_id=cat,type=typ,amount=amount,txn_date=dt,note=note); db.session.add(t); db.session.commit(); return ok(tx_json(t),'创建成功',201)
@bp.get('/records/<int:rid>')
@jwt_required()
def record_get(rid):
    t=Transaction.query.filter_by(id=rid,user_id=uid()).first(); return ok(tx_json(t)) if t else err('账单不存在',404)
@bp.put('/records/<int:rid>')
@jwt_required()
def record_put(rid):
    t=Transaction.query.filter_by(id=rid,user_id=uid()).first()
    if not t:return err('账单不存在',404)
    v,e=validate_tx(request.get_json(silent=True) or {});
    if e:return err(e)
    t.type,t.category_id,t.amount,t.txn_date,t.note=v; db.session.commit(); return ok(tx_json(t))
@bp.delete('/records/<int:rid>')
@jwt_required()
def record_delete(rid):
    t=Transaction.query.filter_by(id=rid,user_id=uid()).first()
    if not t:return err('账单不存在',404)
    db.session.delete(t); db.session.commit(); return ok({'deleted':True})

def _csv_safe_note(note):
    """防止备注以公式起始字符开头时被 Excel 当作公式执行（CSV 注入）。"""
    s=note or ''
    return "'"+s if s[:1] in ('=','+','-','@','\t','\r') else s

@bp.get('/records/export.csv')
@jwt_required()
def records_export():
    """按当前筛选条件导出当前用户的全部账单（不分页），UTF-8 BOM + CSV。"""
    month=request.args.get('month',''); typ=request.args.get('type','all'); cat=request.args.get('category_id')
    if (month and not parse_month(month)) or typ not in ('all','income','expense'): return err('筛选参数不合法')
    q=Transaction.query.filter_by(user_id=uid())
    if month:
        s,e=month_bounds(month); q=q.filter(Transaction.txn_date.between(s,e))
    if typ!='all': q=q.filter_by(type=typ)
    if cat not in (None,''):
        try: cid=int(cat)
        except (TypeError,ValueError): return err('分类参数不合法')
        if not Category.query.filter_by(id=cid,user_id=uid()).first(): return err('分类不存在',404)
        q=q.filter_by(category_id=cid)
    rows=q.order_by(Transaction.txn_date.desc(),Transaction.id.desc()).all()
    names={c.id:c.name for c in Category.query.filter_by(user_id=uid()).all()}
    buf=io.StringIO(newline='')
    writer=csv.writer(buf)
    writer.writerow(['日期','类型','分类','金额','备注'])
    for t in rows:
        writer.writerow([t.txn_date.isoformat(),'收入' if t.type=='income' else '支出',names.get(t.category_id,''),f'{Decimal(t.amount):.2f}',_csv_safe_note(t.note)])
    payload=('\ufeff'+buf.getvalue()).encode('utf-8')
    fname=f'ledger_{month or "all"}_{date.today():%Y%m%d}.csv'
    resp=Response(payload,status=200,content_type='text/csv; charset=utf-8')
    resp.headers['Content-Disposition']=f'attachment; filename="{fname}"'
    resp.headers['Cache-Control']='no-store'
    return resp

def summary(month):
    params={'uid':uid()}; where='t.user_id=:uid'
    if month:
        s,e=month_bounds(month); where+=' AND t.txn_date BETWEEN :start AND :end'; params.update(start=s,end=e)
    row=db.session.execute(text(f'''SELECT COALESCE(SUM(CASE WHEN t.type='income' THEN t.amount ELSE 0 END),0) AS income,
                                           COALESCE(SUM(CASE WHEN t.type='expense' THEN t.amount ELSE 0 END),0) AS expense
                                    FROM transactions t WHERE {where}'''),params).mappings().one()
    inc=Decimal(str(row['income'] or 0)); exp=Decimal(str(row['expense'] or 0))
    b=Budget.query.filter_by(user_id=uid(),year_month=month).first() if month else None; status,usage,remain=budget_info(exp,b.amount if b else 0)
    return {'income':float(inc),'expense':float(exp),'balance':float(inc-exp),'budget':float(b.amount) if b else None,'budget_usage':usage,'budget_status':status,'budget_remaining':remain}

@bp.get('/stats')
@jwt_required()
def stats():
    month=request.args.get('month') or date.today().strftime('%Y-%m'); typ=request.args.get('type','all'); cat=request.args.get('category_id')
    if not parse_month(month) or typ not in ('all','income','expense'):return err('统计参数不合法')
    focus='income' if typ=='income' else 'expense';
    if cat:
        try: cat=int(cat)
        except:return err('分类参数不合法')
    s,e=month_bounds(month); params={'uid':uid(),'focus':focus,'start':s,'end':e}; cat_clause=''
    if cat: cat_clause=' AND t.category_id=:category_id'; params['category_id']=cat
    pie_rows=db.session.execute(text(f'''SELECT c.id AS category_id,c.name AS name,COALESCE(SUM(t.amount),0) AS value
                                         FROM transactions t JOIN categories c ON c.id=t.category_id
                                         WHERE t.user_id=:uid AND t.type=:focus AND t.txn_date BETWEEN :start AND :end{cat_clause}
                                         GROUP BY c.id,c.name ORDER BY value DESC'''),params).mappings().all()
    pie=[{'name':r['name'],'value':float(r['value'] or 0)} for r in pie_rows]
    mlist=months6(month); window_start=month_bounds(mlist[0])[0]
    if db.engine.dialect.name=='sqlite': month_expr="strftime('%Y-%m', t.txn_date)"; day_expr="CAST(strftime('%d', t.txn_date) AS INTEGER)"
    else: month_expr="DATE_FORMAT(t.txn_date, :month_fmt)"; day_expr='DAY(t.txn_date)'
    bar_rows=db.session.execute(text(f'''SELECT {month_expr} AS ym_label,t.type,COALESCE(SUM(t.amount),0) AS total
                                         FROM transactions t WHERE t.user_id=:uid AND t.txn_date BETWEEN :window_start AND :end{cat_clause}
                                         GROUP BY {month_expr},t.type'''),{**params,'window_start':window_start,'month_fmt':'%Y-%m'}).mappings().all()
    bar_map={(r['ym_label'],r['type']):float(r['total'] or 0) for r in bar_rows}
    inc=[bar_map.get((m,'income'),0.0) for m in mlist]; exp=[bar_map.get((m,'expense'),0.0) for m in mlist]
    line_rows=db.session.execute(text(f'''SELECT {day_expr} AS day,COALESCE(SUM(t.amount),0) AS total
                                          FROM transactions t WHERE t.user_id=:uid AND t.type=:focus AND t.txn_date BETWEEN :start AND :end{cat_clause}
                                          GROUP BY {day_expr} ORDER BY day'''),params).mappings().all()
    line_map={int(r['day']):float(r['total'] or 0) for r in line_rows}
    days=[f'{i:02d}' for i in range(1,(e-s).days+2)]; vals=[line_map.get(i,0.0) for i in range(1,len(days)+1)]
    visible=['income','expense'] if typ=='all' else [typ]
    return ok({'month':month,'focus_type':focus,'summary':summary(month),'pie':{'type':focus,'items':pie},'bar':{'months':mlist,'income':inc,'expense':exp,'visible_types':visible},'line':{'type':focus,'days':days,'values':vals}})

@bp.route('/budget',methods=['GET','POST','PUT'])
@jwt_required()
def budget():
    month=request.args.get('month') or (request.get_json(silent=True) or {}).get('month') or date.today().strftime('%Y-%m')
    if not parse_month(month):return err('月份参数不合法')
    if request.method!='GET':
        amount=parse_amount((request.get_json(silent=True) or {}).get('amount'))
        if amount is None:return err('预算金额不合法')
        b=Budget.query.filter_by(user_id=uid(),year_month=month).first()
        if amount==0:
            if b:db.session.delete(b)
        elif b:b.amount=amount
        else:db.session.add(Budget(user_id=uid(),year_month=month,amount=amount))
        db.session.commit()
    b=Budget.query.filter_by(user_id=uid(),year_month=month).first(); exp=summary(month)['expense']; status,usage,remain=budget_info(exp,b.amount if b else 0)
    return ok({'month':month,'amount':float(b.amount) if b else None,'budget':float(b.amount) if b else None,'expense':exp,'budget_usage':usage,'budget_remaining':remain,'budget_status':status})
