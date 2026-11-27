import io
import re

import pytest
from PIL import Image
from sqlalchemy import select

from climatepulse.domain import Role
from climatepulse.models import Alert, Delivery, Observation, Subscription
from conftest import PW, csrf_of, make_user, sign_in


def png(size=(40, 30), exif=False):
    im = Image.new("RGB", size, (200, 30, 30))
    b = io.BytesIO()
    if exif:
        ex = Image.Exif()
        ex[0x010F] = "SecretCameraMaker"
        ex[0x8825] = {1: "N", 2: (1.0, 17.0, 0.0)}
        im.save(b, "JPEG", exif=ex)
    else:
        im.save(b, "PNG")
    return b.getvalue()


def subscribe(client, **over):
    tok = csrf_of(client, "/alerts/new")
    data = {"csrf_token": tok, "county": "kisumu", "sub": "", "hazards": ["rain", "flood"], "min_level": "1", "channels": ["email"],
            "email": "sub@ok.invalid", "consent": "1", **over}
    return client.post("/alerts/new", data=data, follow_redirects=False)


def test_public_pages_render(client):
    for u in ["/map", "/sector/farmer", "/sector/school?county=kisumu", "/sector/business", "/sector/community", "/history", "/prepare", "/sources",
              "/community", "/community/new", "/alerts", "/alerts/new", "/alerts/history", "/start", "/more", "/settings", "/offline", "/login", "/register", "/healthz", "/readyz"]:
        assert client.get(u).status_code == 200, u
    assert client.get("/nope").status_code == 404 and client.get("/sector/bogus").status_code == 404


def test_synthetic_label_and_provenance_fields_on_every_official_card(client):
    html = client.get("/map?county=kisumu&window=168").text
    assert "Synthetic demonstration data" in html
    cards = [c for c in html.split("<article")[1:] if 'data-voice="official"' in c[:300]]
    assert cards
    for c in cards:
        for needle in ("Source</dt>", "Published</dt>", "Valid</dt>", "Coverage</dt>", "Confidence</dt>", "Data class</dt>", "synthetic test data", "View original CAP", "Official warning"):
            assert needle in c, needle


def test_stale_data_gap_and_no_warning_copy(client):
    html = client.get("/map?county=lamu&layer=heat").text
    assert "No active official warning" in html and "does not mean there is no risk" in html


def test_subscription_flow_manage_export_delete(client, seeded):
    r = subscribe(client)
    assert r.status_code == 303 and r.headers["location"].startswith("/alerts/manage/")
    page = client.get(r.headers["location"])
    assert "Sent (sandbox; not confirmed)" in page.text and "ClimatePulse test message" in page.text
    assert seeded.scalar(select(Alert).where(Alert.alert_class == "system_test")) is not None
    exp = client.get(r.headers["location"] + "/export.json").json()
    assert exp["subscription"]["email"] == "sub@ok.invalid" and exp["deliveries"]
    bad = client.post(r.headers["location"] + "/delete", data={"csrf_token": csrf_of(client, r.headers["location"]), "confirm": "nope"})
    assert bad.status_code == 422
    ok = client.post(r.headers["location"] + "/delete", data={"csrf_token": csrf_of(client, r.headers["location"]), "confirm": "DELETE"}, follow_redirects=False)
    assert ok.status_code == 303
    seeded.expire_all()
    assert seeded.scalar(select(Subscription)) is None
    assert client.get(r.headers["location"]).status_code == 404


def test_subscription_validation_inline_errors(client):
    r = subscribe(client, hazards=[], email="bad", consent="")
    assert r.status_code == 422 and "Choose at least one hazard" in r.text and "valid email" in r.text and "aria-invalid" not in "" and 'role="alert"' in r.text


def test_phone_is_encrypted_at_rest(client, seeded):
    subscribe(client, channels=["sms"], phone="+254712345678", email="")
    raw = seeded.connection().exec_driver_sql("select phone from subscriptions").scalar()
    assert raw and "254712345678" not in raw
    assert seeded.scalar(select(Subscription)).phone == "+254712345678"


