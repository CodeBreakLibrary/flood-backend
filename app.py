import os
import base64
from functools import wraps
from flask import Flask, render_template, request, jsonify, Response
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from database import init_db, insert_reading, get_readings, get_all_sensors, upsert_image, get_latest_image

app = Flask(__name__)

# --- Rate Limiting ---
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["500 per day", "100 per hour"]
)

# --- API Key Auth ---
API_KEY = os.environ.get("API_KEY")

def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not API_KEY:
            return jsonify({"error": "API key not configured on server"}), 500
        if request.headers.get("X-API-Key") != API_KEY:
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated


# --- Routes ---

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/data', methods=['POST'])
@require_api_key
@limiter.limit("30 per minute")
def receive_data():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data received"}), 400
    sensor_id = data.get('sensor_id')
    distance = data.get('distance')
    temperature = data.get('temperature')
    humidity = data.get('humidity')
    if None in (sensor_id, distance, temperature, humidity):
        return jsonify({"error": "Missing fields"}), 400
    insert_reading(sensor_id, distance, temperature, humidity)
    return jsonify({"status": "Data saved successfully"}), 200


@app.route('/data', methods=['GET'])
@limiter.limit("60 per minute")
def send_data():
    sensor_id = request.args.get('sensor_id')
    readings = get_readings(sensor_id)
    return jsonify(readings), 200


@app.route('/sensors', methods=['GET'])
@limiter.limit("60 per minute")
def send_sensors():
    sensors = get_all_sensors()
    return jsonify(sensors), 200


@app.route('/image', methods=['POST'])
@require_api_key
@limiter.limit("30 per minute")
def receive_image():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data received"}), 400

    sensor_id = data.get('sensor_id')
    image_b64 = data.get('image')

    if not sensor_id or not image_b64:
        return jsonify({"error": "Missing sensor_id or image"}), 400

    try:
        base64.b64decode(image_b64, validate=True)
    except Exception:
        return jsonify({"error": "Invalid base64 image data"}), 400

    upsert_image(sensor_id, image_b64)
    return jsonify({"status": "Image saved successfully"}), 200


@app.route('/image', methods=['GET'])
@limiter.limit("60 per minute")
def send_image():
    sensor_id = request.args.get('sensor_id')
    if not sensor_id:
        return jsonify({"error": "Missing sensor_id"}), 400

    record = get_latest_image(sensor_id)
    if not record:
        return jsonify({"error": "No image found for this sensor"}), 404

    image_bytes = base64.b64decode(record['image_b64'])
    return Response(image_bytes, mimetype='image/jpeg')


if __name__ == '__main__':
    init_db()
    app.run(debug=True)