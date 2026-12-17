import json
import os
import socket
import threading
import time
import urllib.request

from flask import Flask, jsonify, render_template

app = Flask(__name__)

STARTED_AT = time.time()
APP_VERSION = os.environ.get("APP_VERSION", "v1")
GIT_SHA = os.environ.get("GIT_SHA", "local")


def read_difficulty():
    """DIFFICULTY comes from the task definition (environment variable).
    1.0 = normal, 1.5 = 50% faster. Bad values fall back to 1.0."""
    try:
        speed = float(os.environ.get("DIFFICULTY", "1.0"))
        return min(max(speed, 0.5), 3.0)
    except ValueError:
        return 1.0


DIFFICULTY = read_difficulty()

_lock = threading.Lock()
_requests_served = 0


def read_task_metadata():
    """Ask ECS who we are. Every Fargate task gets this URL in an env var.
    On your Mac the env var doesn't exist, so we fall back to local values."""
    url = os.environ.get("ECS_CONTAINER_METADATA_URI_V4")
    if not url:
        return {"task_id": socket.gethostname()[:12], "az": "local (not on AWS)"}
    try:
        with urllib.request.urlopen(url + "/task", timeout=2) as resp:
            data = json.load(resp)
        task_id = data.get("TaskARN", "").split("/")[-1][:12] or socket.gethostname()[:12]
        return {"task_id": task_id, "az": data.get("AvailabilityZone", "unknown")}
    except Exception:
        return {"task_id": socket.gethostname()[:12], "az": "unknown"}


METADATA = read_task_metadata()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/info")
def info():
    global _requests_served
    with _lock:
        _requests_served += 1
        served = _requests_served
    return jsonify(
        task_id=METADATA["task_id"],
        az=METADATA["az"],
        version=APP_VERSION,
        git_sha=GIT_SHA[:7],
        difficulty=DIFFICULTY,
        uptime_seconds=int(time.time() - STARTED_AT),
        requests_served=served,
    )


@app.route("/health")
def health():
    return jsonify(status="broken"), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
