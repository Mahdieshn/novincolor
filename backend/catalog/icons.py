"""Fetch individual Lucide SVGs on demand and cache them in media storage."""

import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree as ET

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

MAX_SVG_BYTES = 65536
ICON_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")


def normalize_icon_name(value):
    name = value.strip().lower()
    if not name or len(name) > 80 or not ICON_NAME.fullmatch(name):
        raise ValidationError("نام انگلیسی آیکون را مانند spray-can وارد کنید.")
    return name


def icon_path(name):
    return f"catalog-icons/{normalize_icon_name(name)}.svg"


def stored_icon_url(name):
    if not name:
        return None
    path = icon_path(name)
    return default_storage.url(path) if default_storage.exists(path) else None


def sanitize_svg(data):
    if len(data) > MAX_SVG_BYTES or b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise ValidationError("فایل آیکون معتبر نیست.")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise ValidationError("فایل آیکون معتبر نیست.") from exc
    tags = {"svg", "g", "path", "circle", "ellipse", "line", "polyline", "polygon", "rect"}
    attributes = {
        "viewBox", "width", "height", "fill", "stroke", "stroke-width",
        "stroke-linecap", "stroke-linejoin", "d", "x", "y", "x1", "x2",
        "y1", "y2", "cx", "cy", "r", "rx", "ry", "points", "opacity",
    }
    for node in root.iter():
        node.tag = node.tag.removeprefix("{http://www.w3.org/2000/svg}")
        if node.tag not in tags:
            raise ValidationError("فایل آیکون معتبر نیست.")
        for key, value in list(node.attrib.items()):
            if key not in attributes:
                del node.attrib[key]
            elif key in {"fill", "stroke"} and value not in {"none", "currentColor", "black", "white"}:
                raise ValidationError("فایل آیکون معتبر نیست.")
    if root.tag != "svg" or len(root) == 0:
        raise ValidationError("فایل آیکون معتبر نیست.")
    root.set("xmlns", "http://www.w3.org/2000/svg")
    root.set("viewBox", "0 0 24 24")
    license_text = Path(__file__).with_name("lucide-LICENSE.txt").read_text(encoding="utf-8")
    return (f"<!-- Lucide Icons\n{license_text}\n-->\n" + ET.tostring(root, encoding="unicode")).encode()


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def ensure_icon(name):
    name = normalize_icon_name(name)
    path = icon_path(name)
    if default_storage.exists(path):
        return default_storage.url(path)
    request = Request(
        f"https://raw.githubusercontent.com/lucide-icons/lucide/main/icons/{name}.svg",
        headers={"User-Agent": "Novincolor-Lucide/1.0", "Accept": "image/svg+xml"},
    )
    try:
        with build_opener(NoRedirects()).open(request, timeout=8) as response:
            svg = sanitize_svg(response.read(MAX_SVG_BYTES + 1))
    except HTTPError as exc:
        if exc.code == 404:
            raise ValidationError("آیکونی با این نام در Lucide پیدا نشد.") from exc
        raise ValidationError("دریافت آیکون ممکن نشد؛ دوباره تلاش کنید.") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise ValidationError("ارتباط با Lucide برقرار نشد؛ دوباره تلاش کنید.") from exc
    saved_path = default_storage.save(path, ContentFile(svg))
    if saved_path != path and default_storage.exists(path):
        default_storage.delete(saved_path)
    return default_storage.url(path)
