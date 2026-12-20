import csv
import io

import pytest
from app.utils import defaults, budget_info

def test_health(client): assert client.get('/api/health').status_code==200
def test_register_login(client):
    assert client.post('/api/auth/register',json={'username':'a','password':'abc123','confirm_password':'abc123'}).status_code==201
    assert client.post('/api/auth/login',json={'username':'a','password':'abc123'}).status_code==200
def test_duplicate_register(client):
    p={'username':'a','password':'abc123','confirm_password':'abc123'};client.post('/api/auth/register',json=p);assert client.post('/api/auth/register',json=p).status_code==409
def test_bad_register(client): assert client.post('/api/auth/register',json={'username':'','password':'x'}).status_code==400
def test_unauthorized_categories(client): assert client.get('/api/categories').status_code==401
def test_default_categories(client,auth):
    items=client.get('/api/categories',headers=auth).get_json()['data']
    assert len(items)==15
    expense=[c['name'] for c in items if c['type']=='expense']
    income=[c['name'] for c in items if c['type']=='income']
    assert len(expense)==8
    assert income==['生活费','奖学金','兼职','理财','工资','奖金','其他']
def test_defaults_include_salary_and_bonus():
    d=defaults()
    assert len(d)==15 and len(set(d))==15
    assert ('工资','income') in d and ('奖金','income') in d
def test_category_add(client,auth): assert client.post('/api/categories',json={'name':'旅游','type':'expense'},headers=auth).status_code==201
def test_category_duplicate(client,auth):
    p={'name':'旅游','type':'expense'};client.post('/api/categories',json=p,headers=auth);assert client.post('/api/categories',json=p,headers=auth).status_code==409
def test_default_delete_block(client,auth): assert client.delete('/api/categories/1',headers=auth).status_code in (400,403)
def test_record_create(client,auth):
    r=client.post('/api/records',json={'type':'expense','category_id':1,'amount':'12.30','txn_date':'2026-12-01','note':'x'},headers=auth);assert r.status_code==201
def test_record_bad_amount(client,auth): assert client.post('/api/records',json={'type':'expense','category_id':1,'amount':'1.234','txn_date':'2026-12-01'},headers=auth).status_code==400
def test_record_bad_date(client,auth): assert client.post('/api/records',json={'type':'expense','category_id':1,'amount':'1','txn_date':'2026-02-30'},headers=auth).status_code==400
def test_record_type_mismatch(client,auth): assert client.post('/api/records',json={'type':'income','category_id':1,'amount':'1','txn_date':'2026-12-01'},headers=auth).status_code==400
def test_records_list(client,auth): assert client.get('/api/records',headers=auth).status_code==200
def test_record_get_missing(client,auth): assert client.get('/api/records/999',headers=auth).status_code==404
def test_record_update_delete(client,auth):
    r=client.post('/api/records',json={'type':'expense','category_id':1,'amount':'2','txn_date':'2026-12-01'},headers=auth); rid=r.get_json()['data']['id']; assert client.put('/api/records/'+str(rid),json={'type':'expense','category_id':1,'amount':'3','txn_date':'2026-12-02'},headers=auth).status_code==200; assert client.delete('/api/records/'+str(rid),headers=auth).status_code==200
def test_records_filters(client,auth): assert client.get('/api/records?month=2026-12&type=expense&page=bad',headers=auth).status_code==200
def test_stats_default(client,auth):
    d=client.get('/api/stats?month=2026-12',headers=auth).get_json()['data']; assert len(d['bar']['months'])==6 and len(d['line']['days'])==31
def test_stats_income(client,auth): assert client.get('/api/stats?month=2026-12&type=income',headers=auth).get_json()['data']['focus_type']=='income'
def test_stats_income_salary_and_bonus(client,auth):
    cats=client.get('/api/categories?type=income',headers=auth).get_json()['data']
    by_name={c['name']:c['id'] for c in cats}
    assert '工资' in by_name and '奖金' in by_name
    for name,amount,day in (('工资','4200.50','2026-12-05'),('奖金','800.00','2026-12-20')):
        r=client.post('/api/records',json={'type':'income','category_id':by_name[name],'amount':amount,'txn_date':day,'note':name},headers=auth)
        assert r.status_code==201
    d=client.get('/api/stats?month=2026-12&type=income',headers=auth).get_json()['data']
    pie={x['name']:x['value'] for x in d['pie']['items']}
    assert pie['工资']==4200.5 and pie['奖金']==800.0
    assert d['bar']['visible_types']==['income']
    assert sum(d['pie']['items'][i]['value'] for i in range(len(d['pie']['items'])))==5000.5
    assert abs(sum(d['line']['values'])-5000.5)<1e-6
