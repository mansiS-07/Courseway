
from datetime import datetime, timezone
from database import (
    db,
    users_collection,
    courses_collection,
    enrollments_collection
)

# Create indexes
users_collection.create_index("email", unique=True)
courses_collection.create_index("course_code", unique=True)

# Insert a test course if it doesn't exist
courses_collection.update_one(
    {"course_code": "PY101"},
    {
        "$setOnInsert": {
            "course_code": "PY101",
            "title": "Python Programming",
            "description": "Introduction to Python",
            "duration": "8 weeks",
            "created_at": datetime.now(timezone.utc)
        }
    },
    upsert=True
)

print("Collections initialized successfully!")

print("Collections:", db.list_collection_names())
