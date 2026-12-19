import pytest

def test_health(client): assert client.get('/api/health').status_code==200
def test_register_login(client):
    assert client.post('/api/auth/register',json={'username':'a','password':'abc123','confirm_password':'abc123'}).status_code==201
    assert client.post('/api/auth/login',json={'username':'a','password':'abc123'}).status_code==200
def test_duplicate_register(client):
    p={'username':'a','password':'abc123','confirm_password':'abc123'};client.post('/api/auth/register',json=p);assert client.post('/api/auth/register',json=p).status_code==409
def test_bad_register(client): assert client.post('/api/auth/register',json={'username':'','password':'x'}).status_code==400
def test_unauthorized_categories(client): assert client.get('/api/categories').status_code==401
def test_default_categories(client,auth): assert len(client.get('/api/categories',headers=auth).get_json()['data'])==13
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
def test_stats_bad_month(client,auth): assert client.get('/api/stats?month=bad',headers=auth).status_code==400
def test_stats_empty_month(client,auth): assert client.get('/api/stats?month=2000-01',headers=auth).status_code==200
def test_budget_get(client,auth): assert client.get('/api/budget?month=2026-12',headers=auth).status_code==200
def test_budget_set(client,auth): assert client.put('/api/budget',json={'month':'2026-12','amount':'100'},headers=auth).status_code==200
def test_budget_zero(client,auth): assert client.put('/api/budget',json={'month':'2026-12','amount':'0'},headers=auth).status_code==200
def test_budget_bad(client,auth): assert client.put('/api/budget',json={'month':'bad','amount':'1'},headers=auth).status_code==400
def test_me(client,auth): assert client.get('/api/auth/me',headers=auth).status_code==200
