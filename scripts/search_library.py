#!/usr/bin/env python3
"""Zero-token keyword search & PRD v3.2 weekly ranking over Follow Podcast library.

Zero external dependencies (Python 3.9+ standard library only).

Source resolution (``--source auto``, default):
  1. Fetches the latest ``library/index.json`` & ``library/watchlist.json`` from
     GitHub Raw so users receive newly published content without reinstalling.
  2. Falls back seamlessly to the local bundled ``library/`` folder whenever
     offline or inside a network-restricted sandbox.

Usage:
  python3 scripts/search_library.py weekly --basis published --query "企业 AI,GTM" --limit 5
  python3 scripts/search_library.py weekly --basis curated --week 2026-W50
  python3 scripts/search_library.py search --query "OpenClaw 安全" --format markdown
  python3 scripts/search_library.py catalog
  python3 scripts/search_library.py get --episode lenny-metas-muse --story-id muse-jolly-avatar
"""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
import urllib.error
import urllib.request
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

SKILL_ROOT = Path(__file__).resolve().parents[1]
USER_DIR = Path.home() / ".follow-podcast"
DEFAULT_LIBRARY_DIR = SKILL_ROOT / "library"
DEFAULT_REMOTE_BASE = "https://raw.githubusercontent.com/thuandylqw1993/follow-podcast/main/library"
USER_AGENT = "follow-podcast-library-client/3.2"
DEFAULT_TZ = "Asia/Taipei"

