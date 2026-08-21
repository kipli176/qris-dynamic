from qris_dynamic import get_merchant_name, parse_tlv, repair_tlv_lengths, static_to_dynamic_qris


STATIC_PAYLOAD = (
    "00020101021126570011ID.DANA.WWW011893600915346519740402094651974040303UMI"
    "51440014ID.CO.QRIS.WWW0215ID10232708012520303UMI5204549953033605802ID"
    "5907ALIJAYA6014Kab. Indramayu6105452576304E962"
)


def test_parse_static_payload():
    tags = [item.tag for item in parse_tlv(STATIC_PAYLOAD)]
    assert tags == ["00", "01", "26", "51", "52", "53", "58", "59", "60", "61", "63"]


def test_static_to_dynamic_adds_amount_and_crc():
    dynamic = static_to_dynamic_qris(STATIC_PAYLOAD, 12500)
    items = parse_tlv(dynamic)
    values = {item.tag: item.value for item in items}

    assert values["01"] == "12"
    assert values["54"] == "12500"
    assert items[-1].tag == "63"
    assert len(items[-1].value) == 4


def test_get_merchant_name():
    assert get_merchant_name(STATIC_PAYLOAD) == "ALIJAYA"


def test_repair_root_tlv_length_mismatch():
    broken = "0002010102115909KipliNet6015KabupatenBrebe61055226304ABCD"
    repaired = repair_tlv_lengths(broken)
    assert "5908KipliNet" in repaired
    assert "6014KabupatenBrebe" in repaired
