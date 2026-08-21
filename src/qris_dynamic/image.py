from __future__ import annotations

from pathlib import Path

from .core import normalize_qris_payload, repair_tlv_lengths, validate_qris_payload


def decode_qris_image(path: str | Path, *, repair: bool = True) -> str:
    image = _load_image(path)
    payload = _decode_with_pyzbar(image) or _decode_with_opencv(image)
    if not payload:
        raise ValueError("QR code tidak terdeteksi")
    payload = normalize_qris_payload(payload)
    if repair:
        payload = repair_tlv_lengths(payload)
    return validate_qris_payload(payload)


def _load_image(path: str | Path):
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("Install qris-dynamic[image] untuk membaca gambar QRIS") from exc

    image = cv2.imread(str(path))
    if image is None:
        raise ValueError("File gambar tidak bisa dibaca")
    return image


def _decode_with_opencv(image) -> str:
    try:
        import cv2
        import numpy as np
    except ImportError:
        return ""

    detector = cv2.QRCodeDetector()
    candidates = [image]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    candidates.append(gray)

    for scale in (1.5, 2.0, 3.0, 4.0):
        resized = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        candidates.append(resized)
        candidates.append(cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY))

    for source in [gray] + [c for c in candidates if len(c.shape) == 2]:
        blurred = cv2.GaussianBlur(source, (3, 3), 0)
        _, otsu = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        adaptive = cv2.adaptiveThreshold(
            source, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 2
        )
        kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
        sharpened = cv2.filter2D(source, -1, kernel)
        candidates.extend([otsu, adaptive, sharpened])

    for candidate in candidates:
        payload, _, _ = detector.detectAndDecode(candidate)
        if payload:
            return payload
    return ""


def _decode_with_pyzbar(image) -> str:
    try:
        import cv2
        from pyzbar.pyzbar import decode
    except Exception:
        return ""

    candidates = [image, cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)]
    for scale in (1.5, 2.0, 3.0):
        resized = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        candidates.append(resized)
        candidates.append(cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY))

    for candidate in candidates:
        for item in decode(candidate):
            if item.data:
                return item.data.decode("utf-8", errors="ignore")
    return ""
