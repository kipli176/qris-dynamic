from __future__ import annotations

from dataclasses import dataclass
import re


ROOT_TAGS = {
    "00", "01", "26", "27", "28", "29", "30", "31", "51", "52", "53", "54",
    "55", "56", "57", "58", "59", "60", "61", "62", "63",
}


@dataclass(frozen=True)
class TlvItem:
    tag: str
    value: str


def normalize_qris_payload(raw: str) -> str:
    payload = re.sub(r"[\r\n\t]+", "", str(raw or "")).strip()
    idx = payload.find("000201")
    if idx > 0:
        payload = payload[idx:]
    last_crc = payload.rfind("6304")
    if last_crc >= 0 and len(payload) >= last_crc + 8:
        payload = payload[: last_crc + 8]
    return payload


def parse_tlv(payload: str) -> list[TlvItem]:
    raw = normalize_qris_payload(payload)
    if not raw:
        raise ValueError("QRIS payload kosong")
    if len(raw) < 8:
        raise ValueError("QRIS payload terlalu pendek")

    items: list[TlvItem] = []
    i = 0
    while i < len(raw):
        if i + 4 > len(raw):
            raise ValueError("QRIS payload TLV tidak valid")
        tag = raw[i : i + 2]
        length_text = raw[i + 2 : i + 4]
        if not length_text.isdigit():
            near = raw[max(0, i - 12) : min(len(raw), i + 24)]
            raise ValueError(
                f"QRIS payload TLV length tidak valid di posisi {i}, tag {tag}, "
                f"length terbaca '{length_text}'. Potongan: {near}"
            )
        length = int(length_text)
        start = i + 4
        end = start + length
        if end > len(raw):
            raise ValueError("QRIS payload TLV length melebihi data")
        items.append(TlvItem(tag=tag, value=raw[start:end]))
        i = end
    return items


def validate_qris_payload(payload: str) -> str:
    normalized = normalize_qris_payload(payload)
    if not normalized.startswith("000201"):
        raise ValueError("Payload QRIS harus diawali 000201")
    parse_tlv(normalized)
    return normalized


def repair_tlv_lengths(payload: str) -> str:
    raw = normalize_qris_payload(payload)
    out = ""
    i = 0

    while i < len(raw):
        if i + 4 > len(raw):
            return raw

        tag = raw[i : i + 2]
        length_text = raw[i + 2 : i + 4]
        if tag not in ROOT_TAGS or not length_text.isdigit():
            return raw

        length = int(length_text)
        start = i + 4
        end = start + length
        if tag == "63":
            return out + raw[i:]

        next_ok = (
            end == len(raw)
            or (
                end + 4 <= len(raw)
                and raw[end : end + 2] in ROOT_TAGS
                and raw[end + 2 : end + 4].isdigit()
            )
        )

        if not next_ok:
            candidates = []
            for delta in range(-10, 11):
                candidate = end + delta
                if candidate < start or candidate + 4 > len(raw):
                    continue
                if raw[candidate : candidate + 2] in ROOT_TAGS and raw[candidate + 2 : candidate + 4].isdigit():
                    candidates.append(candidate)
            repaired_end = min(candidates, key=lambda x: abs(x - end)) if candidates else None
            if repaired_end is None:
                return raw
            end = repaired_end
            length = end - start

        value = raw[start:end]
        out += f"{tag}{length:02d}{value}"
        i = end

    return out


def build_tlv(items: list[TlvItem] | list[dict[str, str]]) -> str:
    out = ""
    for item in items:
        if isinstance(item, TlvItem):
            tag = item.tag
            value = item.value
        else:
            tag = str(item["tag"])
            value = str(item.get("value", ""))
        if not re.match(r"^\d{2}$", tag):
            raise ValueError("Tag TLV tidak valid")
        if len(value) > 99:
            raise ValueError("TLV length > 99 tidak didukung")
        out += f"{tag}{len(value):02d}{value}"
    return out


def crc16_ccitt_false(text: str) -> int:
    crc = 0xFFFF
    for ch in str(text or ""):
        crc ^= (ord(ch) & 0xFF) << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc & 0xFFFF


def static_to_dynamic_qris(static_payload: str, amount: int | float | str, *, repair: bool = True) -> str:
    numeric_amount = int(float(amount or 0))
    if numeric_amount <= 0:
        raise ValueError("Nominal harus lebih besar dari 0")

    payload = normalize_qris_payload(static_payload)
    if repair:
        payload = repair_tlv_lengths(payload)
    validate_qris_payload(payload)

    source = parse_tlv(payload)
    managed_tags = {"54", "55", "56", "57", "63"}
    result: list[TlvItem] = []
    amount_inserted = False

    for item in source:
        if item.tag in managed_tags:
            continue
        if item.tag == "01":
            result.append(TlvItem(tag="01", value="12"))
            continue
        if item.tag == "58" and not amount_inserted:
            result.append(TlvItem(tag="54", value=str(numeric_amount)))
            amount_inserted = True
        result.append(item)

    if not amount_inserted:
        result.append(TlvItem(tag="54", value=str(numeric_amount)))

    body = build_tlv(result)
    partial = body + "6304"
    crc = f"{crc16_ccitt_false(partial):04X}"
    return partial + crc


def get_merchant_name(payload: str, default: str = "MERCHANT") -> str:
    try:
        for item in parse_tlv(repair_tlv_lengths(payload)):
            if item.tag == "59":
                return item.value
    except Exception:
        pass
    return default
