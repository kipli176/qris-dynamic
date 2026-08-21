# qris-dynamic

Library Python untuk membuat QRIS Dinamis dari QRIS Statis berbasis payload EMVCo.

Python library to generate dynamic QRIS payloads from static QRIS EMVCo payloads.

## Fitur

- Parse payload TLV QRIS EMVCo.
- Validasi payload QRIS statis.
- Konversi QRIS statis menjadi QRIS dinamis dengan nominal transaksi.
- Tambah tag nominal `54`, ubah point of initiation `01` menjadi dinamis `12`, dan hitung ulang CRC16/CCITT-FALSE.
- Repair sederhana untuk length TLV yang meleset karena hasil decode QR kurang sempurna.
- Opsional decode payload QRIS dari gambar memakai OpenCV dan pyzbar.
- Opsional generate gambar QR PNG dari payload.

## Features

- Parse EMVCo QRIS TLV payloads.
- Validate static QRIS payloads.
- Convert static QRIS into dynamic QRIS with transaction amount.
- Insert amount tag `54`, switch point of initiation tag `01` to dynamic `12`, and recalculate CRC16/CCITT-FALSE.
- Repair simple TLV length mismatches caused by imperfect QR decoders.
- Optional QRIS payload decoding from image files using OpenCV and pyzbar.
- Optional QR PNG generation from payload strings.

## Instalasi Lokal

```bash
pip install -e .
```

Dengan fitur upload gambar, generate QR PNG, demo Flask, dan tools dev:

```bash
pip install -e ".[flask-demo,dev]"
```

## Contoh Penggunaan

```python
from qris_dynamic import static_to_dynamic_qris, get_merchant_name

static_payload = "000201010211..."
dynamic_payload = static_to_dynamic_qris(static_payload, 12500)

print(get_merchant_name(static_payload))
print(dynamic_payload)
```

## Decode Gambar QRIS

```python
from qris_dynamic.image import decode_qris_image

payload = decode_qris_image("qris-statis.png")
print(payload)
```

Install extra image terlebih dahulu:

```bash
pip install "qris-dynamic[image]"
```

## Generate PNG QR

```python
from qris_dynamic import static_to_dynamic_qris
from qris_dynamic.qr import make_qr_png

payload = static_to_dynamic_qris("000201010211...", 12500)
png_bytes = make_qr_png(payload)

with open("qris-dinamis.png", "wb") as f:
    f.write(png_bytes)
```

## Demo Flask Upload QRIS

```bash
pip install -e ".[flask-demo]"
python examples/flask_upload_demo.py
```

Buka:

```text
http://localhost:5050
```

Demo ini menyediakan:

- Upload gambar QRIS statis.
- Paste payload QRIS manual.
- Input nominal.
- Generate QRIS dinamis.
- Tampilkan QR code dinamis.

## Build Untuk PyPI

```bash
python -m build
python -m twine check dist/*
```

Upload ke TestPyPI:

```bash
python -m twine upload --repository testpypi dist/*
```

Upload ke PyPI:

```bash
python -m twine upload dist/*
```

## Catatan Produksi

Library ini membuat payload QRIS dinamis dari payload QRIS statis. Untuk penggunaan produksi, tetap validasikan compliance QRIS, aturan merchant/payment provider, dan proses settlement pembayaran.

This library generates payload data only. For production use, validate QRIS compliance, merchant/payment provider rules, and payment settlement behavior.
