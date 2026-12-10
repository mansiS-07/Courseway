from flask_jwt_extended import get_jwt, get_jwt_identity

from models.user import find_user_by_id


def current_user():
    return find_user_by_id(get_jwt_identity())


def admin_required():
    return get_jwt().get("role") == "admin"
