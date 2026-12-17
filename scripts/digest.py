#!/usr/bin/env python3
"""Personal weekly digest, user preferences & themed report generator (PRD v3.2).

Zero external dependencies (Python 3.9+ standard library only).

Strictly stores all user preferences, subscription schedules, execution ledger,
and generated digest files under ``~/.follow-podcast/`` (or ``--user-dir``).
NEVER writes to the public ``library/`` repository directory.
Uses Follow Podcast's v0.10.0 ten-palette Five Elements reading picker directly.
"""

from __future__ import annotations

import argparse
import hashlib
import html as html_lib
import importlib.util
import json
import re
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_USER_DIR = Path.home() / ".follow-podcast"
DEFAULT_LIBRARY_DIR = SKILL_ROOT / "library"

WEEKDAY_MAP = {
    "mon": 0, "monday": 0, "1": 0, "周一": 0,
    "tue": 1, "tuesday": 1, "2": 1, "周二": 1,
    "wed": 2, "wednesday": 2, "3": 2, "周三": 2,
    "thu": 3, "thursday": 3, "4": 3, "周四": 3,
    "fri": 4, "friday": 4, "5": 4, "周五": 4,
    "sat": 5, "saturday": 5, "6": 5, "周六": 5,
    "sun": 6, "sunday": 6, "0": 6, "7": 6, "周日": 6,
}


def _load_mod(name: str, filename: str):
    p = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(name, p)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SRCH = _load_mod("search_library", "search_library.py")
POD = _load_mod("podcast", "podcast.py")
TM = _load_mod("theme_manager", "theme_manager.py")


def _esc(raw: Any) -> str:
    return html_lib.escape(str(raw or ""), quote=True)


def _user_cfg_path(user_dir: Path) -> Path:
    return user_dir / "config.json"


def _state_path(user_dir: Path) -> Path:
    return user_dir / "digest_state.json"


def load_user_config(user_dir: Path) -> dict[str, Any]:
    p = _user_cfg_path(user_dir)
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_user_config(user_dir: Path, cfg: dict[str, Any]) -> Path:
    user_dir.mkdir(parents=True, exist_ok=True)
    p = _user_cfg_path(user_dir)
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def load_state(user_dir: Path) -> dict[str, Any]:
    p = _state_path(user_dir)
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {"subscriptions": {}, "ledger": {}}


def save_state(user_dir: Path, state: dict[str, Any]) -> Path:
    user_dir.mkdir(parents=True, exist_ok=True)
    p = _state_path(user_dir)
    p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def parse_weekday(raw: str | int) -> int:
    key = str(raw).strip().lower()
    if key not in WEEKDAY_MAP:
        raise ValueError(f"Unsupported weekday: {raw!r}. Use mon..sun or 1..7.")
    return WEEKDAY_MAP[key]


def parse_hhmm(raw: str) -> tuple[int, int]:
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", raw.strip())
    if not m:
        raise ValueError(f"Time must be HH:MM (24h), got: {raw!r}")
    hh, mm = int(m.group(1)), int(m.group(2))
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        raise ValueError(f"Invalid clock time: {raw!r}")
    return hh, mm


def compute_next_run(
    weekday: int,
    hh: int,
    mm: int,
    tz_name: str,
    *,
    after_dt: datetime | None = None,
) -> datetime:
    """Compute next valid local execution timestamp, handling DST gaps & folds safely."""
    tz = ZoneInfo(tz_name)
    ref = after_dt.astimezone(tz) if after_dt else datetime.now(tz)
    days_ahead = (weekday - ref.weekday()) % 7
    for step in range(4):
        cand_date = ref.date() + timedelta(days=days_ahead + step * 7)
        naive = datetime.combine(cand_date, time(hh, mm))
        dt_f0 = naive.replace(tzinfo=tz, fold=0)
        rt = dt_f0.astimezone(timezone.utc).astimezone(tz)
        if (rt.hour, rt.minute) != (hh, mm):
            probe = datetime.combine(cand_date, time(0, 0)).replace(tzinfo=tz)
            end_probe = probe + timedelta(hours=6)
            found = None
            cur = probe
            while cur <= end_probe:
                cur_utc = cur.astimezone(timezone.utc)
                back = cur_utc.astimezone(tz)
                if back.date() == cand_date and (back.hour > hh or (back.hour == hh and back.minute >= mm)):
                    found = back
                    break
                cur = (cur_utc + timedelta(minutes=1)).astimezone(tz)
            dt_valid = found or rt
        else:
            dt_valid = rt
        if dt_valid > ref:
            return dt_valid
    return datetime.combine(ref.date() + timedelta(days=7), time(hh, mm)).replace(tzinfo=tz, fold=0)


