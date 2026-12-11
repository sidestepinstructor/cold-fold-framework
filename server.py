import redis
from flask import Flask, jsonify, request

import Einstein

app = Flask(__name__)


@app.route("/health", methods=["GET"])
def health():
    """Liveness: the process is up. Does not touch Redis (see /ready)."""
    return jsonify({"status": "healthy"}), 200


@app.route("/ready", methods=["GET"])
def ready():
    """Readiness: Redis answers, so /cycle can succeed."""
    if Einstein.redis_ready():
        return jsonify({"status": "ready", "redis": "ok"}), 200
    return jsonify({"status": "not ready", "redis": "unreachable"}), 503


@app.route("/cycle", methods=["POST"])
def run_cycle():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"status": "error", "error": "body must be a JSON object"}), 400
    try:
        return jsonify(Einstein.cycle(payload))
    except redis.exceptions.RedisError:
        return jsonify({"status": "error", "error": "redis unavailable"}), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
