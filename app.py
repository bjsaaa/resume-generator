# -*- coding: utf-8 -*-
import io
import json
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file

from resume_gen import ResumeBuilder, extract_keywords, get_templates

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024

PROFILE_PATH = Path(__file__).parent / "profile.json"


def load_profile():
    if PROFILE_PATH.exists():
        return json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    return {}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/templates", methods=["GET"])
def api_templates():
    return jsonify({"templates": get_templates(), "default": "classic"})


@app.route("/api/profile", methods=["GET"])
def api_profile():
    return jsonify(load_profile())


@app.route("/api/profile", methods=["POST"])
def api_save_profile():
    data = request.get_json(silent=True) or {}
    PROFILE_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return jsonify({"ok": True})


@app.route("/api/keywords", methods=["POST"])
def api_keywords():
    data = request.get_json(silent=True) or {}
    kws = extract_keywords(data.get("jd", ""))
    return jsonify({"keywords": sorted(kws)})


@app.route("/api/preview", methods=["POST"])
def api_preview():
    data = request.get_json(silent=True) or {}
    jd_text = data.get("jd", "")
    profile = data.get("profile") or load_profile()
    template = data.get("template", "classic")

    if not profile.get("basic", {}).get("name"):
        return jsonify({"error": "请先填写姓名"}), 400

    buf = io.BytesIO()
    ResumeBuilder(profile, jd_text, template=template).build(buf)
    buf.seek(0)
    return send_file(buf, mimetype="application/pdf")


@app.route("/api/generate", methods=["POST"])
def api_generate():
    data = request.get_json(silent=True) or {}
    jd_text = data.get("jd", "")
    profile = data.get("profile") or load_profile()
    template = data.get("template", "classic")

    if not profile.get("basic", {}).get("name"):
        return jsonify({"error": "请先填写姓名"}), 400

    buf = io.BytesIO()
    ResumeBuilder(profile, jd_text, template=template).build(buf)
    buf.seek(0)

    filename = f"{profile['basic']['name']}-简历.pdf"
    return send_file(
        buf, mimetype="application/pdf",
        as_attachment=True, download_name=filename,
    )


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)