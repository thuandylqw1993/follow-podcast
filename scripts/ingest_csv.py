#!/usr/bin/env python3
"""Import podcast CSV tables into library/watchlist.json and refresh library/CATALOG.md.

Supports both:
  1. Direct YouTube channel export CSVs (e.g., 序号,发布日期,视频标题,视频链接,播放量,时长(秒),频道,...)
  2. Curated Bilibili-to-YouTube trace CSVs (e.g., 序号,发布日期,B站视频标题,BVID,B站链接,来源类型,来源节目/频道,原始来源标题,原始来源链接,匹配可信度)
  3. Generic CSVs with English headers (title, url, published_at, channel)

Never copies raw descriptions, sponsor copy, or transcripts into the public library.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LIBRARY_DIR = SKILL_ROOT / "library"
WATCHLIST_SCHEMA = "1.0"
VERIFIED_CONFIDENCE = {"精确", "较高", "exact", "high"}
NON_PODCAST_TYPES = {"财报电话会", "earnings_call"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def extract_video_id(url: str | None) -> str | None:
    if not url:
        return None
    text = url.strip()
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


def normalize_date(raw: str | None) -> str:
    if not raw:
        return ""
    s = raw.strip()
    m8 = re.fullmatch(r"(\d{4})(\d{2})(\d{2})", s)
    if m8:
        return f"{m8.group(1)}-{m8.group(2)}-{m8.group(3)}"
    m10 = re.match(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m10:
        return f"{int(m10.group(1)):04d}-{int(m10.group(2)):02d}-{int(m10.group(3)):02d}"
    return s


def parse_int(raw: str | None) -> int | None:
    if raw is None:
        return None
    s = re.sub(r"[,\s]", "", str(raw).strip())
    if not s:
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


def make_slug(channel: str, title: str, vid: str | None) -> str:
    base = f"{channel} {title}".lower()
    words = re.findall(r"[a-z0-9]+", base)
    # Keep short, readable slug tokens
    stop = {"the", "and", "for", "with", "how", "why", "what", "you", "your", "are", "that", "this", "from"}
    picked = [w for w in words if w not in stop and len(w) > 1][:4]
    if not picked:
        picked = ["ep"]
    suffix = (vid or "")[:4].lower()
    slug = "-".join(picked)
    if suffix:
        slug = f"{slug}-{suffix}"
    return slug[:48].strip("-")


def detect_schema(fieldnames: list[str]) -> str:
    cols = {c.strip() for c in fieldnames if c}
    if "B站视频标题" in cols or "BVID" in cols or "原始来源链接" in cols:
        return "bilibili_trace"
    if "视频标题" in cols and "视频链接" in cols:
        return "youtube_channel"
    return "generic"


def parse_csv_file(
    csv_path: Path,
    *,
    source_label: str | None = None,
    since: str | None = None,
    only_youtube: bool = True,
    only_verified: bool = True,
    exclude_non_podcast: bool = False,
    min_duration: int = 0,
) -> tuple[str, list[dict[str, Any]], dict[str, int]]:
    rows: list[dict[str, Any]] = []
    stats = {"raw_rows": 0, "kept": 0, "skipped_no_yt": 0, "skipped_unverified": 0, "skipped_date": 0, "skipped_type": 0, "skipped_duration": 0}
    since_norm = normalize_date(since) if since else ""

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            return "unknown", [], stats
        schema = detect_schema(reader.fieldnames)
        for raw in reader:
            stats["raw_rows"] += 1
            if schema == "youtube_channel":
                pub = normalize_date(raw.get("发布日期"))
                title = (raw.get("视频标题") or "").strip()
                yt_url = (raw.get("视频链接") or "").strip()
                vid = extract_video_id(yt_url)
                channel = (raw.get("频道") or source_label or csv_path.stem).strip()
                views = parse_int(raw.get("播放量"))
                duration = parse_int(raw.get("时长(秒)"))
                item: dict[str, Any] = {
                    "video_id": vid,
                    "youtube_url": f"https://www.youtube.com/watch?v={vid}" if vid else (yt_url or None),
                    "title": title,
                    "title_zh": None,
                    "channel": channel,
                    "source_feed": source_label or channel,
                    "published_at": pub,
                    "duration_sec": duration,
                    "views": views,
                    "source_type": "播客/访谈",
                    "bilibili_url": None,
                    "bvid": None,
                    "match_confidence": "精确" if vid else None,
                }
            elif schema == "bilibili_trace":
                pub = normalize_date(raw.get("发布日期"))
                b_title = (raw.get("B站视频标题") or "").strip()
                orig_title = (raw.get("原始来源标题") or raw.get("简介标注的原节目") or "").strip()
                yt_url = (raw.get("原始来源链接") or "").strip()
                vid = extract_video_id(yt_url)
                bvid = (raw.get("BVID") or "").strip() or None
                b_url = (raw.get("B站链接") or "").strip() or None
                src_type = (raw.get("来源类型") or "").strip() or "播客/访谈"
                show = (raw.get("来源节目/频道") or "").strip() or (source_label or "B站AI播客精选")
                conf = (raw.get("匹配可信度") or "").strip() or None
                item = {
                    "video_id": vid,
                    "youtube_url": f"https://www.youtube.com/watch?v={vid}" if vid else None,
                    "title": orig_title or b_title,
                    "title_zh": b_title or None,
                    "channel": show,
                    "source_feed": source_label or "B站AI播客溯源表",
                    "published_at": pub,
                    "duration_sec": None,
                    "views": None,
                    "source_type": src_type,
                    "bilibili_url": b_url,
                    "bvid": bvid,
                    "match_confidence": conf,
                }
            else:
                pub = normalize_date(raw.get("published_at") or raw.get("date"))
                title = (raw.get("title") or "").strip()
                yt_url = (raw.get("youtube_url") or raw.get("url") or "").strip()
                vid = extract_video_id(yt_url)
                channel = (raw.get("channel") or raw.get("show") or source_label or csv_path.stem).strip()
                item = {
                    "video_id": vid,
                    "youtube_url": f"https://www.youtube.com/watch?v={vid}" if vid else (yt_url or None),
                    "title": title,
                    "title_zh": (raw.get("title_zh") or "").strip() or None,
                    "channel": channel,
                    "source_feed": source_label or channel,
                    "published_at": pub,
                    "duration_sec": parse_int(raw.get("duration_sec")),
                    "views": parse_int(raw.get("views")),
                    "source_type": (raw.get("source_type") or "播客/访谈").strip(),
                    "bilibili_url": (raw.get("bilibili_url") or "").strip() or None,
                    "bvid": (raw.get("bvid") or "").strip() or None,
                    "match_confidence": (raw.get("match_confidence") or ("精确" if vid else None)),
                }

            if not item["title"]:
                continue
            if since_norm and item["published_at"] and item["published_at"] < since_norm:
                stats["skipped_date"] += 1
                continue
            if only_youtube and not item["video_id"]:
                stats["skipped_no_yt"] += 1
                continue
            if only_verified and schema == "bilibili_trace" and item["match_confidence"] not in VERIFIED_CONFIDENCE:
                stats["skipped_unverified"] += 1
                continue
            if exclude_non_podcast and item["source_type"] in NON_PODCAST_TYPES:
                stats["skipped_type"] += 1
                continue
            if min_duration and item["duration_sec"] is not None and item["duration_sec"] < min_duration:
                stats["skipped_duration"] += 1
                continue

            item["suggested_slug"] = make_slug(item["channel"], item["title"], item["video_id"])
            rows.append(item)
            stats["kept"] += 1

    return schema, rows, stats


def load_published_video_map(library_dir: Path) -> tuple[dict[str, str], dict[str, Any]]:
    idx_path = library_dir / "index.json"
    if not idx_path.exists():
        return {}, {"schema_version": "3.1", "episodes": [], "cards": []}
    idx = json.loads(idx_path.read_text(encoding="utf-8"))
    vid_to_slug: dict[str, str] = {}
    for ep in idx.get("episodes", []):
        vid = extract_video_id(ep.get("source_url"))
        if vid and ep.get("episode_slug"):
            vid_to_slug[vid] = ep["episode_slug"]
    return vid_to_slug, idx


def merge_items(
    existing: list[dict[str, Any]],
    incoming: list[dict[str, Any]],
    vid_to_slug: dict[str, str],
    limit_per_feed: int = 0,
) -> list[dict[str, Any]]:
    by_key: dict[str, dict[str, Any]] = {}

    def _key(it: dict[str, Any]) -> str:
        if it.get("video_id"):
            return f"yt:{it['video_id']}"
        if it.get("bvid"):
            return f"bvid:{it['bvid']}"
        return f"title:{it.get('title', '').lower()}"

    for src_list in (existing, incoming):
        for it in src_list:
            k = _key(it)
            cur = by_key.get(k)
            if cur is None:
                by_key[k] = dict(it)
            else:
                # Merge complementary metadata without losing verified fields
                for field in ("title_zh", "bilibili_url", "bvid", "duration_sec", "views"):
                    if not cur.get(field) and it.get(field):
                        cur[field] = it[field]
                if it.get("published_at") and (not cur.get("published_at") or it["published_at"] > cur["published_at"]):
                    cur["published_at"] = it["published_at"]
                if it.get("match_confidence") in ("精确", "exact"):
                    cur["match_confidence"] = it["match_confidence"]

    merged = list(by_key.values())
    merged.sort(key=lambda x: (x.get("published_at") or "", x.get("views") or 0), reverse=True)

    if limit_per_feed > 0:
        counts: dict[str, int] = {}
        trimmed: list[dict[str, Any]] = []
        for it in merged:
            feed = it.get("source_feed") or it.get("channel") or "other"
            # Always keep published items regardless of cap
            vid = it.get("video_id")
            is_pub = bool(vid and vid in vid_to_slug)
            if is_pub or counts.get(feed, 0) < limit_per_feed:
                trimmed.append(it)
                if not is_pub:
                    counts[feed] = counts.get(feed, 0) + 1
        merged = trimmed

    for it in merged:
        vid = it.get("video_id")
        if vid and vid in vid_to_slug:
            it["status"] = "published"
            it["episode_slug"] = vid_to_slug[vid]
        else:
            it["status"] = "queued"
            it["episode_slug"] = None
    return merged


def _load_publish_module():
    pub_path = Path(__file__).resolve().parent / "publish_to_library.py"
    spec = importlib.util.spec_from_file_location("publish_to_library", pub_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ingest_csvs(
    csv_paths: list[Path],
    library_dir: Path,
    *,
    labels: list[str] | None = None,
    since: str | None = None,
    only_youtube: bool = True,
    only_verified: bool = True,
    exclude_non_podcast: bool = False,
    min_duration: int = 0,
    limit_per_feed: int = 0,
    replace: bool = False,
) -> dict[str, Any]:
    library_dir.mkdir(parents=True, exist_ok=True)
    wl_path = library_dir / "watchlist.json"
    existing_items: list[dict[str, Any]] = []
    if not replace and wl_path.exists():
        old = json.loads(wl_path.read_text(encoding="utf-8"))
        existing_items = old.get("items", [])

    incoming: list[dict[str, Any]] = []
    feed_reports: list[dict[str, Any]] = []
    for i, path in enumerate(csv_paths):
        lbl = labels[i] if labels and i < len(labels) else None
        schema, parsed, st = parse_csv_file(
            path,
            source_label=lbl,
            since=since,
            only_youtube=only_youtube,
            only_verified=only_verified,
            exclude_non_podcast=exclude_non_podcast,
            min_duration=min_duration,
        )
        incoming.extend(parsed)
        feed_reports.append({"file": path.name, "schema": schema, **st})

    vid_to_slug, idx_doc = load_published_video_map(library_dir)
    merged = merge_items(existing_items, incoming, vid_to_slug, limit_per_feed=limit_per_feed)

    feeds = sorted({it.get("source_feed") or it.get("channel") or "other" for it in merged})
    published_cnt = sum(1 for it in merged if it.get("status") == "published")
    queued_cnt = sum(1 for it in merged if it.get("status") != "published")

    wl_doc = {
        "schema_version": WATCHLIST_SCHEMA,
        "updated_at": _now_iso(),
        "total_items": len(merged),
        "published_count": published_cnt,
        "queued_count": queued_cnt,
        "feeds": feeds,
        "items": merged,
    }
    wl_path.write_text(json.dumps(wl_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Refresh library/CATALOG.md immediately using publish_to_library
    pub_mod = _load_publish_module()
    catalog_path = library_dir / "CATALOG.md"
    catalog_path.write_text(pub_mod.render_catalog_md(idx_doc, watchlist=wl_doc), encoding="utf-8")

    return {
        "status": "updated",
        "watchlist_path": str(wl_path),
        "catalog_path": str(catalog_path),
        "total_items": len(merged),
        "published_count": published_cnt,
        "queued_count": queued_cnt,
        "feeds": feeds,
        "imports": feed_reports,
        "next_step": "python3 scripts/ingest_csv.py pick --limit 2",
    }


def pick_next(library_dir: Path, limit: int = 3, feed: str | None = None) -> list[dict[str, Any]]:
    wl_path = library_dir / "watchlist.json"
    if not wl_path.exists():
        return []
    wl = json.loads(wl_path.read_text(encoding="utf-8"))
    queued = [
        it
        for it in wl.get("items", [])
        if it.get("status") == "queued"
        and it.get("youtube_url")
        and (not feed or feed.lower() in (it.get("source_feed") or "").lower() or feed.lower() in (it.get("channel") or "").lower())
    ]
    # Round-robin across source feeds so each channel gets balanced picks
    by_feed: dict[str, list[dict[str, Any]]] = {}
    for it in queued:
        by_feed.setdefault(it.get("source_feed") or "other", []).append(it)

    picked: list[dict[str, Any]] = []
    feed_keys = list(by_feed.keys())
    idx = 0
    while len(picked) < limit and any(by_feed.values()):
        fk = feed_keys[idx % len(feed_keys)]
        if by_feed[fk]:
            ep = by_feed[fk].pop(0)
            slug = ep.get("suggested_slug") or f"ep-{(ep.get('video_id') or 'x')[:6]}"
            picked.append(
                {
                    "slug": slug,
                    "published_at": ep.get("published_at"),
                    "source_feed": ep.get("source_feed"),
                    "channel": ep.get("channel"),
                    "title": ep.get("title"),
                    "title_zh": ep.get("title_zh"),
                    "youtube_url": ep.get("youtube_url"),
                    "fetch_cmd": f'python3 scripts/fetch_youtube.py episode --url "{ep["youtube_url"]}" --out work/{slug} --source-id {slug}',
                }
            )
        idx += 1
    return picked


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_imp = sub.add_parser("import", help="Import one or more CSVs into library/watchlist.json and update CATALOG.md")
    p_imp.add_argument("csv_files", nargs="*", help="CSV file paths (positional)")
    p_imp.add_argument("--csv", action="append", default=[], help="CSV file path (repeatable)")
    p_imp.add_argument("--label", action="append", help="Optional feed display label matching each CSV")
    p_imp.add_argument("--library", default=str(DEFAULT_LIBRARY_DIR), help="Public library directory")
    p_imp.add_argument("--since", help="Only keep rows on/after YYYY-MM-DD (e.g. 2026-10-01)")
    p_imp.add_argument("--include-no-youtube", action="store_true", help="Also keep rows without a YouTube URL")
    p_imp.add_argument("--include-unverified", action="store_true", help="Include 需核对 matches from trace CSVs")
    p_imp.add_argument("--exclude-non-podcast", action="store_true", help="Skip 财报电话会 rows")
    p_imp.add_argument("--min-duration", type=int, default=0, help="Minimum duration in seconds when duration is present")
    p_imp.add_argument("--limit-per-feed", type=int, default=0, help="Max queued items kept per feed (0 = unlimited)")
    p_imp.add_argument("--replace", action="store_true", help="Replace existing watchlist instead of merging")

    p_pick = sub.add_parser("pick", help="Suggest the next queued episodes to fetch and turn into story cards")
    p_pick.add_argument("--library", default=str(DEFAULT_LIBRARY_DIR), help="Public library directory")
    p_pick.add_argument("--limit", type=int, default=3, help="Number of episodes to pick")
    p_pick.add_argument("--feed", help="Filter by feed/channel keyword")

    args = parser.parse_args(argv)
    if args.cmd == "import":
        all_csvs = list(args.csv_files) + list(args.csv)
        if not all_csvs:
            p_imp.error("at least one CSV file path is required (positional or --csv)")
        res = ingest_csvs(
            [Path(p).expanduser().resolve() for p in all_csvs],
            Path(args.library).expanduser().resolve(),
            labels=args.label,
            since=args.since,
            only_youtube=not args.include_no_youtube,
            only_verified=not args.include_unverified,
            exclude_non_podcast=args.exclude_non_podcast,
            min_duration=args.min_duration,
            limit_per_feed=args.limit_per_feed,
            replace=args.replace,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    picks = pick_next(Path(args.library).expanduser().resolve(), limit=max(1, args.limit), feed=args.feed)
    print(json.dumps({"picks": picks}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
