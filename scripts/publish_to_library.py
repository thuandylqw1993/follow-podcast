#!/usr/bin/env python3
"""Publish a validated Follow Podcast run into the curated public ``library/``.

Zero external dependencies (Python 3.9+ standard library only).

Safety guarantee:
  Copies ONLY reviewed/rendered card deliverables (``package.json``, ``units.md``,
  ``stories.md``, ``cards.html``, ``review.md``) into ``library/episodes/<slug>/``.
  Raw third-party transcripts (``.vtt``, ``.srt``, ``work/``) are NEVER copied.

Usage:
  python3 scripts/publish_to_library.py --run runs/lenny-muse-full-r1 --slug lenny-metas-muse
  python3 scripts/publish_to_library.py --run runs/ep1-full-r1 --reviewed-by thuandylqw1993
  python3 scripts/publish_to_library.py --rebuild-only
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LIBRARY_DIR = SKILL_ROOT / "library"
DEFAULT_REPO = "thuandylqw1993/follow-podcast"
ALLOWED_FILES = ("package.json", "units.md", "stories.md", "cards.html", "review.md")
SCHEMA_VERSION = "3.1"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def current_iso_week() -> str:
    iso = datetime.now(timezone.utc).isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def normalize_week(raw: str | None) -> str:
    if not raw:
        return current_iso_week()
    cleaned = raw.strip().upper()
    if not re.fullmatch(r"\d{4}-W\d{2}", cleaned):
        raise ValueError(f"week must match YYYY-Www (e.g. 2026-W50), got: {raw!r}")
    return cleaned


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def slugify(raw: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", raw.strip().lower()).strip("-")
    if not slug:
        raise ValueError(f"Cannot derive valid episode slug from: {raw!r}")
    return slug


def _dedupe_preserve(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.strip()
        if key and key.lower() not in seen:
            seen.add(key.lower())
            out.append(key)
    return out


def summarize_episode(
    slug: str,
    ep_dir: Path,
    pkg: dict[str, Any],
    existing_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    sources = pkg.get("sources") or []
    if not sources or not isinstance(sources[0], dict):
        raise ValueError(f"{slug}: package.json missing sources[0]")
    src = sources[0]
    q_cards = pkg.get("question_cards") or []
    n_cards = pkg.get("narrative_cards") or []

    # Group Stage A question cards by (episode_order, card_id)
    q_groups: dict[tuple[int, str], dict[str, dict[str, Any]]] = {}
    all_tags: list[str] = []
    for c in q_cards:
        q_groups.setdefault((int(c["episode_order"]), c["card_id"]), {})[c["locale"]] = c
        all_tags.extend(c.get("topic_tags") or [])

    q_summaries = []
    for (order, cid) in sorted(q_groups.keys()):
        pair = q_groups[(order, cid)]
        zh = pair.get("zh")
        en = pair.get("en")
        ref = zh or en
        tags = _dedupe_preserve((zh.get("topic_tags") if zh else []) + (en.get("topic_tags") if en else []))
        q_summaries.append(
            {
                "card_id": cid,
                "episode_order": order,
                "narrative_potential": ref.get("narrative_potential"),
                "question_zh": zh.get("question") if zh else None,
                "question_en": en.get("question") if en else None,
                "core_answer_zh": zh.get("core_answer") if zh else None,
                "core_answer_en": en.get("core_answer") if en else None,
                "tags": tags,
                "paragraph_range": ref.get("paragraph_range"),
                "time_range": ref.get("time_range"),
                "jump_url": ref.get("jump_url"),
            }
        )

    # Group Stage B narrative cards by (series_order, story_id)
    n_groups: dict[tuple[int, str], dict[str, dict[str, Any]]] = {}
    for s in n_cards:
        n_groups.setdefault((int(s["series_order"]), s["story_id"]), {})[s["locale"]] = s
        all_tags.extend(s.get("topic_tags") or [])

    n_summaries = []
    for (order, sid) in sorted(n_groups.keys()):
        pair = n_groups[(order, sid)]
        zh = pair.get("zh")
        en = pair.get("en")
        ref = zh or en
        tags = _dedupe_preserve((zh.get("topic_tags") if zh else []) + (en.get("topic_tags") if en else []))
        n_summaries.append(
            {
                "story_id": sid,
                "series_order": order,
                "title_zh": zh.get("editorial_title") if zh else None,
                "title_en": en.get("editorial_title") if en else None,
                "core_question_zh": zh.get("core_question") if zh else None,
                "core_question_en": en.get("core_question") if en else None,
                "preview_zh": " ".join(st.get("preview", "") for st in (zh.get("stages") or [])) if zh else None,
                "preview_en": " ".join(st.get("preview", "") for st in (en.get("stages") or [])) if en else None,
                "tags": tags,
                "source_question_ids": ref.get("source_question_ids") or [],
            }
        )

    files_map: dict[str, str] = {}
    key_map = {
        "package.json": "package",
        "units.md": "units",
        "stories.md": "stories",
        "cards.html": "cards_html",
        "review.md": "review",
    }
    for fname, key in key_map.items():
        if (ep_dir / fname).exists():
            files_map[key] = f"episodes/{slug}/{fname}"

    pub_meta = pkg.get("library_meta") or {}
    old = existing_meta or {}
    review_status = pub_meta.get("review_status") or "draft"
    added_at = pub_meta.get("added_at") or old.get("added_at") or utc_now()
    week = pub_meta.get("week") or old.get("week") or current_iso_week()
    editor_note = pub_meta.get("editor_note")
    if editor_note is None:
        editor_note = old.get("editor_note")

    return {
        "episode_slug": slug,
        "source_id": src.get("source_id"),
        "original_title": src.get("original_title"),
        "platform": src.get("platform"),
        "source_url": src.get("source_url"),
        "published_at": src.get("source_published_at"),
        "added_at": added_at,
        "week": week,
        "editor_note": editor_note,
        "review_status": review_status,
        "reviewed_by": pub_meta.get("reviewed_by"),
        "participants": [p["name"] for p in (src.get("participants") or []) if isinstance(p, dict) and p.get("name")],
        "series_title": (pkg.get("series") or {}).get("series_title"),
        "topic_tags": _dedupe_preserve(all_tags),
        "question_count": len(q_summaries),
        "story_count": len(n_summaries),
        "files": files_map,
        "question_summaries": q_summaries,
        "story_summaries": n_summaries,
    }


def render_catalog_md(index_doc: dict[str, Any]) -> str:
    """Render a human- and web-tool-readable weekly podcast catalog table."""
    lines = [
        "# Follow Podcast · 公共精选播客总表 / Curated Podcast Catalog",
        "",
        f"> 更新时间：`{index_doc['updated_at']}` · 共 **{index_doc['episode_count']}** 期播客 · "
        f"**{index_doc['total_question_cards']}** 组双语问题卡 · **{index_doc['total_narrative_cards']}** 组五段叙事卡",
        ">",
        "> 本文件由 `scripts/publish_to_library.py` 自动生成，请勿手工编辑。公共库仅保留双语故事卡与简短逐字摘录，不含第三方完整逐字稿。",
        "",
    ]
    episodes = index_doc.get("episodes") or []
    if not episodes:
        lines.append("（公共库暂无已收录播客）")
        return "\n".join(lines) + "\n"

    by_week: dict[str, list[dict[str, Any]]] = {}
    for ep in episodes:
        by_week.setdefault(ep.get("week") or "Unscheduled", []).append(ep)

    for wk in sorted(by_week.keys(), reverse=True):
        lines.append(f"## {wk}")
        lines.append("")
        lines.append("| 播客与原链接 | 节目 / 嘉宾 | 一句话看点 | 热门标签 | 故事卡直达 | 状态 |")
        lines.append("|---|---|---|---|---|---|")
        for ep in by_week[wk]:
            title = (ep.get("original_title") or ep["episode_slug"]).replace("|", "｜")
            url = ep.get("source_url") or ""
            title_col = f"[{title}]({url})" if url else title
            guests = "、".join(ep.get("participants") or [])
            plat = (ep.get("platform") or "").replace("|", "｜")
            show_col = f"{plat}<br/>{guests}" if guests else plat
            note = (ep.get("editor_note") or ep.get("series_title") or "—").replace("|", "｜")
            tags = " ".join(f"`{t}`" for t in (ep.get("topic_tags") or [])[:4])
            files = ep.get("files") or {}
            links = []
            if files.get("stories"):
                links.append(f"[五段卡({ep['story_count']})]({files['stories']})")
            if files.get("units"):
                links.append(f"[问题卡({ep['question_count']})]({files['units']})")
            if files.get("cards_html"):
                links.append(f"[HTML]({files['cards_html']})")
            lines.append(
                f"| {title_col} | {show_col} | {note} | {tags} | {' · '.join(links)} | `{ep.get('review_status')}` |"
            )
        lines.append("")

    top_tags = ", ".join(f"`{t}`" for t in (index_doc.get("all_tags") or [])[:32])
    if top_tags:
        lines.extend(["## 全库热门关键词 / Top Tags", "", top_tags, ""])
    return "\n".join(lines)


def rebuild_index(
    library_dir: Path,
    repo: str = DEFAULT_REPO,
    branch: str = "main",
) -> dict[str, Any]:
    episodes_root = library_dir / "episodes"
    episodes_root.mkdir(parents=True, exist_ok=True)

    existing_by_slug: dict[str, dict[str, Any]] = {}
    index_path = library_dir / "index.json"
    if index_path.exists():
        try:
            old = load_json(index_path)
            for ep in old.get("episodes") or []:
                if ep.get("episode_slug"):
                    existing_by_slug[ep["episode_slug"]] = ep
        except Exception:
            pass

    entries: list[dict[str, Any]] = []
    for ep_dir in sorted(p for p in episodes_root.iterdir() if p.is_dir()):
        pkg_path = ep_dir / "package.json"
        if not pkg_path.exists():
            continue
        pkg = load_json(pkg_path)
        entries.append(
            summarize_episode(ep_dir.name, ep_dir, pkg, existing_meta=existing_by_slug.get(ep_dir.name))
        )

    entries.sort(
        key=lambda e: (e.get("week") or "", e.get("published_at") or "", e.get("added_at") or "", e["episode_slug"]),
        reverse=True,
    )
    weeks = sorted({e["week"] for e in entries if e.get("week")}, reverse=True)

    index_doc = {
        "schema_version": SCHEMA_VERSION,
        "updated_at": utc_now(),
        "repo": repo,
        "raw_base": f"https://raw.githubusercontent.com/{repo}/{branch}/library",
        "latest_week": weeks[0] if weeks else None,
        "weeks": weeks,
        "episode_count": len(entries),
        "total_question_cards": sum(e["question_count"] for e in entries),
        "total_narrative_cards": sum(e["story_count"] for e in entries),
        "all_tags": _dedupe_preserve([t for e in entries for t in e.get("topic_tags", [])]),
        "episodes": entries,
    }
    index_path.write_text(json.dumps(index_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (library_dir / "CATALOG.md").write_text(render_catalog_md(index_doc), encoding="utf-8")
    return index_doc


def publish_run(
    run_dir: Path,
    library_dir: Path,
    slug: str | None = None,
    reviewed_by: str | None = None,
    week: str | None = None,
    editor_note: str | None = None,
    repo: str = DEFAULT_REPO,
    branch: str = "main",
) -> dict[str, Any]:
    pkg_path = run_dir / "package.json"
    run_path = run_dir / "run.json"
    if not pkg_path.exists() or not run_path.exists():
        raise ValueError(f"Run directory must contain package.json and run.json: {run_dir}")

    pkg = load_json(pkg_path)
    run = load_json(run_path)
    if run.get("validation") != "passed" or pkg.get("status") != "draft":
        raise ValueError(
            f"Cannot publish run with validation={run.get('validation')!r}, status={pkg.get('status')!r}"
        )
    if not (pkg.get("question_cards") or pkg.get("narrative_cards")):
        raise ValueError("Cannot publish a run with zero cards")

    src_id = (pkg.get("sources") or [{}])[0].get("source_id") or run_dir.name
    ep_slug = slugify(slug or src_id)
    wk = normalize_week(week)
    dest_dir = library_dir / "episodes" / ep_slug
    dest_dir.mkdir(parents=True, exist_ok=True)

    now = utc_now()
    review_status = "reviewed" if reviewed_by else "draft"
    pkg_copy = dict(pkg)
    pkg_copy["library_meta"] = {
        "episode_slug": ep_slug,
        "added_at": now,
        "week": wk,
        "editor_note": editor_note.strip() if isinstance(editor_note, str) and editor_note.strip() else None,
        "review_status": review_status,
        "reviewed_by": reviewed_by,
        "reviewed_at": now if reviewed_by else None,
        "source_run": run_dir.name,
    }
    if reviewed_by:
        for coll_key in ("question_cards", "narrative_cards"):
            updated = []
            for item in pkg_copy.get(coll_key) or []:
                c = dict(item)
                c["status"] = "reviewed"
                c["reviewer"] = reviewed_by
                c["reviewed_at"] = now
                updated.append(c)
            pkg_copy[coll_key] = updated

    (dest_dir / "package.json").write_text(
        json.dumps(pkg_copy, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    copied = ["package.json"]
    for fname in ALLOWED_FILES:
        if fname == "package.json":
            continue
        src_file = run_dir / fname
        if src_file.exists():
            shutil.copy2(src_file, dest_dir / fname)
            copied.append(fname)

    index_doc = rebuild_index(library_dir, repo=repo, branch=branch)
    return {
        "status": "published",
        "episode_slug": ep_slug,
        "week": wk,
        "review_status": review_status,
        "dest_dir": str(dest_dir),
        "files_copied": copied,
        "index_path": str(library_dir / "index.json"),
        "catalog_path": str(library_dir / "CATALOG.md"),
        "episode_count": index_doc["episode_count"],
        "next_step": f'git add library/ && git commit -m "content({wk}): publish {ep_slug}" && git push',
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", help="Path to a validated render output directory (e.g. runs/ep1-full-r1)")
    parser.add_argument("--slug", help="Optional URL-safe episode folder name (defaults to source_id)")
    parser.add_argument("--week", help="ISO week label YYYY-Www (defaults to current week)")
    parser.add_argument("--editor-note", help="Short curator highlight shown in library/CATALOG.md")
    parser.add_argument("--reviewed-by", help="Reviewer name/handle to mark cards as human-reviewed")
    parser.add_argument("--library", default=str(DEFAULT_LIBRARY_DIR), help="Path to library/ directory")
    parser.add_argument("--repo", default=DEFAULT_REPO, help="GitHub owner/repo for raw_base URL")
    parser.add_argument("--branch", default="main", help="GitHub branch name")
    parser.add_argument("--rebuild-only", action="store_true", help="Only rebuild library/index.json from existing episodes")

    args = parser.parse_args(argv)
    try:
        lib_dir = Path(args.library)
        if args.rebuild_only:
            idx = rebuild_index(lib_dir, repo=args.repo, branch=args.branch)
            print(
                json.dumps(
                    {
                        "status": "rebuilt",
                        "index_path": str(lib_dir / "index.json"),
                        "episode_count": idx["episode_count"],
                        "total_question_cards": idx["total_question_cards"],
                        "total_narrative_cards": idx["total_narrative_cards"],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0
        if not args.run:
            parser.error("Provide --run <dir> or --rebuild-only")
        res = publish_run(
            Path(args.run),
            lib_dir,
            slug=args.slug,
            reviewed_by=args.reviewed_by,
            week=args.week,
            editor_note=args.editor_note,
            repo=args.repo,
            branch=args.branch,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.exit(2, f"Error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
