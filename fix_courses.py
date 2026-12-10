
from app import create_app
from extensions import mongo

app = create_app()

with app.app_context():
    result = mongo.db.courses.update_many(
        {"is_active": {"$exists": False}},
        {
            "$set": {
                "is_active": True,
                "category": "Computer Science",
                "instructor": "TBA",
                "capacity": 30,
                "enrolled_count": 0
            }
        }
    )

    print("Matched courses:", result.matched_count)
    print("Updated courses:", result.modified_count)

    print("Total courses:", mongo.db.courses.count_documents({}))
    print(
        "Active courses:",
        mongo.db.courses.count_documents({"is_active": True})
    )
