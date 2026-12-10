from datetime import datetime, timezone

from bson import ObjectId

from extensions import mongo


def parse_object_id(value):
    try:
        return ObjectId(value) if ObjectId.is_valid(value) else None
    except (TypeError, ValueError):
        return None


def iso_date(value):
    return value.isoformat() if isinstance(value, datetime) else None


def ensure_indexes():
    db = mongo.db
    db.users.create_index("email", unique=True)
    db.courses.create_index([("is_active", 1), ("title", 1)])
    db.enrollments.create_index([("student_id", 1), ("course_id", 1)], unique=True)
    db.enrollments.create_index([("student_id", 1), ("status", 1), ("enrolled_at", -1)])
    db.enrollments.create_index([("course_id", 1), ("status", 1)])


def utc_now():
    return datetime.now(timezone.utc)
