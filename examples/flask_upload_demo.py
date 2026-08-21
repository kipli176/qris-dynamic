from __future__ import annotations

import io
import tempfile

from flask import Flask, render_template_string, request, send_file, session
from qris_dynamic import get_merchant_name, static_to_dynamic_qris
from qris_dynamic.core import repair_tlv_lengths, validate_qris_payload
from qris_dynamic.qr import make_qr_png


app = Flask(__name__)
app.secret_key = "change-this-secret"


HTML = """
<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>QRIS Dynamic Demo</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 760px; margin: 32px auto; padding: 0 16px; color: #172033; }
    form, .box { border: 1px solid #d8dee9; border-radius: 8px; padding: 16px; margin: 16px 0; }
    input, button, textarea { font: inherit; padding: 10px; }
    input[type="number"], textarea { width: 100%; box-sizing: border-box; }
    button { cursor: pointer; background: #2563eb; color: white; border: 0; border-radius: 6px; }
    .error { color: #b91c1c; }
    .ok { color: #047857; }
    img { max-width: 280px; border: 1px solid #d8dee9; padding: 12px; border-radius: 8px; }
  </style>
</head>
<body>
  <h1>Generator QRIS Dinamis</h1>
  {% if error %}<p class="error">{{ error }}</p>{% endif %}
  {% if message %}<p class="ok">{{ message }}</p>{% endif %}

  <form method="post" action="/upload" enctype="multipart/form-data">
    <h2>1. Upload QRIS Statis</h2>
    <input type="file" name="qris_image" accept="image/*" required>
    <button type="submit">Upload & Baca QRIS</button>
  </form>

  <form method="post" action="/manual">
    <h2>Atau Paste Payload QRIS</h2>
    <textarea name="payload" rows="4" placeholder="000201010211..."></textarea>
    <button type="submit">Pakai Payload Ini</button>
  </form>

  {% if static_payload %}
    <div class="box">
      <strong>QRIS statis:</strong> {{ merchant }}
      <textarea rows="4" readonly>{{ static_payload }}</textarea>
    </div>
    <form method="post" action="/generate">
      <h2>2. Input Nominal</h2>
      <input type="number" name="amount" min="1" step="1" placeholder="Contoh: 12500" required>
      <button type="submit">Generate QRIS Dinamis</button>
    </form>
  {% endif %}

  {% if dynamic_payload %}
    <div class="box">
      <h2>QRIS Dinamis</h2>
      <p>Nominal: Rp {{ amount }}</p>
      <img src="/qr.png" alt="QRIS Dinamis">
      <textarea rows="5" readonly>{{ dynamic_payload }}</textarea>
    </div>
  {% endif %}
</body>
</html>
"""


@app.get("/")
def index(error: str = "", message: str = ""):
    static_payload = session.get("static_payload", "")
    return render_template_string(
        HTML,
        static_payload=static_payload,
        dynamic_payload=session.get("dynamic_payload", ""),
        amount=session.get("amount", ""),
        merchant=get_merchant_name(static_payload) if static_payload else "",
        error=error,
        message=message,
    )


@app.post("/upload")
def upload():
    try:
        from qris_dynamic.image import decode_qris_image

        image = request.files.get("qris_image")
        if not image:
            raise ValueError("File QRIS wajib dipilih")
        suffix = "." + image.filename.rsplit(".", 1)[-1].lower() if image.filename and "." in image.filename else ".png"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
            image.save(tmp.name)
            payload = decode_qris_image(tmp.name)
        session["static_payload"] = payload
        session.pop("dynamic_payload", None)
        session.pop("amount", None)
        return index(message="QRIS statis berhasil dibaca.")
    except Exception as exc:
        return index(error=str(exc))


@app.post("/manual")
def manual_payload():
    try:
        payload = repair_tlv_lengths(request.form.get("payload", ""))
        validate_qris_payload(payload)
        session["static_payload"] = payload
        session.pop("dynamic_payload", None)
        session.pop("amount", None)
        return index(message="Payload QRIS berhasil dipakai.")
    except Exception as exc:
        return index(error=str(exc))


@app.post("/generate")
def generate():
    try:
        static_payload = session.get("static_payload")
        if not static_payload:
            raise ValueError("Upload atau paste QRIS statis dulu")
        amount = request.form.get("amount")
        dynamic_payload = static_to_dynamic_qris(static_payload, amount)
        session["amount"] = str(int(float(amount)))
        session["dynamic_payload"] = dynamic_payload
        return index(message="QRIS dinamis berhasil dibuat.")
    except Exception as exc:
        return index(error=str(exc))


@app.get("/qr.png")
def qr_png():
    payload = session.get("dynamic_payload")
    if not payload:
        return "QRIS dinamis belum dibuat", 404
    return send_file(io.BytesIO(make_qr_png(payload)), mimetype="image/png")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050, debug=False)