def test_stats_bad_month(client,auth): assert client.get('/api/stats?month=bad',headers=auth).status_code==400
def test_stats_empty_month(client,auth): assert client.get('/api/stats?month=2000-01',headers=auth).status_code==200
def test_budget_get(client,auth): assert client.get('/api/budget?month=2026-12',headers=auth).status_code==200
def test_budget_set(client,auth): assert client.put('/api/budget',json={'month':'2026-12','amount':'100'},headers=auth).status_code==200
def test_budget_zero(client,auth): assert client.put('/api/budget',json={'month':'2026-12','amount':'0'},headers=auth).status_code==200
def test_budget_bad(client,auth): assert client.put('/api/budget',json={'month':'bad','amount':'1'},headers=auth).status_code==400
def test_budget_thresholds():
    assert budget_info(0,0)[0]=='unset'
    assert budget_info(100,0)[0]=='unset'
    assert budget_info(79.99,100)[0]=='normal'
    assert budget_info(80,100)[0]=='warning'
    assert budget_info(99.99,100)[0]=='warning'
    assert budget_info(100,100)[0]=='over'
    assert budget_info(105,100)[0]=='over'
    status,usage,remain=budget_info(86,100)
    assert (status,usage,remain)==('warning',86.0,14.0)
def test_logout_clears_auth_cookies(client,auth):
    r=client.post('/api/auth/logout',headers=auth)
    assert r.status_code==200 and r.get_json()['data']['logged_out'] is True
    cookies=r.headers.getlist('Set-Cookie')
    assert any(c.startswith('access_token_cookie=;') and 'Max-Age=0' in c for c in cookies)
    assert any(c.startswith('session=;') and 'Max-Age=0' in c for c in cookies)
def test_me(client,auth): assert client.get('/api/auth/me',headers=auth).status_code==200


# ---------- CSV 导出 ----------
def _cat(client,auth,name,typ):
    return next(c['id'] for c in client.get('/api/categories?type='+typ,headers=auth).get_json()['data'] if c['name']==name)

def _add(client,auth,typ,cid,amount,day,note=''):
    r=client.post('/api/records',json={'type':typ,'category_id':cid,'amount':amount,'txn_date':day,'note':note},headers=auth)
    assert r.status_code==201
    return r.get_json()['data']['id']

def _rows(resp):
    assert resp.data[:3]==b'\xef\xbb\xbf'
    return list(csv.reader(io.StringIO(resp.data.decode('utf-8-sig'),newline='')))

def test_export_requires_login(client):
    r=client.get('/api/records/export.csv')
    assert r.status_code==401 and r.is_json and r.get_json()['code']==401

def test_export_csv_format_and_escaping(client,auth):
    dining=_cat(client,auth,'餐饮','expense'); life=_cat(client,auth,'生活费','income')
    _add(client,auth,'income',life,'100','2026-12-02','生活费')
    _add(client,auth,'expense',dining,'12.3','2026-12-01','午餐,含"饮料"\n第二行')
    _add(client,auth,'expense',dining,'5','2026-12-01','=SUM(A1:A2)')
    r=client.get('/api/records/export.csv',headers=auth)
    assert r.status_code==200
    ctype=r.headers['Content-Type']
    assert 'text/csv' in ctype and 'charset=utf-8' in ctype.lower()
    disp=r.headers['Content-Disposition']
    assert disp.startswith('attachment;') and 'filename="ledger_all_' in disp and disp.endswith('.csv"')
    assert r.data[:3]==b'\xef\xbb\xbf'
    raw=r.data.decode('utf-8-sig')
    rows=_rows(r)
    assert rows[0]==['日期','类型','分类','金额','备注']
    assert len(rows)==4
    # 日期倒序；同日按 id 倒序（后写入的 =SUM 在前）
    assert rows[1]==['2026-12-02','收入','生活费','100.00','生活费']
    assert rows[2]==['2026-12-01','支出','餐饮','5.00',"'=SUM(A1:A2)"]
    assert rows[3]==['2026-12-01','支出','餐饮','12.30','午餐,含"饮料"\n第二行']
    # csv 模块对逗号、双引号、换行做标准转义
    assert '"午餐,含""饮料""\n第二行"' in raw
    assert "'=SUM(A1:A2)" in raw

