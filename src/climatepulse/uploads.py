"""Community photo validation: magic bytes, size, pixel limits, then RE-ENCODE (drops EXIF/GPS and any appended payloads)."""

from __future__ import annotations

import io
import uuid
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_PIXELS = 24_000_000  # ~6000x4000
MAX_SIDE = 1600
ALLOWED = {"JPEG": b"\xff\xd8\xff", "PNG": b"\x89PNG\r\n\x1a\n"}  # WEBP/GIF/SVG/HEIC intentionally refused


class UploadError(ValueError):
    pass


def sniff(data: bytes) -> str | None:
    for fmt, magic in ALLOWED.items():
        if data.startswith(magic):
            return fmt
    return None


def sanitize_image(data: bytes, max_bytes: int) -> bytes:
    """Return a freshly encoded JPEG with no metadata. Raises UploadError for anything suspicious."""
    if not data:
        raise UploadError("Empty file.")
    if len(data) > max_bytes:
        raise UploadError(f"File is larger than {max_bytes // (1024 * 1024)} MB.")
    fmt = sniff(data)
    if fmt is None:
        raise UploadError("Only JPEG or PNG photos are accepted.")
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.format != fmt:
                raise UploadError("File content does not match its type.")
            probe.verify()
        with Image.open(io.BytesIO(data)) as im:
            if im.width * im.height > MAX_PIXELS:
                raise UploadError("Image dimensions are too large.")
            im = ImageOps.exif_transpose(im)  # apply orientation BEFORE dropping metadata
            im = im.convert("RGB")
            im.thumbnail((MAX_SIDE, MAX_SIDE))
            clean = Image.new("RGB", im.size)
            clean.paste(im)
            out = io.BytesIO()
            clean.save(out, format="JPEG", quality=82, optimize=True)  # no exif= argument: metadata not carried over
            return out.getvalue()
    except UploadError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError, ValueError) as exc:
        raise UploadError("That file is not a valid image.") from exc


def store_photo(upload_dir: Path, data: bytes, max_bytes: int) -> str:
    clean = sanitize_image(data, max_bytes)
    upload_dir.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.jpg"
    (upload_dir / name).write_bytes(clean)
    return name
