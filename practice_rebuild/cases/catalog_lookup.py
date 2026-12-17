from contextlib import closing
import sqlite3

from flask import Flask, jsonify, request


app = Flask(__name__)


@app.get("/catalog")
def lookup_item():
    item_code = request.args.get("code", "")

    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE catalog (code TEXT PRIMARY KEY, title TEXT)")
        db.execute(
            "INSERT INTO catalog (code, title) VALUES (?, ?)",
            ("A01", "网络安全基础"),
        )
        row = db.execute(
            "SELECT title FROM catalog WHERE code = ?",
            (item_code,),
        ).fetchone()

    if row is None:
        return jsonify({"found": False}), 404
    return jsonify({"found": True, "title": row[0]})
