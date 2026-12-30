#!/usr/bin/env python3
"""Import podcast URL CSVs using unified rules into library/watchlist.json, library/catalog.csv & library/CATALOG.md.

Primary canonical format (7 columns, 1:1 synced with library/CATALOG.md):
  date, channel, title, url, note, status, cards

Also auto-detects and strips redundant columns on the fly from:
  - Minimal URL-only CSVs (just `url` or `链接`)
  - Direct YouTube channel export CSVs (auto-drops raw 简介 / 播放量 / 序号)
  - Curated Bilibili-to-YouTube trace CSVs (auto-drops BVID / 置信度 / 溯源方式)
  - Generic English/Chinese header CSVs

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

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LIBRARY_DIR = SKILL_ROOT / "library"
WATCHLIST_SCHEMA = "2.0"


def _load_sibling_module(name: str, filename: str):
    mod_path = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(name, mod_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RULES = _load_sibling_module("catalog_rules", "catalog_rules.py")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def make_slug(channel: str, title: str, vid: str | None, url: str | None = None) -> str:
    plat, pid = RULES.extract_platform_id(url)
    base = f"{channel} {title}".lower()
    words = re.findall(r"[a-z0-9]+", base)
    stop = {"the", "and", "for", "with", "how", "why", "what", "you", "your", "are", "that", "this", "from", "bilibili", "xiaoyuzhou"}
    picked = [w for w in words if w not in stop and len(w) > 1][:4]
    if not picked:
        if plat == "bilibili":
            picked = ["bili"]
        elif plat == "xiaoyuzhou":
            picked = ["xyz"]
        else:
            picked = ["ep"]
    raw_id = vid or pid or ""
    suffix = raw_id[:8].lower() if plat in ("bilibili", "xiaoyuzhou") else raw_id[:4].lower()
    slug = "-".join(picked)
    if suffix and suffix not in slug:
        slug = f"{slug}-{suffix}"
    return slug[:48].strip("-")


def _default_title(url: str | None, vid: str | None) -> str:
    if vid:
        return f"YouTube {vid}"
    plat, pid = RULES.extract_platform_id(url)
    if plat == "bilibili" and pid:
        return f"Bilibili {pid}"
    if plat == "xiaoyuzhou" and pid:
        return f"小宇宙 {pid[:8]}"
    return ""


def _build_fetch_cmd(url: str | None, slug: str) -> str:
    if not url:
        return ""
    plat = RULES.detect_platform(url)
    if plat in ("bilibili", "xiaoyuzhou"):
        return f'python3 scripts/fetch_cn_podcast.py episode --url "{url}" --out work/{slug} --source-id {slug}'
    return f'python3 scripts/fetch_youtube.py episode --url "{url}" --out work/{slug} --source-id {slug}'


def detect_schema(fieldnames: list[str]) -> str:
    cols = {c.strip() for c in fieldnames if c}
    if {"url"} <= cols and ({"date", "channel", "title"} & cols or cols <= set(RULES.CANONICAL_CSV_COLUMNS)):
        return "canonical"
    if "B站视频标题" in cols or "BVID" in cols or "原始来源链接" in cols:
        return "bilibili_trace"
    if "视频标题" in cols and "视频链接" in cols:
        return "youtube_channel"
    return "generic"


def _first(raw: dict[str, Any], *keys: str) -> str:
    for k in keys:
        val = raw.get(k)
        if val is not None and str(val).strip():
            return str(val).strip()
    return ""


def parse_csv_file(
    csv_path: Path,
    *,
    source_label: str | None = None,
    since: str | None = None,
    only_youtube: bool = False,
    only_supported: bool = True,
    only_verified: bool = True,
    exclude_non_podcast: bool = True,
    min_duration: int = RULES.DEFAULT_MIN_DURATION_SEC,
) -> tuple[str, list[dict[str, Any]], dict[str, int]]:
    rows: list[dict[str, Any]] = []
    stats = {
        "raw_rows": 0,
        "kept": 0,
        "skipped_no_yt": 0,
        "skipped_short_url": 0,
        "skipped_unverified": 0,
        "skipped_date": 0,
        "skipped_type": 0,
        "skipped_duration": 0,
        "skipped_missing": 0,
    }

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            return "unknown", [], stats
        schema = detect_schema(reader.fieldnames)
        for raw in reader:
            stats["raw_rows"] += 1
            if schema == "canonical":
                raw_url = _first(raw, "url")
                vid, url = RULES.canonical_url(raw_url)
                plat, pid = RULES.extract_platform_id(url)
                pub = RULES.normalize_date(_first(raw, "date"))
                ch = _first(raw, "channel") or (source_label or csv_path.stem)
                title = _first(raw, "title")
                note = _first(raw, "note")
                cover_url = _first(raw, "cover_url", "封面链接") or None
                item: dict[str, Any] = {
                    "video_id": vid,
                    "media_id": vid or pid,
                    "platform": plat or RULES.detect_platform(url),
                    "youtube_url": url if vid else None,
                    "url": url,
                    "title": title or note or _default_title(url, vid),
                    "title_zh": note or None,
                    "note": note or None,
                    "channel": ch,
                    "source_feed": source_label or ch,
                    "published_at": pub,
                    "duration_sec": RULES.parse_int(_first(raw, "duration_sec", "时长(秒)")),
                    "source_type": "播客/访谈",
                    "bilibili_url": url if plat == "bilibili" else (_first(raw, "bilibili_url", "B站链接") or None),
                    "cover_url": cover_url,
                    "match_confidence": "精确" if (vid or pid) else None,
                }
            elif schema == "youtube_channel":
                raw_url = _first(raw, "视频链接")
                vid, url = RULES.canonical_url(raw_url)
                plat, pid = RULES.extract_platform_id(url)
                pub = RULES.normalize_date(_first(raw, "发布日期"))
                title = _first(raw, "视频标题")
                ch = _first(raw, "频道") or (source_label or csv_path.stem)
                duration = RULES.parse_int(raw.get("时长(秒)"))
                item = {
                    "video_id": vid,
                    "media_id": vid or pid,
                    "platform": plat or RULES.detect_platform(url),
                    "youtube_url": url if vid else None,
                    "url": url,
                    "title": title,
                    "title_zh": None,
                    "note": None,
                    "channel": ch,
                    "source_feed": source_label or ch,
                    "published_at": pub,
                    "duration_sec": duration,
                    "source_type": "播客/访谈",
                    "bilibili_url": url if plat == "bilibili" else None,
                    "cover_url": _first(raw, "cover_url", "封面链接") or None,
                    "match_confidence": "精确" if (vid or pid) else None,
                }
            elif schema == "bilibili_trace":
                raw_url = _first(raw, "原始来源链接")
                vid, url = RULES.canonical_url(raw_url)
                plat, pid = RULES.extract_platform_id(url)
                pub = RULES.normalize_date(_first(raw, "发布日期"))
                b_title = _first(raw, "B站视频标题")
                orig_title = _first(raw, "原始来源标题", "简介标注的原节目")
                b_url = _first(raw, "B站链接") or None
                src_type = _first(raw, "来源类型") or "播客/访谈"
                ch = _first(raw, "来源节目/频道") or (source_label or "AI播客中文精选")
                conf = _first(raw, "匹配可信度") or None
                item = {
                    "video_id": vid,
                    "media_id": vid or pid,
                    "platform": plat or RULES.detect_platform(url),
                    "youtube_url": url if vid else None,
                    "url": url,
                    "title": orig_title or b_title,
                    "title_zh": b_title or None,
                    "note": b_title or None,
                    "channel": ch,
                    "source_feed": source_label or "AI 播客中文精选",
                    "published_at": pub,
                    "duration_sec": None,
                    "source_type": src_type,
                    "bilibili_url": b_url,
                    "cover_url": _first(raw, "cover_url", "封面链接") or None,
                    "match_confidence": conf,
                }
            else:
                raw_url = _first(raw, "url", "youtube_url", "链接", "原链接", "网址", "小宇宙链接", "B站链接")
                vid, url = RULES.canonical_url(raw_url)
                plat, pid = RULES.extract_platform_id(url)
                pub = RULES.normalize_date(_first(raw, "date", "published_at", "发布日期", "日期"))
                title = _first(raw, "title", "标题", "播客标题")
                note = _first(raw, "note", "title_zh", "中文标题", "看点", "备注")
                ch = _first(raw, "channel", "show", "频道", "节目", "UP主") or (source_label or csv_path.stem)
                item = {
                    "video_id": vid,
                    "media_id": vid or pid,
                    "platform": plat or RULES.detect_platform(url),
                    "youtube_url": url if vid else None,
                    "url": url,
                    "title": title or note or _default_title(url, vid),
                    "title_zh": note or None,
                    "note": note or None,
                    "channel": ch,
                    "source_feed": source_label or ch,
                    "published_at": pub,
                    "duration_sec": RULES.parse_int(_first(raw, "duration_sec", "时长(秒)")),
                    "source_type": _first(raw, "source_type", "来源类型") or "播客/访谈",
                    "bilibili_url": url if plat == "bilibili" else (_first(raw, "bilibili_url", "B站链接") or None),
                    "cover_url": _first(raw, "cover_url", "封面链接") or None,
                    "match_confidence": _first(raw, "match_confidence", "匹配可信度") or ("精确" if (vid or pid) else None),
                }

            reason = RULES.check_filter_rules(
                title=item["title"],
                url=raw_url,
                video_id=item["video_id"],
                published_at=item["published_at"],
                duration_sec=item["duration_sec"],
                source_type=item["source_type"],
                match_confidence=item["match_confidence"],
                require_verified_confidence=(only_verified and schema == "bilibili_trace"),
                since=since,
                only_youtube=only_youtube,
                only_supported_platforms=only_supported,
                exclude_non_podcast=exclude_non_podcast,
                min_duration=min_duration,
            )
            if reason:
                key_map = {
                    "missing_title": "skipped_missing",
                    "short_url": "skipped_short_url",
                    "no_youtube": "skipped_no_yt",
                    "unverified": "skipped_unverified",
                    "non_podcast": "skipped_type",
                    "before_since": "skipped_date",
                    "too_short": "skipped_duration",
                }
                stats[key_map[reason]] += 1
                continue

            item["suggested_slug"] = make_slug(item["channel"], item["title"], item["video_id"], item.get("url"))
            rows.append(item)
            stats["kept"] += 1

    return schema, rows, stats


def load_published_video_map(library_dir: Path) -> tuple[dict[str, str], dict[str, Any]]:
    idx_path = library_dir / "index.json"
    if not idx_path.exists():
        return {}, {
            "schema_version": "3.1",
            "updated_at": _now_iso(),
            "episode_count": 0,
            "total_question_cards": 0,
            "total_narrative_cards": 0,
            "all_tags": [],
            "episodes": [],
        }
    idx = json.loads(idx_path.read_text(encoding="utf-8"))
    key_to_slug: dict[str, str] = {}
    for ep in idx.get("episodes", []):
        slug = ep.get("episode_slug")
        if not slug:
            continue
        vid, url = RULES.canonical_url(ep.get("source_url"))
        if vid:
            key_to_slug[vid] = slug
            key_to_slug[f"yt:{vid}"] = slug
        if url:
            key_to_slug[RULES.dedupe_key(vid, url, None)] = slug
    return key_to_slug, idx


def merge_items(
    existing: list[dict[str, Any]],
    incoming: list[dict[str, Any]],
    vid_to_slug: dict[str, str],
    limit_per_feed: int = 0,
) -> list[dict[str, Any]]:
    by_key: dict[str, dict[str, Any]] = {}

    for src_list in (existing, incoming):
        for it in src_list:
            raw_u = it.get("url") or it.get("youtube_url")
            vid, canon_u = RULES.canonical_url(raw_u)
            vid = it.get("video_id") or vid
            if vid and not canon_u:
                canon_u = f"https://www.youtube.com/watch?v={vid}"
            plat, pid = RULES.extract_platform_id(canon_u)
            k = RULES.dedupe_key(vid, canon_u, it.get("title"))
            cur = by_key.get(k)
            if cur is None:
                clean = dict(it)
                clean["video_id"] = vid
                clean["media_id"] = vid or pid or it.get("media_id")
                clean["platform"] = plat or it.get("platform") or RULES.detect_platform(canon_u)
                clean["url"] = canon_u
                clean["youtube_url"] = f"https://www.youtube.com/watch?v={vid}" if vid else None
                by_key[k] = clean
            else:
                # Merge complementary metadata cleanly
                for field in ("note", "title_zh", "bilibili_url", "cover_url", "duration_sec"):
                    if not cur.get(field) and it.get(field):
                        cur[field] = it[field]
                if not cur.get("note") and cur.get("title_zh"):
                    cur["note"] = cur["title_zh"]
                if not cur.get("title_zh") and cur.get("note"):
                    cur["title_zh"] = cur["note"]
                # Prefer real title over placeholder "YouTube <id>" / "Bilibili <id>" / "小宇宙 <id>"
                cur_t = cur.get("title") or ""
                in_t = it.get("title") or ""
                if (
                    cur_t.startswith(("YouTube ", "Bilibili ", "小宇宙 "))
                    and in_t
                    and not in_t.startswith(("YouTube ", "Bilibili ", "小宇宙 "))
                ):
                    cur["title"] = in_t
                if it.get("published_at") and (not cur.get("published_at") or it["published_at"] > cur["published_at"]):
                    cur["published_at"] = it["published_at"]

    merged = list(by_key.values())
    merged.sort(key=lambda x: (x.get("published_at") or "", x.get("title") or ""), reverse=True)

    def _matched_slug(item: dict[str, Any]) -> str | None:
        v = item.get("video_id")
        u = item.get("url") or item.get("youtube_url")
        mk = RULES.dedupe_key(v, u, item.get("title"))
        return vid_to_slug.get(mk) or (vid_to_slug.get(v) if v else None)

    if limit_per_feed > 0:
        counts: dict[str, int] = {}
        trimmed: list[dict[str, Any]] = []
        for it in merged:
            feed = it.get("source_feed") or it.get("channel") or "other"
            is_pub = bool(_matched_slug(it))
            if is_pub or counts.get(feed, 0) < limit_per_feed:
                trimmed.append(it)
                if not is_pub:
                    counts[feed] = counts.get(feed, 0) + 1
        merged = trimmed

    # Keep only slim, public-safe fields in watchlist.json
    slimmed: list[dict[str, Any]] = []
    for it in merged:
        vid = it.get("video_id")
        canon_u = it.get("url") or it.get("youtube_url")
        plat = it.get("platform") or RULES.detect_platform(canon_u)
        slug = _matched_slug(it)
        is_pub = bool(slug)
        note = it.get("note") or it.get("title_zh") or None
        entry: dict[str, Any] = {
            "video_id": vid,
            "youtube_url": it.get("youtube_url") if vid else None,
            "url": canon_u,
            "platform": plat,
            "title": it.get("title"),
            "title_zh": note,
            "note": note,
            "channel": it.get("channel"),
            "source_feed": it.get("source_feed") or it.get("channel"),
            "published_at": it.get("published_at") or "",
            "bilibili_url": it.get("bilibili_url"),
            "suggested_slug": it.get("suggested_slug") or make_slug(it.get("channel") or "", it.get("title") or "", vid, canon_u),
            "status": "published" if is_pub else "on_demand",
            "episode_slug": slug,
        }
        if it.get("cover_url"):
            entry["cover_url"] = it["cover_url"]
        slimmed.append(entry)
    return slimmed


def ingest_csvs(
    csv_paths: list[Path],
    library_dir: Path,
    *,
    labels: list[str] | None = None,
    since: str | None = None,
    only_youtube: bool = False,
    only_supported: bool = True,
    only_verified: bool = True,
    exclude_non_podcast: bool = True,
    min_duration: int = RULES.DEFAULT_MIN_DURATION_SEC,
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
            only_supported=only_supported,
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

    # Sync BOTH library/CATALOG.md AND library/catalog.csv from the same canonical rows
    pub_mod = _load_sibling_module("publish_to_library", "publish_to_library.py")
    catalog_md_path, catalog_csv_path = pub_mod.sync_catalog_outputs(library_dir, idx_doc, watchlist=wl_doc)

    return {
        "status": "updated",
        "watchlist_path": str(wl_path),
        "catalog_path": str(catalog_md_path),
        "catalog_csv_path": str(catalog_csv_path),
        "total_items": len(merged),
        "published_count": published_cnt,
        "queued_count": queued_cnt,
        "feeds": feeds,
        "imports": feed_reports,
        "next_step": "python3 scripts/ingest_csv.py pick --limit 2",
    }


def normalize_csvs(
    csv_paths: list[Path],
    out_csv: Path,
    *,
    labels: list[str] | None = None,
    since: str | None = None,
    only_youtube: bool = False,
    only_supported: bool = True,
    only_verified: bool = True,
    exclude_non_podcast: bool = True,
    min_duration: int = RULES.DEFAULT_MIN_DURATION_SEC,
    limit_per_feed: int = 0,
) -> dict[str, Any]:
    incoming: list[dict[str, Any]] = []
    reports: list[dict[str, Any]] = []
    for i, path in enumerate(csv_paths):
        lbl = labels[i] if labels and i < len(labels) else None
        schema, parsed, st = parse_csv_file(
            path,
            source_label=lbl,
            since=since,
            only_youtube=only_youtube,
            only_supported=only_supported,
            only_verified=only_verified,
            exclude_non_podcast=exclude_non_podcast,
            min_duration=min_duration,
        )
        incoming.extend(parsed)
        reports.append({"file": path.name, "schema": schema, **st})

    merged = merge_items([], incoming, {}, limit_per_feed=limit_per_feed)
    rows = [
        {
            "date": it.get("published_at") or "",
            "channel": it.get("channel") or "",
            "title": it.get("title") or "",
            "url": it.get("url") or it.get("youtube_url") or "",
            "note": it.get("note") or "",
            "status": "on_demand",
            "cards": "",
        }
        for it in merged
    ]
    RULES.write_canonical_csv(out_csv, rows)
    return {
        "status": "normalized",
        "out_csv": str(out_csv),
        "columns": list(RULES.CANONICAL_CSV_COLUMNS),
        "row_count": len(rows),
        "imports": reports,
    }


def pick_next(library_dir: Path, limit: int = 3, feed: str | None = None) -> list[dict[str, Any]]:
    wl_path = library_dir / "watchlist.json"
    if not wl_path.exists():
        return []
    wl = json.loads(wl_path.read_text(encoding="utf-8"))
    queued = [
        it
        for it in wl.get("items", [])
        if it.get("status") in ("on_demand", "queued")
        and (it.get("url") or it.get("youtube_url"))
        and (
            not feed
            or feed.lower() in (it.get("source_feed") or "").lower()
            or feed.lower() in (it.get("channel") or "").lower()
            or feed.lower() in (it.get("platform") or "").lower()
        )
    ]
    by_feed: dict[str, list[dict[str, Any]]] = {}
    for it in queued:
        by_feed.setdefault(it.get("source_feed") or it.get("channel") or "other", []).append(it)

    picked: list[dict[str, Any]] = []
    feed_keys = list(by_feed.keys())
    idx = 0
    while len(picked) < limit and any(by_feed.values()):
        fk = feed_keys[idx % len(feed_keys)]
        if by_feed[fk]:
            ep = by_feed[fk].pop(0)
            ep_url = ep.get("url") or ep.get("youtube_url") or ""
            slug = ep.get("suggested_slug") or make_slug(ep.get("channel") or "", ep.get("title") or "", ep.get("video_id"), ep_url)
            picked.append(
                {
                    "slug": slug,
                    "platform": ep.get("platform") or RULES.detect_platform(ep_url),
                    "date": ep.get("published_at"),
                    "channel": ep.get("channel"),
                    "title": ep.get("title"),
                    "note": ep.get("note") or ep.get("title_zh"),
                    "url": ep_url,
                    "fetch_cmd": _build_fetch_cmd(ep_url, slug),
                }
            )
        idx += 1
    return picked


def _add_filter_args(subparser: argparse.ArgumentParser) -> None:
    subparser.add_argument("csv_files", nargs="*", help="CSV file paths (positional)")
    subparser.add_argument("--csv", action="append", default=[], help="CSV file path (repeatable)")
    subparser.add_argument("--label", action="append", help="Optional feed display label matching each CSV")
    subparser.add_argument("--since", help="Only keep rows on/after YYYY-MM-DD (e.g. 2026-10-01)")
    subparser.add_argument("--only-youtube", action="store_true", help="Restrict import to YouTube URLs only (default supports YouTube, Bilibili & Xiaoyuzhou)")
    subparser.add_argument("--include-no-youtube", action="store_true", help="Keep rows from any web URL or without a recognized platform ID")
    subparser.add_argument("--include-unverified", action="store_true", help="Include 需核对 matches from trace CSVs")
    subparser.add_argument(
        "--exclude-non-podcast",
        action="store_true",
        default=True,
        help="Skip Shorts and earnings calls (enabled by default)",
    )
    subparser.add_argument(
        "--include-non-podcast",
        action="store_true",
        help="Include Shorts and earnings calls",
    )
    subparser.add_argument(
        "--min-duration",
        type=int,
        default=RULES.DEFAULT_MIN_DURATION_SEC,
        help=f"Minimum duration in seconds when duration is present (default {RULES.DEFAULT_MIN_DURATION_SEC}; 0 = disable)",
    )
    subparser.add_argument("--limit-per-feed", type=int, default=0, help="Max queued items kept per feed (0 = unlimited)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_imp = sub.add_parser("import", help="Import CSV(s) into library/watchlist.json, library/catalog.csv & CATALOG.md")
    _add_filter_args(p_imp)
    p_imp.add_argument("--library", default=str(DEFAULT_LIBRARY_DIR), help="Public library directory")
    p_imp.add_argument("--replace", action="store_true", help="Replace existing watchlist instead of merging")

    p_norm = sub.add_parser("normalize", help="Convert messy CSV(s) into the canonical 7-column simplified CSV")
    _add_filter_args(p_norm)
    p_norm.add_argument("--out", required=True, help="Output canonical 7-column CSV path")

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
            only_youtube=args.only_youtube,
            only_supported=not args.include_no_youtube,
            only_verified=not args.include_unverified,
            exclude_non_podcast=not args.include_non_podcast,
            min_duration=args.min_duration,
            limit_per_feed=args.limit_per_feed,
            replace=args.replace,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "normalize":
        all_csvs = list(args.csv_files) + list(args.csv)
        if not all_csvs:
            p_norm.error("at least one CSV file path is required (positional or --csv)")
        res = normalize_csvs(
            [Path(p).expanduser().resolve() for p in all_csvs],
            Path(args.out).expanduser().resolve(),
            labels=args.label,
            since=args.since,
            only_youtube=args.only_youtube,
            only_supported=not args.include_no_youtube,
            only_verified=not args.include_unverified,
            exclude_non_podcast=not args.include_non_podcast,
            min_duration=args.min_duration,
            limit_per_feed=args.limit_per_feed,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "pick":
        picks = pick_next(Path(args.library).expanduser().resolve(), limit=args.limit, feed=args.feed)
        print(json.dumps({"picks": picks}, ensure_ascii=False, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
