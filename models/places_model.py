from config import places_collection
from bson import ObjectId

def create_place(data):
    places_collection().insert_one(data)
    return {"message": "Place created", "data": data}

def get_all_places():
    places = list(places_collection().find())
    for p in places:
        p["_id"] = str(p["_id"])
    return places
