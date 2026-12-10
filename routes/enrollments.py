from flask import Blueprint, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from extensions import mongo
from models import parse_object_id, utc_now
from models.course import find_course
from models.enrollment import enrollment_public, enrollments_for_student

enrollments_bp = Blueprint("enrollments", __name__)


@enrollments_bp.get("/mine")
@jwt_required()
def my_enrollments():
    rows = enrollments_for_student(get_jwt_identity())
    return jsonify(enrollments=[enrollment_public(row) for row in rows])


@enrollments_bp.post("/<course_id>")
@jwt_required()
def enroll(course_id):
    student_id = parse_object_id(get_jwt_identity())
    course_object_id = parse_object_id(course_id)
    if not course_object_id:
        return jsonify(error="Course not found or no longer available."), 404

    course = find_course(course_object_id, active_only=True)
    if not course:
        return jsonify(error="Course not found or no longer available."), 404
    existing = mongo.db.enrollments.find_one({"student_id": student_id, "course_id": course_object_id})
    if existing and existing["status"] == "enrolled":
        return jsonify(error="You are already enrolled in this course."), 409

    reserved = mongo.db.courses.find_one_and_update(
        {"_id": course_object_id, "is_active": True,
         "$expr": {"$lt": ["$enrolled_count", "$capacity"]}},
        {"$inc": {"enrolled_count": 1}},
        return_document=ReturnDocument.AFTER,
    )
    if not reserved:
        return jsonify(error="This course has reached its capacity."), 409

    try:
        if existing:
            result = mongo.db.enrollments.update_one(
                {"_id": existing["_id"], "status": "dropped"},
                {"$set": {"status": "enrolled", "enrolled_at": utc_now()}},
            )
            if result.modified_count != 1:
                mongo.db.courses.update_one({"_id": course_object_id}, {"$inc": {"enrolled_count": -1}})
                return jsonify(error="You are already enrolled in this course."), 409
            enrollment = mongo.db.enrollments.find_one({"_id": existing["_id"]})
        else:
            document = {"student_id": student_id, "course_id": course_object_id,
                        "status": "enrolled", "enrolled_at": utc_now()}
            result = mongo.db.enrollments.insert_one(document)
            document["_id"] = result.inserted_id
            enrollment = document
    except DuplicateKeyError:
        mongo.db.courses.update_one({"_id": course_object_id}, {"$inc": {"enrolled_count": -1}})
        return jsonify(error="You are already enrolled in this course."), 409

    return jsonify(message="Enrollment successful.", enrollment=enrollment_public(enrollment)), 201


@enrollments_bp.delete("/<course_id>")
@jwt_required()
def drop(course_id):
    student_id = parse_object_id(get_jwt_identity())
    course_object_id = parse_object_id(course_id)
    if not course_object_id:
        return jsonify(error="Active enrollment not found."), 404
    enrollment = mongo.db.enrollments.find_one_and_update(
        {"student_id": student_id, "course_id": course_object_id, "status": "enrolled"},
        {"$set": {"status": "dropped"}},
        return_document=ReturnDocument.BEFORE,
    )
    if not enrollment:
        return jsonify(error="Active enrollment not found."), 404
    mongo.db.courses.update_one(
        {"_id": course_object_id, "enrolled_count": {"$gt": 0}},
        {"$inc": {"enrolled_count": -1}},
    )
    return jsonify(message="You have left the course.")
