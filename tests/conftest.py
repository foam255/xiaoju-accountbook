import os,sys,pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import create_app
from app.extensions import db

@pytest.fixture()
def client(tmp_path):
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite:///'+str(tmp_path/'t.db'),'JWT_SECRET_KEY':'test'})
    with app.app_context(): db.create_all()
    with app.test_client() as c: yield c
    with app.app_context(): db.drop_all()

@pytest.fixture()
def auth(client):
    r=client.post('/api/auth/register',json={'username':'u1','password':'abc123','confirm_password':'abc123'})
    token=client.post('/api/auth/login',json={'username':'u1','password':'abc123'}).get_json()['data']['access_token']
    return {'Authorization':'Bearer '+token}
