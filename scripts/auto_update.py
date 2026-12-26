#!/usr/bin/env python3
"""Maintainer staged batch publisher & privacy-safe auto-updater (PRD v3.2 §1.4).

Zero external dependencies (Python 3.9+ standard library only).

Safety guarantees (T18, T19, T27):
  - Strictly requires explicit public write authorization (``--authorized``).
  - Separates ``human_reviewed`` (``review_status='reviewed'``) from
    ``auto_approved`` and ``draft`` (``review_queue``). Never marks drafts as
    human-reviewed.
  - Enforces source allowlist, weekly card cap, and validation completeness
    (partial transcripts, validation failures, or incomplete captions stay out of
    ``library/``).
  - Stages the entire ``library/`` update + index rebuild in a temp directory,
    runs full schema & privacy/copyright hygiene checks, and only atomically swaps
    on 100% pass (keeping rollback backup on failure).
  - Records private audit logs under ``--state-dir`` outside the public repo.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LIBRARY_DIR = SKILL_ROOT / "library"
DEFAULT_STATE_DIR = Path.home() / ".follow-podcast" / "maintainer"

FORBIDDEN_EXTS = {".vtt", ".srt", ".txt", ".docx", ".pdf", ".epub"}
PRIVACY_RE = re.compile(
    r"aryashri|@shopify\.com|<your-username>|\[Your Name|\[\[FILL|<!-- EDIT|\"subscription\"|\"execution_ledger\"",
    re.IGNORECASE,
)


def _load_pub():
    p = Path(__file__).resolve().parent / "publish_to_library.py"
    spec = importlib.util.spec_from_file_location("publish_to_library", p)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PUB = _load_pub()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _source_allowed(src: dict[str, Any], allowlist: list[str]) -> bool:
    if not allowlist:
        return True
    plat = (src.get("platform") or "").lower()
    url = (src.get("source_url") or "").lower()
    origin = (src.get("source_origin") or "").lower()
    for pat in allowlist:
        p = pat.strip().lower()
        if not p:
            continue
        if p in plat or p in url or p == origin:
            return True
    return False


def _validate_staged_library(staged_lib: Path) -> None:
    idx_path = staged_lib / "index.json"
    if not idx_path.exists():
        raise ValueError("Staged library missing index.json")
    idx = json.loads(idx_path.read_text(encoding="utf-8-sig"))
    if not isinstance(idx.get("episodes"), list):
        raise ValueError("Staged index.json malformed: missing episodes list")
    for p in staged_lib.rglob("*"):
        if not p.is_file():
            continue
        if p.suffix.lower() in FORBIDDEN_EXTS:
            raise ValueError(f"Forbidden raw transcript/document in staged library: {p.name}")
        if p.suffix.lower() in (".json", ".md", ".html", ".csv"):
            txt = p.read_text(encoding="utf-8", errors="ignore")
            m = PRIVACY_RE.search(txt)
            if m:
                raise ValueError(f"Forbidden private/placeholder string {m.group(0)!r} in {p.name}")


def run_auto_update(
    *,
    candidates: list[dict[str, Any]],
    library_dir: Path,
    state_dir: Path,
    week: str,
    authorized: bool = False,
    publish_policy: str = "review_queue",
    weekly_cap: int = 6,
    allowlist: list[str] | None = None,
    execution_key: str | None = None,
    repo: str = PUB.DEFAULT_REPO,
) -> dict[str, Any]:
    """Validate & atomically publish eligible runs into ``library/``."""
    now = _utc_now()
    ex_key = execution_key or f"maintainer:{week}"
    state_dir.mkdir(parents=True, exist_ok=True)
    log_path = state_dir / "auto_update.jsonl"

    def record_log(doc: dict[str, Any]) -> dict[str, Any]:
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(doc, ensure_ascii=False) + "\n")
        return doc

    if not authorized:
        return record_log(
            {
                "status": "rejected_unauthorized",
                "execution_key": ex_key,
                "timestamp": now,
                "published": [],
                "pending_review": [],
                "skipped": [c.get("slug") or c.get("run_dir") for c in candidates],
                "errors": ["Public write not authorized (--authorized required)."],
                "library_changed": False,
            }
        )

    existing_hashes: dict[str, str] = {}
    idx_file = library_dir / "index.json"
    if idx_file.exists():
        try:
            old_idx = json.loads(idx_file.read_text(encoding="utf-8-sig"))
            for ep in old_idx.get("episodes") or []:
                pkg_rel = (ep.get("files") or {}).get("package")
                if pkg_rel and (library_dir / pkg_rel).exists():
                    pkg_doc = json.loads((library_dir / pkg_rel).read_text(encoding="utf-8-sig"))
                    h = (pkg_doc.get("sources") or [{}])[0].get("transcript_sha256")
                    if h:
                        existing_hashes[ep["episode_slug"]] = h
        except Exception:
            pass

    to_publish: list[dict[str, Any]] = []
    pending_review: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    errors: list[str] = []

    for c in candidates:
        run_dir = Path(c["run_dir"])
        slug = PUB.slugify(c.get("slug") or run_dir.name)
        if not (run_dir / "run.json").exists() or not (run_dir / "package.json").exists():
            skipped.append({"slug": slug, "reason": "missing_run_artifacts"})
            continue
        run_doc = PUB.load_json(run_dir / "run.json")
        pkg_doc = PUB.load_json(run_dir / "package.json")
        src = (pkg_doc.get("sources") or [{}])[0]

        if run_doc.get("validation") != "passed":
            skipped.append({"slug": slug, "reason": "validation_failed"})
            continue
        if run_doc.get("partial") is True or pkg_doc.get("status") == "needs_input":
            skipped.append({"slug": slug, "reason": "incomplete_transcript"})
            continue
        if not _source_allowed(src, allowlist or []):
            skipped.append({"slug": slug, "reason": "source_not_in_allowlist"})
            continue

        # Dedup unchanged transcript hash
        tr_hash = src.get("transcript_sha256")
        if tr_hash and existing_hashes.get(slug) == tr_hash:
            skipped.append({"slug": slug, "reason": "unchanged_transcript_hash"})
            continue

        human_rev = c.get("reviewed_by")
        auto_ok = bool(c.get("allow_auto_publish", False))
        if human_rev:
            rev_mode = "human"
        elif publish_policy == "allowlist_auto_publish" and auto_ok:
            rev_mode = "auto"
        else:
            pending_review.append({"slug": slug, "run_dir": str(run_dir), "reason": "awaiting_human_review"})
            continue

        if len(to_publish) >= max(0, weekly_cap):
            skipped.append({"slug": slug, "reason": "weekly_cap_reached"})
            continue

        to_publish.append({**c, "slug": slug, "run_dir": str(run_dir), "_rev_mode": rev_mode})

    if not to_publish:
        return record_log(
            {
                "status": "no_changes",
                "execution_key": ex_key,
                "timestamp": now,
                "discovered_count": len(candidates),
                "published": [],
                "pending_review": pending_review,
                "skipped": skipped,
                "errors": errors,
                "library_changed": False,
            }
        )

    # Stage entire library copy -> publish batch -> validate integrity & hygiene -> atomic swap
    library_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=library_dir.parent) as tmp:
        staged_lib = Path(tmp) / "library"
        if library_dir.exists():
            shutil.copytree(library_dir, staged_lib)
        else:
            staged_lib.mkdir(parents=True)

        published_slugs: list[dict[str, str]] = []
        try:
            for item in to_publish:
                is_human = item["_rev_mode"] == "human"
                res = PUB.publish_run(
                    Path(item["run_dir"]),
                    staged_lib,
                    slug=item["slug"],
                    reviewed_by=item.get("reviewed_by") if is_human else None,
                    auto_approved=not is_human,
                    week=week,
                    editor_note=item.get("editor_note"),
                    repo=repo,
                )
                published_slugs.append(
                    {
                        "slug": res["episode_slug"],
                        "review_status": res["review_status"],
                    }
                )
            _validate_staged_library(staged_lib)
        except Exception as exc:
            errors.append(str(exc))
            return record_log(
                {
                    "status": "rolled_back",
                    "execution_key": ex_key,
                    "timestamp": now,
                    "discovered_count": len(candidates),
                    "published": [],
                    "pending_review": pending_review,
                    "skipped": skipped,
                    "errors": errors,
                    "library_changed": False,
                }
            )

        backup_dir = None
        if library_dir.exists():
            backup_dir = library_dir.parent / f".library-bak-{datetime.now(timezone.utc).strftime('%H%M%S')}"
            if backup_dir.exists():
                shutil.rmtree(backup_dir, ignore_errors=True)
            library_dir.rename(backup_dir)
        try:
            staged_lib.rename(library_dir)
        except Exception as exc:
            if backup_dir and backup_dir.exists() and not library_dir.exists():
                backup_dir.rename(library_dir)
            errors.append(f"Atomic swap failed: {exc}")
            return record_log(
                {
                    "status": "rolled_back",
                    "execution_key": ex_key,
                    "timestamp": now,
                    "published": [],
                    "pending_review": pending_review,
                    "skipped": skipped,
                    "errors": errors,
                    "library_changed": False,
                }
            )
        finally:
            if backup_dir and backup_dir.exists():
                shutil.rmtree(backup_dir, ignore_errors=True)

    return record_log(
        {
            "status": "published",
            "execution_key": ex_key,
            "timestamp": now,
            "week": week,
            "discovered_count": len(candidates),
            "published": published_slugs,
            "pending_review": pending_review,
            "skipped": skipped,
            "errors": errors,
            "library_changed": True,
        }
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", required=True, help="JSON file listing candidate runs [{run_dir, slug, editor_note, ...}]")
    parser.add_argument("--week", default=PUB.current_iso_week())
    parser.add_argument("--library", default=str(DEFAULT_LIBRARY_DIR))
    parser.add_argument("--state-dir", default=str(DEFAULT_STATE_DIR))
    parser.add_argument("--policy", choices=("review_queue", "allowlist_auto_publish"), default="review_queue")
    parser.add_argument("--cap", type=int, default=6)
    parser.add_argument("--allowlist", help="Comma-separated allowed channel/url patterns")
    parser.add_argument("--authorized", action="store_true", help="Confirm maintainer write authorization")
    parser.add_argument("--execution-key")

    args = parser.parse_args(argv)
    try:
        candidates = json.loads(Path(args.batch).read_text(encoding="utf-8-sig"))
        if not isinstance(candidates, list):
            raise ValueError("--batch JSON must be a list of candidate objects")
        allow = [x.strip() for x in (args.allowlist or "").split(",") if x.strip()]
        res = run_auto_update(
            candidates=candidates,
            library_dir=Path(args.library),
            state_dir=Path(args.state_dir).expanduser(),
            week=PUB.normalize_week(args.week),
            authorized=args.authorized,
            publish_policy=args.policy,
            weekly_cap=args.cap,
            allowlist=allow,
            execution_key=args.execution_key,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("status") in ("published", "no_changes") else 2
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
