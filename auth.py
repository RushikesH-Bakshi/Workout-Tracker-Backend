from flask import Blueprint, url_for, request, redirect, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required
from typing import Any, Mapping

# try:
#     from .models import User
#     from . import db
# except ImportError:
#     from models import User
#     from __init__ import db

from __init__ import DatabaseUser, get_azure_db_connection

auth = Blueprint("auth", __name__)

def _get_request_payload() -> Mapping[str, Any]:
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form

@auth.route("/api/signin", methods=['GET', 'POST'])
def signin():
    if request.method == 'GET':
        return jsonify({"message": "Signin endpoint"}), 200

    if request.method == 'POST':
        data = _get_request_payload()
        
        name = data.get("name")
        email = data.get("email")
        password = data.get("password")

        if not name or not email or not password:
            return jsonify({"message": "Name, email, and password are required"}), 400

        with get_azure_db_connection() as conn:
            print(f"\nConn: {conn}")
            with conn.cursor() as cursor:
                print(f"\nCursor: {cursor}")
                user = cursor.execute("SELECT email FROM [User] WHERE email = ?", (email))
                print(f"\nUser: {user}")
                
                if user:
                    return jsonify({"message": "User already exists"}), 409
                
        # user = User.query.filter_by(email=email).first()

        conn = get_azure_db_connection()
        print(f"\nConn: {conn}")
        cursor = conn.cursor()
        print(f"\nCursor: {cursor}")
        new_user = cursor.execute("INSERT INTO [User] (name, email, password) OUTPUT INSERTED.id, INSERTED.name, INSERTED.email VALUES (?, ?, ?)", (name, email, generate_password_hash(password, method="pbkdf2:sha256"))).fetchone()
        conn.commit()
                
        # new_user = User()
        # new_user.name = name
        # new_user.email = email
        # new_user.password = generate_password_hash(password, method='pbkdf2:sha256')

        # db.session.add(new_user)
        # db.session.commit()

        if request.is_json:
            return jsonify({"message": "User created successfully", "user": {"id": new_user[0], "name": new_user[1], "email": new_user[2]}}), 200

        return redirect(url_for('auth.login'))

    return jsonify({"message": "Method not allowed"}), 405

@auth.route("/api/login", methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return jsonify({"message": "Login endpoint"}), 200

    if request.method == 'POST':
        data = _get_request_payload()
        
        email = data.get("email")
        password = data.get("password")

        if not email or not password:
            return jsonify({"message": "Email and password are required"}), 400

        remember_value = data.get("remember", False)
        print(f"\nremember_value: {remember_value}")
        remember = remember_value in (True, "true", "True", "on", "1", 1)
        print(f"remember: {remember}")

        with get_azure_db_connection() as conn:
            with conn.cursor() as cursor:
                user = cursor.execute(
                    "SELECT id, name, email, password FROM [User] WHERE email = ?",
                    (email,),
                ).fetchone()
        # user = User.query.filter_by(email=email).first()

        if not user or not user[3] or not check_password_hash(user[3], password):
            return jsonify({"message": "Invalid email or password"}), 401

        authenticated_user = DatabaseUser(user[0], user[1], user[2])
        login_user(authenticated_user, remember=remember)

        if request.is_json:
            return jsonify({"message": "Login successful", "user": {"id": authenticated_user.id, "name": authenticated_user.name, "email": authenticated_user.email}}), 200

        return redirect(url_for('main.profile'))

    return jsonify({"message": "Method not allowed"}), 405

@auth.route("/api/logout")
@login_required
def logout():
    logout_user()
    if request.is_json:
        return jsonify({"message": "Logout successful"}), 200
    return redirect(url_for('main.home'))