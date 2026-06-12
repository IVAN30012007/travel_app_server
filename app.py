from flask import Flask, request, jsonify
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
import datetime
import requests
import urllib.parse
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client['travel_app']
users = db['users']
admins = db['admin']
trips = db['trips']

SECRET_KEY = "your_secret_key_here"


GOOGLE_API_KEY = "AIzaSyDkaRqcGuL8Csk2yjjFzrkNi_9N6573Uuo"


# 1.
@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "status": "success",
        "message": "Бекенд сервер успішно запущено! Він працює і чекає запитів від твого Travel App."
    })


# 2. ФІКС ДЛЯ ТЕСТУ MAPS
@app.route('/test_route', methods=['GET'])
def test_route():
    origin = "50.6196175,26.2513165"
    destination = "48.9224763,24.710334"

    google_url = (
        f"https://maps.googleapis.com/maps/api/directions/json?"
        f"origin={origin}&destination={destination}"
        f"&waypoints=optimize:true|Хмельницький|Тернопіль"
        f"&mode=driving&language=uk&key={GOOGLE_API_KEY}"
    )

    try:
        res = requests.get(google_url)
        data = res.json()
        if data.get("status") == "OK":
            route = data["routes"][0]
            total_dist = sum(leg["distance"]["value"] for leg in route["legs"])
            return jsonify({
                "інфо": "Тестовий маршрут Рівне - Франківськ згенеровано успішно",
                "статус_google": data.get("status"),
                "реальна_відстань": f"{round(total_dist / 1000, 1)} км"
            })
        return jsonify({"помилка_google": data})
    except Exception as e:
        return jsonify({"error": str(e)})


@app.route('/register', methods=['POST'])
def register():
    data = request.json
    email = data.get("email")
    password = data.get("password")
    role = data.get("role", "user")

    if not email or not password:
        return jsonify({"message": "Введіть email і пароль"}), 400

    if users.find_one({"email": email}) or admins.find_one({"email": email}):
        return jsonify({"message": "Користувач вже існує"}), 400

    hashed_password = generate_password_hash(password)

    if role == "admin":
        admins.insert_one({
            "email": email,
            "password": hashed_password,
            "role": "admin",
            "banned": False
        })
        return jsonify({"status": "ok", "message": "Адмін створений"}), 201

    users.insert_one({
        "email": email,
        "password": hashed_password,
        "role": "user",
        "banned": False
    })
    return jsonify({"status": "ok", "message": "Користувач створений"}), 201


@app.route('/login', methods=['POST'])
def login():
    data = request.json
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"message": "Введіть email і пароль"}), 400

    user = admins.find_one({"email": email})
    if user:
        if user.get("banned"):
            return jsonify({"message": "Адмін заблокований"}), 403
        if not check_password_hash(user["password"], password):
            return jsonify({"message": "Неправильний логін або пароль"}), 401
        role = "admin"
    else:
        user = users.find_one({"email": email})
        if not user:
            return jsonify({"message": "Неправильний логін або пароль"}), 401
        if user.get("banned"):
            return jsonify({"message": "Користувач заблокований"}), 403
        if not check_password_hash(user["password"], password):
            return jsonify({"message": "Неправильний логін або пароль"}), 401
        role = "user"

    token = jwt.encode({
        "email": email,
        "role": role,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }, SECRET_KEY, algorithm="HS256")

    return jsonify({"token": token, "role": role})


@app.route('/home', methods=['GET'])
def home():
    token = request.headers.get("Authorization")
    if not token:
        return jsonify({"message": "Токен відсутній"}), 401

    try:
        if token.startswith("Bearer "):
            token = token.split()[1]
        data_token = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except:
        return jsonify({"message": "Невірний токен"}), 401

    email = data_token["email"]
    role = data_token.get("role")

    tab = request.args.get('tab')
    city = request.args.get('city')

    query = {}
    if role != "admin":
        query["user_email"] = email

    if tab and tab != "all":
        query["status"] = tab

    if city:
        decoded_city = urllib.parse.unquote(city).strip().lower()
        query["$or"] = [
            {"start_address": {"$regex": decoded_city, "$options": "i"}},
            {"end_address": {"$regex": decoded_city, "$options": "i"}},
            {"start": {"$regex": decoded_city, "$options": "i"}},
            {"end": {"$regex": decoded_city, "$options": "i"}}
        ]

    trips_list = list(trips.find(query, {"_id": 0}))
    return jsonify({"data": trips_list})



