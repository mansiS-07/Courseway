from models import iso_date, parse_object_id, utc_now
from extensions import mongo


def public_user(user):
    if not user:
        return None
    return {"id": str(user["_id"]), "name": user["name"], "email": user["email"],
            "role": user["role"], "created_at": iso_date(user.get("created_at"))}


def find_user_by_email(email):
    return mongo.db.users.find_one({"email": email})


def find_user_by_id(user_id):
    object_id = parse_object_id(user_id)
    return mongo.db.users.find_one({"_id": object_id}) if object_id else None


def insert_user(name, email, password_hash, role="student"):
    user = {"name": name, "email": email, "password": password_hash,
            "role": role, "created_at": utc_now()}
    result = mongo.db.users.insert_one(user)
    user["_id"] = result.inserted_id
    return user


def count_users(role=None):
    return mongo.db.users.count_documents({"role": role} if role else {})
