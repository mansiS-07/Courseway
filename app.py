import logging
import os

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from pymongo.errors import PyMongoError

from config import Config
from extensions import bcrypt, jwt, mongo
from models import ensure_indexes
from models.course import count_courses, insert_course
from models.user import find_user_by_email, insert_user
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.courses import courses_bp
from routes.enrollments import enrollments_bp


def create_app(test_config=None):
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    mongo.init_app(app)
    bcrypt.init_app(app)
    jwt.init_app(app)

    @jwt.unauthorized_loader
    def missing_token(_reason):
        return jsonify(error="Sign in to continue."), 401

    @jwt.invalid_token_loader
    def invalid_token(_reason):
        return jsonify(error="Your session token is invalid. Please sign in again."), 401

    @jwt.expired_token_loader
    def expired_token(_header, _payload):
        return jsonify(error="Your session has expired. Please sign in again."), 401

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(courses_bp, url_prefix="/api/courses")
    app.register_blueprint(enrollments_bp, url_prefix="/api/enrollments")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")

    @app.before_request
    def log_request_start():
        app.logger.info("request method=%s path=%s", request.method, request.path)

    @app.after_request
    def log_request_end(response):
        app.logger.info("response method=%s path=%s status=%s", request.method, request.path, response.status_code)
        return response

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/api/health")
    def health():
        mongo.db.command("ping")
        return jsonify(status="ok", service="Course Enrollment API", database="connected")

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify(error="The requested resource was not found."), 404

    @app.errorhandler(500)
    def server_error(_error):
        app.logger.exception("Unhandled server error")
        return jsonify(error="An unexpected server error occurred."), 500

    with app.app_context():
        try:
            mongo.db.command("ping")
            ensure_indexes()
            seed_admin()
            seed_courses()
        except PyMongoError as error:
            mongo.close(app)
            raise RuntimeError(
                "Could not connect to MongoDB. Start MongoDB or set a valid MONGO_URI in .env."
            ) from error
    return app


def seed_admin():
    email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("ADMIN_PASSWORD", "")
    if email and password and not find_user_by_email(email):
        password_hash = bcrypt.generate_password_hash(password).decode("utf-8")
        insert_user("Administrator", email, password_hash, role="admin")


def seed_courses():
    if count_courses():
        return
    examples = [
        ("Python Programming", "Learn Python fundamentals, functions, and practical problem solving.", "Computer Science", "Dr. Asha Rao", 30),
        ("Web Development", "Build accessible, responsive websites with modern web technologies.", "Technology", "Prof. Kiran Shah", 24),
        ("Database Systems", "Explore relational databases, SQL, and data modeling.", "Computer Science", "Dr. Neha Patel", 28),
        ("Introduction to Design", "Practice visual communication, typography, and interface design.", "Design", "Prof. Sam Lee", 20),
    ]
    for title, description, category, instructor, capacity in examples:
        insert_course({"title": title, "description": description, "category": category,
                       "instructor": instructor, "capacity": capacity, "is_active": True})


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
