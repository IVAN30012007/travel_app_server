from flask import Blueprint, request, jsonify
from models.admins_model import create_admin, get_all_admins, get_admin_by_id

admins_bp = Blueprint("admins", __name__)

@admins_bp.route("/create", methods=["POST"])
def create_admin_route():
    return jsonify(create_admin(request.json))

@admins_bp.route("/all", methods=["GET"])
def all_admins():
    return jsonify(get_all_admins())

@admins_bp.route("/<admin_id>", methods=["GET"])
def get_admin(admin_id):
    return jsonify(get_admin_by_id(admin_id))


def create_admin():
    return None


def get_all_admins():
    return None


def get_admin_by_id():
    return None