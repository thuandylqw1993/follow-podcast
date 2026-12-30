#!/usr/bin/env python3
"""Fetch public metadata, official covers, and episode lists for Bilibili & Xiaoyuzhou podcasts.

Zero external dependencies (Python 3.9+ standard library only).

Why metadata + user transcript?
  - Xiaoyuzhou (小宇宙) and unauthenticated Bilibili (B站) expose reliable public episode
    metadata (title, show/UP name, exact publish date, duration, official cover URL),
    but do not expose open full-text transcripts without login/ASR.
  - This script fetches clean metadata + covers for the public on-demand catalog (`list`),
    and stages `work/<slug>/source.json` + optional user-provided transcript (`.docx`,
    `.txt`, `.md`, `.vtt`, `.srt` from 飞书妙记 / 通义听悟 / Word) for ready story cards (`episode`).

Usage:
  # 1. Fetch a Xiaoyuzhou podcast show page or Bilibili UP space -> canonical CSV
  python3 scripts/fetch_cn_podcast.py list --url "https://www.xiaoyuzhoufm.com/podcast/<pid>" --out work/imports/xyz.csv --limit 15
  python3 scripts/fetch_cn_podcast.py list --url "https://space.bilibili.com/<mid>" --out work/imports/bili.csv --limit 15
  python3 scripts/fetch_cn_podcast.py list --urls-file work/imports/cn_urls.txt --out work/imports/cn_batch.csv

  # 2. Stage a single Bilibili or Xiaoyuzhou episode (optionally pairing a local transcript)
  python3 scripts/fetch_cn_podcast.py episode --url "https://www.xiaoyuzhoufm.com/episode/<eid>" --out work/my-ep --transcript ~/Downloads/ep.docx
  python3 scripts/fetch_cn_podcast.py episode --url "https://www.bilibili.com/video/BV1xx411c7mD" --out work/my-bili --transcript ~/Downloads/bili.txt
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import importlib.util
import json
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
CN_TZ = timezone(timedelta(hours=8))

# Standard Bilibili WBI mixin permutation table (public web API spec)
_WBI_MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35,
    27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13,
    37, 48, 7, 16, 24, 55, 40, 61, 26, 17, 0, 1, 60, 51, 30, 4,
    22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11, 36, 20, 34, 44, 52,
]


def _load_catalog_rules():
    rules_path = Path(__file__).resolve().parent / "catalog_rules.py"
    spec = importlib.util.spec_from_file_location("catalog_rules", rules_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RULES = _load_catalog_rules()


def _http_get(
    url: str,
    *,
    referer: str | None = None,
    timeout: int = 20,
    extra_headers: dict[str, str] | None = None,
) -> tuple[str, bytes]:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }
    if referer:
        headers["Referer"] = referer
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.geturl(), resp.read()


def _https_url(url: str | None) -> str | None:
    if not url:
        return None
    s = str(url).strip()
    if s.startswith("//"):
        return "https:" + s
    if s.startswith("http://"):
        return "https://" + s[len("http://") :]
    return s if s.startswith("https://") else None


def _iso_to_cn_date(raw: str | None) -> str:
    if not raw:
        return ""
    s = str(raw).strip()
    if not s:
        return ""
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone(CN_TZ)
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        return RULES.normalize_date(s)


def _ts_to_cn_date(ts: Any) -> str:
    try:
        val = int(ts)
        if val <= 0:
            return ""
        return datetime.fromtimestamp(val, tz=CN_TZ).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OSError):
        return ""


def _parse_mmss_duration(raw: Any) -> int | None:
    if isinstance(raw, (int, float)):
        return int(raw) if raw >= 0 else None
    s = str(raw or "").strip()
    if not s:
        return None
    if s.isdigit():
        return int(s)
    parts = s.split(":")
    try:
        nums = [int(p) for p in parts]
        if len(nums) == 2:
            return nums[0] * 60 + nums[1]
        if len(nums) == 3:
            return nums[0] * 3600 + nums[1] * 60 + nums[2]
    except ValueError:
        return None
    return None


def extract_next_data(page_html: str) -> dict[str, Any] | None:
    """Extract Next.js __NEXT_DATA__ JSON payload from an HTML document."""
    m = re.search(
        r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>',
        page_html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if not m:
        return None
    try:
        return json.loads(html.unescape(m.group(1).strip()))
    except json.JSONDecodeError:
        return None


def _extract_meta_tag(page_html: str, prop: str) -> str | None:
    patterns = [
        rf'<meta[^>]+(?:property|name)=["\']{re.escape(prop)}["\'][^>]+content=["\']([^"\']+)["\']',
        rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{re.escape(prop)}["\']',
    ]
    for pat in patterns:
        m = re.search(pat, page_html, flags=re.IGNORECASE)
        if m:
            return html.unescape(m.group(1).strip())
    return None


def parse_xiaoyuzhou_episode_html(page_html: str, url: str) -> dict[str, Any]:
    """Parse a Xiaoyuzhou episode HTML page into normalized metadata (offline-testable)."""
    eid = RULES.extract_xiaoyuzhou_episode_id(url)
    nd = extract_next_data(page_html)
    ep = ((nd or {}).get("props") or {}).get("pageProps", {}).get("episode") or {}
    pod = ep.get("podcast") or {}

    if not eid:
        eid = (ep.get("eid") or "").strip().lower() or None

    title = (ep.get("title") or _extract_meta_tag(page_html, "og:title") or "").strip()
    show_name = (pod.get("title") or "").strip()
    if not show_name and " - " in title:
        # Fallback when only og:title "单集标题 - 节目名 | 小宇宙" is available
        cleaned = re.sub(r"\s*[|｜]\s*小宇宙.*$", "", title)
        if " - " in cleaned:
            t_part, s_part = cleaned.rsplit(" - ", 1)
            title, show_name = t_part.strip(), s_part.strip()

    cover = _https_url(
        ((ep.get("image") or {}).get("picUrl"))
        or ((pod.get("image") or {}).get("picUrl"))
        or _extract_meta_tag(page_html, "og:image")
    )
    pub_date = _iso_to_cn_date(ep.get("pubDate"))
    duration_sec = _parse_mmss_duration(ep.get("duration"))
    author = pod.get("author")
    participants: list[dict[str, Any]] = []
    if isinstance(author, str) and author.strip():
        participants.append({"name": author.strip(), "transcript_label": None, "role": "Host / 主播"})
    elif isinstance(author, dict) and author.get("nickname"):
        participants.append({"name": str(author["nickname"]).strip(), "transcript_label": None, "role": "Host / 主播"})

    canon = f"https://www.xiaoyuzhoufm.com/episode/{eid}" if eid else url.strip()
    return {
        "platform_type": "xiaoyuzhou",
        "episode_id": eid,
        "podcast_id": pod.get("pid"),
        "title": title,
        "channel": f"小宇宙 · {show_name}" if show_name else "小宇宙",
        "show_name": show_name or "小宇宙",
        "url": canon,
        "published_at": pub_date,
        "duration_sec": duration_sec,
        "cover_url": cover,
        "participants": participants,
        "shownotes": ep.get("shownotes") or ep.get("description") or _extract_meta_tag(page_html, "description"),
    }


def parse_xiaoyuzhou_podcast_html(page_html: str, url: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Parse a Xiaoyuzhou podcast homepage HTML into (podcast_meta, episodes) (offline-testable)."""
    nd = extract_next_data(page_html)
    pod = ((nd or {}).get("props") or {}).get("pageProps", {}).get("podcast") or {}
    show_name = (pod.get("title") or _extract_meta_tag(page_html, "og:title") or "").strip()
    show_name = re.sub(r"\s*[|｜]\s*小宇宙.*$", "", show_name).strip()
    pod_cover = _https_url(((pod.get("image") or {}).get("picUrl")) or _extract_meta_tag(page_html, "og:image"))
    raw_eps = pod.get("episodes") or []

    episodes: list[dict[str, Any]] = []
    for ep in raw_eps:
        if not isinstance(ep, dict):
            continue
        eid = (ep.get("eid") or "").strip().lower()
        if not eid:
            continue
        title = (ep.get("title") or "").strip()
        ep_cover = _https_url(((ep.get("image") or {}).get("picUrl")) or pod_cover)
        episodes.append(
            {
                "platform_type": "xiaoyuzhou",
                "episode_id": eid,
                "title": title,
                "channel": f"小宇宙 · {show_name}" if show_name else "小宇宙",
                "show_name": show_name or "小宇宙",
                "url": f"https://www.xiaoyuzhoufm.com/episode/{eid}",
                "published_at": _iso_to_cn_date(ep.get("pubDate")),
                "duration_sec": _parse_mmss_duration(ep.get("duration")),
                "cover_url": ep_cover,
            }
        )
    pod_meta = {
        "platform_type": "xiaoyuzhou",
        "podcast_id": pod.get("pid"),
        "show_name": show_name,
        "author": pod.get("author"),
        "cover_url": pod_cover,
        "url": url,
    }
    return pod_meta, episodes


