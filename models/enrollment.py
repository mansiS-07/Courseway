from extensions import mongo
from models import parse_object_id, utc_now


def find_enrollment(student_id, course_id):
    return mongo.db.enrollments.find_one({"student_id": parse_object_id(student_id),
                                          "course_id": parse_object_id(course_id)})


def enrollments_for_student(student_id):
    return list(mongo.db.enrollments.find({"student_id": parse_object_id(student_id), "status": "enrolled"})
                .sort("enrolled_at", -1))


def all_enrollments():
    return list(mongo.db.enrollments.find({}).sort("enrolled_at", -1))


def enrollment_public(enrollment):
    student = mongo.db.users.find_one({"_id": enrollment["student_id"]})
    course = mongo.db.courses.find_one({"_id": enrollment["course_id"]})
    return {"id": str(enrollment["_id"]), "student_id": str(enrollment["student_id"]),
            "student_name": student["name"] if student else "Deleted student",
            "student_email": student["email"] if student else "",
            "course_id": str(enrollment["course_id"]),
            "course_title": course["title"] if course else "Deleted course",
            "status": enrollment["status"],
            "enrolled_at": enrollment["enrolled_at"].isoformat()}


def active_enrollment_count():
    return mongo.db.enrollments.count_documents({"status": "enrolled"})