def test_observation_submit_text_only_is_unverified_and_escaped(client, seeded):
    tok = csrf_of(client, "/community/new")
    xss = "<script>alert(1)</script> flooded road near the bridge"
    r = client.post("/community/new", data={"csrf_token": tok, "place": "kisumu", "kind": "flooded_road", "text": xss}, follow_redirects=True)
    assert r.status_code == 200 and "UNVERIFIED" in r.text and "<script>alert(1)</script>" not in r.text and "&lt;script&gt;" in r.text
    ob = seeded.scalars(select(Observation).order_by(Observation.id.desc())).first()
    assert ob.status == "unverified" and ob.source_class.value == "community_observation"


@pytest.mark.parametrize("text,msg", [("short", "10 and 280"), ("x" * 300, "10 and 280"), ("call me on 0712 345 678 please now", "phone numbers")])
def test_observation_validation(client, text, msg):
    tok = csrf_of(client, "/community/new")
    r = client.post("/community/new", data={"csrf_token": tok, "place": "kisumu", "kind": "flooded_road", "text": text})
    assert r.status_code == 422 and msg in r.text


def test_photo_requires_login_and_is_sanitised(client, seeded, clock, settings):
    tok = csrf_of(client, "/community/new")
    r = client.post("/community/new", data={"csrf_token": tok, "place": "kisumu", "kind": "heavy_rain", "text": "heavy rain right now here"},
                    files={"photo": ("a.png", png(), "image/png")})
    assert r.status_code == 422 and "Sign in to attach" in r.text
    make_user(seeded, "obs@x.invalid", Role.OBSERVER)
    sign_in(client, seeded, "obs@x.invalid", clock)
    tok = csrf_of(client, "/community/new")
    jpg = png(exif=True)
    assert b"SecretCameraMaker" in jpg
    r = client.post("/community/new", data={"csrf_token": tok, "place": "kisumu", "kind": "heavy_rain", "text": "heavy rain right now here"},
                    files={"photo": ("a.jpg", jpg, "image/jpeg")}, follow_redirects=False)
    assert r.status_code == 303
    ob = seeded.scalars(select(Observation).order_by(Observation.id.desc())).first()
    stored = (settings.upload_dir / ob.photo_path).read_bytes()
    assert b"SecretCameraMaker" not in stored and b"Exif" not in stored and not Image.open(io.BytesIO(stored)).getexif()
    assert client.get(f"/media/obs/{ob.id}").status_code == 404  # unreviewed photos are not public


