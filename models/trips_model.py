from flask import Blueprint, request, jsonify
from models.trips_model import create_trip, get_all_trips, get_trip_by_id

trips_bp = Blueprint("trips", __name__)

@trips_bp.route("/create", methods=["POST"])
def create_trip_route():
    return jsonify(create_trip(request.json))

@trips_bp.route("/all", methods=["GET"])
def all_trips():
    return jsonify(get_all_trips())

@trips_bp.route("/<trip_id>", methods=["GET"])
def get_trip(trip_id):
    return jsonify(get_trip_by_id(trip_id))


def create_trip():
    return None


def get_trip_by_id():
    return None


def get_all_trips():
    return None