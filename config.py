from pymongo import MongoClient

def get_db():
    client = MongoClient("mongodb://localhost:27017/")
    db = client["travel_app"]
    return db

def users_collection():
    return get_db()["users"]

def admins_collection():
    return get_db()["admins"]

def trips_collection():
    return get_db()["trips"]

def places_collection():
    return get_db()["places"]
