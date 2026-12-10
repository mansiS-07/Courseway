import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-key-change-before-deployment-2026")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-only-jwt-key-change-before-deployment-2026")
    JWT_ACCESS_TOKEN_EXPIRES = 60 * 60 * 8
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "")

    MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017/course_enrollment")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "course_enrollment")
    MONGO_SERVER_SELECTION_TIMEOUT_MS = int(os.getenv("MONGO_SERVER_SELECTION_TIMEOUT_MS", "5000"))
