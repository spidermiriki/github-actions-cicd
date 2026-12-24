"""Petite application web servie par le pipeline CI/CD.

Elle affiche des informations sur le conteneur qui la fait tourner (nom d'hôte,
adresse IP, version de l'image) : cela permet de vérifier d'un coup d'oeil quelle
image, construite par quel commit, est en train de tourner.
"""

import os
import platform
import socket
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template

app = Flask(__name__)

# Injectées au moment du build par GitHub Actions (voir Dockerfile et workflow).
APP_VERSION = os.environ.get("APP_VERSION", "dev")
GIT_COMMIT = os.environ.get("GIT_COMMIT", "local")
BUILD_DATE = os.environ.get("BUILD_DATE", "inconnue")

STARTED_AT = datetime.now(timezone.utc)


def container_info() -> dict:
    hostname = socket.gethostname()
    try:
        ip = socket.gethostbyname(hostname)
    except socket.gaierror:
        ip = "inconnue"
    uptime = int((datetime.now(timezone.utc) - STARTED_AT).total_seconds())
    return {
        "app": "heh-cicd-app",
        "version": APP_VERSION,
        "commit": GIT_COMMIT,
        "build_date": BUILD_DATE,
        "hostname": hostname,
        "ip": ip,
        "python": platform.python_version(),
        "uptime_seconds": uptime,
    }


@app.get("/")
def index():
    return render_template("index.html", info=container_info())


@app.get("/api/info")
def api_info():
    return jsonify(container_info())


@app.get("/health")
def health():
    return jsonify(status="ok")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
