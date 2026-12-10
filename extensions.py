from pymongo import MongoClient
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt

jwt = JWTManager()
bcrypt = Bcrypt()


class MongoStore:
    def init_app(self, app):
        client = MongoClient(
            app.config["MONGO_URI"],
            serverSelectionTimeoutMS=app.config["MONGO_SERVER_SELECTION_TIMEOUT_MS"],
            tz_aware=True,
        )
        database_name = app.config.get("MONGO_DB_NAME")
        database = client.get_default_database(default=database_name)
        if database is None:
            database = client[database_name]
        app.extensions["mongo_client"] = client
        app.extensions["mongo_db"] = database

    @property
    def db(self):
        from flask import current_app
        return current_app.extensions["mongo_db"]

    def close(self, app=None):
        from flask import current_app
        target = app or current_app._get_current_object()
        client = target.extensions.get("mongo_client")
        if client:
            client.close()


mongo = MongoStore()