@pytest.mark.parametrize("name,data,ctype", [
    ("evil.php", b"<?php system($_GET[0]); ?>", "image/jpeg"),
    ("a.png", b"\x89PNG\r\n\x1a\nnot really a png", "image/png"),
    ("a.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>', "image/svg+xml"),
    ("a.gif", b"GIF89a\x01\x00\x01\x00", "image/gif"),
    ("empty.jpg", b"", "image/jpeg"),
])
def test_upload_abuse_rejected(client, seeded, clock, name, data, ctype):
    make_user(seeded, "obs@x.invalid", Role.OBSERVER)
    sign_in(client, seeded, "obs@x.invalid", clock)
    tok = csrf_of(client, "/community/new")
    r = client.post("/community/new", data={"csrf_token": tok, "place": "kisumu", "kind": "heavy_rain", "text": "heavy rain right now here"}, files={"photo": (name, data, ctype)})
    assert r.status_code == 422 and ("photo" in r.text.lower())


def test_oversize_and_pixel_bomb_rejected():
    from climatepulse.uploads import UploadError, sanitize_image

    with pytest.raises(UploadError):
        sanitize_image(png(), max_bytes=10)
    im = Image.new("1", (7000, 7000))
    b = io.BytesIO()
    im.save(b, "PNG")
    with pytest.raises(UploadError):
        sanitize_image(b.getvalue(), max_bytes=10_000_000)
    polyglot = png() + b"<?php evil ?>"
    clean = sanitize_image(polyglot, 10_000_000)
    assert b"<?php" not in clean


def test_moderation_flow_and_scope(client, seeded, clock, org):
    make_user(seeded, "op@x.invalid", Role.OPERATOR, org=org.id)
    inside = Observation(place_id="kisumu", kind="flooded_road", text="inside the operator org scope here", status="unverified", created_at=clock.now())
    outside = Observation(place_id="nairobi", kind="flooded_road", text="outside the operator org scope here", status="unverified", created_at=clock.now())
    seeded.add_all([inside, outside])
    seeded.commit()
    sign_in(client, seeded, "op@x.invalid", clock)
    q = client.get("/ops/moderation").text
    assert "inside the operator" in q and "outside the operator" not in q
    tok = csrf_of(client, "/ops/moderation")
    assert client.post(f"/ops/moderation/{outside.id}", data={"csrf_token": tok, "action": "review"}).status_code == 403
    assert client.post(f"/ops/moderation/{inside.id}", data={"csrf_token": tok, "action": "review", "note": "ok"}, follow_redirects=False).status_code == 303
    seeded.expire_all()
    assert seeded.get(Observation, inside.id).status == "reviewed" and seeded.get(Observation, outside.id).status == "unverified"
    assert "Reviewed by a moderator" in client.get("/community?county=kisumu").text
    from climatepulse.audit import verify_chain

    assert verify_chain(seeded)


def test_e2e_in_process_ingest_alert_delivery(client, seeded, clock):
    """Subscribe -> operator ingests a new CAP fixture -> alert generated + delivered in the sandbox."""
    r = subscribe(client, county="garissa", hazards=["flood"], email="flood@ok.invalid")
    token_url = r.headers["location"]
    make_user(seeded, "admin2@x.invalid", Role.ADMIN)
    op = client
    sign_in(op, seeded, "admin2@x.invalid", clock)
    tok = csrf_of(op, "/ops/ingest")
    res = op.post("/ops/ingest", data={"csrf_token": tok, "source": "synthetic-cap", "fixture": "flood_tana_update"})
    assert res.status_code == 200 and "Accepted" in res.text and "official alert(s) generated" in res.text
    seeded.expire_all()
    assert seeded.scalar(select(Delivery).join(Alert).where(Alert.alert_class == "official")) is not None
    page = op.get(token_url).text
    assert "OFFICIAL WARNING L4" in page and "Sent (sandbox" in page


def test_ingest_rejection_visible_to_operator(client, seeded, clock):
    make_user(seeded, "admin2@x.invalid", Role.ADMIN)
    sign_in(client, seeded, "admin2@x.invalid", clock)
    tok = csrf_of(client, "/ops/ingest")
    res = client.post("/ops/ingest", data={"csrf_token": tok, "source": "synthetic-cap", "fixture": "exercise_reject"})
    assert "Rejected" in res.text and "status_not_actual" in res.text
    assert "Alert pipeline" in client.get("/ops/pipeline").text


def test_history_page_and_csv(client):
    h = client.get("/history?place=kisumu").text
    assert "% of average" in h and "Result checksum" in h and "synthetic" in h.lower()
    assert client.get("/history.csv?place=kisumu").text.startswith("dekad,")
    assert "data gap" in client.get("/history?place=lamu").text


def test_prepare_marks_draft_and_unverified_contacts(client):
    html = client.get("/prepare").text
    assert "Draft" in html and "Unverified" in html and "Reviewed by" not in html
    assert re.search(r"\b(254|999|112|911)\b", html.split("<main")[1].split("</main>")[0]) is None  # no invented emergency numbers


def test_api_docs_and_openapi(client):
    spec = client.get("/api/openapi.json").json()
    assert "/api/v1/subscriptions" in spec["paths"] and "/api/v1/places/{place_id}/risks" in spec["paths"]
    assert client.get("/api/docs").status_code == 200
    assert PW


def test_map_has_mobile_alert_summary_with_text_and_level(client, seeded):
    html = client.get("/map?county=garissa&window=168").text
    m = re.search(r'<a class="mstatus[^"]*" href="#official"[^>]*>(.*?)</a>', html, re.S)
    assert m and "Official warning: Level 3" in m.group(1) and "Take action" in m.group(1)


def test_ops_pages_hide_place_pickers(client, seeded, clock):
    make_user(seeded, "op-ux@demo.invalid", Role.OPERATOR)
    sign_in(client, seeded, "op-ux@demo.invalid", clock)
    assert 'class="area-ops"' in client.get("/ops").text
    assert 'class="area-ops"' not in client.get("/map").text