def manage_profile(
    action: str,
    *,
    user_dir: Path,
    interests: list[str] | None = None,
    tz_name: str | None = None,
) -> dict[str, Any]:
    cfg = load_user_config(user_dir)
    prof = cfg.setdefault("profile", {"interests": [], "preferred_channels": [], "timezone": None})
    if action == "show":
        return {"status": "ok", "profile": prof, "config_path": str(_user_cfg_path(user_dir))}
    if action == "set-interests":
        prof["interests"] = SRCH._parse_terms_list(interests or [])
        path = save_user_config(user_dir, cfg)
        return {"status": "saved", "profile": prof, "config_path": str(path)}
    if action == "clear-interests":
        prof["interests"] = []
        path = save_user_config(user_dir, cfg)
        return {"status": "cleared", "profile": prof, "config_path": str(path)}
    if action == "set-tz":
        if tz_name:
            ZoneInfo(tz_name)
        prof["timezone"] = tz_name
        path = save_user_config(user_dir, cfg)
        return {"status": "saved", "profile": prof, "config_path": str(path)}
    raise ValueError(f"Unknown profile action: {action}")


def configure_subscription(
    *,
    user_dir: Path,
    sub_id: str = "default",
    weekday: str | int = "mon",
    hhmm: str = "08:00",
    tz_name: str | None = None,
    window: str = "7d",
    limit: int = 5,
    theme: str | None = None,
    landscape: str | None = None,
    delivery: str = "agent_session",
    scheduler_mode: str = "local",
    now_dt: datetime | None = None,
) -> dict[str, Any]:
    wd = parse_weekday(weekday)
    hh, mm = parse_hhmm(hhmm)
    tz = SRCH.resolve_timezone(tz_name, load_user_config(user_dir).get("profile", {}).get("timezone"))
    tz_key = getattr(tz, "key", SRCH.DEFAULT_TZ)
    ref_now = now_dt.astimezone(tz) if now_dt else datetime.now(tz)

    if window not in ("7d", "week", "latest-curated"):
        raise ValueError(f"Unsupported subscription window {window!r}")

    if theme:
        TM.set_user_theme_preference(theme, landscape=landscape, user_dir=user_dir)

    state = load_state(user_dir)
    subs = state.setdefault("subscriptions", {})
    prev = subs.get(sub_id) or {}

    if scheduler_mode == "none":
        sub_rec = {
            "id": sub_id,
            "task_id": None,
            "enabled": False,
            "status": "not_enabled",
            "weekday": wd,
            "time": f"{hh:02d}:{mm:02d}",
            "timezone": tz_key,
            "window": window,
            "limit": max(1, limit),
            "delivery": delivery,
            "scheduler_mode": "none",
            "next_run_at": None,
            "updated_at": ref_now.isoformat(),
        }
        subs[sub_id] = sub_rec
        save_state(user_dir, state)
        return {
            **sub_rec,
            "manual_command": f"python3 scripts/digest.py run --id {sub_id}",
            "message": "宿主未授予定时调度权限，订阅尚未启用；可使用手动运行或试用预览。",
        }

    next_dt = compute_next_run(wd, hh, mm, tz_key, after_dt=ref_now)
    task_id = prev.get("task_id") or f"fp-digest-{sub_id}"
    ledger = state.get("ledger") or {}
    cur_week_key = f"{sub_id}:{tz_key}:{SRCH.format_iso_week(ref_now.date())}"
    already_delivered = (ledger.get(cur_week_key) or {}).get("status") == "delivered"
    if already_delivered and next_dt.date().isocalendar()[:2] == ref_now.date().isocalendar()[:2]:
        next_dt = compute_next_run(wd, hh, mm, tz_key, after_dt=next_dt + timedelta(hours=1))

    sub_rec = {
        "id": sub_id,
        "task_id": task_id,
        "enabled": True,
        "status": "active",
        "weekday": wd,
        "time": f"{hh:02d}:{mm:02d}",
        "timezone": tz_key,
        "window": window,
        "limit": max(1, limit),
        "delivery": delivery,
        "scheduler_mode": scheduler_mode,
        "next_run_at": next_dt.isoformat(),
        "effective_from": "next_week" if already_delivered else "immediate",
        "updated_at": ref_now.isoformat(),
    }
    subs[sub_id] = sub_rec
    save_state(user_dir, state)
    return sub_rec