STAGES = ("start", "obstacle", "conflict", "turn", "development")
LABELS = {
    "zh": ("起点", "阻力", "冲突", "转折", "发展"),
    "en": ("Start", "Obstacle", "Conflict", "Turn", "Development"),
}
CJK_SEQ_RE = re.compile(r"[\u4e00-\u9fff]+")
ALNUM_RE = re.compile(r"[a-z0-9][a-z0-9_+-]*")
SPLIT_PHRASE_RE = re.compile(r"[\s,，、;；/|]+")
TOPIC_SPLIT_RE = re.compile(r"[,，、;；/|]+")
FULL_TS_RE = re.compile(r"^\d{4}-\d{1,2}-\d{1,2}[T\s]\d{1,2}:\d{2}")
DATE_ONLY_RE = re.compile(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$")

# Public bilingual alias groups: synonymous terms collapse into 1 distinct interest item.
TOPIC_ALIAS_GROUPS: tuple[tuple[str, ...], ...] = (
    ("enterprise ai", "企业 ai", "企业ai", "企业级 ai", "企业级ai", "b2b ai"),
    ("gtm", "go-to-market", "go to market", "进入市场", "市场进入"),
    ("ai agent", "agent", "agents", "智能体"),
    ("product", "pm", "product management", "产品", "产品经理"),
    ("embodied ai", "embodied", "robotics", "robot", "humanoid", "具身智能", "具身", "机器人", "人形机器人"),
    ("world model", "world models", "spatial intelligence", "世界模型", "空间智能"),
    ("consumer product", "消费产品", "消费级产品", "toc", "to c"),
    ("global", "overseas", "出海", "国际化", "卖token"),
    ("investing", "investment", "vc", "投资", "投资逻辑"),
    ("founder", "founders", "startup", "创业", "创始人"),
    ("life systems", "habit", "habits", "生活系统", "精力管理", "个人成长"),
    ("healthcare", "biotech", "life sciences", "医药", "医疗", "生命科学"),
)


def _norm_text(raw: str | None) -> str:
    if not raw:
        return ""
    s = unicodedata.normalize("NFKC", str(raw)).lower()
    return re.sub(r"\s+", " ", s).strip()


def _build_alias_lookup() -> dict[str, tuple[int, tuple[str, ...]]]:
    table: dict[str, tuple[int, tuple[str, ...]]] = {}
    for idx, grp in enumerate(TOPIC_ALIAS_GROUPS):
        normed = tuple(_norm_text(g) for g in grp if _norm_text(g))
        for term in normed:
            table[term] = (idx, normed)
    return table


ALIAS_LOOKUP = _build_alias_lookup()


def _load_user_and_default_config(user_dir: Path | None = None) -> dict[str, Any]:
    cfg: dict[str, Any] = {
        "library": {
            "remote_base": DEFAULT_REMOTE_BASE,
            "source_mode": "auto",
            "timeout_sec": 6,
        },
        "profile": {
            "interests": [],
            "preferred_channels": [],
            "timezone": None,
        },
        "output": {
            "theme": "wood",
            "landscape": "nature",
        },
    }
    udir = user_dir if user_dir is not None else USER_DIR
    for path in (SKILL_ROOT / "config" / "config.example.json", udir / "config.json"):
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
                if not isinstance(data, dict):
                    continue
                for sec in ("library", "profile", "output"):
                    if isinstance(data.get(sec), dict):
                        cfg[sec].update({k: v for k, v in data[sec].items() if v is not None})
            except Exception:
                pass
    return cfg


def _load_library_config(user_dir: Path | None = None) -> dict[str, Any]:
    return _load_user_and_default_config(user_dir=user_dir)["library"]


def _fetch_remote_json(url: str, timeout: int = 6) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_library_json(
    rel_path: str,
    *,
    source_mode: str = "auto",
    remote_base: str = DEFAULT_REMOTE_BASE,
    local_dir: Path = DEFAULT_LIBRARY_DIR,
    timeout: int = 6,
    fetcher=_fetch_remote_json,
) -> tuple[Any, str, str | None]:
    """Return ``(data, source_used, remote_error)``."""
    remote_error: str | None = None
    rel_clean = rel_path.lstrip("/")
    if source_mode in ("auto", "remote") and remote_base:
        url = remote_base.rstrip("/") + "/" + rel_clean
        try:
            return fetcher(url, timeout), "remote", None
        except Exception as exc:
            remote_error = str(exc)
            if source_mode == "remote":
                raise ValueError(f"Failed to fetch remote library file {url}: {exc}") from exc

    local_path = local_dir / rel_clean
    if not local_path.exists():
        hint = f" (remote error: {remote_error})" if remote_error else ""
        raise ValueError(f"Local library file not found: {local_path}{hint}")
    data = json.loads(local_path.read_text(encoding="utf-8-sig"))
    used = "local_fallback" if remote_error else "local"
    return data, used, remote_error


def _safe_load_optional_json(
    rel_path: str,
    *,
    source_mode: str,
    remote_base: str,
    local_dir: Path,
    timeout: int,
    fetcher=_fetch_remote_json,
) -> tuple[dict[str, Any] | None, str | None, str | None]:
    try:
        doc, used, r_err = load_library_json(
            rel_path,
            source_mode=source_mode,
            remote_base=remote_base,
            local_dir=local_dir,
            timeout=timeout,
            fetcher=fetcher,
        )
        return (doc if isinstance(doc, dict) else None), used, r_err
    except Exception as exc:
        return None, None, str(exc)


def load_optional_watchlist(
    *,
    source_mode: str,
    remote_base: str,
    local_dir: Path,
    timeout: int,
    fetcher=_fetch_remote_json,
) -> dict[str, Any] | None:
    doc, _, _ = _safe_load_optional_json(
        "watchlist.json",
        source_mode=source_mode,
        remote_base=remote_base,
        local_dir=local_dir,
        timeout=timeout,
        fetcher=fetcher,
    )
    return doc


def tokenize_query(query: str) -> tuple[list[str], list[str]]:
    """Extract normalized phrases and search tokens (English words + CJK phrases/bigrams)."""
    cleaned = _norm_text(query)
    if not cleaned:
        return [], []
    phrases = [p for p in SPLIT_PHRASE_RE.split(cleaned) if p]
    tokens: list[str] = []
    seen: set[str] = set()

    def add(tok: str) -> None:
        if tok and tok not in seen:
            seen.add(tok)
            tokens.append(tok)

    for phrase in phrases:
        for w in ALNUM_RE.findall(phrase):
            add(w)
        for seg in CJK_SEQ_RE.findall(phrase):
            add(seg)
            if len(seg) >= 3:
                for i in range(len(seg) - 1):
                    add(seg[i : i + 2])
    return phrases, tokens


def _score_entry(
    phrases: list[str],
    tokens: list[str],
    *,
    titles: list[str],
    tags: list[str],
    episode_meta: list[str],
    summaries: list[str],
    stage_bonus: float = 0.0,
) -> tuple[float, list[str]]:
    title_blob = " ".join(_norm_text(t) for t in titles if t)
    tag_list = [_norm_text(t) for t in tags if t]
    tag_blob = " ".join(tag_list)
    meta_blob = " ".join(_norm_text(m) for m in episode_meta if m)
    sum_blob = " ".join(_norm_text(s) for s in summaries if s)

    score = 0.0
    matched: list[str] = []

    for p in phrases:
        if len(p) >= 2:
            if p in title_blob:
                score += 12.0
                if p not in matched:
                    matched.append(p)
            if any(p == tg or p in tg for tg in tag_list):
                score += 10.0
                if p not in matched:
                    matched.append(p)

    for tok in tokens:
        hit = False
        if tok in title_blob:
            score += 5.0
            hit = True
        if tok in tag_blob:
            score += 4.5
            hit = True
        if tok in meta_blob:
            score += 3.5
            hit = True
        if tok in sum_blob:
            score += 2.0
            hit = True
        if hit and tok not in matched:
            matched.append(tok)

    if score > 0:
        score += stage_bonus
    return round(score, 2), matched


def search_index(
    index_doc: dict[str, Any],
    query: str,
    *,
    stage: str = "all",
    limit: int = 5,
    episode_filter: str | None = None,
) -> list[dict[str, Any]]:
    phrases, tokens = tokenize_query(query)
    if not tokens and not phrases:
        return []

    hits: list[dict[str, Any]] = []
    for ep in index_doc.get("episodes") or []:
        slug = ep["episode_slug"]
        if episode_filter and slug != episode_filter:
            continue
        ep_meta = [
            ep.get("original_title") or "",
            ep.get("title_zh") or "",
            ep.get("platform") or "",
            ep.get("series_title") or "",
            " ".join(ep.get("participants") or []),
            " ".join(ep.get("topic_tags") or []),
        ]

        if stage in ("all", "b"):
            for st in ep.get("story_summaries") or []:
                score, matched = _score_entry(
                    phrases,
                    tokens,
                    titles=[st.get("title_zh") or "", st.get("title_en") or "", st.get("story_id") or ""],
                    tags=st.get("tags") or [],
                    episode_meta=ep_meta,
                    summaries=[
                        st.get("core_question_zh") or "",
                        st.get("core_question_en") or "",
                        st.get("preview_zh") or "",
                        st.get("preview_en") or "",
                    ],
                    stage_bonus=1.5,
                )
                if score > 0:
                    hits.append(
                        {
                            "score": score,
                            "matched_terms": matched,
                            "card_type": "narrative_story",
                            "stage": "b",
                            "episode_slug": slug,
                            "episode_title": ep.get("original_title"),
                            "source_url": ep.get("source_url"),
                            "published_at": ep.get("published_at"),
                            "review_status": ep.get("review_status"),
                            "story_id": st["story_id"],
                            "package_rel": (ep.get("files") or {}).get("package"),
                            "summary": st,
                        }
                    )

        if stage in ("all", "a"):
            for q in ep.get("question_summaries") or []:
                bonus = 0.5 if q.get("narrative_potential") == "high" else 0.0
                score, matched = _score_entry(
                    phrases,
                    tokens,
                    titles=[q.get("question_zh") or "", q.get("question_en") or ""],
                    tags=q.get("tags") or [],
                    episode_meta=ep_meta,
                    summaries=[q.get("core_answer_zh") or "", q.get("core_answer_en") or ""],
                    stage_bonus=bonus,
                )
                if score > 0:
                    hits.append(
                        {
                            "score": score,
                            "matched_terms": matched,
                            "card_type": "question_unit",
                            "stage": "a",
                            "episode_slug": slug,
                            "episode_title": ep.get("original_title"),
                            "source_url": ep.get("source_url"),
                            "published_at": ep.get("published_at"),
                            "review_status": ep.get("review_status"),
                            "card_id": q["card_id"],
                            "package_rel": (ep.get("files") or {}).get("package"),
                            "summary": q,
                        }
                    )

    hits.sort(
        key=lambda h: (h["score"], 1 if h["stage"] == "b" else 0, h.get("published_at") or ""),
        reverse=True,
    )
    return hits[:limit]


def hydrate_hits(
    hits: list[dict[str, Any]],
    *,
    locale: str = "both",
    source_mode: str = "auto",
    remote_base: str = DEFAULT_REMOTE_BASE,
    local_dir: Path = DEFAULT_LIBRARY_DIR,
    timeout: int = 6,
    fetcher=_fetch_remote_json,
) -> list[dict[str, Any]]:
    """Fetch only the matched episodes' package.json and attach full cards + linked claims."""
    pkg_cache: dict[str, dict[str, Any]] = {}
    hydrated: list[dict[str, Any]] = []
    allowed_locales = {"zh", "en"} if locale == "both" else {locale}

    for hit in hits:
        rel = hit.get("package_rel")
        if not rel:
            continue
        if rel not in pkg_cache:
            pkg_data, _, _ = load_library_json(
                rel,
                source_mode=source_mode,
                remote_base=remote_base,
                local_dir=local_dir,
                timeout=timeout,
                fetcher=fetcher,
            )
            pkg_cache[rel] = pkg_data
        pkg = pkg_cache[rel]
        claims_by_id = {c["claim_id"]: c for c in (pkg.get("claims") or [])}
        source = (pkg.get("sources") or [{}])[0]

        if hit["card_type"] == "narrative_story":
            cards = [
                s
                for s in (pkg.get("narrative_cards") or [])
                if s["story_id"] == hit["story_id"] and s["locale"] in allowed_locales
            ]
            cards.sort(key=lambda x: 0 if x["locale"] == "zh" else 1)
            used_ids = list(
                dict.fromkeys(
                    cid
                    for c in cards
                    for st in c.get("stages") or []
                    for cid in st.get("claim_ids") or []
                )
            )
        else:
            cards = [
                q
                for q in (pkg.get("question_cards") or [])
                if q["card_id"] == hit["card_id"] and q["locale"] in allowed_locales
            ]
            cards.sort(key=lambda x: 0 if x["locale"] == "zh" else 1)
            used_ids = list(
                dict.fromkeys(
                    cid
                    for c in cards
                    for pt in c.get("discussion_points") or []
                    for cid in pt.get("claim_ids") or []
                )
            )

        linked_claims = [claims_by_id[cid] for cid in used_ids if cid in claims_by_id]
        hydrated.append(
            {
                "score": hit["score"],
                "matched_terms": hit["matched_terms"],
                "card_type": hit["card_type"],
                "episode_slug": hit["episode_slug"],
                "review_status": hit.get("review_status"),
                "source": {
                    "original_title": source.get("original_title"),
                    "platform": source.get("platform"),
                    "source_url": source.get("source_url"),
                    "published_at": source.get("source_published_at"),
                },
                "cards": cards,
                "claims": linked_claims,
            }
        )
    return hydrated


def search_watchlist(
    watchlist_doc: dict[str, Any] | None,
    query: str,
    *,
    limit: int = 5,
) -> list[dict[str, Any]]:
    if not watchlist_doc:
        return []
    phrases, tokens = tokenize_query(query)
    if not tokens and not phrases:
        return []
    scored: list[dict[str, Any]] = []
    for it in watchlist_doc.get("items") or []:
        if it.get("status") == "published":
            continue
        title = it.get("title") or ""
        title_zh = it.get("title_zh") or ""
        channel = it.get("channel") or ""
        feed = it.get("source_feed") or ""
        title_blob = _norm_text(f"{title} {title_zh}")
        hay = _norm_text(f"{title_blob} {channel} {feed}")
        matched: list[str] = []
        score = 0.0
        for p in phrases:
            if p in hay:
                score += 7.0 if p in title_blob else 3.5
                if p not in matched:
                    matched.append(p)
        for t in tokens:
            if t in hay:
                score += 5.0 if t in title_blob else 2.5
                if t not in matched:
                    matched.append(t)
        if not matched:
            continue
        ep_url = it.get("url") or it.get("youtube_url") or ""
        slug = it.get("suggested_slug") or f"ep-{(it.get('video_id') or 'x')[:6]}"
        scored.append(
            {
                "score": round(score, 2),
                "matched_terms": matched,
                **it,
                "slug": slug,
                "fetch_cmd": _build_fetch_cmd(ep_url, slug),
            }
        )
    scored.sort(key=lambda x: (x["score"], x.get("published_at") or ""), reverse=True)
    return scored[:limit]


def select_on_demand_recommendations(
    watchlist_doc: dict[str, Any] | None,
    *,
    query: str | None = None,
    limit: int = 4,
) -> list[dict[str, Any]]:
    """Select numbered on-demand podcast candidates (matched by query or round-robin across feeds)."""
    if not watchlist_doc:
        return []
    if query and query.strip():
        return search_watchlist(watchlist_doc, query, limit=limit)
    pool = [
        it
        for it in (watchlist_doc.get("items") or [])
        if it.get("status") != "published" and (it.get("youtube_url") or it.get("url"))
    ]
    by_feed: dict[str, list[dict[str, Any]]] = {}
    for it in pool:
        by_feed.setdefault(it.get("source_feed") or it.get("channel") or "other", []).append(it)
    picked: list[dict[str, Any]] = []
    keys = list(by_feed.keys())
    idx = 0
    while len(picked) < limit and any(by_feed.values()):
        k = keys[idx % len(keys)]
        if by_feed[k]:
            it = by_feed[k].pop(0)
            ep_url = it.get("url") or it.get("youtube_url") or ""
            slug = it.get("suggested_slug") or f"ep-{(it.get('video_id') or 'x')[:6]}"
            picked.append(
                {
                    **it,
                    "slug": slug,
                    "fetch_cmd": _build_fetch_cmd(ep_url, slug),
                }
            )
        idx += 1
    return picked


# =============================================================================
# PRD v3.2 Weekly Date-Window, Pool-Merge & Interest-Ranking Engine
# =============================================================================

def _extract_yt_vid(url: str | None) -> str | None:
    if not url:
        return None
    s = str(url).strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", s):
        return s
    parsed = urlsplit(s)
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


def _extract_bili_bvid(url: str | None) -> str | None:
    if not url:
        return None
    s = str(url).strip()
    if re.fullmatch(r"BV[0-9A-Za-z]{10}", s):
        return s
    parsed = urlsplit(s)
    if (parsed.hostname or "").lower().endswith("bilibili.com"):
        m = re.search(r"/video/(BV[0-9A-Za-z]{10})(?:/|$|\?)", parsed.path)
        if m:
            return m.group(1)
    return None


def _extract_xyz_eid(url: str | None) -> str | None:
    if not url:
        return None
    parsed = urlsplit(str(url).strip())
    if (parsed.hostname or "").lower().endswith("xiaoyuzhoufm.com"):
        m = re.search(r"/episodes?/([0-9a-fA-F]{24})(?:/|$|\?)", parsed.path)
        if m:
            return m.group(1).lower()
    return None


def _build_fetch_cmd(url: str | None, slug: str) -> str:
    if not url:
        return ""
    if _extract_bili_bvid(url) or _extract_xyz_eid(url):
        return f'python3 scripts/fetch_cn_podcast.py episode --url "{url}" --out work/{slug} --source-id {slug}'
    host = (urlsplit(url).hostname or "").lower()
    if host.endswith("bilibili.com") or host == "b23.tv" or host.endswith("xiaoyuzhoufm.com"):
        return f'python3 scripts/fetch_cn_podcast.py episode --url "{url}" --out work/{slug} --source-id {slug}'
    return f'python3 scripts/fetch_youtube.py episode --url "{url}" --out work/{slug} --source-id {slug}'


def _normalize_web_url(url: str | None) -> str | None:
    if not url:
        return None
    s = str(url).strip()
    if not s:
        return None
    vid = _extract_yt_vid(s)
    if vid:
        return f"https://www.youtube.com/watch?v={vid}"
    bvid = _extract_bili_bvid(s)
    if bvid:
        return f"https://www.bilibili.com/video/{bvid}"
    eid = _extract_xyz_eid(s)
    if eid:
        return f"https://www.xiaoyuzhoufm.com/episode/{eid}"
    parsed = urlsplit(s)
    if parsed.scheme in ("http", "https") and parsed.hostname:
        path = parsed.path.rstrip("/") or "/"
        q = f"?{parsed.query}" if parsed.query else ""
        return f"{parsed.scheme.lower()}://{parsed.hostname.lower()}{path}{q}"
    return s.lower()


def resolve_timezone(tz_arg: str | None = None, config_tz: str | None = None) -> ZoneInfo:
    for cand in (tz_arg, config_tz):
        if cand and str(cand).strip():
            try:
                return ZoneInfo(str(cand).strip())
            except Exception:
                pass
    try:
        local_tz = datetime.now().astimezone().tzinfo
        key = getattr(local_tz, "key", None)
        if key:
            return ZoneInfo(key)
    except Exception:
        pass
    return ZoneInfo(DEFAULT_TZ)


def resolve_now(now_arg: str | None, tz: ZoneInfo) -> datetime:
    if not now_arg:
        return datetime.now(tz)
    raw = now_arg.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=tz)
    return dt.astimezone(tz)


