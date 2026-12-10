from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from extensions import mongo
from models import parse_object_id
from models.course import (count_courses, find_course, insert_course, list_courses,
                           public_course, update_course, hide_course)
from models.enrollment import active_enrollment_count, all_enrollments, enrollment_public
from models.user import count_users
from routes import admin_required

admin_bp = Blueprint("admin", __name__)


def check_admin():
    if not admin_required():
        return jsonify(error="Administrator access is required."), 403
    return None


def course_values(data, existing=None):
    title = data.get("title", existing.get("title", "") if existing else "")
    description = data.get("description", existing.get("description", "") if existing else "")
    category = data.get("category", existing.get("category", "General") if existing else "General")
    instructor = data.get("instructor", existing.get("instructor", "TBA") if existing else "TBA")
    capacity = data.get("capacity", existing.get("capacity", 30) if existing else 30)
    if not all(isinstance(value, str) for value in (title, description, category, instructor)):
        return None, "Text fields must be strings."
    title, description, category, instructor = [value.strip() for value in (title, description, category, instructor)]
    if not title or len(title) > 160 or len(description) > 5000 or not category or len(category) > 80 or not instructor or len(instructor) > 120:
        return None, "Provide a title, description (up to 5000 characters), category, and instructor within their length limits."
    if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1 or capacity > 10000:
        return None, "Capacity must be a whole number between 1 and 10,000."
    if existing and capacity < existing.get("enrolled_count", 0):
        return None, "Capacity cannot be lower than the current number of enrolled students."
    is_active = data.get("is_active", existing.get("is_active", True) if existing else True)
    if not isinstance(is_active, bool):
        return None, "is_active must be true or false."
    return {"title": title, "description": description, "category": category,
            "instructor": instructor, "capacity": capacity, "is_active": is_active}, None


@admin_bp.get("/overview")
@jwt_required()
def overview():
    denied = check_admin()
    if denied:
        return denied
    return jsonify(stats={"courses": count_courses(),
                          "active_courses": count_courses(active_only=True),
                          "students": count_users(role="student"),
                          "enrollments": active_enrollment_count()})


@admin_bp.get("/courses")
@jwt_required()
def get_courses():
    denied = check_admin()
    if denied:
        return denied
    courses = list(mongo.db.courses.find({}).sort("created_at", -1))
    return jsonify(courses=[public_course(course) for course in courses])


@admin_bp.post("/courses")
@jwt_required()
def create_course():
    denied = check_admin()
    if denied:
        return denied
    values, error = course_values(request.get_json(silent=True) or {})
    if error:
        return jsonify(error=error), 400
    return jsonify(course=public_course(insert_course(values))), 201


@admin_bp.put("/courses/<course_id>")
@jwt_required()
def edit_course(course_id):
    denied = check_admin()
    if denied:
        return denied
    existing = find_course(course_id)
    if not existing:
        return jsonify(error="Course not found."), 404
    values, error = course_values(request.get_json(silent=True) or {}, existing)
    if error:
        return jsonify(error=error), 400
    updated = update_course(course_id, values)
    return jsonify(course=public_course(updated))


@admin_bp.delete("/courses/<course_id>")
@jwt_required()
def delete_course(course_id):
    denied = check_admin()
    if denied:
        return denied
    if not hide_course(course_id):
        return jsonify(error="Course not found."), 404
    return jsonify(message="Course is now hidden from the catalog.")


@admin_bp.get("/enrollments")
@jwt_required()
def get_enrollments():
    denied = check_admin()
    if denied:
        return denied
    return jsonify(enrollments=[enrollment_public(row) for row in all_enrollments()])
