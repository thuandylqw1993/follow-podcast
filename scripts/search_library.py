#!/usr/bin/env python3
"""Zero-token keyword search over the curated Follow Podcast public library.

Zero external dependencies (Python 3.9+ standard library only).

Source resolution (``--source auto``, default):
  1. Fetches the latest ``library/index.json`` from GitHub Raw so users receive
     newly published episodes without reinstalling the skill.
  2. Falls back seamlessly to the local bundled ``library/`` folder whenever
     offline or inside a network-restricted sandbox.

Usage:
  python3 scripts/search_library.py list
  python3 scripts/search_library.py search --query "OpenClaw 安全" --format markdown
  python3 scripts/search_library.py search --query "Jolly logo" --stage b --locale both --format json
  python3 scripts/search_library.py get --episode lenny-metas-muse --story-id muse-jolly-avatar --format markdown
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parents[1]
USER_DIR = Path.home() / ".follow-podcast"
DEFAULT_LIBRARY_DIR = SKILL_ROOT / "library"
DEFAULT_REMOTE_BASE = "https://raw.githubusercontent.com/thuandylqw1993/follow-podcast/main/library"
USER_AGENT = "follow-podcast-library-client/3.0"

STAGES = ("start", "obstacle", "conflict", "turn", "development")
LABELS = {
    "zh": ("起点", "阻力", "冲突", "转折", "发展"),
    "en": ("Start", "Obstacle", "Conflict", "Turn", "Development"),
}
CJK_SEQ_RE = re.compile(r"[\u4e00-\u9fff]+")
ALNUM_RE = re.compile(r"[a-z0-9][a-z0-9_+-]*")
SPLIT_PHRASE_RE = re.compile(r"[\s,，、;；/|]+")


def _load_library_config(user_dir: Path | None = None) -> dict[str, Any]:
    cfg: dict[str, Any] = {
        "remote_base": DEFAULT_REMOTE_BASE,
        "source_mode": "auto",
        "timeout_sec": 6,
    }
    udir = user_dir if user_dir is not None else USER_DIR
    for path in (SKILL_ROOT / "config" / "config.example.json", udir / "config.json"):
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
                lib_cfg = data.get("library")
                if isinstance(lib_cfg, dict):
                    cfg.update({k: v for k, v in lib_cfg.items() if v is not None})
            except Exception:
                pass
    return cfg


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


def tokenize_query(query: str) -> tuple[list[str], list[str]]:
    """Extract normalized phrases and search tokens (English words + CJK phrases/bigrams)."""
    cleaned = query.strip().lower()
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
    title_blob = " ".join(t.lower() for t in titles if t)
    tag_list = [t.lower() for t in tags if t]
    tag_blob = " ".join(tag_list)
    meta_blob = " ".join(m.lower() for m in episode_meta if m)
    sum_blob = " ".join(s.lower() for s in summaries if s)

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


def load_optional_watchlist(
    *,
    source_mode: str,
    remote_base: str,
    local_dir: Path,
    timeout: int,
) -> dict[str, Any] | None:
    try:
        doc, _, _ = load_library_json(
            "watchlist.json",
            source_mode=source_mode,
            remote_base=remote_base,
            local_dir=local_dir,
            timeout=timeout,
        )
        return doc if isinstance(doc, dict) else None
    except Exception:
        return None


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
        title_blob = f"{title} {title_zh}".lower()
        hay = f"{title_blob} {channel} {feed}".lower()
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
        yt = it.get("youtube_url") or it.get("url") or ""
        slug = it.get("suggested_slug") or f"ep-{(it.get('video_id') or 'x')[:6]}"
        scored.append(
            {
                "score": round(score, 2),
                "matched_terms": matched,
                **it,
                "slug": slug,
                "fetch_cmd": f'python3 scripts/fetch_youtube.py episode --url "{yt}" --out work/{slug} --source-id {slug}' if yt else "",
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
            yt = it.get("youtube_url") or it.get("url") or ""
            slug = it.get("suggested_slug") or f"ep-{(it.get('video_id') or 'x')[:6]}"
            picked.append(
                {
                    **it,
                    "slug": slug,
                    "fetch_cmd": f'python3 scripts/fetch_youtube.py episode --url "{yt}" --out work/{slug} --source-id {slug}',
                }
            )
        idx += 1
    return picked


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
        yt = w.get("youtube_url") or w.get("url") or ""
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
            yt = it.get("youtube_url") or ""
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
    """Select featured narrative cards (falling back to high-potential Q&A) for the target/latest week."""
    episodes = index_doc.get("episodes") or []
    if not episodes:
        return None, [], []
    weeks = sorted({e.get("week") for e in episodes if e.get("week")}, reverse=True)
    target_week = week.strip().upper() if week else (index_doc.get("latest_week") or (weeks[0] if weeks else None))
    selected_eps = [e for e in episodes if e.get("week") == target_week] if target_week else episodes[:2]
    if not selected_eps and episodes:
        # Requested week has no entries yet; fall back cleanly to latest week.
        target_week = weeks[0] if weeks else None
        selected_eps = [e for e in episodes if e.get("week") == target_week] if target_week else episodes[:1]

    hits: list[dict[str, Any]] = []
    # Pick top Stage B narrative stories round-robin across episodes so every weekly episode gets represented!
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
    if len(hits) < limit:
        for ep in selected_eps:
            for q in ep.get("question_summaries") or []:
                if len(hits) >= limit:
                    break
                if q.get("narrative_potential") == "high":
                    hits.append(
                        {
                            "score": 80.0 - len(hits),
                            "matched_terms": [target_week or "latest"],
                            "card_type": "question_unit",
                            "stage": "a",
                            "episode_slug": ep["episode_slug"],
                            "episode_title": ep.get("original_title"),
                            "source_url": ep.get("source_url"),
                            "published_at": ep.get("published_at"),
                            "review_status": ep.get("review_status"),
                            "card_id": q["card_id"],
                            "package_rel": (ep.get("files") or {}).get("package"),
                            "summary": q,
                        }
                    )
    return target_week, selected_eps, hits


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)

    for name in ("list", "catalog", "weekly", "recommend", "search", "get"):
        p = sub.add_parser(name)
        p.add_argument("--source", choices=("auto", "remote", "local"), help="Index source mode")
        p.add_argument("--remote-base", help="Override GitHub raw library base URL")
        p.add_argument("--local-dir", default=str(DEFAULT_LIBRARY_DIR), help="Local library directory")
        p.add_argument("--format", choices=("markdown", "json"), default="markdown", help="Output format")
        if name == "weekly":
            p.add_argument("--week", help="Optional ISO week (e.g. 2026-W50); defaults to latest week in library")
            p.add_argument("--locale", choices=("both", "zh", "en"), default="both", help="Card language filter")
            p.add_argument("--limit", type=int, default=2, help="Max featured story cards to output")
            p.add_argument("--on-demand-limit", type=int, default=4, help="Max on-demand picks appended to weekly recommendations")
        if name == "recommend":
            p.add_argument("--query", help="Optional topic/guest filter for personalized recommendations")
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
        cfg = _load_library_config()
        src_mode = args.source or cfg.get("source_mode", "auto")
        remote_base = args.remote_base or cfg.get("remote_base", DEFAULT_REMOTE_BASE)
        timeout = int(cfg.get("timeout_sec", 6))
        local_dir = Path(args.local_dir)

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

        if args.mode == "weekly":
            target_week, selected_eps, hits = select_weekly_hits(
                index_doc,
                week=args.week,
                limit=max(1, args.limit),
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
            on_demand_picks = select_on_demand_recommendations(wl_doc, limit=max(0, args.on_demand_limit))
            if args.format == "json":
                print(
                    json.dumps(
                        {
                            "week": target_week,
                            "source_used": source_used,
                            "remote_error": remote_err,
                            "episodes": [
                                {
                                    "slug": e["episode_slug"],
                                    "title": e.get("original_title"),
                                    "source_url": e.get("source_url"),
                                    "editor_note": e.get("editor_note"),
                                }
                                for e in selected_eps
                            ],
                            "results": hydrated,
                            "on_demand_recommendations": on_demand_picks,
                        },
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            else:
                ep_lines = "\n".join(
                    (
                        f"- **[{e.get('original_title')}]({e.get('source_url')})** (`{e['episode_slug']}`)"
                        if e.get("source_url")
                        else f"- **{e.get('original_title')}** (`{e['episode_slug']}`)"
                    )
                    + (f" — {e['editor_note']}" if e.get("editor_note") else "")
                    for e in selected_eps
                )
                header = (
                    f"# 本周精选播客故事卡（{target_week or '最新'}）\n\n"
                    f"数据来源：`{source_used}`\n\n"
                    f"### 现货双语故事卡（即点即看）\n{ep_lines or '（暂无）'}\n\n"
                )
                body = format_hits_markdown(target_week or "weekly", hydrated, source_used, index_doc)
                body_rest = "\n".join(body.splitlines()[1:]).lstrip()
                od_md = format_on_demand_section(
                    on_demand_picks,
                    heading="### 🔥 本周可点播推荐（选 1 期即刻生成双语故事卡）",
                )
                print(header + body_rest + od_md + "\n", end="")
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
            pkg, _, _ = load_library_json(
                pkg_rel,
                source_mode="remote" if source_used == "remote" else "local",
                remote_base=index_doc.get("raw_base") or remote_base,
                local_dir=local_dir,
                timeout=timeout,
            )
            hits = []
            if args.story_id:
                hits.append(
                    {
                        "score": 100.0,
                        "matched_terms": [args.story_id],
                        "card_type": "narrative_story",
                        "episode_slug": args.episode,
                        "review_status": ep.get("review_status"),
                        "story_id": args.story_id,
                        "package_rel": pkg_rel,
                    }
                )
            elif args.card_id:
                hits.append(
                    {
                        "score": 100.0,
                        "matched_terms": [args.card_id],
                        "card_type": "question_unit",
                        "episode_slug": args.episode,
                        "review_status": ep.get("review_status"),
                        "card_id": args.card_id,
                        "package_rel": pkg_rel,
                    }
                )
            else:
                for st in ep.get("story_summaries") or []:
                    hits.append(
                        {
                            "score": 100.0,
                            "matched_terms": [args.episode],
                            "card_type": "narrative_story",
                            "episode_slug": args.episode,
                            "review_status": ep.get("review_status"),
                            "story_id": st["story_id"],
                            "package_rel": pkg_rel,
                        }
                    )
                for q in ep.get("question_summaries") or []:
                    hits.append(
                        {
                            "score": 90.0,
                            "matched_terms": [args.episode],
                            "card_type": "question_unit",
                            "episode_slug": args.episode,
                            "review_status": ep.get("review_status"),
                            "card_id": q["card_id"],
                            "package_rel": pkg_rel,
                        }
                    )
            hydrated = hydrate_hits(
                hits,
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
