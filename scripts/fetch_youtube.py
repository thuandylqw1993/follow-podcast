#!/usr/bin/env python3
"""Discover YouTube podcast videos and fetch transcripts locally (no API key).

Channel discovery uses YouTube's public Atom RSS feeds with an HTML
``ytInitialData`` fallback (a pattern inspired by follow-builders).

Single-episode transcript fetching tries local backends in order:
  1. ``yt-dlp`` CLI (downloads VTT captions + full metadata & YouTube chapters)
  2. ``youtube-transcript-api`` Python package (writes VTT + fetches oEmbed)
  3. Graceful ``needs_input`` report so the user can supply a local transcript

Usage examples:
  python3 scripts/fetch_youtube.py list --channel https://www.youtube.com/@SomePodcast --limit 5
  python3 scripts/fetch_youtube.py episode --url https://www.youtube.com/watch?v=VIDEO_ID --out work/ep1
  python3 scripts/fetch_youtube.py channel-fetch --channel https://www.youtube.com/@SomePodcast --limit 1 --out work/
"""

from __future__ import annotations

import argparse
import csv
import html as html_lib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _load_catalog_rules():
    rules_path = Path(__file__).resolve().parent / "catalog_rules.py"
    spec = importlib.util.spec_from_file_location("catalog_rules", rules_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RULES = _load_catalog_rules()

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
DEFAULT_LANGS = ("en", "zh-Hans", "zh-Hant", "zh")
DEFAULT_STATE_PATH = Path.home() / ".follow-podcast" / "state.json"

ATOM_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
}