def transition_subscription(
    action: str,
    *,
    user_dir: Path,
    sub_id: str = "default",
    now_dt: datetime | None = None,
) -> dict[str, Any]:
    state = load_state(user_dir)
    subs = state.setdefault("subscriptions", {})
    rec = subs.get(sub_id)
    if not rec:
        raise ValueError(f"Subscription not found: {sub_id}")
    tz = ZoneInfo(rec.get("timezone") or SRCH.DEFAULT_TZ)
    ref = now_dt.astimezone(tz) if now_dt else datetime.now(tz)
    if action == "pause":
        rec["enabled"] = False
        rec["status"] = "paused"
        rec["next_run_at"] = None
    elif action == "resume":
        if rec.get("scheduler_mode") == "none":
            rec["enabled"] = False
            rec["status"] = "not_enabled"
        else:
            rec["enabled"] = True
            rec["status"] = "active"
            hh, mm = parse_hhmm(rec["time"])
            rec["next_run_at"] = compute_next_run(rec["weekday"], hh, mm, rec["timezone"], after_dt=ref).isoformat()
    elif action == "cancel":
        rec["enabled"] = False
        rec["status"] = "cancelled"
        rec["task_id"] = None
        rec["next_run_at"] = None
    else:
        raise ValueError(f"Unsupported transition: {action}")
    rec["updated_at"] = ref.isoformat()
    save_state(user_dir, state)
    return rec


def _trim_preview(text: str | None, *, is_en: bool) -> str:
    s = re.sub(r"\s+", " ", (text or "")).strip()
    if not s:
        return ""
    if is_en:
        words = s.split()
        return (" ".join(words[:66]).rstrip(".,;:") + "…") if len(words) > 68 else s
    return (s[:117].rstrip("，。、；：") + "…") if len(s) > 120 else s


def _enrich_digest_items(
    items: list[dict[str, Any]],
    *,
    source_mode: str,
    remote_base: str,
    local_dir: Path,
    timeout: int,
) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    pkg_cache: dict[str, dict[str, Any]] = {}
    for it in items:
        rec = dict(it)
        if it["status"] != "published" or not it.get("package_rel"):
            rec["preview"] = None
            enriched.append(rec)
            continue
        rel = it["package_rel"]
        if rel not in pkg_cache:
            try:
                pkg_data, _, _ = SRCH.load_library_json(
                    rel,
                    source_mode="remote" if source_mode == "remote" else "local",
                    remote_base=remote_base,
                    local_dir=local_dir,
                    timeout=timeout,
                )
                pkg_cache[rel] = pkg_data
            except Exception:
                pkg_cache[rel] = {}
        pkg = pkg_cache[rel]
        n_cards = pkg.get("narrative_cards") or []
        q_cards = pkg.get("question_cards") or []
        claims_by_id = {c["claim_id"]: c for c in (pkg.get("claims") or [])}

        st_zh = next((s for s in n_cards if s.get("locale") == "zh"), None)
        st_en = next((s for s in n_cards if s.get("locale") == "en"), None)
        if st_zh:
            first_jump = None
            first_clock = None
            for cid in [cid for st in st_zh.get("stages") or [] for cid in st.get("claim_ids") or []]:
                cl = claims_by_id.get(cid)
                if cl and cl.get("jump_url"):
                    first_jump = cl["jump_url"]
                    first_clock = cl.get("time")
                    break
            rec["preview"] = {
                "headline_zh": st_zh.get("editorial_title"),
                "core_question_zh": st_zh.get("core_question"),
                "summary_zh": _trim_preview(" ".join(st.get("preview", "") for st in (st_zh.get("stages") or [])[:3]), is_en=False),
                "headline_en": (st_en or {}).get("editorial_title"),
                "core_question_en": (st_en or {}).get("core_question"),
                "summary_en": _trim_preview(" ".join(st.get("preview", "") for st in ((st_en or {}).get("stages") or [])[:3]), is_en=True),
                "jump_url": first_jump or it.get("source_url"),
                "jump_clock": first_clock,
                "zh_stages": st_zh.get("stages") or [],
                "en_stages": (st_en or {}).get("stages") or [],
            }
        elif q_cards:
            qz = next((q for q in q_cards if q.get("locale") == "zh"), None)
            qe = next((q for q in q_cards if q.get("locale") == "en"), None)
            rec["preview"] = {
                "headline_zh": (qz or {}).get("question"),
                "core_question_zh": (qz or {}).get("question"),
                "summary_zh": _trim_preview((qz or {}).get("core_answer"), is_en=False),
                "headline_en": (qe or {}).get("question"),
                "core_question_en": (qe or {}).get("question"),
                "summary_en": _trim_preview((qe or {}).get("core_answer"), is_en=True),
                "jump_url": (qz or qe or {}).get("jump_url") or it.get("source_url"),
                "jump_clock": (qz or qe or {}).get("time_range"),
                "zh_stages": [],
                "en_stages": [],
            }
        else:
            rec["preview"] = None
        enriched.append(rec)
    return enriched


