#!/usr/bin/env python3
"""Unified canonical schema and content filtering rules for Follow Podcast.

Single source of truth shared by:
  - scripts/fetch_youtube.py  (channel video discovery -> canonical 7-column CSV)
  - scripts/ingest_csv.py     (CSV import -> watchlist.json + catalog.csv + CATALOG.md)
  - scripts/publish_to_library.py (story-card publish -> index.json + watchlist.json + catalog.csv + CATALOG.md)
  - scripts/search_library.py (CLI catalog & search formatting)

Canonical 7-column CSV schema (1:1 aligned with CATALOG.md):
  date, channel, title, url, note, status, cards
"""
from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

CANONICAL_CSV_COLUMNS: tuple[str, ...] = (
    "date",
    "channel",
    "title",
    "url",
    "note",
    "status",
    "cards",
)

# Unified content-fetch & ingestion filtering rules
DEFAULT_MIN_DURATION_SEC = 180  # Skip <3 min clips / Shorts when duration is known
VERIFIED_CONFIDENCE = {"精确", "较高", "exact", "high"}
NON_PODCAST_TYPES = {"财报电话会", "earnings_call", "short", "shorts"}
NON_PODCAST_TITLE_RE = re.compile(
    r"(财报电话会|earnings\s+call|\b#shorts?\b)",
    re.IGNORECASE,
)


def extract_video_id(url: str | None) -> str | None:
    """Extract an 11-char YouTube video ID from any common YouTube URL form."""
    if not url:
        return None
    text = str(url).strip()
    if not text:
        return None
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", text):
        return text
    parsed = urlsplit(text)
    host = (parsed.hostname or "").lower()
    if host in ("youtu.be", "www.youtu.be"):
        seg = parsed.path.strip("/").split("/")[0]
        return seg if re.fullmatch(r"[A-Za-z0-9_-]{11}", seg) else None
    if host in ("youtube.com", "www.youtube.com", "m.youtube.com", "www.youtube-nocookie.com"):
        if parsed.path == "/watch":
            vid = parse_qs(parsed.query).get("v", [None])[0]
            return vid if vid and re.fullmatch(r"[A-Za-z0-9_-]{11}", vid) else None
        if parsed.path.startswith(("/shorts/", "/embed/", "/live/")):
            parts = parsed.path.strip("/").split("/")
            if len(parts) > 1 and re.fullmatch(r"[A-Za-z0-9_-]{11}", parts[1]):
                return parts[1]
    return None


def extract_bilibili_bvid(url: str | None) -> str | None:
    """Extract a case-sensitive Bilibili BV ID (BV + 10 base58 chars) from a URL or bare ID."""
    if not url:
        return None
    text = str(url).strip()
    if not text:
        return None
    if re.fullmatch(r"BV[0-9A-Za-z]{10}", text):
        return text
    parsed = urlsplit(text)
    host = (parsed.hostname or "").lower()
    if host.endswith("bilibili.com"):
        m = re.search(r"/video/(BV[0-9A-Za-z]{10})(?:/|$|\?)", parsed.path)
        if m:
            return m.group(1)
    return None


def extract_xiaoyuzhou_episode_id(url: str | None) -> str | None:
    """Extract a 24-hex Xiaoyuzhou episode ID from xiaoyuzhoufm.com/episode/<id>."""
    if not url:
        return None
    text = str(url).strip()
    if not text:
        return None
    parsed = urlsplit(text)
    host = (parsed.hostname or "").lower()
    if host.endswith("xiaoyuzhoufm.com"):
        m = re.search(r"/episodes?/([0-9a-fA-F]{24})(?:/|$|\?)", parsed.path)
        if m:
            return m.group(1).lower()
    return None


def extract_platform_id(url: str | None) -> tuple[str | None, str | None]:
    """Return (platform, stable_id) for YouTube, Bilibili, or Xiaoyuzhou URLs."""
    vid = extract_video_id(url)
    if vid:
        return "youtube", vid
    bvid = extract_bilibili_bvid(url)
    if bvid:
        return "bilibili", bvid
    eid = extract_xiaoyuzhou_episode_id(url)
    if eid:
        return "xiaoyuzhou", eid
    return None, None


