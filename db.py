"""MongoDB connection. Falls back to an in-memory mock so the demo always runs."""
import os
from pymongo import MongoClient
_db, MODE = None, "mongodb"

def get_db():
    global _db, MODE
    if _db is not None:
        return _db
    try:
        c = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"), serverSelectionTimeoutMS=1500)
        c.admin.command("ping")
        _db = c[os.getenv("MONGO_DB", "lineage_registry")]
    except Exception:
        import mongomock
        _db, MODE = mongomock.MongoClient()["lineage_registry"], "in-memory mock (start MongoDB for persistence)"
    return _db
