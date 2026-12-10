import re

from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from pymongo.errors import DuplicateKeyError

from extensions import bcrypt
from models.user import find_user_by_email, find_user_by_id, insert_user, public_user

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    name = data.get("name", "").strip() if isinstance(data.get("name"), str) else ""
    email = data.get("email", "").strip().lower() if isinstance(data.get("email"), str) else ""
    password = data.get("password", "")
    if not name or len(name) > 120:
        return jsonify(error="Enter your name (up to 120 characters)."), 400
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 255:
        return jsonify(error="Enter a valid email address."), 400
    if not isinstance(password, str) or len(password) < 8 or len(password) > 128:
        return jsonify(error="Password must contain between 8 and 128 characters."), 400
    if find_user_by_email(email):
        return jsonify(error="An account with this email already exists."), 409
    role = "admin" if email == current_app.config.get("ADMIN_EMAIL", "").strip().lower() else "student"
    password_hash = bcrypt.generate_password_hash(password).decode("utf-8")
    try:
        user = insert_user(name, email, password_hash, role)
    except DuplicateKeyError:
        return jsonify(error="An account with this email already exists."), 409
    token = create_access_token(identity=str(user["_id"]), additional_claims={"role": user["role"]})
    return jsonify(access_token=token, user=public_user(user)), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower() if isinstance(data.get("email"), str) else ""
    password = data.get("password", "")
    user = find_user_by_email(email)
    if not user or not isinstance(password, str) or not bcrypt.check_password_hash(user["password"], password):
        current_app.logger.info("Rejected login for supplied email")
        return jsonify(error="Email or password is incorrect."), 401
    token = create_access_token(identity=str(user["_id"]), additional_claims={"role": user["role"]})
    return jsonify(access_token=token, user=public_user(user))


@auth_bp.get("/me")
@jwt_required()
def me():
    user = find_user_by_id(get_jwt_identity())
    if not user:
        return jsonify(error="Account not found."), 404
    return jsonify(user=public_user(user))