def _collect_catchup_items(
    index_doc: dict[str, Any] | None,
    watchlist_doc: dict[str, Any] | None,
    *,
    last_run_at: str | None,
    last_delivered_ids: set[str],
    current_ids: set[str],
    tz: ZoneInfo,
    now_dt: datetime,
    window: str,
) -> list[dict[str, Any]]:
    if window == "week" or not last_run_at:
        return []
    try:
        last_dt = datetime.fromisoformat(last_run_at)
        last_dt = last_dt.replace(tzinfo=tz) if last_dt.tzinfo is None else last_dt.astimezone(tz)
    except Exception:
        return []
    last_day = last_dt.date()
    pool = SRCH.merge_candidate_pools(index_doc, watchlist_doc)
    catchup: list[dict[str, Any]] = []
    for cand in pool:
        if cand["identity_key"] in last_delivered_ids or cand["identity_key"] in current_ids:
            continue
        pdt = SRCH.parse_published_value(cand.get("published_at"), tz)
        if not pdt["valid"]:
            continue
        if pdt["has_time"]:
            dt_l = pdt["dt"]
            if last_dt < dt_l <= now_dt and dt_l.date() == last_day:
                catchup.append({**cand, "display_date": dt_l.date().isoformat()})
        elif pdt["date"] == last_day:
            catchup.append({**cand, "display_date": pdt["date"].isoformat()})
    catchup.sort(key=lambda x: x.get("stable_id") or "")
    return catchup


def render_digest_markdown(doc: dict[str, Any]) -> str:
    hdr = doc["header"]
    lines = [
        f"# Follow Podcast 周报 · {hdr['title']}",
        "",
        f"> 时间范围：`{hdr['date_range_label']}`（{hdr['timezone']}） · 命中 **{hdr['total_items']}** 期（✅ 成品 {hdr['published_count']} / ⚡ 点播 {hdr['on_demand_count']}） · 数据来源：`{hdr['source_used']}` · 快照：`{hdr['library_version']}`",
        "",
    ]
    if doc.get("preview_mode"):
        lines.append("> 💡 **试读预览模式**（未占用每周推送额度，未写入公共库）\n")
    if doc.get("curated_unchanged"):
        lines.append("> ℹ️ 本期精选内容与上一期周报完全一致：**精选未更新**。\n")

    items = doc.get("items") or []
    if not items:
        lines.append(f"本期暂无新收录节目（状态：{doc.get('empty_reason') or 'empty_window'}）。")
        return "\n".join(lines) + "\n"

    if all(x["status"] == "on_demand" for x in items):
        lines.append("> ℹ️ **本期暂无可预览的成品**，以下为可点播推荐（回复编号即可生成故事卡）：\n")

    for it in items:
        t_link = f"[{it['title']}]({it['source_url']})" if it.get("source_url") else it["title"]
        zh_s = f"｜{it['title_zh']}" if it.get("title_zh") else ""
        badge = "✅ 已有双语卡" if it["status"] == "published" else "⚡ 可点播"
        lines.append(f"## #{it['rank']}　{t_link}{zh_s}")
        lines.append(f"{it['display_date']} · {it['channel']} · {badge} · {it['match_reason']}")
        prev = it.get("preview")
        if prev and it["status"] == "published":
            lines.append("")
            lines.append(f"**{prev.get('headline_zh') or it['title']}**")
            if prev.get("summary_zh"):
                lines.append(prev["summary_zh"])
            if prev.get("summary_en"):
                lines.append(f"*{prev['summary_en']}*")
            if prev.get("jump_url"):
                clk = f"从 {prev['jump_clock']} 回听" if prev.get("jump_clock") else "查看原节目"
                lines.append(f"[{clk}]({prev['jump_url']})")
        else:
            lines.append(f"回复「**{it['action']}**」拉取原版字幕生成双语故事卡。")
        lines.append("")

    catchup = doc.get("catchup_items") or []
    if catchup:
        lines.extend(["---", "", f"<details><summary>上次发送后补录（{len(catchup)} 期，不计入本期新增）</summary>", ""])
        for c in catchup:
            t_link = f"[{c['title']}]({c['source_url']})" if c.get("source_url") else c["title"]
            lines.append(f"- `{c['display_date']}` · {t_link}（{c['channel']}）")
        lines.extend(["", "</details>", ""])
    return "\n".join(lines).rstrip() + "\n"


