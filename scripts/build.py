#!/usr/bin/env python3
"""Regenerate the public trip site from journal/ day folders."""

from __future__ import annotations

import html
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
JOURNAL = ROOT / "journal"
MEDIA = ROOT / "media"
DAYS_DIR = ROOT / "days"
DATA_DIR = ROOT / "data"
TRIP_META = DATA_DIR / "trip.json"

PHOTO_MAX = 1800
THUMB_MAX = 900
MAP_MAX = 1400
PHOTO_QUALITY = 82
THUMB_QUALITY = 78
MAP_QUALITY = 84

PRIVACY_PATTERNS = [
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b"),
    re.compile(r"\+\d{1,3}[\s.-]?\d[\d\s.-]{6,}\d"),
    re.compile(r"\b(?:confirmation|reservation|booking|ticket)\s*(?:number|no\.?|#|ref)?\s*[:#]?\s*[A-Z0-9-]{5,}\b", re.I),
    re.compile(r"\b(?:CF#|Tkt No\.?|ticket number)\b", re.I),
    re.compile(r"\bseat[s]?\s*[:#]?\s*\d{1,2}[A-K]\b", re.I),
    re.compile(r"carlisletravel|dawn@|itinerary\.md", re.I),
]


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def format_day_heading(date_str: str) -> str:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return dt.strftime("%A, %-d %B %Y")


def format_short_date(date_str: str) -> str:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return dt.strftime("%-d %b")


def format_time(entry: dict) -> str:
    dt = parse_timestamp(entry.get("timestamp_local"))
    if not dt:
        return ""
    stamp = dt.strftime("%-I:%M %p")
    tz = entry.get("timezone") or ""
    labels = {
        "America/Phoenix": "MST",
        "America/Los_Angeles": "PT",
        "Pacific/Auckland": "NZDT",
        "Australia/Sydney": "AEDT",
        "Australia/Melbourne": "AEDT",
        "Australia/Adelaide": "ACDT",
    }
    suffix = labels.get(tz, "")
    return f"{stamp} {suffix}".strip()


def photo_jpeg_name(photo: dict) -> str | None:
    for key in ("jpeg", "jpg", "file", "src"):
        value = photo.get(key)
        if value:
            return Path(value).name
    return None


def open_image(path: Path) -> Image.Image:
    image = Image.open(path)
    image = ImageOps.exif_transpose(image)
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    elif image.mode == "L":
        image = image.convert("RGB")
    return image


def save_jpeg(image: Image.Image, dest: Path, max_edge: int, quality: int) -> tuple[int, int]:
    work = image.copy()
    work.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    work.save(
        dest,
        format="JPEG",
        quality=quality,
        optimize=True,
        progressive=True,
        exif=b"",
    )
    return work.size


def strip_journal_image(path: Path) -> None:
    """Rewrite a journal source image as a metadata-free JPEG/PNG."""
    suffix = path.suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".mpo"}:
        return
    image = open_image(path)
    if suffix == ".png":
        clean = Image.new("RGB", image.size)
        clean.paste(image)
        clean.save(path, format="PNG", optimize=True)
        return
    dest = path if suffix in {".jpg", ".jpeg"} else path.with_suffix(".jpg")
    image.save(dest, format="JPEG", quality=90, optimize=True, exif=b"")
    if dest != path:
        path.unlink()


def assert_no_exif(path: Path) -> None:
    with Image.open(path) as image:
        exif = image.getexif()
        if exif:
            raise RuntimeError(f"EXIF remained in published image: {path}")
        if image.info.get("exif") or image.info.get("xmp") or image.info.get("icc_profile"):
            # ICC is not GPS, but we still drop extra metadata on published JPEGs.
            if path.suffix.lower() in {".jpg", ".jpeg"} and (
                image.info.get("exif") or image.info.get("xmp")
            ):
                raise RuntimeError(f"Metadata remained in published image: {path}")
        gps = exif.get_ifd(0x8825) if exif else None
        if gps:
            raise RuntimeError(f"GPS remained in published image: {path}")


def privacy_scan(text: str, label: str) -> None:
    for pattern in PRIVACY_PATTERNS:
        match = pattern.search(text)
        if match:
            raise RuntimeError(f"Privacy check failed in {label}: {match.group(0)!r}")


def collect_days() -> list[dict]:
    days = []
    if not JOURNAL.exists():
        raise SystemExit("journal/ folder is missing")
    for day_dir in sorted(p for p in JOURNAL.iterdir() if p.is_dir()):
        entries_path = day_dir / "entries.json"
        if not entries_path.exists():
            continue
        payload = load_json(entries_path)
        payload["_dir"] = day_dir
        days.append(payload)
    if not days:
        raise SystemExit("No journal days with entries.json were found")
    return days