def detect_platform(url: str | None) -> str:
    """Classify a podcast source URL into youtube | bilibili | xiaoyuzhou | web | local."""
    if not url or not str(url).strip():
        return "local"
    plat, _ = extract_platform_id(url)
    if plat:
        return plat
    parsed = urlsplit(str(url).strip())
    host = (parsed.hostname or "").lower()
    if host.endswith("bilibili.com") or host == "b23.tv":
        return "bilibili"
    if host.endswith("xiaoyuzhoufm.com"):
        return "xiaoyuzhou"
    if parsed.scheme in ("http", "https") and host:
        return "web"
    return "local"


def is_youtube_short_url(url: str | None) -> bool:
    if not url:
        return False
    parsed = urlsplit(str(url).strip())
    return parsed.path.lower().startswith("/shorts/")


def canonical_url(url: str | None) -> tuple[str | None, str | None]:
    """Return (youtube_video_id, canonical_episode_url) for YouTube, Bilibili, or Xiaoyuzhou."""
    vid = extract_video_id(url)
    if vid:
        return vid, f"https://www.youtube.com/watch?v={vid}"
    bvid = extract_bilibili_bvid(url)
    if bvid:
        return None, f"https://www.bilibili.com/video/{bvid}"
    eid = extract_xiaoyuzhou_episode_id(url)
    if eid:
        return None, f"https://www.xiaoyuzhoufm.com/episode/{eid}"
    cleaned = (url or "").strip()
    return None, (cleaned or None)


