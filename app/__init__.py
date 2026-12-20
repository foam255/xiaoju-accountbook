import os
from flask import Flask, jsonify, send_from_directory, send_file, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from dotenv import load_dotenv
from .extensions import db

jwt = JWTManager()

def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.getenv('SECRET_KEY', 'dev-secret'),
        SQLALCHEMY_DATABASE_URI=os.getenv('DATABASE_URL', 'sqlite:///ledger.db'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JWT_SECRET_KEY=os.getenv('JWT_SECRET_KEY', os.getenv('SECRET_KEY', 'dev-secret')), 
        JWT_ACCESS_TOKEN_EXPIRES=86400,
        TESTING=False,
    )
    if test_config: app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app); jwt.init_app(app)
    CORS(app, resources={r'/api/*': {'origins': ['http://localhost:5173','http://127.0.0.1:5173','http://localhost:4173','http://127.0.0.1:4173']}})
    from .api import bp
    app.register_blueprint(bp, url_prefix='/api')

    @jwt.unauthorized_loader
    def unauthorized(msg): return jsonify(code=401, msg='未登录或缺少令牌', data=None), 401
    @jwt.invalid_token_loader
    def invalid(msg): return jsonify(code=401, msg='令牌无效', data=None), 401
    @jwt.expired_token_loader
    def expired(jwt_header, jwt_payload): return jsonify(code=401, msg='令牌已过期', data=None), 401
    @app.errorhandler(400)
    def bad(e): return jsonify(code=400,msg='请求参数不合法',data=None) if request.path.startswith('/api/') else ('API 正在运行，请启动 frontend', 400)
    @app.errorhandler(404)
    def notfound(e):
        if request.path.startswith('/api/'): return jsonify(code=404,msg='资源不存在',data=None),404
        dist=os.path.join(app.root_path,'..','frontend','dist')
        if os.path.exists(os.path.join(dist,'index.html')): return send_from_directory(dist,'index.html')
        return jsonify(code=0,msg='ok',data={'message':'API 正在运行，请 cd frontend && npm run dev'})
    @app.errorhandler(405)
    def method(e): return jsonify(code=405,msg='请求方法不允许',data=None),405
    @app.errorhandler(500)
    def server(e): db.session.rollback(); return jsonify(code=500,msg='服务器内部错误',data=None),500

    @app.route('/')
    def index():
        dist=os.path.join(app.root_path,'..','frontend','dist')
        if os.path.exists(os.path.join(dist,'index.html')): return send_from_directory(dist,'index.html')
        return jsonify(code=0,msg='ok',data={'message':'API 正在运行，请 cd frontend && npm run dev'})
    @app.route('/assets/<path:filename>')
    def assets(filename):
        assets_dir=os.path.realpath(os.path.join(app.root_path,'..','frontend','dist','assets'))
        path=os.path.realpath(os.path.join(assets_dir,filename))
        if os.path.commonpath([assets_dir,path])!=assets_dir or not os.path.isfile(path):
            return jsonify(code=404,msg='资源不存在',data=None),404
        ext=os.path.splitext(path)[1].lower()
        mime={'.js':'application/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg'}.get(ext)
        return send_file(path,mimetype=mime) if mime else send_from_directory(os.path.dirname(path),os.path.basename(path))
    return app
