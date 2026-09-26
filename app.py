#!/usr/bin/env python3
"""
SMC VAHAN lookup — Flask API.

Routes:
    GET /rc?vehicle=HR26EV0001            -> VAHAN record as JSON
    GET /rc?vehicle=HR26EV0001&pretty=1   -> same, pretty-printed
    GET /health                           -> {"ok": true}

Run:
    pip install flask requests
    python smc_api.py
    curl "http://127.0.0.1:5001/rc?vehicle=HR26EV0001"
"""

import json
import time
from flask import Flask, request, jsonify, Response
import requests

API_URL = "https://www.smcinsurance.com/central/centralcall/CallReqWithHeader"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/148.0.0.0 Mobile Safari/537.36"
    ),
    "Content-Type": "application/json",
    "origin": "https://www.smcinsurance.com",
    "referer": "https://www.smcinsurance.com/",
    "accept-language": "en-GB,en;q=0.9,hi;q=0.8",
}

app = Flask(__name__)
session = requests.Session()
session.headers.update(HEADERS)


def fetch_vahan(vehicle_no: str, timeout: int = 20) -> dict:
    vehicle_no = vehicle_no.strip().upper().replace(" ", "").replace("-", "")
    if not vehicle_no:
        raise ValueError("empty vehicle number")

    payload = {
        "URL": "GetVaahanDetailsByVehicleNo",
        "Props": [vehicle_no],
        "Token": "",
    }
    r = session.post(API_URL, data=json.dumps(payload), timeout=timeout)
    r.raise_for_status()
    body = r.json()
    if isinstance(body, str):
        try:
            body = json.loads(body)
        except json.JSONDecodeError:
            pass
    return {
        "vehicle": vehicle_no,
        "fetched_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "data": body,
    }


@app.get("/health")
def health():
    return jsonify(ok=True, time=time.time())


@app.get("/rc")
def rc():
    vehicle = request.args.get("vehicle", "").strip().upper()
    if not vehicle:
        return jsonify(error="vehicle parameter required"), 400

    pretty = request.args.get("pretty") in ("1", "true", "yes")

    try:
        result = fetch_vahan(vehicle)
    except requests.HTTPError as e:
        return jsonify(
            error="upstream_http",
            status=e.response.status_code if e.response else None,
        ), 502
    except requests.RequestException as e:
        return jsonify(error="network", detail=str(e)), 502
    except ValueError as e:
        return jsonify(error="bad_request", detail=str(e)), 400
    except Exception as e:
        return jsonify(error="internal", detail=str(e)), 500

    if pretty:
        return Response(
            json.dumps(result, indent=4, ensure_ascii=False),
            mimetype="application/json",
        )
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)