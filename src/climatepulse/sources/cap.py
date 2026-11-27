"""CAP 1.2 (OASIS, 1 July 2010) parser and RSS feed reader.

Handles the full element set used in practice: alert header, multiple <info> blocks (languages), eventCode/parameter,
resources, multiple <area> blocks with polygon, circle, geocode, altitude/ceiling; references and incidents.
XML is parsed with defusedxml (no external entities / entity expansion).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from xml.etree.ElementTree import Element  # nosec B405 - type annotation only; parsing uses defusedxml

from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException

NS12 = "urn:oasis:names:tc:emergency:cap:1.2"
STATUSES = {"Actual", "Exercise", "System", "Test", "Draft"}
MSG_TYPES = {"Alert", "Update", "Cancel", "Ack", "Error"}
SCOPES = {"Public", "Restricted", "Private"}
CATEGORIES = {"Geo", "Met", "Safety", "Security", "Rescue", "Fire", "Health", "Env", "Transport", "Infra", "CBRNE", "Other"}
URGENCIES = {"Immediate", "Expected", "Future", "Past", "Unknown"}
SEVERITIES = {"Extreme", "Severe", "Moderate", "Minor", "Unknown"}
CERTAINTIES = {"Observed", "Likely", "Possible", "Unlikely", "Unknown"}
RESPONSE_TYPES = {"Shelter", "Evacuate", "Prepare", "Execute", "Avoid", "Monitor", "Assess", "AllClear", "None"}

_DT = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(Z|[+-]\d{2}:\d{2})$")


class CapError(ValueError):
    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


@dataclass
class CapResource:
    description: str
    mime_type: str
    uri: str = ""
    size: int | None = None


@dataclass
class CapArea:
    desc: str
    polygons: list[list[tuple[float, float]]] = field(default_factory=list)
    circles: list[tuple[float, float, float]] = field(default_factory=list)  # lat, lon, radius_km
    geocodes: list[tuple[str, str]] = field(default_factory=list)
    altitude: float | None = None
    ceiling: float | None = None


@dataclass
class CapInfo:
    language: str
    categories: list[str]
    event: str
    urgency: str
    severity: str
    certainty: str
    response_types: list[str] = field(default_factory=list)
    audience: str = ""
    event_codes: list[tuple[str, str]] = field(default_factory=list)
    effective: datetime | None = None
    onset: datetime | None = None
    expires: datetime | None = None
    sender_name: str = ""
    headline: str = ""
    description: str = ""
    instruction: str = ""
    web: str = ""
    contact: str = ""
    parameters: list[tuple[str, str]] = field(default_factory=list)
    resources: list[CapResource] = field(default_factory=list)
    areas: list[CapArea] = field(default_factory=list)


@dataclass
class CapAlert:
    identifier: str
    sender: str
    sent: datetime
    status: str
    msg_type: str
    scope: str
    source: str = ""
    restriction: str = ""
    addresses: str = ""
    codes: list[str] = field(default_factory=list)
    note: str = ""
    references: list[tuple[str, str, str]] = field(default_factory=list)  # sender, identifier, sent (as text)
    incidents: str = ""
    infos: list[CapInfo] = field(default_factory=list)
    lenient_notes: list[str] = field(default_factory=list)

    def primary_info(self) -> CapInfo | None:
        for i in self.infos:
            if i.language.lower().startswith("en"):
                return i
        return self.infos[0] if self.infos else None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _text(el: Element, name: str) -> str:
    for c in el:
        if _local(c.tag) == name:
            return (c.text or "").strip()
    return ""


def _all(el: Element, name: str) -> list[Element]:
    return [c for c in el if _local(c.tag) == name]


def parse_cap_datetime(text: str, notes: list[str] | None = None) -> datetime:
    """CAP requires an explicit zone offset. 'Z' is accepted leniently (noted); a missing zone is an error."""
    t = text.strip()
    if not _DT.match(t):
        raise CapError("bad_datetime", t[:40])
    if t.endswith("Z") and notes is not None:
        notes.append("datetime used 'Z' (CAP 1.2 asks for a numeric offset); accepted")
    try:
        dt = datetime.fromisoformat(t.replace("Z", "+00:00"))
    except ValueError as exc:
        raise CapError("bad_datetime", t[:40]) from exc
    return dt.astimezone(UTC)


def _parse_polygon(text: str) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for pair in text.split():
        try:
            lat_s, lon_s = pair.split(",")
            lat, lon = float(lat_s), float(lon_s)
        except ValueError as exc:
            raise CapError("bad_polygon", pair) from exc
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise CapError("bad_polygon", "coordinate out of range")
        pts.append((lat, lon))
    if len(pts) < 4 or pts[0] != pts[-1]:
        raise CapError("bad_polygon", "must be a closed ring of at least 4 points (first == last)")
    return pts


def _parse_circle(text: str) -> tuple[float, float, float]:
    m = re.match(r"^\s*(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s*$", text)
    if not m:
        raise CapError("bad_circle", text[:40])
    lat, lon, r = float(m[1]), float(m[2]), float(m[3])
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise CapError("bad_circle", "coordinate out of range")
    return lat, lon, r


def _need(value: str, field_name: str) -> str:
    if not value:
        raise CapError("missing_field", field_name)
    return value


def _enum(value: str, allowed: set[str], field_name: str) -> str:
    if value not in allowed:
        raise CapError("bad_enum", f"{field_name}={value[:30]!r}")
    return value


def _parse_info(el: Element, notes: list[str]) -> CapInfo:
    cats = [_enum(c.text.strip() if c.text else "", CATEGORIES, "category") for c in _all(el, "category")]
    if not cats:
        raise CapError("missing_field", "info/category")
    info = CapInfo(
        language=_text(el, "language") or "en-US",
        categories=cats,
        event=_need(_text(el, "event"), "info/event"),
        urgency=_enum(_text(el, "urgency"), URGENCIES, "urgency"),
        severity=_enum(_text(el, "severity"), SEVERITIES, "severity"),
        certainty=_enum(_text(el, "certainty"), CERTAINTIES, "certainty"),
        audience=_text(el, "audience"),
        sender_name=_text(el, "senderName"),
        headline=_text(el, "headline"),
        description=_text(el, "description"),
        instruction=_text(el, "instruction"),
        web=_text(el, "web"),
        contact=_text(el, "contact"),
    )
    for r in _all(el, "responseType"):
        info.response_types.append(_enum((r.text or "").strip(), RESPONSE_TYPES, "responseType"))
    for ec in _all(el, "eventCode"):
        info.event_codes.append((_text(ec, "valueName"), _text(ec, "value")))
    for p in _all(el, "parameter"):
        info.parameters.append((_text(p, "valueName"), _text(p, "value")))
    for tag, attr in (("effective", "effective"), ("onset", "onset"), ("expires", "expires")):
        v = _text(el, tag)
        if v:
            setattr(info, attr, parse_cap_datetime(v, notes))
    for r in _all(el, "resource"):
        size = _text(r, "size")
        info.resources.append(
            CapResource(_need(_text(r, "resourceDesc"), "resource/resourceDesc"), _need(_text(r, "mimeType"), "resource/mimeType"),
                        _text(r, "uri"), int(size) if size.isdigit() else None)
        )
    for a in _all(el, "area"):
        area = CapArea(desc=_need(_text(a, "areaDesc"), "area/areaDesc"))
        for p in _all(a, "polygon"):
            area.polygons.append(_parse_polygon(p.text or ""))
        for c in _all(a, "circle"):
            area.circles.append(_parse_circle(c.text or ""))
        for g in _all(a, "geocode"):
            area.geocodes.append((_text(g, "valueName"), _text(g, "value")))
        alt, ceil = _text(a, "altitude"), _text(a, "ceiling")
        try:
            area.altitude = float(alt) if alt else None
            area.ceiling = float(ceil) if ceil else None
        except ValueError as exc:
            raise CapError("bad_altitude", alt or ceil) from exc
        info.areas.append(area)
    return info


def parse_cap(xml: str | bytes) -> CapAlert:
    """Parse and structurally validate one CAP 1.2 <alert>. Raises CapError with a machine-readable code."""
    try:
        root = SafeET.fromstring(xml if isinstance(xml, bytes) else xml.encode("utf-8"))
    except (SafeET.ParseError, DefusedXmlException) as exc:
        raise CapError("xml_invalid", str(exc)[:120]) from exc
    if _local(root.tag) != "alert":
        raise CapError("not_cap", f"root element is {_local(root.tag)}")
    ns = root.tag[1:].split("}")[0] if root.tag.startswith("{") else ""
    if ns != NS12:
        raise CapError("cap_version_unsupported", f"namespace {ns or '(none)'}; only CAP 1.2 is supported")
    notes: list[str] = []
    sent_txt = _need(_text(root, "sent"), "sent")
    refs: list[tuple[str, str, str]] = []
    for token in _text(root, "references").split():
        parts = token.split(",")
        if len(parts) != 3:
            raise CapError("bad_references", token[:60])
        refs.append((parts[0], parts[1], parts[2]))
    alert = CapAlert(
        identifier=_need(_text(root, "identifier"), "identifier"),
        sender=_need(_text(root, "sender"), "sender"),
        sent=parse_cap_datetime(sent_txt, notes),
        status=_enum(_text(root, "status"), STATUSES, "status"),
        msg_type=_enum(_text(root, "msgType"), MSG_TYPES, "msgType"),
        scope=_enum(_text(root, "scope"), SCOPES, "scope"),
        source=_text(root, "source"),
        restriction=_text(root, "restriction"),
        addresses=_text(root, "addresses"),
        codes=[(c.text or "").strip() for c in _all(root, "code")],
        note=_text(root, "note"),
        references=refs,
        incidents=_text(root, "incidents"),
        lenient_notes=notes,
    )
    if alert.scope == "Restricted" and not alert.restriction:
        raise CapError("missing_field", "restriction (required when scope is Restricted)")
    if alert.scope == "Private" and not alert.addresses:
        raise CapError("missing_field", "addresses (required when scope is Private)")
    if alert.msg_type in ("Update", "Cancel") and not refs:
        raise CapError("missing_field", f"references (required for msgType {alert.msg_type})")
    for info_el in _all(root, "info"):
        alert.infos.append(_parse_info(info_el, notes))
    if alert.msg_type in ("Alert", "Update", "Cancel") and not alert.infos:
        raise CapError("missing_field", "info (an Alert/Update/Cancel must carry at least one info block)")
    return alert


def effective_window(alert: CapAlert, info: CapInfo) -> tuple[datetime, datetime | None]:
    start = info.onset or info.effective or alert.sent
    return start, info.expires


# ---- RSS feed (KMD publishes an RSS 2.0 feed linking to CAP XML files) ----
@dataclass
class FeedItem:
    title: str
    link: str
    guid: str
    published: datetime | None


def parse_rss(xml: str | bytes) -> tuple[dict[str, str], list[FeedItem]]:
    try:
        root = SafeET.fromstring(xml if isinstance(xml, bytes) else xml.encode("utf-8"))
    except (SafeET.ParseError, DefusedXmlException) as exc:
        raise CapError("xml_invalid", str(exc)[:120]) from exc
    chan = root.find("channel")
    if chan is None:
        raise CapError("not_rss", "no <channel>")
    meta = {k: (chan.findtext(k) or "").strip() for k in ("title", "link", "description", "copyright", "lastBuildDate")}
    items: list[FeedItem] = []
    for it in chan.findall("item"):
        pub = None
        pd = (it.findtext("pubDate") or "").strip()
        if pd:
            from email.utils import parsedate_to_datetime

            try:
                pub = parsedate_to_datetime(pd).astimezone(UTC)
            except (TypeError, ValueError):
                pub = None
        items.append(FeedItem((it.findtext("title") or "").strip(), (it.findtext("link") or "").strip(),
                              (it.findtext("guid") or "").strip(), pub))
    return meta, items


def clock_skew_ok(sent: datetime, now: datetime, tolerance: timedelta = timedelta(minutes=10)) -> bool:
    return sent <= now + tolerance