@app.route('/add_trip', methods=['POST'])
def add_trip():
    token = request.headers.get("Authorization")
    if not token:
        return jsonify({"message": "Токен відсутній"}), 401

    try:
        if token.startswith("Bearer "):
            token = token.split()[1]
        data_token = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except:
        return jsonify({"message": "Невірний токен"}), 401

    email = data_token["email"]
    data = request.json


    trip_name = data.get("trip_name") or data.get("name")


    start_address = data.get("start_address") or data.get("start", "")
    end_address = data.get("end_address") or data.get("end", "")

    waypoints = data.get("waypoints", [])
    comment = data.get("comment", "")

    if not trip_name:
        return jsonify({"message": "Вкажіть назву подорожі (trip_name / name)"}), 400


    trips.insert_one({
        "trip_name": trip_name,
        "name": trip_name,
        "user_email": email,
        "start_address": start_address,
        "start": start_address,
        "end_address": end_address,
        "end": end_address,
        "waypoints": waypoints,
        "comment": comment,
        "start_lat": data.get("start_lat", 50.6196175),
        "start_lng": data.get("start_lng", 26.2513165),
        "end_lat": data.get("end_lat", 48.9224763),
        "end_lng": data.get("end_lng", 24.710334),
        "lat": data.get("end_lat", 48.9224763),
        "lng": data.get("end_lng", 24.710334),
        "status": "active"
    })
    return jsonify({"status": "ok", "message": "Подорож успішно додана"})


@app.route('/get_map/<trip_name>', methods=['GET'])
def get_map(trip_name):
    token = request.headers.get("Authorization")
    if not token:
        return jsonify({"message": "Токен відсутній"}), 401

    try:
        if token.startswith("Bearer "):
            token = token.split()[1]
        jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except:
        return jsonify({"message": "Невірний токен"}), 401

    decoded_name = urllib.parse.unquote(trip_name).strip()


    trip = trips.find_one({"$or": [{"trip_name": decoded_name}, {"name": decoded_name}]}, {"_id": 0})

    if not trip:
        return jsonify({"status": "error", "message": "Маршруту немає в базі"}), 404


    if trip.get("start_lat") and trip.get("start_lng") and (trip.get("end_lat") or trip.get("lat")):
        e_lat = trip.get("end_lat") or trip.get("lat")
        e_lng = trip.get("end_lng") or trip.get("lng")
        origin = f"{trip['start_lat']},{trip['start_lng']}"
        destination = f"{e_lat},{e_lng}"
    else:
        origin = (trip.get("start_address") or trip.get("start", "")).strip()
        destination = (trip.get("end_address") or trip.get("end", "")).strip()

    waypoints = trip.get("waypoints", [])
    waypoints_param = ""
    valid_waypoints = [str(w).strip() for w in waypoints if str(w).strip()]
    if valid_waypoints:
        waypoints_param = "&waypoints=optimize:true|" + "|".join(valid_waypoints)

    google_url = (
        f"https://maps.googleapis.com/maps/api/directions/json?"
        f"origin={origin}&"
        f"destination={destination}"
        f"{waypoints_param}&mode=driving&language=uk&key={GOOGLE_API_KEY}"
    )

    try:
        response = requests.get(google_url, timeout=10)
        google_data = response.json()

        if google_data.get("status") == "OK" and google_data.get("routes"):
            route = google_data["routes"][0]

            total_distance_meters = 0
            total_duration_seconds = 0
            legs_processed = []

            for leg in route["legs"]:
                total_distance_meters += leg["distance"]["value"]
                total_duration_seconds += leg["duration"]["value"]
                legs_processed.append({
                    "start_location": leg["start_location"],
                    "end_location": leg["end_location"],
                    "start_address": leg["start_address"],
                    "end_address": leg["end_address"]
                })

            distance_km = f"{round(total_distance_meters / 1000, 1)} км"
            total_mins = total_duration_seconds // 60
            duration_str = f"{total_mins // 60} год {total_mins % 60} хв" if total_mins > 60 else f"{total_mins} хв"

            return jsonify({
                "status": "ok",
                "data": {
                    "trip_name": decoded_name,
                    "name": decoded_name,
                    "start_address": trip.get("start_address") or trip.get("start", origin),
                    "end_address": trip.get("end_address") or trip.get("end", destination),
                    "distance": distance_km,
                    "duration": duration_str,
                    "overview_polyline": route["overview_polyline"]["points"],
                    "legs": legs_processed,
                    "waypoints": valid_waypoints
                }
            })
        else:
            return jsonify({
                "status": "error",
                "message": f"Помилка Google Maps: {google_data.get('status', 'Unknown error')}"
            }), 400

    except Exception as e:
        return jsonify({"status": "error", "message": f"Помилка сервера: {str(e)}"}), 500