def parse_bilibili_view_json(payload: dict[str, Any]) -> dict[str, Any]:
    """Parse Bilibili /x/web-interface/view JSON payload (offline-testable)."""
    code = payload.get("code")
    if code != 0:
        raise RuntimeError(f"Bilibili view API error (code={code}): {payload.get('message')}")
    data = payload.get("data") or {}
    bvid = (data.get("bvid") or "").strip()
    if not bvid:
        raise RuntimeError("Bilibili view API returned no bvid")
    owner = (data.get("owner") or {}).get("name") or ""
    owner = str(owner).strip()
    participants = [{"name": owner, "transcript_label": None, "role": "UP主 / Creator"}] if owner else []
    return {
        "platform_type": "bilibili",
        "bvid": bvid,
        "cid": data.get("cid"),
        "title": str(data.get("title") or "").strip(),
        "channel": f"B站 · {owner}" if owner else "B站",
        "show_name": owner or "B站",
        "url": f"https://www.bilibili.com/video/{bvid}",
        "published_at": _ts_to_cn_date(data.get("pubdate")),
        "duration_sec": _parse_mmss_duration(data.get("duration")),
        "cover_url": _https_url(data.get("pic")),
        "participants": participants,
        "description": data.get("desc"),
    }


def _wbi_sign_params(params: dict[str, Any], img_url: str, sub_url: str) -> dict[str, Any]:
    img_key = img_url.rsplit("/", 1)[-1].split(".")[0]
    sub_key = sub_url.rsplit("/", 1)[-1].split(".")[0]
    orig = img_key + sub_key
    mixin_key = "".join(orig[i] for i in _WBI_MIXIN_KEY_ENC_TAB if i < len(orig))[:32]
    signed = {k: re.sub(r"[!'()*]", "", str(v)) for k, v in params.items()}
    signed["wts"] = str(int(time.time()))
    query = urllib.parse.urlencode(sorted(signed.items()))
    signed["w_rid"] = hashlib.md5((query + mixin_key).encode("utf-8")).hexdigest()
    return signed


