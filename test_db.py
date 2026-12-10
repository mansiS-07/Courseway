from database import db

db.command("ping")

print("Database name:", db.name)
print("MongoDB connection working!")