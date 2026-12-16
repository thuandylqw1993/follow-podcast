#!/usr/bin/env python3
"""Manage Five-Element ten-palette manifest verification, incremental sync & preferences.

Zero external dependencies (Python 3.9+ standard library only).

Integrates directly with ``templates/reading-themes.json`` (5 elements × 2 landscapes:
nature-* and tibet-*) plus legacy CSS presets (warm-editorial, ink-minimal, night-studio).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parents[1]
BUNDLED_TEMPLATES_DIR = SKILL_ROOT / "templates"
USER_DIR = Path.home() / ".follow-podcast"
RENDERER_VERSION = "2.0"

ELEMENTS: tuple[str, ...] = ("metal", "wood", "water", "fire", "earth")
FAMILIES: tuple[str, ...] = ("nature", "tibet")
TEN_PALETTES: tuple[str, ...] = tuple(f"{fam}-{el}" for el in ELEMENTS for fam in FAMILIES)
LEGACY_THEMES: tuple[str, ...] = ("warm-editorial", "ink-minimal", "night-studio")

UNSAFE_CSS_RE = re.compile(
    r"(<script|</script|javascript:|@import\b|expression\s*\(|url\(\s*['\"]?(?:https?:|//))",
    re.IGNORECASE,
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def _ver_tuple(ver: str | None) -> tuple[int, ...]:
    if not ver:
        return (0,)
    nums = [int(x) for x in re.findall(r"\d+", str(ver))]
    return tuple(nums) if nums else (0,)


def _luminance(hex_color: str) -> float:
    def lin(ch: str) -> float:
        c = int(ch, 16) / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(hex_color[1:3]) + 0.7152 * lin(hex_color[3:5]) + 0.0722 * lin(hex_color[5:7])


def contrast_ratio(c1: str, c2: str) -> float:
    lo, hi = sorted((_luminance(c1), _luminance(c2)))
    return (hi + 0.05) / (lo + 0.05)


def is_safe_css(css_text: str) -> bool:
    return not bool(UNSAFE_CSS_RE.search(css_text or ""))


def verify_manifest(
    templates_dir: Path = BUNDLED_TEMPLATES_DIR,
    *,
    renderer_version: str = RENDERER_VERSION,
) -> dict[str, Any]:
    """Validate reading-themes.json palettes, contrast ratios, optional SHA-256s & CSS safety."""
    manifest_path = templates_dir / "reading-themes.json"
    if not manifest_path.exists():
        raise ValueError(f"Missing reading-themes.json in {templates_dir}")
    doc = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    if not isinstance(doc, dict) or not isinstance(doc.get("themes"), dict):
        raise ValueError("Invalid reading-themes.json schema")
    min_r = str(doc.get("min_renderer_version") or "1.0")
    if _ver_tuple(renderer_version) < _ver_tuple(min_r):
        raise ValueError(f"Renderer {renderer_version} older than required {min_r}")

    themes = doc["themes"]
    required = set(TEN_PALETTES)
    if set(themes.keys()) != required:
        raise ValueError(f"Expected ten Five-Element palettes, got: {sorted(themes.keys())}")
    if doc.get("default") not in themes:
        raise ValueError(f"Invalid default theme: {doc.get('default')!r}")

    for key, entry in themes.items():
        for role in ("paper", "ink", "accent"):
            col = entry.get(role) or ""
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", col):
                raise ValueError(f"Invalid color {role}={col!r} in {key}")
        if contrast_ratio(entry["paper"], entry["ink"]) < 4.5:
            raise ValueError(f"Insufficient text contrast in {key}")
        if contrast_ratio(entry["paper"], entry["accent"]) < 4.5:
            raise ValueError(f"Insufficient accent contrast in {key}")
        swatches = entry.get("swatches") or {}
        if len(swatches) != 4 or not all(re.fullmatch(r"#[0-9a-fA-F]{6}", str(v)) for v in swatches.values()):
            raise ValueError(f"Invalid 4-step swatches in {key}")

    # Verify bundled CSS safety & optional checksums map if present
    checksums = doc.get("asset_sha256") or {}
    for rel_name, expected_sha in checksums.items():
        if Path(rel_name).name != rel_name:
            raise ValueError(f"Unsafe asset path: {rel_name!r}")
        ap = templates_dir / rel_name
        if not ap.exists() or sha256_file(ap) != expected_sha:
            raise ValueError(f"SHA-256 mismatch for asset {rel_name!r}")

    css_files = [templates_dir / "reading.css"]
    if (templates_dir / "themes").exists():
        css_files.extend(sorted((templates_dir / "themes").glob("*.css")))
    for cf in css_files:
        if cf.exists() and not is_safe_css(cf.read_text(encoding="utf-8")):
            raise ValueError(f"Unsafe CSS content detected in {cf}")

    palette_hashes = {
        k: sha256_bytes(json.dumps(v, sort_keys=True, ensure_ascii=False).encode("utf-8"))
        for k, v in themes.items()
    }
    return {
        "valid": True,
        "version": doc.get("version"),
        "default": doc.get("default"),
        "templates_dir": str(templates_dir),
        "verified_count": len(themes),
        "palette_hashes": palette_hashes,
        "themes": themes,
    }


def _default_fetcher(url: str, timeout: int = 8) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "follow-podcast-theme-client/1.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def sync_themes(
    source: str | Path,
    *,
    user_dir: Path | None = None,
    renderer_version: str = RENDERER_VERSION,
    fetcher=None,
) -> dict[str, Any]:
    """Incrementally sync changed palettes/assets into <user_dir>/themes-cache/.

    Tracks per-palette hashes so only changed themes are reported updated;
    validates full manifest, contrast, checksums, and CSS safety in staging before
    atomic swap. Any error falls back to previous valid cache or bundled templates.
    """
    udir = user_dir if user_dir is not None else USER_DIR
    cache_dir = udir / "themes-cache"
    read_fn = fetcher or _default_fetcher
    src_str = str(source).rstrip("/")
    is_local = not src_str.startswith(("http://", "https://"))

    def load_asset(rel_name: str) -> bytes:
        if is_local:
            base = Path(src_str)
            if base.name == "reading-themes.json":
                base = base.parent
            return (base / rel_name).read_bytes()
        base_url = src_str[:-len("/reading-themes.json")] if src_str.endswith("/reading-themes.json") else src_str
        return read_fn(f"{base_url}/{rel_name}")

    try:
        old_hashes: dict[str, str] = {}
        if (cache_dir / "reading-themes.json").exists():
            try:
                old_hashes = verify_manifest(cache_dir, renderer_version=renderer_version)["palette_hashes"]
            except Exception:
                old_hashes = {}

        manifest_bytes = load_asset("reading-themes.json")
        remote_doc = json.loads(manifest_bytes.decode("utf-8-sig"))

        cache_dir.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache_dir.parent) as tmp:
            stage = Path(tmp) / "stage"
            stage.mkdir()
            (stage / "reading-themes.json").write_bytes(manifest_bytes)
            for opt_file in ("reading.css", "reading-picker.html"):
                try:
                    (stage / opt_file).write_bytes(load_asset(opt_file))
                except Exception:
                    if (BUNDLED_TEMPLATES_DIR / opt_file).exists():
                        shutil.copy2(BUNDLED_TEMPLATES_DIR / opt_file, stage / opt_file)

            verified = verify_manifest(stage, renderer_version=renderer_version)
            new_hashes = verified["palette_hashes"]
            updated = [k for k, h in new_hashes.items() if old_hashes.get(k) != h]
            reused = [k for k, h in new_hashes.items() if old_hashes.get(k) == h]

            backup_dir = None
            if cache_dir.exists():
                backup_dir = cache_dir.parent / f".themes-cache-bak-{datetime.now(timezone.utc).strftime('%H%M%S')}"
                if backup_dir.exists():
                    shutil.rmtree(backup_dir, ignore_errors=True)
                cache_dir.rename(backup_dir)
            try:
                stage.rename(cache_dir)
            except Exception:
                if backup_dir and backup_dir.exists() and not cache_dir.exists():
                    backup_dir.rename(cache_dir)
                raise
            finally:
                if backup_dir and backup_dir.exists():
                    shutil.rmtree(backup_dir, ignore_errors=True)

        return {
            "status": "updated" if updated else "up_to_date",
            "source": str(source),
            "cache_dir": str(cache_dir),
            "updated_palettes": updated,
            "reused_palettes": reused,
            "fallback_used": False,
        }
    except Exception as exc:
        fallback_source = "bundled"
        if (cache_dir / "reading-themes.json").exists():
            try:
                verify_manifest(cache_dir, renderer_version=renderer_version)
                fallback_source = "previous_cache"
            except Exception:
                fallback_source = "bundled"
        return {
            "status": "fallback",
            "error": str(exc),
            "fallback_source": fallback_source,
            "updated_palettes": [],
            "reused_palettes": [],
            "fallback_used": True,
        }


def resolve_theme_name(theme: str, landscape: str | None = None) -> str:
    t = theme.strip().lower()
    if t == "auto" or t in TEN_PALETTES or t in LEGACY_THEMES:
        return t
    if t in ELEMENTS:
        fam = "tibet" if (landscape or "").strip().lower() in ("tibet", "tibetan") else "nature"
        return f"{fam}-{t}"
    raise ValueError(
        f"Unsupported theme {theme!r}. Use auto, one of {', '.join(TEN_PALETTES)}, "
        f"element shorthand ({', '.join(ELEMENTS)}), or legacy ({', '.join(LEGACY_THEMES)})."
    )


def set_user_theme_preference(
    theme: str,
    *,
    landscape: str | None = None,
    user_dir: Path | None = None,
) -> Path:
    resolved = resolve_theme_name(theme, landscape=landscape)
    udir = user_dir if user_dir is not None else USER_DIR
    udir.mkdir(parents=True, exist_ok=True)
    cfg_path = udir / "config.json"
    cfg: dict[str, Any] = {}
    if cfg_path.exists():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
        except Exception:
            cfg = {}
    cfg.setdefault("output", {})["theme"] = resolved
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return cfg_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)

    p_ver = sub.add_parser("verify", help="Verify reading-themes.json contrast, schema & CSS safety")
    p_ver.add_argument("--dir", default=str(BUNDLED_TEMPLATES_DIR))
    p_ver.add_argument("--renderer-version", default=RENDERER_VERSION)

    p_sync = sub.add_parser("sync", help="Incrementally sync reading themes into user cache")
    p_sync.add_argument("--from", dest="source", required=True)
    p_sync.add_argument("--user-dir")
    p_sync.add_argument("--renderer-version", default=RENDERER_VERSION)

    p_set = sub.add_parser("set", help="Save user default theme in ~/.follow-podcast/config.json")
    p_set.add_argument("--theme", required=True)
    p_set.add_argument("--landscape", choices=("nature", "tibet", "tibetan"))
    p_set.add_argument("--user-dir")

    args = parser.parse_args(argv)
    try:
        if args.mode == "verify":
            print(json.dumps(verify_manifest(Path(args.dir), renderer_version=args.renderer_version), ensure_ascii=False, indent=2))
            return 0
        if args.mode == "sync":
            udir = Path(args.user_dir).expanduser() if args.user_dir else None
            print(json.dumps(sync_themes(args.source, user_dir=udir, renderer_version=args.renderer_version), ensure_ascii=False, indent=2))
            return 0
        if args.mode == "set":
            udir = Path(args.user_dir).expanduser() if args.user_dir else None
            resolved = resolve_theme_name(args.theme, landscape=args.landscape)
            p = set_user_theme_preference(args.theme, landscape=args.landscape, user_dir=udir)
            print(json.dumps({"status": "saved", "config_path": str(p), "theme": resolved}, ensure_ascii=False, indent=2))
            return 0
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