def parse_bilibili_space_json(payload: dict[str, Any], fallback_channel: str = "") -> list[dict[str, Any]]:
    """Parse Bilibili /x/space/wbi/arc/search JSON payload (offline-testable)."""
    code = payload.get("code")
    if code != 0:
        raise RuntimeError(f"Bilibili space API error (code={code}): {payload.get('message')}")
    vlist = (((payload.get("data") or {}).get("list") or {}).get("vlist")) or []
    items: list[dict[str, Any]] = []
    for v in vlist:
        if not isinstance(v, dict):
            continue
        bvid = (v.get("bvid") or "").strip()
        if not bvid:
            continue
        author = str(v.get("author") or fallback_channel or "").strip()
        items.append(
            {
                "platform_type": "bilibili",
                "bvid": bvid,
                "title": str(v.get("title") or "").strip(),
                "channel": f"B站 · {author}" if author else "B站",
                "show_name": author or "B站",
                "url": f"https://www.bilibili.com/video/{bvid}",
                "published_at": _ts_to_cn_date(v.get("created")),
                "duration_sec": _parse_mmss_duration(v.get("length")),
                "cover_url": _https_url(v.get("pic")),
            }
        )
    return items


def extract_bilibili_mid(url: str) -> str | None:
    s = url.strip()
    if s.isdigit():
        return s
    parsed = urllib.parse.urlsplit(s)
    if (parsed.hostname or "").lower() == "space.bilibili.com":
        m = re.match(r"^/(\d+)(?:/|$)", parsed.path)
        if m:
            return m.group(1)
    return None


def extract_xiaoyuzhou_podcast_id(url: str) -> str | None:
    parsed = urllib.parse.urlsplit(url.strip())
    if (parsed.hostname or "").lower().endswith("xiaoyuzhoufm.com"):
        m = re.search(r"/podcast/([0-9a-fA-F]{24})(?:/|$|\?)", parsed.path)
        if m:
            return m.group(1).lower()
    return None


