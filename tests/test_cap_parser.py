import pytest

from climatepulse.sources.cap import CapError, parse_cap, parse_rss
from conftest import DATA

SPEC = DATA / "cap_spec"


def load(n):
    return (SPEC / n).read_text()


def test_spec_example_advisory():
    a = parse_cap(load("homeland_advisory.xml"))
    assert (a.identifier, a.status, a.msg_type, a.scope) == ("EXAMPLE-ADVISORY-0001", "Actual", "Alert", "Public")
    assert a.codes == ["EXAMPLE-LEVELS-V1"] and a.source == "Example Security Office"
    i = a.primary_info()
    assert i.urgency == "Unknown" and i.parameters == [("ExampleAdvisoryColor", "YELLOW")]
    assert i.areas[0].desc == "Entire territory" and not i.areas[0].polygons
    assert a.sent.isoformat() == "2026-03-02T14:30:00+00:00"


def test_spec_example_thunderstorm_geometry_and_codes():
    a = parse_cap(load("severe_thunderstorm.xml"))
    i = a.primary_info()
    assert i.response_types == ["Shelter"] and i.severity == "Severe" and i.event_codes == [("SAME", "SVR")]
    area = i.areas[0]
    assert len(area.polygons[0]) == 5 and area.polygons[0][0] == area.polygons[0][-1]
    assert area.circles == [(38.5, -119.9, 12.5)] and area.geocodes == [("FIPS6", "006109")]
    assert (area.altitude, area.ceiling) == (1000.0, 3000.0)
    assert i.effective < i.expires and i.web.startswith("https://")


def test_spec_example_update_references_and_two_languages():
    a = parse_cap(load("earthquake_update.xml"))
    assert a.msg_type == "Update" and a.references == [("seismic@example.invalid", "EXAMPLE-QUAKE-0007", "2026-06-10T04:05:00+03:00")]
    assert a.incidents == "quake-example-2026-06"
    assert [i.language for i in a.infos] == ["en-US", "sw"]
    assert a.primary_info().language == "en-US"
    assert a.infos[0].resources[0].size == 20344 and a.infos[0].resources[0].mime_type == "image/png"


def test_spec_example_multi_category_multi_area_resources_and_lenient_z():
    a = parse_cap(load("amber_multi_area.xml"))
    i = a.primary_info()
    assert i.categories == ["Rescue", "Safety"] and len(i.areas) == 2 and len(i.resources) == 2
    assert i.areas[1].geocodes == [("ExampleCode", "B-12")]
    assert any("'Z'" in n for n in a.lenient_notes)


def sub(xml, a, b):
    assert a in xml
    return xml.replace(a, b)


@pytest.mark.parametrize("old,new,code", [
    ("<status>Actual</status>", "<status>Bogus</status>", "bad_enum"),
    ("<severity>Severe</severity>", "<severity>Huge</severity>", "bad_enum"),
    ("<identifier>EXAMPLE-STORM-0042</identifier>", "", "missing_field"),
    ("<sent>2026-05-03T16:49:00-07:00</sent>", "<sent>2026-05-03 16:49</sent>", "bad_datetime"),
    ("<sent>2026-05-03T16:49:00-07:00</sent>", "<sent>2026-05-03T16:49:00</sent>", "bad_datetime"),
    ("38.47,-120.14 38.34,-119.95 38.52,-119.74 38.62,-119.89 38.47,-120.14", "38.47,-120.14 38.34,-119.95 38.52,-119.74", "bad_polygon"),
    ("38.47,-120.14 38.34,-119.95 38.52,-119.74 38.62,-119.89 38.47,-120.14", "98.47,-120.14 38.34,-119.95 38.52,-119.74 38.62,-119.89 98.47,-120.14", "bad_polygon"),
    ("<circle>38.50,-119.90 12.5</circle>", "<circle>nonsense</circle>", "bad_circle"),
    ("<scope>Public</scope>", "<scope>Restricted</scope>", "missing_field"),
    ("urn:oasis:names:tc:emergency:cap:1.2", "urn:oasis:names:tc:emergency:cap:1.1", "cap_version_unsupported"),
    ("<category>Met</category>", "", "missing_field"),
])
def test_invalid_variants_rejected(old, new, code):
    with pytest.raises(CapError) as e:
        parse_cap(sub(load("severe_thunderstorm.xml"), old, new))
    assert e.value.code == code


def test_malformed_and_wrong_root():
    with pytest.raises(CapError) as e:
        parse_cap("<alert")
    assert e.value.code == "xml_invalid"
    with pytest.raises(CapError) as e:
        parse_cap("<rss/>")
    assert e.value.code == "not_cap"


def test_update_requires_references():
    x = load("earthquake_update.xml").replace("<references>seismic@example.invalid,EXAMPLE-QUAKE-0007,2026-06-10T04:05:00+03:00</references>", "")
    with pytest.raises(CapError):
        parse_cap(x)


def test_xml_entity_attacks_blocked():
    bomb = '<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x "aaaa"><!ENTITY y "&x;&x;&x;&x;">]><alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">&y;</alert>'
    with pytest.raises(CapError) as e:
        parse_cap(bomb)
    assert e.value.code == "xml_invalid"
    xxe = '<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">&x;</alert>'
    with pytest.raises(CapError):
        parse_cap(xxe)


def test_rss_feed():
    xml = """<rss version="2.0"><channel><title>Latest alerts</title><link>https://example.invalid/</link><description>d</description>
    <copyright>public domain</copyright><item><title>A</title><link>https://example.invalid/a.xml</link><guid>1</guid><pubDate>Sat, 24 Oct 2026 10:00:00 +0300</pubDate></item></channel></rss>"""
    meta, items = parse_rss(xml)
    assert meta["copyright"] == "public domain" and items[0].link.endswith("a.xml") and items[0].published.hour == 7
    with pytest.raises(CapError):
        parse_rss("<feed/>")