def test_export_filters_and_no_pagination(client,auth):
    dining=_cat(client,auth,'餐饮','expense'); transport=_cat(client,auth,'交通','expense'); life=_cat(client,auth,'生活费','income')
    for day in range(1,13):
        _add(client,auth,'expense',dining,'10',f'2026-12-{day:02d}',f'餐{day}')
    for day in (3,4):
        _add(client,auth,'expense',dining,'20',f'2026-11-{day:02d}',f'上月餐{day}')
    _add(client,auth,'expense',transport,'8.5','2026-12-20','地铁')
    _add(client,auth,'income',life,'500','2026-12-21','生活费')
    # 列表接口按每页 10 条分页，导出接口不受此限制
    page=client.get('/api/records?month=2026-12&type=expense&category_id='+str(dining),headers=auth).get_json()['data']
    assert len(page['items'])==10 and page['pagination']['total']==12 and page['pagination']['pages']==2
    r=client.get(f'/api/records/export.csv?month=2026-12&type=expense&category_id={dining}',headers=auth)
    assert r.status_code==200
    assert 'filename="ledger_2026-12_' in r.headers['Content-Disposition']
    rows=_rows(r)
    assert len(rows)==13
    assert [row[0] for row in rows[1:]]==[f'2026-12-{d:02d}' for d in range(12,0,-1)]
    assert all(row[1]=='支出' and row[2]=='餐饮' and row[3]=='10.00' for row in rows[1:])
    inc=_rows(client.get('/api/records/export.csv?month=2026-12&type=income',headers=auth))
    assert len(inc)==2 and inc[1][:4]==['2026-12-21','收入','生活费','500.00']
    nov=_rows(client.get('/api/records/export.csv?month=2026-11',headers=auth))
    assert len(nov)==3 and all(row[0].startswith('2026-11') for row in nov[1:])
    only_transport=_rows(client.get('/api/records/export.csv?category_id='+str(transport),headers=auth))
    assert len(only_transport)==2 and only_transport[1][2]=='交通' and only_transport[1][3]=='8.50'
    all_expense=_rows(client.get('/api/records/export.csv?type=expense',headers=auth))
    assert len(all_expense)==16

def test_export_only_current_user(client,auth):
    dining=_cat(client,auth,'餐饮','expense')
    _add(client,auth,'expense',dining,'1','2026-12-01','u1-private')
    assert client.post('/api/auth/register',json={'username':'u2','password':'abc123','confirm_password':'abc123'}).status_code==201
    token=client.post('/api/auth/login',json={'username':'u2','password':'abc123'}).get_json()['data']['access_token']
    auth2={'Authorization':'Bearer '+token}
    dining2=_cat(client,auth2,'餐饮','expense')
    _add(client,auth2,'expense',dining2,'2','2026-12-02','u2-secret')
    rows1=_rows(client.get('/api/records/export.csv',headers=auth))
    assert len(rows1)==2 and rows1[1][4]=='u1-private'
    rows2=_rows(client.get('/api/records/export.csv',headers=auth2))
    assert len(rows2)==2 and rows2[1][4]=='u2-secret'
    # 用别人的分类 id 作为筛选条件，视为不存在
    r=client.get('/api/records/export.csv?category_id='+str(dining2),headers=auth)
    assert r.status_code==404 and r.is_json and r.get_json()['code']==404

def test_export_invalid_params(client,auth):
    for url in ('/api/records/export.csv?month=bad','/api/records/export.csv?type=bad','/api/records/export.csv?category_id=abc'):
        r=client.get(url,headers=auth)
        assert r.status_code==400 and r.is_json and r.get_json()['code']==400
    r=client.get('/api/records/export.csv?category_id=99999',headers=auth)
    assert r.status_code==404 and r.is_json and r.get_json()['code']==404

def test_export_empty_has_header_only(client,auth):
    r=client.get('/api/records/export.csv',headers=auth)
    assert r.status_code==200
    rows=_rows(r)
    assert rows==[['日期','类型','分类','金额','备注']]