def resolve_short_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url.strip())
    if (parsed.hostname or "").lower() in ("b23.tv", "www.b23.tv"):
        final_url, _ = _http_get(url.strip(), referer="https://www.bilibili.com/")
        return final_url
    return url.strip()


def fetch_single_episode_meta(url: str) -> dict[str, Any]:
    resolved = resolve_short_url(url)
    plat, pid = RULES.extract_platform_id(resolved)
    if plat == "xiaoyuzhou" and pid:
        _, raw_bytes = _http_get(f"https://www.xiaoyuzhoufm.com/episode/{pid}", referer="https://www.xiaoyuzhoufm.com/")
        return parse_xiaoyuzhou_episode_html(raw_bytes.decode("utf-8", errors="replace"), resolved)
    if plat == "bilibili" and pid:
        api_url = f"https://api.bilibili.com/x/web-interface/view?bvid={urllib.parse.quote(pid)}"
        _, raw_bytes = _http_get(api_url, referer="https://www.bilibili.com/")
        payload = json.loads(raw_bytes.decode("utf-8"))
        return parse_bilibili_view_json(payload)
    raise ValueError(
        f"Unsupported URL for fetch_cn_podcast.py: {url!r}. "
        "Expected xiaoyuzhoufm.com/episode/<id>, bilibili.com/video/BV..., or b23.tv/..."
    )


def fetch_channel_episodes(url: str, *, limit: int = 15) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    resolved = resolve_short_url(url)
    pid = extract_xiaoyuzhou_podcast_id(resolved)
    if pid:
        page_url = f"https://www.xiaoyuzhoufm.com/podcast/{pid}"
        _, raw_bytes = _http_get(page_url, referer="https://www.xiaoyuzhoufm.com/")
        meta, eps = parse_xiaoyuzhou_podcast_html(raw_bytes.decode("utf-8", errors="replace"), page_url)
        return meta, eps[:limit] if limit > 0 else eps

    mid = extract_bilibili_mid(resolved)
    if mid:
        _, nav_bytes = _http_get("https://api.bilibili.com/x/web-interface/nav", referer="https://www.bilibili.com/")
        nav = json.loads(nav_bytes.decode("utf-8"))
        wbi = ((nav.get("data") or {}).get("wbi_img")) or {}
        img_url, sub_url = wbi.get("img_url") or "", wbi.get("sub_url") or ""
        if not img_url or not sub_url:
            raise RuntimeError("Could not obtain Bilibili WBI keys from /x/web-interface/nav")
        ps = min(max(limit, 1), 30) if limit > 0 else 30
        params = _wbi_sign_params({"mid": mid, "ps": ps, "pn": 1, "order": "pubdate"}, img_url, sub_url)
        qs = urllib.parse.urlencode(params)
        api_url = f"https://api.bilibili.com/x/space/wbi/arc/search?{qs}"
        _, raw_bytes = _http_get(api_url, referer=f"https://space.bilibili.com/{mid}/video")
        payload = json.loads(raw_bytes.decode("utf-8"))
        eps = parse_bilibili_space_json(payload)
        show_name = eps[0]["show_name"] if eps else f"UP {mid}"
        meta = {"platform_type": "bilibili", "mid": mid, "show_name": show_name, "url": f"https://space.bilibili.com/{mid}"}
        return meta, eps[:limit] if limit > 0 else eps

    raise ValueError(
        f"Unsupported channel URL: {url!r}. "
        "Expected https://www.xiaoyuzhoufm.com/podcast/<pid> or https://space.bilibili.com/<mid>"
    )


def extract_docx_text(docx_path: Path) -> str:
    """Extract clean paragraph-separated plain text from a .docx file using pure stdlib."""
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(docx_path, "r") as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    lines: list[str] = []
    for p in root.findall(".//w:body/w:p", ns):
        chunks = [t.text for t in p.findall(".//w:t", ns) if t.text]
        text = "".join(chunks).strip()
        if text:
            lines.append(text)
    return "\n\n".join(lines) + ("\n" if lines else "")