def render_digest_html(doc: dict[str, Any], cfg: dict[str, Any], *, user_dir: Path | None = None) -> str:
    base_css = (SKILL_ROOT / "templates" / "card-theme.css").read_text(encoding="utf-8")
    shell = (SKILL_ROOT / "templates" / "card-shell.html").read_text(encoding="utf-8")
    requested = (cfg.get("output") or {}).get("theme") or "auto"
    theme_css, picker_html = POD.reading_ui(requested, user_dir=user_dir)
    css = base_css + theme_css
    hdr = doc["header"]
    items = doc.get("items") or []

    cards_parts: list[str] = []
    if items and all(x["status"] == "on_demand" for x in items):
        cards_parts.append('<p class="fp-answer">本期暂无可预览的成品，以下均来自可点播推荐（确认后拉字幕生成）：</p>')

    for it in items:
        t_html = (
            f'<a href="{_esc(it["source_url"])}" target="_blank" rel="noopener noreferrer">{_esc(it["title"])}</a>'
            if it.get("source_url")
            else _esc(it["title"])
        )
        zh_sub = f'<p class="fp-core-q">{_esc(it["title_zh"])}</p>' if it.get("title_zh") else ""
        badge = "✅ 已有双语卡" if it["status"] == "published" else "⚡ 可点播"
        prev = it.get("preview")
        prev_html = ""
        expand_html = ""
        if prev and it["status"] == "published":
            jump_html = (
                f'<a class="fp-pill fp-pill--jump" href="{_esc(prev["jump_url"])}" target="_blank" rel="noopener noreferrer">'
                f'▶ {_esc("从 " + prev["jump_clock"] + " 回听" if prev.get("jump_clock") else "原节目入口")}</a>'
                if prev.get("jump_url")
                else ""
            )
            prev_html = (
                f'<div class="fp-preview-box">'
                f'<p class="fp-preview-row"><strong>{_esc(prev.get("headline_zh") or "")}</strong></p>'
                f'<p class="fp-preview-row">{_esc(prev.get("summary_zh") or "")}</p>'
                f'<p class="fp-preview-row">{_esc(prev.get("summary_en") or "")}</p>'
                f'<div>{jump_html}</div>'
                f'</div>'
            )
            if prev.get("zh_stages"):
                stage_rows = "".join(
                    f'<div class="fp-stage" data-stage="{_esc(st["stage"])}">'
                    f'<span class="fp-stage-label">{_esc(lbl)}</span>'
                    f'<p class="fp-stage-body">{_esc(st["body"])}</p>'
                    f'</div>'
                    for lbl, st in zip(SRCH.LABELS["zh"], prev["zh_stages"])
                )
                expand_html = f'<details class="fp-sources"><summary>展开五段故事卡（中文 / EN）</summary><div class="fp-stages">{stage_rows}</div></details>'
        else:
            prev_html = f'<p class="fp-boundary">尚未预生成故事卡，可核对原链接或回复 <strong>{_esc(it["action"])}</strong> 现场制作。</p>'

        cards_parts.append(
            f'<article class="fp-card" id="digest-item-{it["rank"]}" data-locale="zh" lang="zh">'
            f'<div class="fp-card-top">'
            f'<span class="fp-pill fp-pill--mono">#{it["rank"]}</span>'
            f'<span class="fp-pill">{_esc(it["display_date"])}</span>'
            f'<span class="fp-pill">{_esc(it["channel"])}</span>'
            f'<span class="fp-pill fp-pill--{"high" if it["status"] == "published" else "medium"}">{_esc(badge)}</span>'
            f'<button class="fp-copy-btn" type="button" data-copy-card>📋 复制</button>'
            f'</div>'
            f'<h3 class="fp-card-title">{t_html}</h3>'
            f'{zh_sub}'
            f'<p class="fp-episode-meta">{_esc(it["match_reason"])}</p>'
            f'{prev_html}'
            f'{expand_html}'
            f'</article>'
        )

    catchup = doc.get("catchup_items") or []
    if catchup:
        c_list = "".join(f'<li>{_esc(c["display_date"])} · {_esc(c["title"])}（{_esc(c["channel"])}）</li>' for c in catchup)
        cards_parts.append(f'<details class="fp-sources"><summary>上次发送后补录（{len(catchup)} 期，不计入本期新增）</summary><ul>{c_list}</ul></details>')

    if not items:
        cards_parts.append('<section class="fp-empty">本期暂无新收录节目，可放宽时间窗口或查看最近一期精选。</section>')

    toolbar = (
        '<nav class="fp-toolbar" aria-label="Digest view controls">'
        '<div style="display:flex;flex-wrap:wrap;gap:8px;">'
        '<div class="fp-btn-group" role="group" aria-label="Language filter">'
        '<button class="fp-btn" type="button" data-locale-btn data-value="both" aria-pressed="true">双语</button>'
        '<button class="fp-btn" type="button" data-locale-btn data-value="zh" aria-pressed="false">中文</button>'
        '<button class="fp-btn" type="button" data-locale-btn data-value="en" aria-pressed="false">EN</button>'
        '</div></div>'
        f'{picker_html}'
        '</nav>'
    )
    meta_str = f"{hdr['date_range_label']} · {hdr['timezone']} · 成品 {hdr['published_count']} / 点播 {hdr['on_demand_count']} · 快照 {hdr['library_version']}"
    digest_cover = (
        '<div class="fp-cover-box" role="img" aria-label="每周播客周报文字封面">'
        + POD._render_typographic_cover(
            tag="Weekly Digest",
            date_label=str(hdr.get("date_range_label") or ""),
            headline=str(hdr.get("title") or "Follow Podcast 周报"),
            subtitle=f"{hdr['timezone']} · 快照 {hdr['library_version']}",
            foot_left=f"成品 {hdr['published_count']} · 点播 {hdr['on_demand_count']}",
            foot_right="📄 周报速览",
        )
        + "</div>"
    )
    repl = {
        "{{PAGE_TITLE}}": _esc(f"Follow Podcast 周报 · {hdr['title']}"),
        "{{THEME_CSS}}": css,
        "{{BRAND_LABEL}}": "FOLLOW PODCAST · WEEKLY DIGEST",
        "{{EPISODE_TITLE}}": _esc(hdr["title"]),
        "{{EPISODE_URL}}": "https://github.com/thuandylqw1993/follow-podcast",
        "{{EPISODE_META}}": _esc(meta_str),
        "{{HEADER_COVER}}": digest_cover,
        "{{TOOLBAR}}": toolbar,
        "{{CONTENT}}": f'<section class="fp-section"><div class="fp-stages">{"".join(cards_parts)}</div></section>',
        "{{FOOTER}}": _esc(f"Execution: {doc['execution_key']} · Source: {hdr['source_used']}"),
    }
    pat = re.compile("|".join(re.escape(k) for k in repl))
    return pat.sub(lambda m: repl[m.group(0)], shell)