def parse_iso_week(week_str: str) -> tuple[int, int]:
    cleaned = week_str.strip().upper()
    m = re.fullmatch(r"(\d{4})-W(\d{2})", cleaned)
    if not m:
        raise ValueError(f"Invalid ISO week format {week_str!r}; expected YYYY-Www (e.g. 2026-W51)")
    yr, wk = int(m.group(1)), int(m.group(2))
    # Raises ValueError if invalid week number (e.g. W54)
    date.fromisocalendar(yr, wk, 1)
    return yr, wk


def format_iso_week(d: date) -> str:
    iso = d.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def parse_published_value(raw: str | None, tz: ZoneInfo) -> dict[str, Any]:
    """Parse published_at strictly without fabricating missing times."""
    if not raw or not str(raw).strip():
        return {"valid": False, "reason": "missing"}
    s = str(raw).strip()
    m_date = DATE_ONLY_RE.match(s)
    if m_date:
        try:
            d = date(int(m_date.group(1)), int(m_date.group(2)), int(m_date.group(3)))
            return {"valid": True, "has_time": False, "date": d, "dt": None, "raw": d.isoformat()}
        except ValueError:
            return {"valid": False, "reason": "invalid"}
    if FULL_TS_RE.match(s):
        iso_str = s[:-1] + "+00:00" if s.endswith("Z") else s
        try:
            dt = datetime.fromisoformat(iso_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=tz)
            else:
                dt = dt.astimezone(tz)
            return {
                "valid": True,
                "has_time": True,
                "date": dt.date(),
                "dt": dt,
                "raw": s,
            }
        except ValueError:
            return {"valid": False, "reason": "invalid"}
    return {"valid": False, "reason": "invalid"}


def _clean_channel(raw: str | None) -> str:
    s = (raw or "").strip()
    if s.startswith("YouTube · "):
        return s[len("YouTube · ") :].strip()
    return s


def _identity_for_ready(ep: dict[str, Any]) -> tuple[str, str]:
    src_u = ep.get("source_url")
    vid = _extract_yt_vid(src_u)
    if vid:
        return f"yt:{vid}", str(ep.get("source_id") or vid)
    bvid = _extract_bili_bvid(src_u)
    if bvid:
        return f"bili:{bvid}", str(ep.get("source_id") or bvid)
    eid = _extract_xyz_eid(src_u)
    if eid:
        return f"xyz:{eid}", str(ep.get("source_id") or eid)
    nurl = _normalize_web_url(src_u)
    if nurl:
        return f"url:{nurl}", str(ep.get("source_id") or ep.get("episode_slug") or nurl)
    sid = str(ep.get("source_id") or ep.get("episode_slug") or ep.get("id") or "")
    return f"id:{sid}", sid


def _identity_for_watchlist(it: dict[str, Any]) -> tuple[str, str]:
    ep_u = it.get("url") or it.get("youtube_url")
    vid = it.get("video_id") or _extract_yt_vid(ep_u)
    if vid:
        return f"yt:{vid}", str(it.get("id") or vid)
    bvid = _extract_bili_bvid(ep_u)
    if bvid:
        return f"bili:{bvid}", str(it.get("id") or bvid)
    eid = _extract_xyz_eid(ep_u)
    if eid:
        return f"xyz:{eid}", str(it.get("id") or eid)
    nurl = _normalize_web_url(ep_u)
    if nurl:
        return f"url:{nurl}", str(it.get("id") or it.get("episode_slug") or it.get("suggested_slug") or nurl)
    sid = str(it.get("id") or it.get("source_id") or it.get("episode_slug") or it.get("suggested_slug") or "")
    return f"id:{sid}", sid


