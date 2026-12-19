import os
from flask import Flask, jsonify, request, redirect, url_for
from flask_login import LoginManager, UserMixin
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from datetime import timedelta
from dotenv import load_dotenv
import mssql_python

load_dotenv(dotenv_path=".flaskenv", verbose=True, override=True)

class DatabaseUser(UserMixin):
    def __init__(self, user_id, name, email):
        self.id = user_id
        self.name = name
        self.email = email

def get_azure_db_connection():
    azuresql_connection_str = os.environ.get('AZURE_SQL_CONNECTIONSTRING')
    return mssql_python.connect(connection_str=azuresql_connection_str, timeout=30)

def create_app():
    app = Flask(__name__)
    app.instance_path = os.path.join(os.getcwd())

    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')
    # app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('SQLALCHEMY_DATABASE_URI') or 'sqlite:///workout.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    # app.config['AZURE_SQL_CONNECTIONSTRING'] = os.environ.get('AZURE_SQL_CONNECTIONSTRING')
    app.config['REMEMBER_COOKIE_DURATION'] = timedelta(days=3)
    app.config['REMEMBER_COOKIE_HTTPONLY'] = True
    app.config['REMEMBER_COOKIE_SAMESITE'] = 'Strict'

    @app.after_request
    def add_frontend_cors_headers(response):
        allowed_origins = {"http://172.198.52.54:7010", 'http://localhost:7010'}
        if request.path.startswith('/api/') and request.headers.get('Origin') in allowed_origins:
            frontend_origin = request.headers['Origin']
            response.headers['Access-Control-Allow-Origin'] = frontend_origin
            response.headers['Access-Control-Allow-Credentials'] = 'true'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
            response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
            response.vary.add('Origin')
        return response

    # db.init_app(app)
    # Migrate(app, db)

    # try:
    #     from .models import User
    # except ImportError:
    #     from models import User
    
    login_view = 'auth.login'
    login_manager = LoginManager()
    setattr(login_manager, 'login_view', login_view)

    login_manager.init_app(app)

    @login_manager.unauthorized_handler
    def unauthorized():
        print("Inside unauthorized_handler")
        if request.path.startswith('/api/'):
            return jsonify({"message": "Login required"}), 401
        return redirect(url_for(login_view, next=request.url))

    # with app.app_context():
    #     db.create_all()
    
    # User_loader - Used to load the user from userID stored in session
    @login_manager.user_loader
    def load_user(user_id):
        with get_azure_db_connection() as conn:
            with conn.cursor() as cursor:
                row = cursor.execute(
                    "SELECT id, name, email FROM [User] WHERE id = ?",
                    (user_id,),
                ).fetchone()
        if row is None:
            return None
        return DatabaseUser(row[0], row[1], row[2])
        # return User.query.get(int(user_id))

    try:
        from .main import main as main_blueprint
        from .auth import auth as auth_blueprint
    except ImportError:
        from main import main as main_blueprint
        from auth import auth as auth_blueprint

    app.register_blueprint(main_blueprint)
    app.register_blueprint(auth_blueprint)
    
    return app

app = create_app()
# db = SQLAlchemy()

# if __name__ == "__main__":
#     serve(app, host='0.0.0.0', port=7010, threads=4, debug=True, reload=True)