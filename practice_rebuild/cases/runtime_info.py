import subprocess
import sys

from flask import Flask, jsonify, request


app = Flask(__name__)


@app.get("/runtime")
def runtime_info():
    operation = request.args.get("operation", "")
    if operation != "version":
        return jsonify({"error": "unsupported operation"}), 400

    result = subprocess.run(
        [sys.executable, "--version"],
        shell=False,
        capture_output=True,
        text=True,
        timeout=3,
        check=True,
    )
    return jsonify({"version": result.stdout.strip()})