def normalize_date(raw: str | None) -> str:
    """Normalize YYYYMMDD / YYYY/M/D / ISO timestamps into YYYY-MM-DD."""
    if not raw:
        return ""
    s = str(raw).strip()
    if not s:
        return ""
    m8 = re.fullmatch(r"(\d{4})(\d{2})(\d{2})", s)
    if m8:
        return f"{m8.group(1)}-{m8.group(2)}-{m8.group(3)}"
    m10 = re.match(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m10:
        return f"{int(m10.group(1)):04d}-{int(m10.group(2)):02d}-{int(m10.group(3)):02d}"
    return s[:10] if len(s) >= 10 else s


def parse_int(raw: Any) -> int | None:
    if raw is None:
        return None
    s = re.sub(r"[,\s]", "", str(raw).strip())
    if not s:
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


def check_filter_rules(
    *,
    title: str | None,
    url: str | None,
    video_id: str | None,
    published_at: str | None,
    duration_sec: int | None = None,
    source_type: str | None = None,
    match_confidence: str | None = None,
    require_verified_confidence: bool = False,
    since: str | None = None,
    only_youtube: bool = False,
    only_supported_platforms: bool = True,
    exclude_non_podcast: bool = True,
    min_duration: int = DEFAULT_MIN_DURATION_SEC,
) -> str | None:
    """Apply unified podcast eligibility rules across YouTube, Bilibili & Xiaoyuzhou.

    Returns None when the item passes, or a short skip reason code:
      'missing_title' | 'short_url' | 'no_youtube' | 'unverified' |
      'non_podcast' | 'before_since' | 'too_short'
    """
    clean_title = (title or "").strip()
    plat, plat_id = extract_platform_id(url)
    if not clean_title and not video_id and not plat_id:
        return "missing_title"
    if exclude_non_podcast and is_youtube_short_url(url):
        return "short_url"
    if only_youtube and not video_id:
        return "no_youtube"
    if only_supported_platforms and not video_id and not plat_id:
        return "no_youtube"
    if require_verified_confidence and match_confidence not in VERIFIED_CONFIDENCE:
        return "unverified"
    if exclude_non_podcast:
        st = (source_type or "").strip().lower()
        if st in NON_PODCAST_TYPES or (clean_title and NON_PODCAST_TITLE_RE.search(clean_title)):
            return "non_podcast"
    since_norm = normalize_date(since) if since else ""
    pub_norm = normalize_date(published_at)
    if since_norm and pub_norm and pub_norm < since_norm:
        return "before_since"
    if min_duration > 0 and duration_sec is not None and duration_sec < min_duration:
        return "too_short"
    return None


def dedupe_key(video_id: str | None, url: str | None, title: str | None) -> str:
    if video_id:
        return f"yt:{video_id}"
    plat, pid = extract_platform_id(url)
    if plat == "youtube" and pid:
        return f"yt:{pid}"
    if plat == "bilibili" and pid:
        return f"bili:{pid}"
    if plat == "xiaoyuzhou" and pid:
        return f"xyz:{pid}"
    if url:
        return f"url:{url.strip().rstrip('/').lower()}"
    return f"title:{(title or '').strip().lower()}"


def write_canonical_csv(path: Path, rows: list[dict[str, Any]]) -> Path:
    """Write rows using the exact 7-column canonical CSV schema (UTF-8 with BOM for Excel)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(CANONICAL_CSV_COLUMNS), extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({col: (row.get(col) or "") for col in CANONICAL_CSV_COLUMNS})
    return path


def build_catalog_rows(
    index_doc: dict[str, Any],
    watchlist: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Build unified (published_rows, queued_rows) in the exact canonical 7-column format.

    Published rows come from index.json (with verified story cards), enriched with watchlist
    dates/notes when available. Queued rows come from watchlist.json excluding any video already
    published, sorted newest-first.
    """
    wl_items = (watchlist or {}).get("items") or []
    wl_by_key: dict[str, dict[str, Any]] = {}
    for it in wl_items:
        raw_u = it.get("url") or it.get("youtube_url")
        vid = it.get("video_id") or extract_video_id(raw_u)
        if vid or raw_u:
            wl_by_key[dedupe_key(vid, raw_u, it.get("title"))] = it

    published_rows: list[dict[str, Any]] = []
    published_keys: set[str] = set()
    for ep in index_doc.get("episodes") or []:
        slug = ep.get("episode_slug") or ""
        vid, url = canonical_url(ep.get("source_url"))
        ep_key = dedupe_key(vid, url, None) if (vid or url) else None
        if ep_key:
            published_keys.add(ep_key)
        wl_match = wl_by_key.get(ep_key) if ep_key else None
        date_val = normalize_date(ep.get("published_at") or (wl_match or {}).get("published_at") or "")
        plat = (ep.get("platform") or "").strip()
        channel = plat.replace("YouTube · ", "").strip() if plat.startswith("YouTube · ") else (plat or (wl_match or {}).get("channel") or "—")
        title = (ep.get("original_title") or slug).strip()
        note = (ep.get("editor_note") or ep.get("series_title") or (wl_match or {}).get("note") or (wl_match or {}).get("title_zh") or "").strip()
        files = ep.get("files") or {}
        cards_path = files.get("stories") or files.get("units") or (f"episodes/{slug}/stories.md" if slug else "")
        published_rows.append(
            {
                "date": date_val,
                "channel": channel,
                "title": title,
                "url": url or "",
                "note": note,
                "status": "published",
                "cards": cards_path,
                # Extra rendering metadata (ignored when writing CSV)
                "_slug": slug,
                "_week": ep.get("week") or "Unscheduled",
                "_guests": "、".join(ep.get("participants") or []),
                "_story_count": ep.get("story_count", 0),
                "_question_count": ep.get("question_count", 0),
                "_files": files,
                "_review_status": ep.get("review_status") or "draft",
            }
        )

    published_rows.sort(key=lambda r: (r.get("_week") or "", r.get("date") or "", r.get("_slug") or ""), reverse=True)

    queued_rows: list[dict[str, Any]] = []
    seen_queued: set[str] = set()
    for it in wl_items:
        raw_u = it.get("url") or it.get("youtube_url")
        vid, url = canonical_url(raw_u)
        k = dedupe_key(vid, url, it.get("title"))
        if k in published_keys or it.get("status") == "published":
            continue
        if k in seen_queued:
            continue
        seen_queued.add(k)
        note = (it.get("note") or it.get("title_zh") or "").strip()
        queued_rows.append(
            {
                "date": normalize_date(it.get("published_at") or it.get("date") or ""),
                "channel": (it.get("channel") or it.get("source_feed") or "—").strip(),
                "title": (it.get("title") or note or "—").strip(),
                "url": url or "",
                "note": note,
                "status": "on_demand",
                "cards": "",
                # Extra rendering metadata (ignored when writing CSV)
                "_source_feed": (it.get("source_feed") or it.get("channel") or "其他").strip(),
                "_bilibili_url": (it.get("bilibili_url") or "").strip(),
                "_platform": it.get("platform") or detect_platform(url),
            }
        )

    queued_rows.sort(key=lambda r: (r.get("date") or "", r.get("title") or ""), reverse=True)
    return published_rows, queued_rows