def stage_transcript_file(transcript_src: Path, out_dir: Path) -> Path:
    """Copy or convert (.docx -> .txt) a user transcript into work/<slug>/transcript.*."""
    ext = transcript_src.suffix.lower()
    if ext == ".docx":
        dest = out_dir / "transcript.txt"
        dest.write_text(extract_docx_text(transcript_src), encoding="utf-8")
        return dest
    if ext in (".txt", ".md", ".vtt", ".srt"):
        dest = out_dir / f"transcript{ext}"
        shutil.copy2(transcript_src, dest)
        return dest
    raise ValueError(f"Unsupported transcript format: {ext!r} (expected .docx, .txt, .md, .vtt, .srt)")


def make_source_slug(meta: dict[str, Any]) -> str:
    plat = meta.get("platform_type") or "cn"
    pid = meta.get("bvid") or meta.get("episode_id") or ""
    prefix = "bili" if plat == "bilibili" else ("xyz" if plat == "xiaoyuzhou" else "cn")
    suffix = str(pid)[:10].lower() if pid else "ep"
    return f"{prefix}-{suffix}"


def write_episode_workspace(
    meta: dict[str, Any],
    out_dir: Path,
    *,
    source_id: str | None = None,
    transcript_path: Path | None = None,
    has_speaker_labels: bool = False,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    sid = (source_id or make_source_slug(meta)).strip()

    staged_tx: Path | None = None
    if transcript_path is not None:
        staged_tx = stage_transcript_file(transcript_path, out_dir)

    plat_type = meta.get("platform_type")
    platform_label = (
        f"Bilibili · {meta.get('show_name')}"
        if plat_type == "bilibili"
        else f"小宇宙 · {meta.get('show_name')}"
    )
    source_doc: dict[str, Any] = {
        "source_id": sid,
        "original_title": meta.get("title") or sid,
        "platform": platform_label,
        "source_url": meta.get("url"),
        "cover_url": meta.get("cover_url"),
        "participants": meta.get("participants") or [],
        "source_published_at": meta.get("published_at") or None,
        "kind": "manual_transcript" if staged_tx else "needs_transcript",
        "caption_language": "zh",
        "has_speaker_labels": bool(has_speaker_labels),
        "material_scope": "full_episode",
        "clock_note": (
            "来自 B 站原视频信息 + 本地完整转写文稿"
            if plat_type == "bilibili"
            else "来自小宇宙原节目信息 + 本地完整转写文稿"
        ),
    }
    if staged_tx:
        source_doc["transcript_url"] = meta.get("url")

    source_path = out_dir / "source.json"
    source_path.write_text(json.dumps(source_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = {
        "status": "ready_for_prepare" if staged_tx else "metadata_only_needs_transcript",
        "platform": plat_type,
        "source_id": sid,
        "source_path": str(source_path),
        "transcript_path": str(staged_tx) if staged_tx else None,
        "metadata": meta,
        "next_step": (
            f"python3 scripts/podcast.py prepare --source {source_path} --transcript {staged_tx} --out {out_dir}"
            if staged_tx
            else "请提供该期的转写文稿（飞书妙记 / 通义听悟 / Word .docx / .txt），使用 --transcript 传入即可开始生成现货故事卡。"
        ),
    }
    (out_dir / "fetch_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def write_cn_catalog_csv(path: Path, episodes: list[dict[str, Any]]) -> Path:
    """Write canonical 7 columns + optional cover_url column (accepted natively by ingest_csv.py)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = [*RULES.CANONICAL_CSV_COLUMNS, "cover_url"]
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        for ep in episodes:
            writer.writerow(
                {
                    "date": ep.get("published_at") or "",
                    "channel": ep.get("channel") or "",
                    "title": ep.get("title") or "",
                    "url": ep.get("url") or "",
                    "note": ep.get("note") or "",
                    "status": "on_demand",
                    "cards": "",
                    "cover_url": ep.get("cover_url") or "",
                }
            )
    return path


def filter_fetched_episodes(
    episodes: list[dict[str, Any]],
    *,
    since: str | None = None,
    min_duration: int = RULES.DEFAULT_MIN_DURATION_SEC,
    exclude_non_podcast: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    kept: list[dict[str, Any]] = []
    skipped: dict[str, int] = {}
    for ep in episodes:
        reason = RULES.check_filter_rules(
            title=ep.get("title"),
            url=ep.get("url"),
            video_id=None,
            published_at=ep.get("published_at"),
            duration_sec=ep.get("duration_sec"),
            since=since,
            only_youtube=False,
            only_supported_platforms=True,
            exclude_non_podcast=exclude_non_podcast,
            min_duration=min_duration,
        )
        if reason:
            skipped[reason] = skipped.get(reason, 0) + 1
            continue
        kept.append(ep)
    return kept, skipped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ep = sub.add_parser("episode", help="Fetch metadata + cover for a single Bilibili or Xiaoyuzhou episode")
    p_ep.add_argument("--url", required=True, help="Bilibili video URL (BV.../b23.tv) or Xiaoyuzhou episode URL")
    p_ep.add_argument("--out", required=True, help="Output working directory (e.g. work/my-ep)")
    p_ep.add_argument("--source-id", help="Optional custom source_id / slug")
    p_ep.add_argument("--transcript", help="Optional local transcript file (.docx, .txt, .md, .vtt, .srt)")
    p_ep.add_argument("--has-speaker-labels", action="store_true", help="Mark staged transcript as having explicit speaker labels")

    p_list = sub.add_parser("list", help="Fetch episodes from a Xiaoyuzhou podcast, Bilibili UP space, or URL list -> CSV")
    p_list.add_argument("--url", action="append", default=[], help="Xiaoyuzhou podcast/episode URL or Bilibili space/video URL (repeatable)")
    p_list.add_argument("--urls-file", help="Text file with one Bilibili/Xiaoyuzhou URL per line")
    p_list.add_argument("--out", required=True, help="Output CSV path (ready for scripts/ingest_csv.py import)")
    p_list.add_argument("--limit", type=int, default=15, help="Max episodes per podcast/UP channel (default 15)")
    p_list.add_argument("--since", help="Only keep episodes on/after YYYY-MM-DD")
    p_list.add_argument("--min-duration", type=int, default=RULES.DEFAULT_MIN_DURATION_SEC, help="Min duration in seconds (default 180)")
    p_list.add_argument("--include-non-podcast", action="store_true", help="Keep earnings calls / non-podcast items")

    args = parser.parse_args(argv)

    try:
        if args.cmd == "episode":
            meta = fetch_single_episode_meta(args.url)
            tx = Path(args.transcript).expanduser().resolve() if args.transcript else None
            report = write_episode_workspace(
                meta,
                Path(args.out).expanduser().resolve(),
                source_id=args.source_id,
                transcript_path=tx,
                has_speaker_labels=args.has_speaker_labels,
            )
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "list":
            raw_urls: list[str] = list(args.url or [])
            if args.urls_file:
                for line in Path(args.urls_file).expanduser().read_text(encoding="utf-8").splitlines():
                    u = line.strip()
                    if u and not u.startswith("#"):
                        raw_urls.append(u)
            if not raw_urls:
                p_list.error("Provide at least one --url or --urls-file")

            all_eps: list[dict[str, Any]] = []
            sources_report: list[dict[str, Any]] = []
            for u in raw_urls:
                resolved = resolve_short_url(u)
                if extract_xiaoyuzhou_podcast_id(resolved) or extract_bilibili_mid(resolved):
                    ch_meta, eps = fetch_channel_episodes(resolved, limit=args.limit)
                    all_eps.extend(eps)
                    sources_report.append({"url": resolved, "kind": "channel", "fetched": len(eps), "show": ch_meta.get("show_name")})
                else:
                    ep_meta = fetch_single_episode_meta(resolved)
                    all_eps.append(ep_meta)
                    sources_report.append({"url": resolved, "kind": "episode", "fetched": 1, "show": ep_meta.get("show_name")})

            kept, skipped = filter_fetched_episodes(
                all_eps,
                since=args.since,
                min_duration=args.min_duration,
                exclude_non_podcast=not args.include_non_podcast,
            )
            out_csv = write_cn_catalog_csv(Path(args.out).expanduser().resolve(), kept)
            print(
                json.dumps(
                    {
                        "status": "ok",
                        "out_csv": str(out_csv),
                        "fetched_total": len(all_eps),
                        "kept": len(kept),
                        "skipped": skipped,
                        "sources": sources_report,
                        "next_step": f"python3 scripts/ingest_csv.py import {out_csv}",
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0
    except (ValueError, OSError, urllib.error.URLError, RuntimeError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