def process_day_media(day: dict) -> dict:
    date = day["date"]
    day_dir: Path = day["_dir"]
    public_entries = []
    places = []
    photo_count = 0

    for entry in day.get("entries", []):
        location = entry.get("location_name") or ""
        if location and location not in places:
            places.append(location)

        photos_out = []
        for photo in entry.get("photos") or []:
            name = photo_jpeg_name(photo)
            if not name:
                continue
            src = day_dir / "photos" / name
            if not src.exists():
                print(f"Warning: missing photo {src}")
                continue
            stem = Path(name).stem
            full_rel = f"media/{date}/photos/{stem}.jpg"
            thumb_rel = f"media/{date}/thumbs/{stem}.jpg"
            image = open_image(src)
            save_jpeg(image, ROOT / full_rel, PHOTO_MAX, PHOTO_QUALITY)
            save_jpeg(image, ROOT / thumb_rel, THUMB_MAX, THUMB_QUALITY)
            assert_no_exif(ROOT / full_rel)
            assert_no_exif(ROOT / thumb_rel)
            caption = photo.get("caption") or ""
            photos_out.append(
                {
                    "src": full_rel,
                    "thumb": thumb_rel,
                    "caption": caption,
                    "alt": caption or location or "Trip photo",
                }
            )
            photo_count += 1

        map_out = None
        snapshot = entry.get("map_snapshot")
        if snapshot:
            src = day_dir / snapshot
            if src.exists():
                stem = Path(snapshot).stem
                map_rel = f"media/{date}/maps/{stem}.jpg"
                image = open_image(src)
                save_jpeg(image, ROOT / map_rel, MAP_MAX, MAP_QUALITY)
                assert_no_exif(ROOT / map_rel)
                map_out = {
                    "src": map_rel,
                    "alt": f"Map snapshot: {location}" if location else "Map snapshot",
                }
            else:
                print(f"Warning: missing map {src}")

        public_entries.append(
            {
                "id": entry.get("id"),
                "time": format_time(entry),
                "timestamp_local": entry.get("timestamp_local"),
                "timezone": entry.get("timezone"),
                "location_name": location,
                "latitude": entry.get("latitude"),
                "longitude": entry.get("longitude"),
                "note": entry.get("note") or "",
                "photos": photos_out,
                "map": map_out,
            }
        )

    title = day.get("day_title") or (places[0] if places else date)
    return {
        "date": date,
        "heading": format_day_heading(date),
        "short_date": format_short_date(date),
        "title": title,
        "places": places,
        "photo_count": photo_count,
        "entries": public_entries,
    }


def sanitize_journal_sources() -> None:
    blocked = {".dng", ".DNG"}
    for path in JOURNAL.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix in blocked or path.suffix.lower() == ".dng":
            raise RuntimeError(f"Raw camera file must not be published: {path}")
        if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}:
            strip_journal_image(path)


def route_points(days: list[dict]) -> list[dict]:
    points = []
    for day in days:
        for entry in day["entries"]:
            lat, lon = entry.get("latitude"), entry.get("longitude")
            if lat is None or lon is None:
                continue
            points.append(
                {
                    "lat": lat,
                    "lon": lon,
                    "label": entry.get("location_name") or day["title"],
                    "date": day["date"],
                    "time": entry.get("time") or "",
                }
            )
    return points


def nav_html(days: list[dict], current: str | None, prefix: str) -> str:
    links = [f'<a class="day-chip{" is-active" if current is None else ""}" href="{prefix}index.html">Overview</a>']
    for day in days:
        active = " is-active" if current == day["date"] else ""
        links.append(
            f'<a class="day-chip{active}" href="{prefix}days/{day["date"]}.html">{esc(day["short_date"])}</a>'
        )
    return '<nav class="day-nav" aria-label="Trip days">' + "".join(links) + "</nav>"


def gallery_html(photos: list[dict], prefix: str) -> str:
    if not photos:
        return ""
    figures = []
    for photo in photos:
        caption = photo.get("caption") or ""
        figures.append(
            f'''<figure class="photo">
  <button class="photo-open" type="button" data-full="{esc(prefix + photo["src"])}" data-caption="{esc(caption)}" aria-label="Open photo">
    <img src="{esc(prefix + photo["thumb"])}" alt="{esc(photo["alt"])}" loading="lazy" width="900" height="600">
  </button>
  {f'<figcaption>{esc(caption)}</figcaption>' if caption else ""}
</figure>'''
        )
    return '<div class="gallery">' + "\n".join(figures) + "</div>"