@app.route('/change_password', methods=['POST'])
def change_password():
    token = request.headers.get("Authorization")
    if not token: return jsonify({"message": "Токен відсутній"}), 401

    try:
        if token.startswith("Bearer "): token = token.split()[1]
        data_token = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except:
        return jsonify({"message": "Невірний токен"}), 401

    data = request.json
    email = data_token["email"]
    old_pass = data.get("old_password")
    new_pass = data.get("new_password")

    user = users.find_one({"email": email}) or admins.find_one({"email": email})

    if user and check_password_hash(user["password"], old_pass):
        new_hashed = generate_password_hash(new_pass)
        if user["role"] == "admin":
            admins.update_one({"email": email}, {"$set": {"password": new_hashed}})
        else:
            users.update_one({"email": email}, {"$set": {"password": new_hashed}})
        return jsonify({"status": "ok", "message": "Пароль оновлено"})

    return jsonify({"status": "error", "message": "Старий пароль невірний"}), 400


@app.route('/delete_trip/<trip_name>', methods=['DELETE'])
def delete_trip(trip_name):
    token = request.headers.get("Authorization")
    if not token:
        return jsonify({"message": "Токен відсутній"}), 401

    try:
        if token.startswith("Bearer "):
            token = token.split()[1]
        data_token = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except:
        return jsonify({"message": "Невірний токен"}), 401

    email = data_token["email"]
    role = data_token.get("role")

    decoded_name = urllib.parse.unquote(trip_name).strip()
    query = {"$or": [{"trip_name": decoded_name}, {"name": decoded_name}]}
    if role != "admin":
        query["user_email"] = email

    result = trips.delete_one(query)

    if result.deleted_count > 0:
        return jsonify({"status": "ok", "message": "Подорож успішно видалено"})
    return jsonify({"status": "error", "message": "Подорож не знайдено або доступ заборонено"}), 404


# ==========================================
# НОВИЙ ЕНДПОЇНТ ДЛЯ ПРОФІЛЮ МАНДРІВНИКА ТА АДМІНА
# ==========================================
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    token = request.headers.get("Authorization")
    if not token:
        return jsonify({"message": "Токен відсутній"}), 401

    try:
        if token.startswith("Bearer "):
            token = token.split()[1]
        data_token = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except:
        return jsonify({"message": "Невірний токен"}), 401

    email = data_token["email"]
    role = data_token.get("role", "user")

    if request.method == 'GET':
        # Спочатку шукаємо в адмінах, якщо роль адмін, або в користувачах
        user_data = None
        if role == "admin":
            user_data = admins.find_one({"email": email})
        else:
            user_data = users.find_one({"email": email})

        if not user_data:
            # Спроба пошуку в іншій колекції на випадок збою ролі
            user_data = users.find_one({"email": email}) or admins.find_one({"email": email})

        if not user_data:
            return jsonify({"message": "Користувача не знайдено"}), 404

        return jsonify({
            "email": email,
            "role": user_data.get("role", role),
            "name": user_data.get("name", "Без імені"),
            "avatar_url": user_data.get("avatar_url", "")
        })

    elif request.method == 'POST':
        data = request.json or {}
        name = data.get("name", "Без імені")
        avatar_url = data.get("avatar_url", "")

        if role == "admin":
            admins.update_one({"email": email}, {"$set": {"name": name, "avatar_url": avatar_url}})
        else:
            users.update_one({"email": email}, {"$set": {"name": name, "avatar_url": avatar_url}})

        return jsonify({"status": "ok", "message": "Профіль успішно оновлено"})


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True)