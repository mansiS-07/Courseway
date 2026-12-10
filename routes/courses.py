from flask import Blueprint, jsonify, request

from models.course import find_course, list_courses, public_course

courses_bp = Blueprint("courses", __name__)


@courses_bp.get("")
def get_courses():
    category = request.args.get("category", "").strip()
    search = request.args.get("q", "").strip()
    courses = list_courses(active_only=True, category=category, search=search)
    return jsonify(courses=[public_course(course) for course in courses])


@courses_bp.get("/<course_id>")
def get_course(course_id):
    course = find_course(course_id, active_only=True)
    if not course:
        return jsonify(error="Course not found."), 404
    return jsonify(course=public_course(course))