def entry_html(entry: dict, prefix: str) -> str:
    map_block = ""
    if entry.get("map"):
        snap = entry["map"]
        map_block = f'''<figure class="map-snap">
  <button class="photo-open" type="button" data-full="{esc(prefix + snap["src"])}" data-caption="{esc(snap["alt"])}" aria-label="Open map snapshot">
    <img src="{esc(prefix + snap["src"])}" alt="{esc(snap["alt"])}" loading="lazy">
  </button>
  <figcaption>Where we were</figcaption>
</figure>'''
    coords = ""
    if entry.get("latitude") is not None and entry.get("longitude") is not None:
        coords = f'<span class="coords">{entry["latitude"]:.4f}, {entry["longitude"]:.4f}</span>'
    return f'''<article class="entry" id="{esc(entry.get("id") or "")}">
  <header class="entry-head">
    <p class="entry-time">{esc(entry.get("time") or "")}</p>
    <h3>{esc(entry.get("location_name") or "On the road")}</h3>
    {coords}
  </header>
  {f'<p class="note">{esc(entry.get("note"))}</p>' if entry.get("note") else ""}
  {gallery_html(entry.get("photos") or [], prefix)}
  {map_block}
</article>'''


def day_section_html(day: dict, prefix: str, link_title: bool) -> str:
    places = " · ".join(day["places"])
    title = (
        f'<a href="{prefix}days/{day["date"]}.html">{esc(day["title"])}</a>'
        if link_title
        else esc(day["title"])
    )
    entries = "\n".join(entry_html(entry, prefix) for entry in day["entries"])
    return f'''<section class="day" id="day-{esc(day["date"])}">
  <header class="day-head">
    <p class="eyebrow">{esc(day["heading"])}</p>
    <h2>{title}</h2>
    {f'<p class="places">{esc(places)}</p>' if places else ""}
  </header>
  {entries}
</section>'''


def page_shell(*, title: str, prefix: str, body: str, extra_head: str = "") -> str:
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="Travel journal of Brent, Teresa, Dylan, and Sophia Wood in New Zealand and Australia, December 2026 to January 2027.">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,650&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{prefix}vendor/leaflet/leaflet.css">
  <link rel="stylesheet" href="{prefix}css/style.css">
  {extra_head}
</head>
<body>
  <a class="skip" href="#content">Skip to journal</a>
  {body}
  <div class="lightbox" id="lightbox" hidden>
    <button class="lightbox-close" type="button" aria-label="Close photo">Close</button>
    <button class="lightbox-prev" type="button" aria-label="Previous photo">‹</button>
    <img alt="">
    <button class="lightbox-next" type="button" aria-label="Next photo">›</button>
    <p class="lightbox-caption"></p>
  </div>
  <script src="{prefix}vendor/leaflet/leaflet.js"></script>
  <script src="{prefix}js/site.js"></script>
</body>
</html>
'''


def hero_html(trip: dict, days: list[dict], prefix: str) -> str:
    latest = days[-1]
    return f'''<header class="hero">
  <div class="hero-photo" style="background-image:url('{prefix}media/hero.jpg')"></div>
  <div class="hero-shade"></div>
  <div class="hero-copy">
    <p class="kicker">{esc(trip["hero_kicker"])}</p>
    <h1>{esc(trip["title"])}<span>{esc(trip["subtitle"])}</span></h1>
    <p class="hero-family">{esc(trip["family"])}</p>
    <p class="hero-dates">22 December 2026 — 26 January 2027</p>
    <p class="hero-status">Latest: {esc(latest["heading"])} · {esc(latest["title"])}</p>
  </div>
</header>'''


def overview_html(trip: dict, days: list[dict]) -> str:
    route_items = "\n".join(
        f'<li><span class="when">{esc(stop["when"])}</span><strong>{esc(stop["place"])}</strong><span>{esc(stop["detail"])}</span></li>'
        for stop in trip.get("route_ahead", [])
    )
    day_cards = "\n".join(
        f'''<a class="day-card" href="days/{day["date"]}.html">
  <span class="when">{esc(day["heading"])}</span>
  <strong>{esc(day["title"])}</strong>
  <span>{esc(" · ".join(day["places"]))}</span>
  <em>{day["photo_count"]} photo{"s" if day["photo_count"] != 1 else ""}</em>
