
import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "course_enrollment")

if not MONGO_URI:
    raise ValueError("MONGO_URI is missing from .env")

client = MongoClient(
    MONGO_URI,
    serverSelectionTimeoutMS=10000
)

# Verify connection
client.admin.command("ping")

db = client[MONGO_DB_NAME]

users_collection = db["users"]
courses_collection = db["courses"]
enrollments_collection = db["enrollments"]

print("MongoDB Atlas connected successfully!")