def merge_candidate_pools(
    index_doc: dict[str, Any] | None,
    watchlist_doc: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """Merge published episodes & on-demand watchlist items without title-only merging."""
    merged: dict[str, dict[str, Any]] = {}

    for ep in (index_doc or {}).get("episodes") or []:
        slug = ep.get("episode_slug") or ""
        ident, stable_id = _identity_for_ready(ep)
        files = ep.get("files") or {}
        readable_cards = bool(files.get("package") and (files.get("stories") or files.get("units")))
        stories = ep.get("story_summaries") or []
        questions = ep.get("question_summaries") or []
        merged[ident] = {
            "identity_key": ident,
            "stable_id": str(ep.get("id") or stable_id or slug),
            "status": "published",
            "episode_slug": slug,
            "source_id": ep.get("source_id"),
            "title": ep.get("original_title") or slug,
            "title_zh": ep.get("title_zh"),
            "channel": _clean_channel(ep.get("platform")) or "—",
            "source_url": ep.get("source_url"),
            "published_at": ep.get("published_at"),
            "curated_week": ep.get("week"),
            "editor_note": ep.get("editor_note"),
            "review_status": ep.get("review_status") or "draft",
            "readable_cards": readable_cards or bool(stories or questions),
            "package_rel": files.get("package"),
            "cards_rel": files.get("stories") or files.get("units"),
            "cards_html_rel": files.get("cards_html"),
            "story_summaries": stories,
            "question_summaries": questions,
            "fetch_cmd": "",
        }

    for it in (watchlist_doc or {}).get("items") or []:
        ident, wl_stable = _identity_for_watchlist(it)
        yt = it.get("url") or it.get("youtube_url") or ""
        sug_slug = it.get("suggested_slug") or (
            f"ep-{(it.get('video_id') or 'x')[:6]}" if it.get("video_id") else wl_stable
        )
        if ident in merged:
            cur = merged[ident]
            if not cur.get("title_zh") and it.get("title_zh"):
                cur["title_zh"] = it["title_zh"]
            if not cur.get("published_at") and it.get("published_at"):
                cur["published_at"] = it["published_at"]
            if not cur.get("source_url") and yt:
                cur["source_url"] = _normalize_web_url(yt)
            if (not cur.get("channel") or cur["channel"] == "—") and it.get("channel"):
                cur["channel"] = _clean_channel(it["channel"])
            continue

        # Also check slug link when URL wasn't identical (e.g. converted item without YT ID)
        wl_slug = it.get("episode_slug")
        if wl_slug:
            match_by_slug = next((v for v in merged.values() if v.get("episode_slug") == wl_slug), None)
            if match_by_slug is not None:
                if not match_by_slug.get("title_zh") and it.get("title_zh"):
                    match_by_slug["title_zh"] = it["title_zh"]
                continue

        norm_yt = _normalize_web_url(yt)
        merged[ident] = {
            "identity_key": ident,
            "stable_id": str(it.get("id") or wl_stable or sug_slug),
            "status": "on_demand",
            "episode_slug": None,
            "suggested_slug": sug_slug,
            "source_id": sug_slug,
            "title": it.get("title") or it.get("title_zh") or it.get("note") or "—",
            "title_zh": it.get("title_zh"),
            "channel": _clean_channel(it.get("channel") or it.get("source_feed")) or "—",
            "source_url": norm_yt,
            "published_at": it.get("published_at") or it.get("date"),
            "curated_week": None,
            "editor_note": it.get("note"),
            "review_status": None,
            "readable_cards": False,
            "package_rel": None,
            "cards_rel": None,
            "cards_html_rel": None,
            "story_summaries": [],
            "question_summaries": [],
            "fetch_cmd": _build_fetch_cmd(norm_yt, sug_slug) if norm_yt else "",
        }

    return list(merged.values())


def _parse_terms_list(raw: str | list[str] | None) -> list[str]:
    if not raw:
        return []
    if isinstance(raw, list):
        parts = [str(x).strip() for x in raw]
    else:
        parts = [p.strip() for p in TOPIC_SPLIT_RE.split(str(raw))]
    out: list[str] = []
    seen_norm: set[str] = set()
    for p in parts:
        np = _norm_text(p)
        if np and np not in seen_norm:
            seen_norm.add(np)
            out.append(p.strip())
    return out


def _term_matches_blob(term_norm: str, blob_norm: str) -> bool:
    if not term_norm or not blob_norm:
        return False
    # Pure ASCII term -> enforce alphanumeric boundary so e.g. 'ai' != 'daily', while '企业ai' matches
    if re.fullmatch(r"[a-z0-9][a-z0-9 _+-]*", term_norm):
        pat = rf"(?<![a-z0-9]){re.escape(term_norm)}(?![a-z0-9])"
        return bool(re.search(pat, blob_norm))
    # Mixed CJK + ASCII (e.g. '企业 ai' matches both '企业 ai' and '企业ai')
    compact_term = term_norm.replace(" ", "")
    compact_blob = blob_norm.replace(" ", "")
    return (term_norm in blob_norm) or (compact_term in compact_blob)


def _expand_interest_items(terms: list[str]) -> list[dict[str, Any]]:
    """Collapse synonymous terms (e.g. GTM & Go-to-market) into single interest entries."""
    items: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for raw in terms:
        tn = _norm_text(raw)
        if not tn:
            continue
        if tn in ALIAS_LOOKUP:
            grp_idx, grp_terms = ALIAS_LOOKUP[tn]
            key = f"grp:{grp_idx}"
            variants = grp_terms
        else:
            key = f"raw:{tn}"
            variants = (tn,)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        items.append({"key": key, "label": raw, "variants": variants})
    return items


def _match_shared_fields(cand: dict[str, Any], interest_items: list[dict[str, Any]]) -> dict[str, Any]:
    """Match ONLY shared fields (title, title_zh, channel) per PRD v3.2 §3.2.3."""
    t_en = _norm_text(cand.get("title"))
    t_zh = _norm_text(cand.get("title_zh"))
    ch = _norm_text(cand.get("channel"))
    matched_labels: list[str] = []
    sources_hit: list[str] = []

    for item in interest_items:
        hit_where = None
        for v in item["variants"]:
            if _term_matches_blob(v, t_en) or _term_matches_blob(v, t_zh):
                hit_where = "标题"
                break
            if _term_matches_blob(v, ch):
                hit_where = "频道"
                break
        if hit_where:
            matched_labels.append(item["label"])
            if hit_where not in sources_hit:
                sources_hit.append(hit_where)

    return {
        "hit_count": len(matched_labels),
        "matched_terms": matched_labels,
        "reason": (
            f"{'/'.join(sources_hit)}命中" + "".join(f"「{t}」" for t in matched_labels)
            if matched_labels
            else "按发布时间推荐"
        ),
    }


def _candidate_excluded(cand: dict[str, Any], exclude_terms: list[str]) -> bool:
    if not exclude_terms:
        return False
    blob = _norm_text(f"{cand.get('title') or ''} {cand.get('title_zh') or ''} {cand.get('channel') or ''}")
    for ex in exclude_terms:
        en = _norm_text(ex)
        if en in ALIAS_LOOKUP:
            variants = ALIAS_LOOKUP[en][1]
        else:
            variants = (en,)
        if any(_term_matches_blob(v, blob) for v in variants):
            return True
    return False


def _weekly_sort_key(cand: dict[str, Any]) -> tuple[int, int, str]:
    # Descending hit_count, descending publish date ordinal, ascending stable_id
    d: date = cand["_sort_date"]
    return (-int(cand["_hit_count"]), -d.toordinal(), cand.get("stable_id") or "")


def select_weekly_v32(
    index_doc: dict[str, Any] | None,
    watchlist_doc: dict[str, Any] | None,
    *,
    basis: str = "published",
    window: str = "week",
    week: str | None = None,
    query: str | None = None,
    saved_interests: list[str] | None = None,
    match_mode: str = "any",
    exclude: list[str] | None = None,
    ready_only: bool = False,
    limit: int = 5,
    tz: ZoneInfo | None = None,
    now_dt: datetime | None = None,
) -> dict[str, Any]:
    """Unified PRD v3.2 weekly recommendation & ranking engine."""
    target_tz = tz or ZoneInfo(DEFAULT_TZ)
    as_of = now_dt or datetime.now(target_tz)
    today_local = as_of.date()
    current_iso_week = format_iso_week(today_local)

    if basis == "latest-curated":
        weeks = sorted(
            {e.get("week") for e in ((index_doc or {}).get("episodes") or []) if e.get("week")},
            reverse=True,
        )
        effective_week = (index_doc or {}).get("latest_week") or (weeks[0] if weeks else current_iso_week)
        effective_basis = "curated"
    elif basis == "curated":
        effective_week = week.strip().upper() if week else current_iso_week
        parse_iso_week(effective_week)
        effective_basis = "curated"
    else:
        effective_basis = "published"
        if week:
            effective_week = week.strip().upper()
            parse_iso_week(effective_week)
        else:
            effective_week = current_iso_week

    # Compute explicit date bounds when basis == 'published'
    win_start_date: date | None = None
    win_end_excl: date | None = None
    if effective_basis == "published":
        if window == "7d":
            win_end_excl = today_local + timedelta(days=1)
            win_start_date = today_local - timedelta(days=6)
        elif window == "30d":
            win_end_excl = today_local + timedelta(days=1)
            win_start_date = today_local - timedelta(days=29)
        else:
            yr, wk = parse_iso_week(effective_week)
            win_start_date = date.fromisocalendar(yr, wk, 1)
            win_end_excl = win_start_date + timedelta(days=7)

    pool = merge_candidate_pools(index_doc, watchlist_doc)
    eligible: list[dict[str, Any]] = []

    for cand in pool:
        if cand["status"] == "published":
            if not cand.get("readable_cards"):
                continue
        else:
            if ready_only:
                continue
            if not cand.get("source_url"):
                continue

        if _candidate_excluded(cand, exclude or []):
            continue

        parsed_dt = parse_published_value(cand.get("published_at"), target_tz)

        if effective_basis == "curated":
            if cand["status"] != "published":
                continue
            if cand.get("curated_week") != effective_week:
                continue
            sort_d = parsed_dt["date"] if parsed_dt["valid"] else date(1900, 1, 1)
            cand_copy = dict(cand)
            cand_copy["_sort_date"] = sort_d
            cand_copy["display_date"] = parsed_dt["date"].isoformat() if parsed_dt["valid"] else "发布日期待核"
            cand_copy["effective_dt_iso"] = parsed_dt["dt"].isoformat() if (parsed_dt["valid"] and parsed_dt["has_time"]) else None
            eligible.append(cand_copy)
            continue

        # basis == 'published': strict published_at window check (T10, T14, T15)
        if not parsed_dt["valid"]:
            continue
        assert win_start_date is not None and win_end_excl is not None
        if parsed_dt["has_time"]:
            pub_dt: datetime = parsed_dt["dt"]
            win_start_dt = datetime.combine(win_start_date, time.min, tzinfo=target_tz)
            win_end_dt = datetime.combine(win_end_excl, time.min, tzinfo=target_tz)
            if not (win_start_dt <= pub_dt < win_end_dt):
                continue
            if pub_dt > as_of:
                continue
        else:
            pub_d: date = parsed_dt["date"]
            if not (win_start_date <= pub_d < win_end_excl):
                continue
            if pub_d > today_local:
                continue

        cand_copy = dict(cand)
        cand_copy["_sort_date"] = parsed_dt["date"]
        cand_copy["display_date"] = parsed_dt["date"].isoformat()
        cand_copy["effective_dt_iso"] = parsed_dt["dt"].isoformat() if parsed_dt["has_time"] else None
        eligible.append(cand_copy)

    # Preference handling (Rule 3.1)
    query_terms = _parse_terms_list(query)
    saved_terms = _parse_terms_list(saved_interests)
    if query_terms:
        pref_source = "query"
        active_terms = query_terms
    elif saved_terms:
        pref_source = "saved_profile"
        active_terms = saved_terms
    else:
        pref_source = "none"
        active_terms = []

    interest_items = _expand_interest_items(active_terms)
    ranked_pool: list[dict[str, Any]] = []
    for cand in eligible:
        m_info = _match_shared_fields(cand, interest_items) if interest_items else {
            "hit_count": 0,
            "matched_terms": [],
            "reason": "按发布时间推荐",
        }
        if pref_source == "query":
            if match_mode == "all" and m_info["hit_count"] < len(interest_items):
                continue
            if match_mode != "all" and m_info["hit_count"] == 0:
                continue
        cand["_hit_count"] = m_info["hit_count"]
        cand["matched_terms"] = m_info["matched_terms"]
        cand["match_reason"] = m_info["reason"]
        cand["section"] = (
            "matched"
            if (pref_source == "saved_profile" and m_info["hit_count"] > 0)
            else ("other_new" if pref_source == "saved_profile" else "main")
        )
        ranked_pool.append(cand)

    ranked_pool.sort(key=_weekly_sort_key)
    final_items = ranked_pool[: max(1, limit)] if ranked_pool else []

    out_items: list[dict[str, Any]] = []
    for rank, it in enumerate(final_items, 1):
        action = f"看 #{rank}" if it["status"] == "published" else f"生成 #{rank}"
        out_items.append(
            {
                "rank": rank,
                "id": it["stable_id"],
                "identity_key": it["identity_key"],
                "status": it["status"],
                "title": it["title"],
                "title_zh": it.get("title_zh"),
                "channel": it["channel"],
                "published_at": it.get("published_at"),
                "display_date": it["display_date"],
                "curated_week": it.get("curated_week"),
                "review_status": it.get("review_status"),
                "source_url": it.get("source_url"),
                "episode_slug": it.get("episode_slug"),
                "suggested_slug": it.get("suggested_slug"),
                "package_rel": it.get("package_rel"),
                "cards_rel": it.get("cards_rel"),
                "cards_html_rel": it.get("cards_html_rel"),
                "story_summaries": it.get("story_summaries") or [],
                "question_summaries": it.get("question_summaries") or [],
                "matched_interest_count": it["_hit_count"],
                "matched_terms": it["matched_terms"],
                "match_reason": it["match_reason"],
                "section": it["section"],
                "action": action,
                "fetch_cmd": it.get("fetch_cmd") or "",
            }
        )

    empty_reason: str | None = None
    if not out_items:
        if pref_source == "query" and eligible:
            empty_reason = "no_topic_match"
        elif not eligible:
            empty_reason = "empty_window"

    start_iso = win_start_date.isoformat() if win_start_date else None
    end_incl = (min(win_end_excl - timedelta(days=1), today_local) if win_end_excl else None)
    end_iso = end_incl.isoformat() if end_incl else None

    return {
        "basis": effective_basis,
        "requested_basis": basis,
        "window": window if effective_basis == "published" else "curated",
        "target_week": effective_week,
        "date_range": {
            "start": start_iso,
            "end": end_iso,
            "timezone": getattr(target_tz, "key", DEFAULT_TZ),
            "as_of": as_of.isoformat(),
        },
        "preference_source": pref_source,
        "active_interests": active_terms,
        "total_in_window": len(eligible),
        "total_matched": len(ranked_pool),
        "matched_count": sum(1 for x in out_items if x["section"] == "matched"),
        "other_count": sum(1 for x in out_items if x["section"] == "other_new"),
        "empty_reason": empty_reason,
        "items": out_items,
    }


def _select_weekly_heading(res: dict[str, Any]) -> str:
    dr = res["date_range"]
    tz_name = dr["timezone"]
    if res["basis"] == "curated":
        if res["requested_basis"] == "latest-curated":
            return f"最近一期精选 · {res['target_week']}"
        return f"本周精选 · {res['target_week']}"
    if res["window"] == "7d":
        return f"近 7 天发布 · {dr['start']} 至 {dr['end']} · {tz_name}"
    if res["window"] == "30d":
        return f"近 30 天发布 · {dr['start']} 至 {dr['end']} · {tz_name}"
    return f"本周新发布（{res['target_week']}）· {dr['start']} 至 {dr['end']} · {tz_name}"


def format_weekly_v32_markdown(
    res: dict[str, Any],
    *,
    expanded_item: dict[str, Any] | None = None,
    source_used: str = "local",
    partial_data: bool = False,
    missing_sources: list[str] | None = None,
    index_doc: dict[str, Any] | None = None,
) -> str:
    heading = _select_weekly_heading(res)
    lines: list[str] = [f"# {heading}", ""]

    meta_parts = [f"数据来源：`{source_used}`"]
    if source_used == "local_fallback":
        meta_parts.append("⚠️ 当前为离线随包快照")
    if partial_data and missing_sources:
        meta_parts.append(f"⚠️ 部分索引不可用（缺失：{', '.join(missing_sources)}）")
    if res.get("active_interests"):
        meta_parts.append(f"关注主题：`{'` / `'.join(res['active_interests'])}`")
    lines.append(" · ".join(meta_parts))
    lines.append("")

    items = res.get("items") or []
    if not items:
        reason = res.get("empty_reason")
        if reason == "no_topic_match":
            q_txt = "、".join(res.get("active_interests") or [])
            lines.append(
                f"> 本时间范围共收录 **{res.get('total_in_window', 0)}** 期节目，暂无严格匹配「{q_txt}」的新节目（不以旧节目或外部搜索充数）。"
            )
            lines.append("")
            lines.append("你可以选择：**查看全部本期新节目**，或**扩大到近 30 天同主题检索**。")
        elif partial_data and missing_sources:
            lines.append("> 可用索引中本范围暂无符合条件的新节目（因部分数据源缺失，结果可能不完整）。")
        else:
            lines.append("> 当前公共库在本时间范围暂无符合条件的新收录节目（不跨周误标历史节目）。")
            lines.append("")
            lines.append("你可以选择：**看近 7 天新发布**、**看最近一期精选**，或直接贴一条新链接现场生成。")
        return "\n".join(lines) + "\n"

    def render_row(it: dict[str, Any]) -> str:
        t = it["title"]
        t_link = f"[{t}]({it['source_url']})" if it.get("source_url") else t
        zh_suffix = f"｜{it['title_zh']}" if it.get("title_zh") else ""
        status_badge = "✅ 已有双语卡" if it["status"] == "published" else "⚡ 可点播"
        if res["basis"] == "curated" and it.get("curated_week"):
            date_lbl = f"{it['display_date']} 发布 · {it['curated_week']} 精选"
        else:
            date_lbl = f"{it['display_date']} 发布"
        action_hint = (
            f"可查看原节目，或回复「看 #{it['rank']}」展开故事卡"
            if it["status"] == "published"
            else (
                f"可查看原节目，或回复「生成 #{it['rank']}」拉字幕制卡"
                if it.get("source_url")
                else "无公开链接，待补充原稿"
            )
        )
        return (
            f"**#{it['rank']}　{t_link}{zh_suffix}**\n"
            f"{date_lbl} · {it['channel']} · {status_badge}\n"
            f"{it['match_reason']}。{action_hint}。"
        )

    if res.get("preference_source") == "saved_profile":
        matched = [x for x in items if x["section"] == "matched"]
        others = [x for x in items if x["section"] == "other_new"]
        lines.append(f"### 🎯 主题匹配（{len(matched)} 期）")
        lines.append("")
        if matched:
            for it in matched:
                lines.append(render_row(it))
                lines.append("")
        else:
            lines.append("（本期暂未命中你保存的常用兴趣）")
            lines.append("")
        if others:
            lines.append(f"### 🆕 本周其他新节目（{len(others)} 期）")
            lines.append("")
            for it in others:
                lines.append(render_row(it))
                lines.append("")
    else:
        lines.append(f"公共库共命中 **{len(items)}** 期（按匹配度与发布时间统一排序）：")
        lines.append("")
        for it in items:
            lines.append(render_row(it))
            lines.append("")

    if expanded_item and expanded_item.get("hydrated"):
        rank_num = expanded_item["rank"]
        h = expanded_item["hydrated"]
        body_md = format_hits_markdown(
            res["target_week"],
            [h],
            source_used,
            index_doc or {"episode_count": 0},
        )
        body_lines = body_md.splitlines()
        body_rest = "\n".join(body_lines[3:]).lstrip() if len(body_lines) > 3 else body_md
        lines.extend(
            [
                "---",
                "",
                f"### 📖 展开 #{rank_num} 现货双语故事卡 · {expanded_item['title']}",
                "",
                body_rest.strip(),
                "",
            ]
        )
        if h.get("review_status") == "draft":
            lines.append("> 注：该期卡片当前状态为 `draft`，建议核对原文链接与时间戳。")
    return "\n".join(lines).rstrip() + "\n"


def format_hits_markdown(
    query: str,
    results: list[dict[str, Any]],
    source_used: str,
    index_doc: dict[str, Any],
    watchlist_hits: list[dict[str, Any]] | None = None,
) -> str:
    wl_section = format_on_demand_section(watchlist_hits or [])

    if not results:
        tags = ", ".join(f"`{t}`" for t in (index_doc.get("all_tags") or [])[:24])
        eps = "\n".join(
            f"- `{e['episode_slug']}` — {e.get('original_title')}（{e.get('question_count')} 组问题卡，{e.get('story_count')} 组五段故事卡）"
            for e in (index_doc.get("episodes") or [])
        )
        return (
            f"# 未在现货故事卡中命中关键词：`{query}`\n\n"
            f"数据来源：`{source_used}`（当前现货故事卡 {index_doc.get('episode_count', 0)} 期）\n"
            f"{wl_section}\n"
            f"### 公共库现有话题标签\n{tags or '（暂无）'}\n\n"
            f"### 已出现货故事卡播客\n{eps or '（暂无）'}\n"
        )

    blocks = [
        f"# 公共库关键词检索结果：`{query}`",
        f"命中 **{len(results)}** 组故事卡 · 数据来源：`{source_used}`（库内共 {index_doc.get('episode_count', 0)} 期播客）",
    ]
    for idx, item in enumerate(results, 1):
        src = item["source"]
        claims_by_id = {c["claim_id"]: c for c in item["claims"]}
        kind_lbl = "阶段 B · 五段叙事故事卡" if item["card_type"] == "narrative_story" else "阶段 A · 讨论问题单元卡"
        terms = ", ".join(f"`{t}`" for t in item["matched_terms"])
        blocks.append(
            f"---\n\n## 命中 #{idx} · {kind_lbl}（相关度 {item['score']} · 命中词：{terms}）"
        )
        for card in item["cards"]:
            loc = card["locale"]
            if item["card_type"] == "narrative_story":
                blocks.append(f"### {card['editorial_title']} (`{loc}`)")
                blocks.append(f"**核心问题：** {card['core_question']}")
                prev = "\n".join(
                    f"- **{lbl}** {st['preview']}"
                    for lbl, st in zip(LABELS[loc], card["stages"])
                )
                blocks.append("#### 五句故事线 / Preview\n" + prev)
                body = "\n\n".join(
                    f"**{lbl}** {st['body']}"
                    for lbl, st in zip(LABELS[loc], card["stages"])
                )
                blocks.append("#### 五段详情 / Story\n" + body)
                used = list(dict.fromkeys(cid for st in card["stages"] for cid in st["claim_ids"]))
                trace = []
                for cid in used:
                    c = claims_by_id.get(cid)
                    if not c:
                        continue
                    loc_txt = c["paragraph"] + (f" · {c['time']}" if c.get("time") else "")
                    if c.get("jump_url"):
                        loc_txt = f"[{loc_txt}]({c['jump_url']})"
                    trace.append(f"- `{cid}` · {loc_txt} · {c['speaker']} — “{c['excerpt']}”")
                src_title = src.get("original_title") or item["episode_slug"]
                src_ref = f"[{src_title}]({src['source_url']})" if src.get("source_url") else src_title
                blocks.append(
                    f"**Source:** {src_ref} ({src.get('platform')})\n\n"
                    + "\n".join(trace)
                )
            else:
                lo, hi = card["paragraph_range"]
                loc_tag = f"P{lo}–P{hi}" + (f" · {card['time_range']}" if card.get("time_range") else "")
                if card.get("jump_url"):
                    loc_tag = f"[{loc_tag}]({card['jump_url']})"
                blocks.append(f"### Q{card['episode_order']} · {card['question']} (`{loc}` · {loc_tag})")
                blocks.append(f"**核心回应：** {card['core_answer']}")
                pts = "\n".join(
                    f"- {pt['point']} ({', '.join(pt['claim_ids'])})"
                    for pt in card["discussion_points"]
                )
                blocks.append(pts)
                kq = card["key_quote"]
                quote = f"> “{kq['excerpt']}” — {kq['speaker']} ({kq['paragraph']})"
                if kq.get("translation"):
                    quote += f"\n>\n> {kq['translation']}"
                blocks.append(quote)
                blocks.append(f"**结论边界：** {card['boundary_note']}")
                src_title = src.get("original_title") or item["episode_slug"]
                src_ref = f"[{src_title}]({src['source_url']})" if src.get("source_url") else src_title
                blocks.append(f"**Source:** {src_ref}")
    if wl_section:
        blocks.append(wl_section.strip())
    return "\n\n".join(blocks) + "\n"


def format_on_demand_section(
    items: list[dict[str, Any]],
    *,
    heading: str = "### ⚡ 可点播生成故事卡（命中精选池）",
) -> str:
    if not items:
        return ""
    rows = []
    for idx, w in enumerate(items, 1):
        title = w.get("title") or w.get("note") or w.get("title_zh") or "—"
        yt = w.get("url") or w.get("youtube_url") or ""
        link = f"[{title}]({yt})" if yt else title
        note = w.get("note") or w.get("title_zh") or ""
        zh = f" · {note}" if note and note != title else ""
        ch = w.get("channel") or "—"
        rows.append(f"{idx}. `{w.get('published_at') or '-'}` · {link}{zh}（{ch} · `⚡ 可点播生成`）")
    return (
        f"\n{heading}\n"
        "> 以下精选播客已核对原版链接、尚未预生成故事卡（绝不凭标题脑补）。\n"
        "> 💡 **直接回复编号（如「生成 #1」或「把第 1 期做成故事卡」）**，即可自动拉取原版字幕并现场生成可回溯原视频秒数的双语故事卡。\n\n"
        + "\n".join(rows)
        + "\n"
    )


def format_list_markdown(index_doc: dict[str, Any], source_used: str) -> str:
    lines = [
        "# Follow Podcast 公共精选播客库",
        f"数据来源：`{source_used}` · 共 **{index_doc.get('episode_count', 0)}** 期播客 · "
        f"**{index_doc.get('total_question_cards', 0)}** 组问题单元卡 · "
        f"**{index_doc.get('total_narrative_cards', 0)}** 组五段叙事卡",
        "",
        "| 期数标识 (`slug`) | 标题 | 平台 / 嘉宾 | 发布日期 | 卡片数 | 审核状态 |",
        "|---|---|---|---|---|---|",
    ]
    for ep in index_doc.get("episodes") or []:
        guests = "、".join(ep.get("participants") or [])
        title = f"[{ep.get('original_title')}]({ep.get('source_url')})" if ep.get("source_url") else ep.get("original_title")
        lines.append(
            f"| `{ep['episode_slug']}` | {title} | {ep.get('platform')} · {guests} | "
            f"{ep.get('published_at') or '-'} | {ep.get('question_count')} 问答 / {ep.get('story_count')} 叙事 | `{ep.get('review_status')}` |"
        )
    tags = ", ".join(f"`{t}`" for t in (index_doc.get("all_tags") or [])[:30])
    if tags:
        lines.extend(["", "### 热门关键词 / 话题标签", tags])
    return "\n".join(lines) + "\n"


def format_catalog_markdown(
    index_doc: dict[str, Any],
    source_used: str,
    watchlist: dict[str, Any] | None = None,
) -> str:
    wl_items = (watchlist or {}).get("items") or []
    wl_queued = [it for it in wl_items if it.get("status") != "published"]
    wl_note = f" · 可点播生成池 **{len(wl_queued)}** 期" if wl_items else ""
    lines = [
        "# Follow Podcast · 每周播客链接总表 / Weekly Podcast Catalog",
        f"数据来源：`{source_used}` · 最新周次：`{index_doc.get('latest_week') or '-'}` · "
        f"已出故事卡 **{index_doc.get('episode_count', 0)}** 期（"
        f"**{index_doc.get('total_question_cards', 0)}** 组问题卡 · **{index_doc.get('total_narrative_cards', 0)}** 组五段故事卡）{wl_note}",
        "",
    ]
    episodes = index_doc.get("episodes") or []
    by_week: dict[str, list[dict[str, Any]]] = {}
    for ep in episodes:
        by_week.setdefault(ep.get("week") or "Unscheduled", []).append(ep)
    for wk in sorted(by_week.keys(), reverse=True):
        lines.append(f"## {wk} · 已出双语故事卡")
        lines.append("")
        lines.append("| 发布日期 | 频道 | 标题与原链接 | 看点 / 中文标题 | 状态 | 卡片数 |")
        lines.append("|---|---|---|---|---|---|")
        for ep in by_week[wk]:
            dt = ep.get("published_at") or "—"
            plat = (ep.get("platform") or "—").replace("YouTube · ", "").replace("|", "｜")
            title = (ep.get("original_title") or ep["episode_slug"]).replace("|", "｜")
            tcol = f"[{title}]({ep['source_url']})" if ep.get("source_url") else title
            note = (ep.get("editor_note") or ep.get("series_title") or "—").replace("|", "｜")
            lines.append(
                f"| {dt} | {plat} | {tcol} | {note} | ✅ `{ep['episode_slug']}` | {ep.get('story_count', 0)} 叙事 / {ep.get('question_count', 0)} 问答 |"
            )
        lines.append("")
    if wl_queued:
        lines.extend(
            [
                f"## 可点播生成池（展示前 10 / 共 {len(wl_queued)} 期）",
                "",
                "| 发布日期 | 频道 | 标题与原链接 | 看点 / 中文标题 | 状态 |",
                "|---|---|---|---|---|",
            ]
        )
        for it in wl_queued[:10]:
            t = (it.get("title") or "—").replace("|", "｜")
            yt = it.get("url") or it.get("youtube_url") or ""
            tcol = f"[{t}]({yt})" if yt else t
            ch = (it.get("channel") or "—").replace("|", "｜")
            note = (it.get("note") or it.get("title_zh") or "—").replace("|", "｜")
            lines.append(f"| {it.get('published_at') or '-'} | {ch} | {tcol} | {note} | ⚡ 可点播生成 |")
        lines.append("")
    tags = ", ".join(f"`{t}`" for t in (index_doc.get("all_tags") or [])[:24])
    if tags:
        lines.extend(["### 热门关键词 / Top Tags", tags])
    return "\n".join(lines) + "\n"


def select_weekly_hits(
    index_doc: dict[str, Any],
    *,
    week: str | None = None,
    limit: int = 3,
) -> tuple[str | None, list[dict[str, Any]], list[dict[str, Any]]]:
    """Legacy curated-week helper preserved for explicit recommend without fallback distortion."""
    episodes = index_doc.get("episodes") or []
    if not episodes:
        return None, [], []
    weeks = sorted({e.get("week") for e in episodes if e.get("week")}, reverse=True)
    target_week = week.strip().upper() if week else (index_doc.get("latest_week") or (weeks[0] if weeks else None))
    selected_eps = [e for e in episodes if e.get("week") == target_week] if target_week else []

    hits: list[dict[str, Any]] = []
    max_stories = max((len(e.get("story_summaries") or []) for e in selected_eps), default=0)
    for idx in range(max_stories):
        for ep in selected_eps:
            stories = ep.get("story_summaries") or []
            if idx < len(stories) and len(hits) < limit:
                st = stories[idx]
                hits.append(
                    {
                        "score": 100.0 - len(hits),
                        "matched_terms": [target_week or "latest"],
                        "card_type": "narrative_story",
                        "stage": "b",
                        "episode_slug": ep["episode_slug"],
                        "episode_title": ep.get("original_title"),
                        "source_url": ep.get("source_url"),
                        "published_at": ep.get("published_at"),
                        "review_status": ep.get("review_status"),
                        "story_id": st["story_id"],
                        "package_rel": (ep.get("files") or {}).get("package"),
                        "summary": st,
                    }
                )
    return target_week, selected_eps, hits


def _expand_first_ready_item(
    items: list[dict[str, Any]],
    *,
    locale: str,
    source_mode: str,
    remote_base: str,
    local_dir: Path,
    timeout: int,
) -> dict[str, Any] | None:
    for it in items:
        if it["status"] != "published" or not it.get("package_rel"):
            continue
        hit_stub: dict[str, Any] | None = None
        if it.get("story_summaries"):
            st = it["story_summaries"][0]
            hit_stub = {
                "score": 100.0,
                "matched_terms": it["matched_terms"] or [it["display_date"]],
                "card_type": "narrative_story",
                "episode_slug": it["episode_slug"],
                "review_status": it.get("review_status"),
                "story_id": st["story_id"],
                "package_rel": it["package_rel"],
            }
        elif it.get("question_summaries"):
            q = it["question_summaries"][0]
            hit_stub = {
                "score": 90.0,
                "matched_terms": it["matched_terms"] or [it["display_date"]],
                "card_type": "question_unit",
                "episode_slug": it["episode_slug"],
                "review_status": it.get("review_status"),
                "card_id": q["card_id"],
                "package_rel": it["package_rel"],
            }
        if hit_stub:
            try:
                hyd = hydrate_hits(
                    [hit_stub],
                    locale=locale,
                    source_mode=source_mode,
                    remote_base=remote_base,
                    local_dir=local_dir,
                    timeout=timeout,
                )
                if hyd:
                    return {"rank": it["rank"], "title": it["title"], "hydrated": hyd[0]}
            except Exception:
                continue
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)

    for name in ("list", "catalog", "weekly", "recommend", "search", "get"):
        p = sub.add_parser(name)
        p.add_argument("--source", choices=("auto", "remote", "local"), help="Index source mode")
        p.add_argument("--remote-base", help="Override GitHub raw library base URL")
        p.add_argument("--local-dir", default=str(DEFAULT_LIBRARY_DIR), help="Local library directory")
        p.add_argument("--user-dir", help="Override ~/.follow-podcast directory")
        p.add_argument("--format", choices=("markdown", "json"), default="markdown", help="Output format")
        if name == "weekly":
            p.add_argument("--basis", choices=("published", "curated", "latest-curated"), default="published", help="published (original date) or curated (curator week)")
            p.add_argument("--window", choices=("week", "7d", "30d"), default="week", help="Date window for basis=published")
            p.add_argument("--week", help="ISO week YYYY-Www")
            p.add_argument("--query", help="Explicit topic/guest filter overriding saved interests")
            p.add_argument("--match", choices=("any", "all"), default="any", help="Match any or all explicit query interests")
            p.add_argument("--exclude", help="Comma-separated topics/terms to exclude")
            p.add_argument("--ready-only", action="store_true", help="Only return episodes with ready story cards")
            p.add_argument("--no-expand", action="store_true", help="Only return ordered list without expanding first ready card")
            p.add_argument("--no-user-profile", action="store_true", help="Ignore saved profile.interests")
            p.add_argument("--tz", help="IANA timezone (e.g. Asia/Taipei)")
            p.add_argument("--now", help="Override ISO-8601 current timestamp for deterministic runs")
            p.add_argument("--locale", choices=("both", "zh", "en"), default="both", help="Card language filter")
            p.add_argument("--limit", type=int, default=5, help="Max total unified recommendations (default: 5)")
            p.add_argument("--on-demand-limit", type=int, help="Optional cap on on-demand entries without appending extras")
        if name == "recommend":
            p.add_argument("--query", help="Optional topic/guest filter for recommendations")
            p.add_argument("--locale", choices=("both", "zh", "en"), default="both", help="Card language filter")
            p.add_argument("--limit", type=int, default=4, help="Max on-demand recommendations to show")
        if name == "search":
            p.add_argument("--query", required=True, help="Keywords in Chinese and/or English")
            p.add_argument("--stage", choices=("all", "a", "b"), default="all", help="Filter Stage A / Stage B")
            p.add_argument("--locale", choices=("both", "zh", "en"), default="both", help="Card language filter")
            p.add_argument("--episode", help="Optional episode_slug filter")
            p.add_argument("--limit", type=int, default=5, help="Max matched card groups")
        if name == "get":
            p.add_argument("--episode", required=True, help="Episode slug")
            p.add_argument("--card-id", help="Specific Stage A card_id")
            p.add_argument("--story-id", help="Specific Stage B story_id")
            p.add_argument("--locale", choices=("both", "zh", "en"), default="both")

    args = parser.parse_args(argv)
    try:
        udir = Path(args.user_dir).expanduser() if getattr(args, "user_dir", None) else None
        full_cfg = _load_user_and_default_config(user_dir=udir)
        lib_cfg = full_cfg["library"]
        prof_cfg = full_cfg["profile"]

        src_mode = args.source or lib_cfg.get("source_mode", "auto")
        remote_base = args.remote_base or lib_cfg.get("remote_base", DEFAULT_REMOTE_BASE)
        timeout = int(lib_cfg.get("timeout_sec", 6))
        local_dir = Path(args.local_dir)

        if args.mode == "weekly":
            index_doc, idx_used, idx_err = _safe_load_optional_json(
                "index.json",
                source_mode=src_mode,
                remote_base=remote_base,
                local_dir=local_dir,
                timeout=timeout,
            )
            wl_remote_base = (index_doc or {}).get("raw_base") or remote_base
            wl_doc, wl_used, wl_err = _safe_load_optional_json(
                "watchlist.json",
                source_mode=src_mode,
                remote_base=wl_remote_base,
                local_dir=local_dir,
                timeout=timeout,
            )
            if index_doc is None and wl_doc is None:
                raise ValueError(
                    f"Offline / library unavailable: cannot read index.json ({idx_err}) or watchlist.json ({wl_err})"
                )

            missing_sources: list[str] = []
            if index_doc is None:
                missing_sources.append("index")
            if wl_doc is None:
                missing_sources.append("watchlist")
            partial_data = bool(missing_sources)
            source_used = idx_used or wl_used or "local"

            target_tz = resolve_timezone(args.tz, prof_cfg.get("timezone"))
            now_dt = resolve_now(args.now, target_tz)
            saved_interests = [] if args.no_user_profile else list(prof_cfg.get("interests") or [])
            exclude_list = _parse_terms_list(args.exclude)

            res = select_weekly_v32(
                index_doc,
                wl_doc,
                basis=args.basis,
                window=args.window,
                week=args.week,
                query=args.query,
                saved_interests=saved_interests,
                match_mode=args.match,
                exclude=exclude_list,
                ready_only=args.ready_only,
                limit=max(1, args.limit),
                tz=target_tz,
                now_dt=now_dt,
            )

            # Optional explicit cap on on-demand entries (never appends extra candidates)
            if args.on_demand_limit is not None:
                od_cap = max(0, args.on_demand_limit)
                filtered_items: list[dict[str, Any]] = []
                od_seen = 0
                for it in res["items"]:
                    if it["status"] == "on_demand":
                        if od_seen >= od_cap:
                            continue
                        od_seen += 1
                    filtered_items.append(it)
                for new_rank, it in enumerate(filtered_items, 1):
                    it["rank"] = new_rank
                    it["action"] = f"看 #{new_rank}" if it["status"] == "published" else f"生成 #{new_rank}"
                res["items"] = filtered_items

            hydrate_mode = "remote" if source_used == "remote" else "local"
            expanded = (
                None
                if (args.no_expand or index_doc is None)
                else _expand_first_ready_item(
                    res["items"],
                    locale=args.locale,
                    source_mode=hydrate_mode,
                    remote_base=wl_remote_base,
                    local_dir=local_dir,
                    timeout=timeout,
                )
            )

            if args.format == "json":
                payload = {
                    **res,
                    "source_used": source_used,
                    "partial_data": partial_data,
                    "missing_sources": missing_sources,
                    "remote_error": idx_err or wl_err,
                    "expanded_item": expanded,
                    # Legacy compatibility fields (deprecated)
                    "week": res["target_week"],
                    "results": [expanded["hydrated"]] if (expanded and expanded.get("hydrated")) else [],
                    "on_demand_recommendations": [x for x in res["items"] if x["status"] == "on_demand"],
                }
                print(json.dumps(payload, ensure_ascii=False, indent=2))
            else:
                print(
                    format_weekly_v32_markdown(
                        res,
                        expanded_item=expanded,
                        source_used=source_used,
                        partial_data=partial_data,
                        missing_sources=missing_sources,
                        index_doc=index_doc,
                    ),
                    end="",
                )
            return 0

        index_doc, source_used, remote_err = load_library_json(
            "index.json",
            source_mode=src_mode,
            remote_base=remote_base,
            local_dir=local_dir,
            timeout=timeout,
        )

        if args.mode in ("list", "catalog"):
            wl_doc = load_optional_watchlist(
                source_mode="remote" if source_used == "remote" else "local",
                remote_base=index_doc.get("raw_base") or remote_base,
                local_dir=local_dir,
                timeout=timeout,
            )
            if args.format == "json":
                print(
                    json.dumps(
                        {"source_used": source_used, "remote_error": remote_err, "index": index_doc, "watchlist": wl_doc},
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            elif args.mode == "catalog":
                print(format_catalog_markdown(index_doc, source_used, watchlist=wl_doc), end="")
            else:
                print(format_list_markdown(index_doc, source_used), end="")
            return 0

        if args.mode == "recommend":
            wl_doc = load_optional_watchlist(
                source_mode="remote" if source_used == "remote" else "local",
                remote_base=index_doc.get("raw_base") or remote_base,
                local_dir=local_dir,
                timeout=timeout,
            )
            ready_hits = (
                search_index(index_doc, args.query, stage="all", limit=2)
                if args.query
                else select_weekly_hits(index_doc, limit=2)[2]
            )
            hydrated = hydrate_hits(
                ready_hits,
                locale=args.locale,
                source_mode="remote" if source_used == "remote" else "local",
                remote_base=index_doc.get("raw_base") or remote_base,
                local_dir=local_dir,
                timeout=timeout,
            )
            on_demand_picks = select_on_demand_recommendations(wl_doc, query=args.query, limit=max(1, args.limit))
            if args.format == "json":
                print(
                    json.dumps(
                        {
                            "query": args.query,
                            "source_used": source_used,
                            "remote_error": remote_err,
                            "ready_story_cards": hydrated,
                            "on_demand_recommendations": on_demand_picks,
                        },
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            else:
                title_line = f"# 播客推荐：`{args.query}`" if args.query else "# 播客推荐（现货故事卡 + 可点播生成）"
                ready_lines = "\n".join(
                    (
                        f"- **[{h['source'].get('original_title')}]({h['source'].get('source_url')})** (`{h['episode_slug']}` · `✅ 现货故事卡`)"
                        if h["source"].get("source_url")
                        else f"- **{h['source'].get('original_title')}** (`{h['episode_slug']}` · `✅ 现货故事卡`)"
                    )
                    for h in hydrated
                ) or "（当前主题暂无现货故事卡，可从下方精选池直接点播生成）"
                od_md = format_on_demand_section(
                    on_demand_picks,
                    heading="### ⚡ 推荐点播生成（回复编号即刻拉字幕出卡）",
                )
                print(f"{title_line}\n\n数据来源：`{source_used}`\n\n### ✅ 现货双语故事卡（即点即看）\n{ready_lines}\n{od_md}", end="")
            return 0

        if args.mode == "search":
            hits = search_index(
                index_doc,
                args.query,
                stage=args.stage,
                limit=max(1, args.limit),
                episode_filter=args.episode,
            )
            hydrated = hydrate_hits(
                hits,
                locale=args.locale,
                source_mode="remote" if source_used == "remote" else "local",
                remote_base=index_doc.get("raw_base") or remote_base,
                local_dir=local_dir,
                timeout=timeout,
            )
            wl_doc = load_optional_watchlist(
                source_mode="remote" if source_used == "remote" else "local",
                remote_base=index_doc.get("raw_base") or remote_base,
                local_dir=local_dir,
                timeout=timeout,
            )
            wl_hits = search_watchlist(wl_doc, args.query, limit=5)
            if args.format == "json":
                print(
                    json.dumps(
                        {
                            "query": args.query,
                            "source_used": source_used,
                            "remote_error": remote_err,
                            "match_count": len(hydrated),
                            "results": hydrated,
                            "watchlist_hits": wl_hits,
                            "available_tags": index_doc.get("all_tags") or [],
                            "episodes": [
                                {"slug": e["episode_slug"], "title": e.get("original_title")}
                                for e in (index_doc.get("episodes") or [])
                            ],
                        },
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            else:
                print(
                    format_hits_markdown(
                        args.query,
                        hydrated,
                        source_used,
                        index_doc,
                        watchlist_hits=wl_hits,
                    ),
                    end="",
                )
            return 0

        if args.mode == "get":
            ep = next((e for e in (index_doc.get("episodes") or []) if e["episode_slug"] == args.episode), None)
            if not ep:
                raise ValueError(f"Episode not found in library: {args.episode}")
            pkg_rel = (ep.get("files") or {}).get("package")
            if not pkg_rel:
                raise ValueError(f"Episode {args.episode} has no package file")
            hydrated = hydrate_hits(
                [
                    {
                        "score": 100.0,
                        "matched_terms": [args.episode],
                        "card_type": "narrative_story",
                        "episode_slug": args.episode,
                        "review_status": ep.get("review_status"),
                        "story_id": st["story_id"],
                        "package_rel": pkg_rel,
                    }
                    for st in (
                        [{"story_id": args.story_id}]
                        if args.story_id
                        else ([] if args.card_id else (ep.get("story_summaries") or []))
                    )
                ]
                + [
                    {
                        "score": 90.0,
                        "matched_terms": [args.episode],
                        "card_type": "question_unit",
                        "episode_slug": args.episode,
                        "review_status": ep.get("review_status"),
                        "card_id": q["card_id"],
                        "package_rel": pkg_rel,
                    }
                    for q in (
                        [{"card_id": args.card_id}]
                        if args.card_id
                        else ([] if args.story_id else (ep.get("question_summaries") or []))
                    )
                ],
                locale=args.locale,
                source_mode="remote" if source_used == "remote" else "local",
                remote_base=index_doc.get("raw_base") or remote_base,
                local_dir=local_dir,
                timeout=timeout,
            )
            if args.format == "json":
                print(json.dumps({"source_used": source_used, "results": hydrated}, ensure_ascii=False, indent=2))
            else:
                print(format_hits_markdown(args.episode, hydrated, source_used, index_doc), end="")
            return 0
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