</a>'''
        for day in days
    )
    journal = "\n".join(day_section_html(day, "", True) for day in days)
    return f'''{hero_html(trip, days, "")}
{nav_html(days, None, "")}
<main id="content" class="wrap">
  <section class="intro">
    <p>{esc(trip["intro"])}</p>
    <p class="date-line">{esc(trip["date_line_note"])}</p>
  </section>
  <section class="map-panel">
    <div class="section-head">
      <p class="eyebrow">Route so far</p>
      <h2>Where the journal has been</h2>
    </div>
    <div id="route-map" class="route-map" role="img" aria-label="Map of journal locations so far"></div>
  </section>
  <section class="day-index">
    <div class="section-head">
      <p class="eyebrow">Journal</p>
      <h2>Days so far</h2>
    </div>
    <div class="day-cards">{day_cards}</div>
  </section>
  <section class="route-ahead">
    <div class="section-head">
      <p class="eyebrow">Still ahead</p>
      <h2>The planned route</h2>
    </div>
    <ol class="route-list">{route_items}</ol>
  </section>
  {journal}
</main>
<footer class="site-foot">
  <p>Wood family journal · New Zealand &amp; Australia · 2026–2027</p>
</footer>'''


def day_page_html(trip: dict, days: list[dict], day: dict, prev_day: dict | None, next_day: dict | None) -> str:
    prefix = "../"
    pager = ['<nav class="pager" aria-label="Nearby days">']
    if prev_day:
        pager.append(f'<a href="{prev_day["date"]}.html">← {esc(prev_day["short_date"])}</a>')
    else:
        pager.append('<a href="../index.html">← Overview</a>')
    pager.append('<a href="../index.html">All days</a>')
    if next_day:
        pager.append(f'<a href="{next_day["date"]}.html">{esc(next_day["short_date"])} →</a>')
    else:
        pager.append('<span></span>')
    pager.append("</nav>")
    body = f'''<header class="day-hero">
  <p class="kicker"><a href="../index.html">{esc(trip["title"])} · {esc(trip["subtitle"])}</a></p>
  <h1>{esc(day["title"])}</h1>
  <p class="hero-dates">{esc(day["heading"])}</p>
</header>
{nav_html(days, day["date"], prefix)}
<main id="content" class="wrap">
  {"".join(pager)}
  {day_section_html(day, prefix, False)}
  {"".join(pager)}
</main>
<footer class="site-foot">
  <p>Wood family journal · New Zealand &amp; Australia · 2026–2027</p>
</footer>'''
    return page_shell(title=f'{day["title"]} · Wood Family Journal', prefix=prefix, body=body)


def write_hero(days: list[dict]) -> None:
    candidates = []
    for day in days:
        for entry in day["entries"]:
            for photo in entry["photos"]:
                candidates.append(ROOT / photo["src"])
    preferred = ROOT / "media/2026-12-24/photos/01-akl-arrival.jpg"
    source = preferred if preferred.exists() else (candidates[0] if candidates else None)
    if not source:
        return
    image = open_image(source)
    save_jpeg(image, MEDIA / "hero.jpg", 2000, 80)
    assert_no_exif(MEDIA / "hero.jpg")


def main() -> None:
    trip = load_json(TRIP_META)
    sanitize_journal_sources()

    if MEDIA.exists():
        shutil.rmtree(MEDIA)
    if DAYS_DIR.exists():
        shutil.rmtree(DAYS_DIR)
    MEDIA.mkdir()
    DAYS_DIR.mkdir()

    raw_days = collect_days()
    days = [process_day_media(day) for day in raw_days]
    write_hero(days)

    public = {
        "trip": trip,
        "days": days,
        "route": route_points(days),
    }
    public_json = json.dumps(public, indent=2, ensure_ascii=False)
    privacy_scan(public_json, "data/public.json")
    (DATA_DIR / "public.json").write_text(public_json + "\n", encoding="utf-8")

    index = page_shell(
        title="Wood Family · New Zealand & Australia",
        prefix="",
        body=overview_html(trip, days),
    )
    privacy_scan(index, "index.html")
    (ROOT / "index.html").write_text(index, encoding="utf-8")

    for i, day in enumerate(days):
        prev_day = days[i - 1] if i else None
        next_day = days[i + 1] if i + 1 < len(days) else None
        html_page = day_page_html(trip, days, day, prev_day, next_day)
        privacy_scan(html_page, f"days/{day['date']}.html")
        (DAYS_DIR / f"{day['date']}.html").write_text(html_page, encoding="utf-8")

    leftover = list(ROOT.rglob("*.dng")) + list(ROOT.rglob("itinerary.md"))
    leftover = [p for p in leftover if ".git" not in p.parts]
    if leftover:
        raise RuntimeError(f"Private or raw files are present: {leftover}")

    print(f"Built {len(days)} day(s), {sum(d['photo_count'] for d in days)} photo(s).")


if __name__ == "__main__":
    main()
