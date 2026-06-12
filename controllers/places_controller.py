from flask import Blueprint, request, jsonify
from models.places_model import create_place, get_all_places

places_bp = Blueprint("places", __name__)

@places_bp.route("/create", methods=["POST"])
def create_place_route():
    return jsonify(create_place(request.json))

@places_bp.route("/all", methods=["GET"])
def all_places():
    return jsonify(get_all_places())
