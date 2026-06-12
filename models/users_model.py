from config import users_collection
from bson import ObjectId

def create_user(data):
    users_collection().insert_one(data)
    return {"message": "User created", "data": data}

def get_all_users():
    users = list(users_collection().find())
    for u in users:
        u["_id"] = str(u["_id"])
    return users

def get_user_by_id(user_id):
    user = users_collection().find_one({"_id": ObjectId(user_id)})
    if user:
        user["_id"] = str(user["_id"])
    return user
