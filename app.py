from flask import Flask, jsonify, request
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})  # allow all origins for quick testing

MICROBURBS_URL = "https://www.microburbs.com.au/report_generator/api/suburb/properties"
API_TOKEN = "test"  


@app.route("/")
def home():
    return "Microburbs Flask API is running", 200


@app.route("/api/properties", methods=["GET"])
def get_properties():
    suburb = request.args.get("suburb", "Belmont North")

    # Microburbs API setup
    params = {"suburb": suburb}
    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.get(MICROBURBS_URL, params=params, headers=headers, timeout=15)
        response.raise_for_status()  
        data = response.json()
        return jsonify(data), 200
    except requests.exceptions.HTTPError as e:
        return jsonify({"error": f"HTTP error: {e}", "details": response.text[:400]}), 400
    except Exception as e:
        return jsonify({"error": f"Request failed: {e}"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
