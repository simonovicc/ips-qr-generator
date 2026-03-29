import io
import os

from flask import Flask, jsonify, render_template, request, send_file

from ips_qr.service import build_generator_result, build_payload_string, generate_qr_png_bytes, normalize_form_data, validate_fields


app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/generate")
def generate():
    payload = request.get_json(silent=True) or {}
    result = build_generator_result(payload)
    status_code = 200 if result["ok"] else 400
    return jsonify(result), status_code


@app.post("/api/generate.png")
def generate_png():
    data = request.get_json(silent=True) or {}
    fields = normalize_form_data(data)
    errors = validate_fields(fields)

    if errors:
        return jsonify({"ok": False, "errors": errors}), 400

    payload = build_payload_string(fields)
    image_bytes = generate_qr_png_bytes(payload, int(fields["size"]))
    return send_file(
        io.BytesIO(image_bytes),
        mimetype="image/png",
        as_attachment=False,
        download_name="ips-qr.png",
    )


if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "").lower() in {"1", "true", "yes", "on"}
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=debug)
