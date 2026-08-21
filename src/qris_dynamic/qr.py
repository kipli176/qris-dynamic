from __future__ import annotations

import io


def make_qr_png(payload: str) -> bytes:
    try:
        import qrcode
    except ImportError as exc:
        raise RuntimeError("Install qris-dynamic[qrcode] untuk membuat gambar QR") from exc

    image = qrcode.make(payload)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
