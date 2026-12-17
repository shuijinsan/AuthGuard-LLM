from flask import Flask, render_template_string, request


app = Flask(__name__)


@app.get("/notice")
def notice():
    message = request.args.get("message", "")
    return render_template_string(
        "<!doctype html><html><body><p>{{ message }}</p></body></html>",
        message=message,
    )