CHAPTER_LINE_RE = re.compile(
    r"^\s*[\[\(]?(?P<time>(?:\d{1,2}:)?\d{1,2}:\d{2})[\]\)]?\s*(?:[-–—|:]\s*)?(?P<title>.+?)\s*$"
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def extract_video_id(value: str | None) -> str | None:
    if not value or not isinstance(value, str):
        return None
    parsed = urllib.parse.urlsplit(value.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return None
    host = parsed.hostname.lower()
    if host in ("youtu.be", "www.youtu.be"):
        return parsed.path.strip("/").split("/")[0] or None
    if host in (
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "www.youtube-nocookie.com",
    ):
        if parsed.path == "/watch":
            return urllib.parse.parse_qs(parsed.query).get("v", [None])[0]
        if parsed.path.startswith(("/shorts/", "/embed/", "/live/")):
            parts = parsed.path.strip("/").split("/")
            return parts[1] if len(parts) > 1 and parts[1] else None
    return None


def slugify_source_id(video_id: str | None, title: str | None = None) -> str:
    if video_id:
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "", video_id)
        return f"yt-{safe_id}"
    base = re.sub(r"[^a-z0-9]+", "-", (title or "episode").lower()).strip("-")
    return f"ep-{base[:32] or 'untitled'}"


def http_get_text(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.read().decode(charset, errors="replace")


def time_to_seconds(ts: str) -> int:
    parts = [int(p) for p in ts.strip().split(":")]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    raise ValueError(f"Unsupported timestamp: {ts}")


def seconds_to_vtt(seconds: float) -> str:
    total_ms = max(0, int(round(seconds * 1000)))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def format_upload_date(raw: str | None) -> str | None:
    if not raw:
        return None
    cleaned = raw.strip()
    if re.fullmatch(r"\d{8}", cleaned):
        return f"{cleaned[:4]}-{cleaned[4:6]}-{cleaned[6:8]}"
    if re.match(r"^\d{4}-\d{2}-\d{2}", cleaned):
        return cleaned[:10]
    return None


def parse_description_chapters(description: str | None) -> list[dict[str, Any]]:
    """Extract timestamped chapter markers from a YouTube description block."""
    if not description:
        return []
    found: list[dict[str, Any]] = []
    for line in description.splitlines():
        m = CHAPTER_LINE_RE.match(line)
        if not m:
            continue
        title = m.group("title").strip(" -–—|:")
        if not title or len(title) > 160:
            continue
        sec = time_to_seconds(m.group("time"))
        if found and sec < found[-1]["start_sec"]:
            continue
        found.append(
            {
                "title": title,
                "start_time": m.group("time"),
                "start_sec": sec,
                "end_sec": None,
                "source": "description",
            }
        )
    # YouTube requires at least 3 ascending chapters to be meaningful chapter lists.
    if len(found) < 3:
        return []
    for idx in range(len(found) - 1):
        found[idx]["end_sec"] = found[idx + 1]["start_sec"]
    return found


def normalize_ytdlp_chapters(raw_chapters: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_chapters, list):
        return []
    chapters: list[dict[str, Any]] = []
    for item in raw_chapters:
        if not isinstance(item, dict) or not item.get("title"):
            continue
        start = item.get("start_time")
        end = item.get("end_time")
        if start is None:
            continue
        start_sec = int(round(float(start)))
        end_sec = int(round(float(end))) if end is not None else None
        h, rem = divmod(start_sec, 3600)
        m, s = divmod(rem, 60)
        label = f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
        chapters.append(
            {
                "title": str(item["title"]).strip(),
                "start_time": label,
                "start_sec": start_sec,
                "end_sec": end_sec,
                "source": "youtube_chapters",
            }
        )
    return chapters


# -- Channel / Playlist discovery --------------------------------------------


def extract_channel_id_from_html(page_html: str) -> str | None:
    patterns = (
        r'<link\s+rel="canonical"\s+href="https?://(?:www\.)?youtube\.com/channel/(UC[A-Za-z0-9_-]{20,})"',
        r'https?://(?:www\.)?youtube\.com/feeds/videos\.xml\?channel_id=(UC[A-Za-z0-9_-]{20,})',
        r'<meta\s+itemprop="(?:identifier|channelId)"\s+content="(UC[A-Za-z0-9_-]{20,})"',
        r'"externalId":"(UC[A-Za-z0-9_-]{20,})"',
        r'"channelMetadataRenderer":\{[^}]{0,600}?"externalId":"(UC[A-Za-z0-9_-]{20,})"',
        r'"channelId":"(UC[A-Za-z0-9_-]{20,})"',
    )
    for pat in patterns:
        m = re.search(pat, page_html)
        if m:
            return m.group(1)
    return None


def resolve_atom_feed_url(channel_url: str, fetcher=http_get_text) -> str | None:
    if not channel_url or "youtube.com" not in channel_url:
        return None
    parsed = urllib.parse.urlsplit(channel_url.strip())
    qs = urllib.parse.parse_qs(parsed.query)
    if qs.get("list"):
        return f"https://www.youtube.com/feeds/videos.xml?playlist_id={qs['list'][0]}"
    m_chan = re.search(r"/channel/(UC[A-Za-z0-9_-]+)", parsed.path)
    if m_chan:
        return f"https://www.youtube.com/feeds/videos.xml?channel_id={m_chan.group(1)}"
    if re.search(r"/@[A-Za-z0-9_.-]+", parsed.path) or parsed.path.startswith(("/c/", "/user/")):
        try:
            page_html = fetcher(channel_url.strip())
        except Exception:
            return None
        cid = extract_channel_id_from_html(page_html)
        if cid:
            return f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
    return None


def parse_atom_feed(xml_text: str) -> list[dict[str, Any]]:
    videos: list[dict[str, Any]] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return videos
    channel_title_el = root.find("atom:title", ATOM_NS)
    channel_name = (
        channel_title_el.text.strip()
        if channel_title_el is not None and channel_title_el.text
        else None
    )
    for entry in root.findall("atom:entry", ATOM_NS):
        vid_el = entry.find("yt:videoId", ATOM_NS)
        title_el = entry.find("atom:title", ATOM_NS)
        pub_el = entry.find("atom:published", ATOM_NS)
        if vid_el is None or not (vid_el.text and vid_el.text.strip()):
            continue
        vid = vid_el.text.strip()
        title = title_el.text.strip() if title_el is not None and title_el.text else "Untitled"
        published = format_upload_date(pub_el.text if pub_el is not None else None)
        videos.append(
            {
                "video_id": vid,
                "title": title,
                "url": f"https://www.youtube.com/watch?v={vid}",
                "published_at": published,
                "channel": channel_name,
                "discovery": "atom_rss",
            }
        )
    return videos


def _extract_runs_text(obj: Any) -> str:
    if not isinstance(obj, dict):
        return ""
    if isinstance(obj.get("simpleText"), str):
        return obj["simpleText"].strip()
    runs = obj.get("runs")
    if isinstance(runs, list):
        return "".join(str(r.get("text", "")) for r in runs if isinstance(r, dict)).strip()
    return ""


def parse_yt_initial_data(page_html: str) -> list[dict[str, Any]]:
    """Fallback HTML parser reading embedded ``ytInitialData`` JSON."""
    m = re.search(r"var\s+ytInitialData\s*=\s*({[\s\S]*?});\s*</script>", page_html)
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
    except json.JSONDecodeError:
        return []

    videos: list[dict[str, Any]] = []
    seen: set[str] = set()
    channel_name = (
        data.get("metadata", {})
        .get("channelMetadataRenderer", {})
        .get("title")
    )

    tabs = (
        data.get("contents", {})
        .get("twoColumnBrowseResultsRenderer", {})
        .get("tabs", [])
    )
    for tab in tabs:
        content = (tab.get("tabRenderer") or {}).get("content") or {}
        grid = (content.get("richGridRenderer") or {}).get("contents") or []
        for item in grid:
            v = ((item.get("richItemRenderer") or {}).get("content") or {}).get("videoRenderer")
            if isinstance(v, dict) and v.get("videoId") and v["videoId"] not in seen:
                title = _extract_runs_text(v.get("title"))
                if title:
                    vid = v["videoId"]
                    seen.add(vid)
                    videos.append(
                        {
                            "video_id": vid,
                            "title": title,
                            "url": f"https://www.youtube.com/watch?v={vid}",
                            "published_at": None,
                            "published_text": _extract_runs_text(v.get("publishedTimeText")) or None,
                            "channel": channel_name,
                            "discovery": "html_scrape",
                        }
                    )
        if videos:
            break

        sections = (content.get("sectionListRenderer") or {}).get("contents") or []
        for sec in sections:
            items = (sec.get("itemSectionRenderer") or {}).get("contents") or []
            for inner in items:
                pl = (inner.get("playlistVideoListRenderer") or {}).get("contents") or []
                for entry in pl:
                    v = entry.get("playlistVideoRenderer")
                    if isinstance(v, dict) and v.get("videoId") and v["videoId"] not in seen:
                        title = _extract_runs_text(v.get("title"))
                        if title:
                            vid = v["videoId"]
                            seen.add(vid)
                            videos.append(
                                {
                                    "video_id": vid,
                                    "title": title,
                                    "url": f"https://www.youtube.com/watch?v={vid}",
                                    "published_at": None,
                                    "channel": channel_name or _extract_runs_text(v.get("shortBylineText")) or None,
                                    "discovery": "html_scrape",
                                }
                            )
        if videos:
            break
    return videos


def list_channel_videos(
    channel_url: str,
    limit: int = 10,
    channel_label: str | None = None,
    fetcher=http_get_text,
) -> dict[str, Any]:
    errors: list[str] = []
    videos: list[dict[str, Any]] = []

    feed_url = resolve_atom_feed_url(channel_url, fetcher=fetcher)
    if feed_url:
        try:
            videos = parse_atom_feed(fetcher(feed_url))
        except Exception as exc:
            errors.append(f"Atom RSS failed: {exc}")

    if not videos and "youtube.com" in channel_url:
        target = (
            channel_url
            if "/playlist?" in channel_url or channel_url.rstrip("/").endswith("/videos")
            else channel_url.rstrip("/") + "/videos"
        )
        try:
            videos = parse_yt_initial_data(fetcher(target))
        except Exception as exc:
            errors.append(f"HTML scrape fallback failed: {exc}")

    if channel_label:
        for v in videos:
            v.setdefault("channel_label", channel_label)
            if not v.get("channel"):
                v["channel"] = channel_label

    return {
        "channel_url": channel_url,
        "channel_label": channel_label,
        "feed_url": feed_url,
        "count": min(len(videos), limit),
        "videos": videos[:limit],
        "errors": errors,
    }


# -- State deduplication -----------------------------------------------------


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"seen_videos": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("seen_videos"), dict):
            return data
    except Exception:
        pass
    return {"seen_videos": {}}


def save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# -- Single-episode transcript fetching --------------------------------------


def choose_caption_track(
    manual_subs: dict[str, Any],
    auto_subs: dict[str, Any],
    preferred_langs: tuple[str, ...],
    prefer_manual: bool = True,
) -> tuple[str | None, str | None]:
    """Return ``(lang_code, kind)`` where kind is ``platform_captions`` or ``auto_captions``."""
    order = (
        [("platform_captions", manual_subs), ("auto_captions", auto_subs)]
        if prefer_manual
        else [("auto_captions", auto_subs), ("platform_captions", manual_subs)]
    )
    for kind, tracks in order:
        if not isinstance(tracks, dict) or not tracks:
            continue
        keys = list(tracks.keys())
        for pref in preferred_langs:
            if pref in tracks:
                return pref, kind
            # Match regional variants such as en-US, en-orig, zh-CN.
            pref_low = pref.lower()
            for key in keys:
                if key.lower().startswith(pref_low + "-"):
                    return key, kind
    return None, None


def _fetch_via_ytdlp(
    video_url: str,
    out_dir: Path,
    langs: tuple[str, ...],
    prefer_manual: bool,
) -> dict[str, Any]:
    binary = shutil.which("yt-dlp")
    if not binary:
        sibling = Path(sys.executable).parent / "yt-dlp"
        if sibling.exists():
            binary = str(sibling)
    if not binary:
        return {"ok": False, "backend": "yt-dlp", "error": "yt-dlp is not installed on PATH"}

    meta_cmd = [binary, "--dump-single-json", "--no-warnings", "--skip-download", video_url]
    meta_proc = subprocess.run(meta_cmd, capture_output=True, text=True, timeout=60)
    if meta_proc.returncode != 0:
        return {
            "ok": False,
            "backend": "yt-dlp",
            "error": (meta_proc.stderr or meta_proc.stdout or "metadata fetch failed").strip()[:400],
        }
    info = json.loads(meta_proc.stdout)
    manual = info.get("subtitles") or {}
    auto = info.get("automatic_captions") or {}
    lang_code, kind = choose_caption_track(manual, auto, langs, prefer_manual=prefer_manual)

    chapters = normalize_ytdlp_chapters(info.get("chapters")) or parse_description_chapters(
        info.get("description")
    )
    meta = {
        "video_id": info.get("id") or extract_video_id(video_url),
        "title": info.get("title") or "Untitled YouTube Episode",
        "channel": info.get("channel") or info.get("uploader") or "YouTube",
        "published_at": format_upload_date(info.get("upload_date")),
        "duration_sec": info.get("duration"),
        "chapters": chapters,
        "available_manual_langs": sorted(manual.keys()),
        "available_auto_langs": sorted(auto.keys())[:20],
    }
    if not lang_code or not kind:
        return {
            "ok": False,
            "backend": "yt-dlp",
            "meta": meta,
            "error": f"No caption track matched preferred languages ({', '.join(langs)})",
        }

    sub_flag = "--write-subs" if kind == "platform_captions" else "--write-auto-subs"
    out_template = str(out_dir / "raw_sub.%(ext)s")
    sub_cmd = [
        binary,
        "--skip-download",
        "--no-warnings",
        sub_flag,
        "--sub-format",
        "vtt",
        "--sub-langs",
        lang_code,
        "-o",
        out_template,
        video_url,
    ]
    sub_proc = subprocess.run(sub_cmd, capture_output=True, text=True, timeout=60)
    if sub_proc.returncode != 0:
        return {
            "ok": False,
            "backend": "yt-dlp",
            "meta": meta,
            "error": (sub_proc.stderr or sub_proc.stdout or "subtitle download failed").strip()[:400],
        }

    vtt_files = sorted(out_dir.glob("raw_sub*.vtt"))
    if not vtt_files:
        return {
            "ok": False,
            "backend": "yt-dlp",
            "meta": meta,
            "error": "yt-dlp exited 0 but did not produce a .vtt file",
        }
    target_vtt = out_dir / "transcript.vtt"
    if target_vtt.exists():
        target_vtt.unlink()
    vtt_files[0].rename(target_vtt)
    for extra in vtt_files[1:]:
        extra.unlink(missing_ok=True)

    return {
        "ok": True,
        "backend": "yt-dlp",
        "meta": meta,
        "kind": kind,
        "caption_lang": lang_code,
        "transcript_path": target_vtt,
    }


def _fetch_oembed(video_url: str) -> dict[str, Any]:
    encoded = urllib.parse.quote(video_url, safe="")
    try:
        raw = http_get_text(f"https://www.youtube.com/oembed?url={encoded}&format=json", timeout=10)
        data = json.loads(raw)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def _snippets_to_vtt(snippets: list[dict[str, Any]]) -> str:
    lines = ["WEBVTT", ""]
    for idx, item in enumerate(snippets, 1):
        start = float(item.get("start", 0.0))
        dur = float(item.get("duration", 0.0))
        end = start + max(dur, 0.2)
        txt = html_lib.unescape(str(item.get("text", ""))).strip()
        if not txt:
            continue
        lines.append(str(idx))
        lines.append(f"{seconds_to_vtt(start)} --> {seconds_to_vtt(end)}")
        lines.append(txt)
        lines.append("")
    return "\n".join(lines)


def _fetch_via_transcript_api(
    video_url: str,
    video_id: str,
    out_dir: Path,
    langs: tuple[str, ...],
    prefer_manual: bool,
) -> dict[str, Any]:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi  # type: ignore
    except ImportError:
        return {
            "ok": False,
            "backend": "youtube-transcript-api",
            "error": "youtube-transcript-api is not installed",
        }

    try:
        if hasattr(YouTubeTranscriptApi, "list_transcripts"):
            listing = YouTubeTranscriptApi.list_transcripts(video_id)
        else:
            listing = YouTubeTranscriptApi().list(video_id)

        finders = (
            [("platform_captions", listing.find_manually_created_transcript),
             ("auto_captions", listing.find_generated_transcript)]
            if prefer_manual
            else [("auto_captions", listing.find_generated_transcript),
                  ("platform_captions", listing.find_manually_created_transcript)]
        )
        chosen = None
        chosen_kind = None
        for kind, finder in finders:
            try:
                chosen = finder(list(langs))
                chosen_kind = kind
                break
            except Exception:
                continue
        if chosen is None:
            return {
                "ok": False,
                "backend": "youtube-transcript-api",
                "error": f"No caption track matched preferred languages ({', '.join(langs)})",
            }
        raw_items = chosen.fetch()
        snippets = [
            item if isinstance(item, dict) else {
                "text": getattr(item, "text", ""),
                "start": getattr(item, "start", 0.0),
                "duration": getattr(item, "duration", 0.0),
            }
            for item in raw_items
        ]
        target_vtt = out_dir / "transcript.vtt"
        target_vtt.write_text(_snippets_to_vtt(snippets), encoding="utf-8")
        oembed = _fetch_oembed(video_url)
        return {
            "ok": True,
            "backend": "youtube-transcript-api",
            "meta": {
                "video_id": video_id,
                "title": oembed.get("title") or f"YouTube Video {video_id}",
                "channel": oembed.get("author_name") or "YouTube",
                "published_at": None,
                "duration_sec": None,
                "chapters": [],
            },
            "kind": chosen_kind,
            "caption_lang": getattr(chosen, "language_code", None),
            "transcript_path": target_vtt,
        }
    except Exception as exc:
        return {
            "ok": False,
            "backend": "youtube-transcript-api",
            "error": str(exc)[:400],
        }


def fetch_episode(
    video_url: str,
    out_dir: Path,
    langs: tuple[str, ...] = DEFAULT_LANGS,
    prefer_manual: bool = True,
    source_id: str | None = None,
    channel_override: str | None = None,
) -> dict[str, Any]:
    vid = extract_video_id(video_url)
    if not vid:
        raise ValueError(f"Not a recognized YouTube video URL: {video_url}")
    canonical_url = f"https://www.youtube.com/watch?v={vid}"
    out_dir.mkdir(parents=True, exist_ok=True)

    attempts: list[dict[str, Any]] = []
    winner: dict[str, Any] | None = None
    fallback_meta: dict[str, Any] = {}

    res_ytdlp = _fetch_via_ytdlp(canonical_url, out_dir, langs, prefer_manual)
    attempts.append({k: v for k, v in res_ytdlp.items() if k not in ("meta", "transcript_path")})
    if res_ytdlp.get("meta"):
        fallback_meta = res_ytdlp["meta"]
    if res_ytdlp.get("ok"):
        winner = res_ytdlp
    else:
        res_api = _fetch_via_transcript_api(canonical_url, vid, out_dir, langs, prefer_manual)
        attempts.append({k: v for k, v in res_api.items() if k not in ("meta", "transcript_path")})
        if res_api.get("ok"):
            winner = res_api

    winner_meta = (winner or {}).get("meta") or {}
    meta = dict(fallback_meta)
    for k, v in winner_meta.items():
        if v not in (None, "", []):
            meta[k] = v
    sid = source_id or slugify_source_id(vid, meta.get("title"))
    channel_name = channel_override or meta.get("channel") or "YouTube"
    chapters = meta.get("chapters") or []
    chapters_path: Path | None = None
    if chapters:
        chapters_path = out_dir / "chapters.json"
        chapters_path.write_text(
            json.dumps(chapters, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    if winner:
        kind = winner["kind"]
        clock_note = (
            "时间戳来自 YouTube 创作者字幕 / YouTube creator captions."
            if kind == "platform_captions"
            else "时间戳来自 YouTube 自动字幕，不含可靠说话人标签 / YouTube auto-captions without speaker diarization."
        )
        source_doc = {
            "source_id": sid,
            "original_title": meta.get("title") or f"YouTube Video {vid}",
            "platform": f"YouTube · {channel_name}",
            "source_url": canonical_url,
            "transcript_url": canonical_url,
            "participants": [
                {
                    "name": channel_name,
                    "transcript_label": None,
                    "role": "Channel / 待核对具体主持人与嘉宾",
                }
            ],
            "source_published_at": meta.get("published_at"),
            "kind": kind,
            "caption_language": winner.get("caption_lang"),
            "has_speaker_labels": False,
            "material_scope": "full_episode",
            "clock_note": clock_note,
        }
        source_path = out_dir / "source.json"
        source_path.write_text(
            json.dumps(source_doc, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        report = {
            "status": "ready",
            "fetched_at": utc_now(),
            "video_id": vid,
            "source_id": sid,
            "backend": winner["backend"],
            "kind": kind,
            "caption_language": winner.get("caption_lang"),
            "source_path": str(source_path),
            "transcript_path": str(winner["transcript_path"]),
            "chapters_path": str(chapters_path) if chapters_path else None,
            "chapter_count": len(chapters),
            "next_step": (
                f"python3 scripts/podcast.py prepare --source {source_path} "
                f"--transcript {winner['transcript_path']}"
                + (f" --chapters {chapters_path}" if chapters_path else "")
            ),
            "notes": [
                "YouTube 字幕通常不包含说话人姓名。请结合视频标题、简介和开场白补全 source.json 的 participants，并在无标签段落上标记 speaker_inferred: true。"
            ],
            "attempts": attempts,
        }
    else:
        source_doc = {
            "source_id": sid,
            "original_title": meta.get("title") or "",
            "platform": f"YouTube · {channel_name}",
            "source_url": canonical_url,
            "participants": [],
            "source_published_at": meta.get("published_at"),
            "kind": "uploaded_transcript",
            "has_speaker_labels": False,
            "material_scope": "full_episode",
            "clock_note": None,
        }
        source_path = out_dir / "source.json"
        source_path.write_text(
            json.dumps(source_doc, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        report = {
            "status": "needs_input",
            "fetched_at": utc_now(),
            "video_id": vid,
            "source_id": sid,
            "source_path": str(source_path),
            "transcript_path": None,
            "chapters_path": str(chapters_path) if chapters_path else None,
            "missing": [
                "readable primary transcript (automatic YouTube caption fetch unavailable)"
            ],
            "how_to_fix": [
                "安装本地抓取工具之一：brew install yt-dlp  或  pip install youtube-transcript-api",
                "或手动在 YouTube 视频下方点击“显示转录稿 / Show transcript”，复制保存为 TXT/MD/VTT 后传入 podcast.py prepare",
            ],
            "attempts": attempts,
        }

    (out_dir / "fetch_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return report


def parse_langs(raw: str | None) -> tuple[str, ...]:
    if not raw:
        return DEFAULT_LANGS
    items = tuple(p.strip() for p in raw.split(",") if p.strip())
    return items or DEFAULT_LANGS


def load_channels_file(path: Path) -> list[dict[str, str]]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    channels = data.get("channels") if isinstance(data, dict) else data
    if not isinstance(channels, list):
        raise ValueError("channels file must contain a 'channels' list")
    result = []
    for item in channels:
        if isinstance(item, dict) and item.get("url"):
            result.append(
                {
                    "name": str(item.get("name") or item["url"]),
                    "url": str(item["url"]),
                }
            )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)

    p_list = sub.add_parser("list", help="List recent videos from a YouTube channel or playlist")
    p_list.add_argument("--channel", help="YouTube channel /@handle, /channel/UC..., or playlist URL")
    p_list.add_argument("--channels-file", help="Path to channels.json file")
    p_list.add_argument("--limit", type=int, default=10, help="Max videos per channel")
    p_list.add_argument("--since", help="Only keep videos published on/after YYYY-MM-DD")
    p_list.add_argument("--include-non-podcast", action="store_true", help="Include Shorts and earnings calls")
    p_list.add_argument("--out-csv", help="Write/merge filtered videos directly into a canonical 7-column CSV")
    p_list.add_argument("--new-only", action="store_true", help="Exclude videos already in state.json")
    p_list.add_argument("--state", default=str(DEFAULT_STATE_PATH), help="Path to dedup state JSON")

    p_ep = sub.add_parser("episode", help="Fetch captions, metadata, and chapters for one YouTube video")
    p_ep.add_argument("--url", required=True, help="YouTube video URL")
    p_ep.add_argument("--out", required=True, help="Output directory for source.json and transcript.vtt")
    p_ep.add_argument("--langs", default=",".join(DEFAULT_LANGS), help="Comma-separated caption language preference")
    p_ep.add_argument("--prefer", choices=("manual", "auto"), default="manual", help="Prefer manual or auto captions")
    p_ep.add_argument("--source-id", help="Optional custom source_id")
    p_ep.add_argument("--mark-seen", action="store_true", help="Record video_id in state.json on success")
    p_ep.add_argument("--state", default=str(DEFAULT_STATE_PATH), help="Path to dedup state JSON")

    p_cf = sub.add_parser("channel-fetch", help="Discover latest videos from channel(s) and fetch captions")
    p_cf.add_argument("--channel", help="YouTube channel or playlist URL")
    p_cf.add_argument("--channels-file", help="Path to channels.json file")
    p_cf.add_argument("--out", required=True, help="Parent output directory")
    p_cf.add_argument("--limit", type=int, default=1, help="Max new episodes to fetch per channel")
    p_cf.add_argument("--langs", default=",".join(DEFAULT_LANGS), help="Comma-separated caption language preference")
    p_cf.add_argument("--prefer", choices=("manual", "auto"), default="manual")
    p_cf.add_argument("--state", default=str(DEFAULT_STATE_PATH), help="Path to dedup state JSON")
    p_cf.add_argument("--include-seen", action="store_true", help="Also re-fetch videos already in state.json")

    args = parser.parse_args(argv)
    try:
        if args.mode == "list":
            if not args.channel and not args.channels_file:
                parser.error("Provide --channel or --channels-file")
            state_path = Path(args.state).expanduser()
            seen = load_state(state_path)["seen_videos"] if args.new_only else {}
            targets = (
                [{"name": None, "url": args.channel}]
                if args.channel
                else load_channels_file(Path(args.channels_file))
            )
            results = []
            canonical_rows: list[dict[str, Any]] = []
            seen_ids: set[str] = set()
            for t in targets:
                res = list_channel_videos(t["url"], limit=args.limit, channel_label=t["name"])
                filtered: list[dict[str, Any]] = []
                for v in res["videos"]:
                    if args.new_only and v["video_id"] in seen:
                        continue
                    vid, canon_url = RULES.canonical_url(v.get("url") or v.get("video_id"))
                    pub_date = RULES.normalize_date(v.get("published_at"))
                    skip = RULES.check_filter_rules(
                        title=v.get("title"),
                        url=v.get("url"),
                        video_id=vid,
                        published_at=pub_date,
                        since=args.since,
                        only_youtube=True,
                        exclude_non_podcast=not args.include_non_podcast,
                        min_duration=0,
                    )
                    if skip:
                        continue
                    v["url"] = canon_url or v.get("url")
                    v["published_at"] = pub_date
                    filtered.append(v)
                    if vid and vid not in seen_ids:
                        seen_ids.add(vid)
                        canonical_rows.append(
                            {
                                "date": pub_date,
                                "channel": v.get("channel") or t["name"] or "YouTube",
                                "title": v.get("title") or "",
                                "url": canon_url or "",
                                "note": "",
                                "status": "on_demand",
                                "cards": "",
                            }
                        )
                res["videos"] = filtered
                res["count"] = len(filtered)
                results.append(res)

            out_payload: dict[str, Any] = {"channels": results}
            if args.out_csv:
                csv_out = Path(args.out_csv).expanduser().resolve()
                merged_map: dict[str, dict[str, Any]] = {}
                if csv_out.exists():
                    with csv_out.open("r", encoding="utf-8-sig", newline="") as fh:
                        for old in csv.DictReader(fh):
                            ovid, ourl = RULES.canonical_url(old.get("url"))
                            k = RULES.dedupe_key(ovid, ourl, old.get("title"))
                            merged_map[k] = {c: (old.get(c) or "") for c in RULES.CANONICAL_CSV_COLUMNS}
                            if ourl:
                                merged_map[k]["url"] = ourl
                for row in canonical_rows:
                    vid = RULES.extract_video_id(row["url"])
                    k = RULES.dedupe_key(vid, row["url"], row["title"])
                    if k not in merged_map:
                        merged_map[k] = row
                final_rows = sorted(
                    merged_map.values(),
                    key=lambda r: (r.get("date") or "", r.get("title") or ""),
                    reverse=True,
                )
                RULES.write_canonical_csv(csv_out, final_rows)
                out_payload["out_csv"] = str(csv_out)
                out_payload["csv_row_count"] = len(final_rows)

            print(json.dumps(out_payload, ensure_ascii=False, indent=2))
            return 0

        if args.mode == "episode":
            report = fetch_episode(
                args.url,
                Path(args.out),
                langs=parse_langs(args.langs),
                prefer_manual=(args.prefer == "manual"),
                source_id=args.source_id,
            )
            if args.mark_seen and report["status"] == "ready":
                state_path = Path(args.state).expanduser()
                state = load_state(state_path)
                state["seen_videos"][report["video_id"]] = utc_now()
                save_state(state_path, state)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0

        if args.mode == "channel-fetch":
            if not args.channel and not args.channels_file:
                parser.error("Provide --channel or --channels-file")
            state_path = Path(args.state).expanduser()
            state = load_state(state_path)
            seen = state["seen_videos"]
            targets = (
                [{"name": None, "url": args.channel}]
                if args.channel
                else load_channels_file(Path(args.channels_file))
            )
            parent = Path(args.out)
            reports = []
            errors = []
            for t in targets:
                listing = list_channel_videos(t["url"], limit=max(args.limit * 3, 10), channel_label=t["name"])
                errors.extend(listing["errors"])
                candidates = [
                    v for v in listing["videos"]
                    if args.include_seen or v["video_id"] not in seen
                ][: args.limit]
                for v in candidates:
                    sid = slugify_source_id(v["video_id"], v.get("title"))
                    rep = fetch_episode(
                        v["url"],
                        parent / sid,
                        langs=parse_langs(args.langs),
                        prefer_manual=(args.prefer == "manual"),
                        source_id=sid,
                        channel_override=v.get("channel") or t["name"],
                    )
                    if rep["status"] == "ready":
                        seen[v["video_id"]] = utc_now()
                    reports.append(rep)
            save_state(state_path, state)
            print(json.dumps({"fetched": reports, "errors": errors}, ensure_ascii=False, indent=2))
            return 0
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
