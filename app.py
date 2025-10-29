import os, json, re
from statistics import median
from flask import Flask, request, jsonify, render_template
import requests


API_BEARER = os.getenv("API_BEARER", "test")  
UPSTREAM = "https://www.microburbs.com.au/report_generator/api/suburb/properties"

app = Flask(__name__)

def safe_json_loads(txt: str):
    """Parse slightly dirty JSON."""
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        pass
    cleaned = re.sub(r',\s*([}\]])', r'\1', txt)
    try:
        return json.loads(cleaned, strict=False)
    except json.JSONDecodeError:
        cleaned2 = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', cleaned)
        return json.loads(cleaned2, strict=False)

def fetch_properties(suburb: str):
    """Fetch property data from Microburbs API or fallback to demo data."""
    headers = {
        "Authorization": f"Bearer {API_BEARER}",
        "Accept": "application/json",
        "User-Agent": "curl/8.0",
        "Referer": "https://www.microburbs.com.au/",
    }
    params = {"suburb": suburb}
    try:
        r = requests.get(UPSTREAM, params=params, headers=headers, timeout=20)
        if r.status_code == 401:
            raise RuntimeError("Unauthorized (invalid API token)")
        r.raise_for_status()
        return safe_json_loads(r.text)
    except Exception as e:
        demo = {
            "results": [
                {
                    "area_name": f"Demo St, {suburb}",
                    "address": {"street": "Demo St", "sal": suburb, "state": ""},
                    "attributes": {
                        "bedrooms": 3,
                        "bathrooms": 2,
                        "building_size": "—",
                        "description": f"Demo property for {suburb}. ({e})"
                    }
                },
                {
                    "area_name": f"Sample Ave, {suburb}",
                    "address": {"street": "Sample Ave", "sal": suburb, "state": ""},
                    "attributes": {
                        "bedrooms": 4,
                        "bathrooms": 3,
                        "building_size": "—",
                        "description": "Fallback data used when API is unreachable."
                    }
                }
            ]
        }
        return demo

def normalise(data):
    """Extract safe property info from raw JSON."""
    root = data if isinstance(data, dict) else {}
    items = root.get("results", [])
    props = []
    for x in items:
        addr = x.get("address", {}) if isinstance(x, dict) else {}
        at = x.get("attributes", {}) if isinstance(x, dict) else {}
        address_line = ", ".join([v for v in [addr.get("street"), addr.get("sal"), addr.get("state")] if v])
        props.append({
            "address": address_line or x.get("area_name") or "—",
            "bedrooms": at.get("bedrooms"),
            "bathrooms": at.get("bathrooms"),
            "description": (at.get("description") or "")
        })
    return props

def summarize(props):
    beds = [p["bedrooms"] for p in props if isinstance(p.get("bedrooms"), (int, float))]
    baths = [p["bathrooms"] for p in props if isinstance(p.get("bathrooms"), (int, float))]
    return {
        "total_listings": len(props),
        "median_bedrooms": (median(beds) if beds else None),
        "median_bathrooms": (median(baths) if baths else None),
    }

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/properties")
def api_properties():
    suburb = request.args.get("suburb", "Belmont North NSW")
    data = fetch_properties(suburb)
    props = normalise(data)
    summary = summarize(props)
    return jsonify({"summary": summary, "properties": props})

@app.route("/health")
def health():
    return "OK", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
