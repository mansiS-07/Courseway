import re

from extensions import mongo
from models import parse_object_id, utc_now, iso_date


def public_course(course):
    if not course:
        return None
    capacity = course.get("capacity", 0)
    enrolled_count = course.get("enrolled_count", 0)
    return {"id": str(course["_id"]), "title": course["title"],
            "description": course.get("description", ""), "category": course.get("category", "General"),
            "instructor": course.get("instructor", "TBA"), "capacity": capacity,
            "enrolled_count": enrolled_count, "available_seats": max(capacity - enrolled_count, 0),
            "is_active": course.get("is_active", True), "created_at": iso_date(course.get("created_at"))}


def find_course(course_id, active_only=False):
    object_id = parse_object_id(course_id)
    if not object_id:
        return None
    query = {"_id": object_id}
    if active_only:
        query["is_active"] = True
    return mongo.db.courses.find_one(query)


def list_courses(active_only=True, category=None, search=None):
    query = {}
    if active_only:
        query["is_active"] = True
    if category and category.lower() != "all":
        query["category"] = {"$regex": f"^{re.escape(category)}$", "$options": "i"}
    if search:
        pattern = re.escape(search[:80])
        query["$or"] = [{field: {"$regex": pattern, "$options": "i"}}
                        for field in ("title", "instructor", "description")]
    return list(mongo.db.courses.find(query).sort("title", 1))


def insert_course(values):
    course = {**values, "enrolled_count": 0, "created_at": utc_now()}
    result = mongo.db.courses.insert_one(course)
    course["_id"] = result.inserted_id
    return course


def update_course(course_id, values):
    object_id = parse_object_id(course_id)
    if not object_id:
        return None
    mongo.db.courses.update_one({"_id": object_id}, {"$set": values})
    return find_course(object_id)


def hide_course(course_id):
    object_id = parse_object_id(course_id)
    if not object_id:
        return False
    return mongo.db.courses.update_one({"_id": object_id}, {"$set": {"is_active": False}}).matched_count > 0


def count_courses(active_only=False):
    return mongo.db.courses.count_documents({"is_active": True} if active_only else {})
