from flask import Flask, request, jsonify
from Einstein import cycle

app = Flask(__name__)

@app.route("/health", methods=["GET"])
def health():
    """Return the service health status.

    Returns:
        tuple[Response, int]: A JSON health object and HTTP status 200.
    """
    return jsonify({"status": "healthy"}), 200

@app.route("/cycle", methods=["POST"])
def run_cycle():
    """Execute one Cold-Fold cycle from a JSON request.

    Returns:
        Response: The JSON acknowledgement returned by
            :func:`Einstein.cycle`.
    """
    return jsonify(cycle(request.json))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
