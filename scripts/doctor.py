#!/usr/bin/env python3
"""Fast silent environment & library self-check for Follow Podcast onboarding.

Zero external dependencies (Python 3.9+ standard library only).

Usage:
  python3 scripts/doctor.py
  python3 scripts/doctor.py --check-remote
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
import urllib.request
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parents[1]
USER_DIR = Path.home() / ".follow-podcast"
DEFAULT_REMOTE_BASE = "https://raw.githubusercontent.com/thuandylqw1993/follow-podcast/main/library"


def run_doctor(
    *,
    user_dir: Path | None = None,
    library_dir: Path | None = None,
    check_remote: bool = False,
) -> dict[str, Any]:
    udir = user_dir if user_dir is not None else USER_DIR
    lib_dir = library_dir if library_dir is not None else (SKILL_ROOT / "library")
    user_cfg_path = udir / "config.json"
    first_run = not user_cfg_path.exists()

    # Detect local YouTube caption fetchers (only needed for Mode 2).
    ytdlp_bin = shutil.which("yt-dlp")
    if not ytdlp_bin:
        sib = Path(sys.executable).parent / "yt-dlp"
        if sib.exists():
            ytdlp_bin = str(sib)
    has_yta = importlib.util.find_spec("youtube_transcript_api") is not None

    # Inspect local bundled library index.
    idx_path = lib_dir / "index.json"
    local_lib: dict[str, Any] = {
        "available": False,
        "episode_count": 0,
        "latest_week": None,
        "catalog_exists": (lib_dir / "CATALOG.md").exists(),
    }
    remote_base = DEFAULT_REMOTE_BASE
    if idx_path.exists():
        try:
            idx = json.loads(idx_path.read_text(encoding="utf-8-sig"))
            eps = idx.get("episodes") or []
            weeks = [e.get("week") for e in eps if e.get("week")]
            local_lib = {
                "available": True,
                "episode_count": idx.get("episode_count", len(eps)),
                "total_question_cards": idx.get("total_question_cards", 0),
                "total_narrative_cards": idx.get("total_narrative_cards", 0),
                "latest_week": sorted(weeks, reverse=True)[0] if weeks else None,
                "catalog_exists": (lib_dir / "CATALOG.md").exists(),
            }
            if idx.get("raw_base"):
                remote_base = idx["raw_base"]
        except Exception as exc:
            local_lib["error"] = str(exc)

    remote_status: dict[str, Any] = {
        "checked": check_remote,
        "reachable": None,
        "catalog_url": remote_base.rstrip("/") + "/CATALOG.md",
        "index_url": remote_base.rstrip("/") + "/index.json",
    }
    if check_remote:
        try:
            req = urllib.request.Request(
                remote_status["index_url"],
                headers={"User-Agent": "follow-podcast-doctor/0.4"},
                method="HEAD",
            )
            with urllib.request.urlopen(req, timeout=4) as resp:
                remote_status["reachable"] = resp.status == 200
        except Exception as exc:
            remote_status["reachable"] = False
            remote_status["error"] = str(exc)

    dirs = (SKILL_ROOT / "templates" / "themes", udir / "templates" / "themes")
    themes = {p.stem for directory in dirs for p in directory.glob("*.css")}
    manifest = SKILL_ROOT / "templates" / "reading-themes.json"
    try:
        themes.update(json.loads(manifest.read_text(encoding="utf-8"))["themes"])
    except (OSError, KeyError, ValueError, TypeError):
        pass  # The legacy CSS presets remain available.

    return {
        "skill_root": str(SKILL_ROOT),
        "python_version": sys.version.split()[0],
        "first_run": first_run,
        "user_config_path": str(user_cfg_path),
        "mode_1_public_library": {
            "ready": local_lib["available"],
            "local": local_lib,
            "remote": remote_status,
        },
        "mode_2_youtube_fetch": {
            "ready_for_auto_fetch": bool(ytdlp_bin or has_yta),
            "yt_dlp": ytdlp_bin,
            "youtube_transcript_api": has_yta,
            "fallback": "Manual transcript paste (TXT/MD/SRT/VTT) or local Whisper always works offline.",
        },
        "available_themes": sorted(themes),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-remote", action="store_true", help="Probe GitHub Raw reachability")
    parser.add_argument("--user-dir", help="Override ~/.follow-podcast directory")
    parser.add_argument("--library", help="Override local library directory")
    args = parser.parse_args(argv)
    udir = Path(args.user_dir).expanduser() if args.user_dir else None
    ldir = Path(args.library) if args.library else None
    print(
        json.dumps(
            run_doctor(user_dir=udir, library_dir=ldir, check_remote=args.check_remote),
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