def run_digest(
    *,
    user_dir: Path,
    sub_id: str = "default",
    preview: bool = False,
    source_mode: str = "auto",
    local_dir: Path = DEFAULT_LIBRARY_DIR,
    remote_base: str = SRCH.DEFAULT_REMOTE_BASE,
    out_dir: Path | None = None,
    now_str: str | None = None,
    scheduled_at_str: str | None = None,
    window_override: str | None = None,
    limit_override: int | None = None,
) -> dict[str, Any]:
    cfg = load_user_config(user_dir)
    state = load_state(user_dir)
    subs = state.setdefault("subscriptions", {})
    sub = subs.get(sub_id) or {
        "id": sub_id,
        "enabled": True,
        "status": "active",
        "timezone": (cfg.get("profile") or {}).get("timezone") or SRCH.DEFAULT_TZ,
        "window": "7d",
        "limit": 5,
    }
    tz = SRCH.resolve_timezone(sub.get("timezone"), (cfg.get("profile") or {}).get("timezone"))
    tz_key = getattr(tz, "key", SRCH.DEFAULT_TZ)
    now_dt = SRCH.resolve_now(now_str, tz)
    iso_week = SRCH.format_iso_week(now_dt.date())
    exec_key = f"{sub_id}:{tz_key}:{iso_week}"

    if not preview and sub.get("status") in ("paused", "cancelled", "not_enabled"):
        return {
            "status": "skipped_inactive",
            "subscription_status": sub.get("status"),
            "execution_key": exec_key,
            "preview_mode": False,
        }

    ledger = state.setdefault("ledger", {})
    if not preview and (ledger.get(exec_key) or {}).get("status") == "delivered":
        return {
            "status": "skipped_duplicate",
            "execution_key": exec_key,
            "delivered_at": ledger[exec_key].get("delivered_at"),
            "preview_mode": False,
        }

    index_doc, idx_used, idx_err = SRCH._safe_load_optional_json(
        "index.json", source_mode=source_mode, remote_base=remote_base, local_dir=local_dir, timeout=6
    )
    wl_remote = (index_doc or {}).get("raw_base") or remote_base
    wl_doc, wl_used, wl_err = SRCH._safe_load_optional_json(
        "watchlist.json", source_mode=source_mode, remote_base=wl_remote, local_dir=local_dir, timeout=6
    )
    if index_doc is None and wl_doc is None:
        fail_rec = {
            "status": "failed",
            "execution_key": exec_key,
            "scheduled_at": scheduled_at_str or now_dt.isoformat(),
            "attempted_at": now_dt.isoformat(),
            "retry_after_minutes": [15, 60],
            "error": f"Library unreachable (index={idx_err}, watchlist={wl_err})",
            "preview_mode": preview,
        }
        if not preview:
            ledger[exec_key] = fail_rec
            save_state(user_dir, state)
        return fail_rec

    win_choice = window_override or sub.get("window") or "7d"
    basis = "latest-curated" if win_choice == "latest-curated" else "published"
    window = "week" if win_choice == "week" else "7d"
    limit_val = limit_override if limit_override is not None else int(sub.get("limit") or 5)
    saved_interests = list((cfg.get("profile") or {}).get("interests") or [])

    sel = SRCH.select_weekly_v32(
        index_doc, wl_doc,
        basis=basis, window=window, saved_interests=saved_interests,
        limit=limit_val, tz=tz, now_dt=now_dt,
    )

    source_used = idx_used or wl_used or "local"
    enriched_items = _enrich_digest_items(
        sel["items"],
        source_mode="remote" if source_used == "remote" else "local",
        remote_base=wl_remote,
        local_dir=local_dir,
        timeout=6,
    )
    catchup = _collect_catchup_items(
        index_doc, wl_doc,
        last_run_at=state.get("last_run_at"),
        last_delivered_ids=set(state.get("last_delivered_ids") or []),
        current_ids={x["identity_key"] for x in enriched_items},
        tz=tz, now_dt=now_dt, window=win_choice,
    )

    lib_ver = (index_doc or {}).get("updated_at") or (wl_doc or {}).get("updated_at") or iso_week
    cur_sig = hashlib.sha256(
        json.dumps([x["identity_key"] for x in enriched_items], sort_keys=True).encode("utf-8")
    ).hexdigest()
    curated_unchanged = bool(
        basis == "latest-curated"
        and state.get("last_curated_sig") == cur_sig
        and state.get("last_curated_week") == sel["target_week"]
    )

    dr = sel["date_range"]
    dr_label = f"策展周 {sel['target_week']}" if sel["basis"] == "curated" else f"{dr['start']} 至 {dr['end']}"
    doc = {
        "status": "preview" if preview else "delivered",
        "preview_mode": preview,
        "execution_key": exec_key,
        "scheduled_at": scheduled_at_str or now_dt.isoformat(),
        "delivered_at": now_dt.isoformat(),
        "curated_unchanged": curated_unchanged,
        "header": {
            "title": SRCH._select_weekly_heading(sel),
            "date_range_label": dr_label,
            "timezone": tz_key,
            "total_items": len(enriched_items),
            "published_count": sum(1 for x in enriched_items if x["status"] == "published"),
            "on_demand_count": sum(1 for x in enriched_items if x["status"] == "on_demand"),
            "source_used": source_used,
            "library_version": str(lib_ver),
        },
        "empty_reason": sel.get("empty_reason"),
        "items": enriched_items,
        "catchup_items": catchup,
    }

    target_out = out_dir or (user_dir / "digests")
    target_out.mkdir(parents=True, exist_ok=True)
    stem = f"digest-preview-{iso_week}" if preview else f"digest-{iso_week}"
    md_path = target_out / f"{stem}.md"
    html_path = target_out / f"{stem}.html"
    md_path.write_text(render_digest_markdown(doc), encoding="utf-8")
    html_path.write_text(render_digest_html(doc, cfg, user_dir=user_dir), encoding="utf-8")

    doc["markdown_path"] = str(md_path)
    doc["html_path"] = str(html_path)

    if not preview:
        ledger[exec_key] = {
            "status": "delivered",
            "scheduled_at": doc["scheduled_at"],
            "delivered_at": doc["delivered_at"],
            "item_count": len(enriched_items),
            "markdown_path": str(md_path),
            "html_path": str(html_path),
        }
        state["last_run_at"] = now_dt.isoformat()
        state["last_delivered_ids"] = list(
            {*(state.get("last_delivered_ids") or []), *(x["identity_key"] for x in enriched_items)}
        )
        if basis == "latest-curated":
            state["last_curated_sig"] = cur_sig
            state["last_curated_week"] = sel["target_week"]
        save_state(user_dir, state)

    return doc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_prof = sub.add_parser("profile", help="Manage explicit user interests and timezone")
    p_prof.add_argument("action", choices=("show", "set-interests", "clear-interests", "set-tz"))
    p_prof.add_argument("--interests")
    p_prof.add_argument("--tz")
    p_prof.add_argument("--user-dir", default=str(DEFAULT_USER_DIR))

    p_sub = sub.add_parser("subscribe", help="Configure, pause, resume, or cancel weekly digest")
    p_sub.add_argument("action", choices=("status", "configure", "pause", "resume", "cancel"))
    p_sub.add_argument("--id", default="default")
    p_sub.add_argument("--weekday", default="mon")
    p_sub.add_argument("--time", default="08:00")
    p_sub.add_argument("--tz")
    p_sub.add_argument("--window", default="7d", choices=("7d", "week", "latest-curated"))
    p_sub.add_argument("--limit", type=int, default=5)
    p_sub.add_argument("--theme")
    p_sub.add_argument("--landscape", choices=("song", "tibet", "tibetan", "editorial", "nature"))
    p_sub.add_argument("--delivery", default="agent_session")
    p_sub.add_argument("--scheduler-mode", default="local", choices=("local", "cron", "launchd", "none"))
    p_sub.add_argument("--now")
    p_sub.add_argument("--user-dir", default=str(DEFAULT_USER_DIR))

    p_run = sub.add_parser("run", help="Generate weekly digest report (Markdown + themed HTML)")
    p_run.add_argument("--id", default="default")
    p_run.add_argument("--preview", action="store_true")
    p_run.add_argument("--source", choices=("auto", "remote", "local"), default="auto")
    p_run.add_argument("--local-dir", default=str(DEFAULT_LIBRARY_DIR))
    p_run.add_argument("--remote-base", default=SRCH.DEFAULT_REMOTE_BASE)
    p_run.add_argument("--out-dir")
    p_run.add_argument("--now")
    p_run.add_argument("--scheduled-at")
    p_run.add_argument("--window", choices=("7d", "week", "latest-curated"))
    p_run.add_argument("--limit", type=int)
    p_run.add_argument("--user-dir", default=str(DEFAULT_USER_DIR))

    args = parser.parse_args(argv)
    try:
        udir = Path(args.user_dir).expanduser()
        if args.cmd == "profile":
            ints = SRCH._parse_terms_list(args.interests) if args.interests else None
            print(json.dumps(manage_profile(args.action, user_dir=udir, interests=ints, tz_name=args.tz), ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "subscribe":
            if args.action == "status":
                st = load_state(udir)
                print(json.dumps({"subscription": (st.get("subscriptions") or {}).get(args.id)}, ensure_ascii=False, indent=2))
                return 0
            tz = SRCH.resolve_timezone(args.tz)
            now_dt = SRCH.resolve_now(args.now, tz) if args.now else None
            if args.action == "configure":
                res = configure_subscription(
                    user_dir=udir, sub_id=args.id, weekday=args.weekday, hhmm=args.time,
                    tz_name=args.tz, window=args.window, limit=args.limit,
                    theme=args.theme, landscape=args.landscape, delivery=args.delivery,
                    scheduler_mode=args.scheduler_mode, now_dt=now_dt,
                )
            else:
                res = transition_subscription(args.action, user_dir=udir, sub_id=args.id, now_dt=now_dt)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "run":
            res = run_digest(
                user_dir=udir, sub_id=args.id, preview=args.preview,
                source_mode=args.source, local_dir=Path(args.local_dir),
                remote_base=args.remote_base, out_dir=Path(args.out_dir) if args.out_dir else None,
                now_str=args.now, scheduled_at_str=args.scheduled_at,
                window_override=args.window, limit_override=args.limit,
            )
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0 if res.get("status") != "failed" else 2
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
