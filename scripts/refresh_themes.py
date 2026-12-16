#!/usr/bin/env python3
"""Refresh all bundled library & example HTML views from package.json without altering content."""
from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

import podcast


def refresh(path: Path, clean_templates: Path, *, allow_layout_upgrade: bool = False) -> str:
    old = path.read_text(encoding="utf-8")
    package = podcast.load_json(path.with_name("package.json"))
    rows = {claim["paragraph"]: claim for claim in package.get("claims", [])}
    # Preserve the two review notes that live in the exported HTML rather than package.json.
    note = re.search(r'<p class="fp-episode-meta">.*?((?:本次核对范围|覆盖部分材料) / .+?)</p>', old)
    clock = re.search(r'<p style="margin:6px 0 4px;">(.*?)</p>', old)
    new = podcast.render_cards_html(
        package,
        rows,
        html.unescape(note[1]) if note else "",
        html.unescape(clock[1]) if clock else "",
        podcast.DEFAULT_CONFIG,
        clean_templates,
    )
    if not new:
        raise ValueError(f"{path}: failed to render HTML")

    # Never allow changes to copyable card payloads when refreshing templates/themes.
    old_copies = re.findall(r'data-copy-text="([^"]*)"', old)
    new_copies = re.findall(r'data-copy-text="([^"]*)"', new)
    if old_copies != new_copies:
        raise ValueError(f"{path}: copyable card payload changed during refresh")

    if not allow_layout_upgrade:
        def strip_theme(doc: str) -> str:
            doc = re.sub(r"<style>.*?</style>", "", doc, count=1, flags=re.S)
            return re.sub(
                r'(<nav class="fp-toolbar".*?</div>).*?</nav>',
                r"\1</nav>",
                doc,
                count=1,
                flags=re.S,
            )

        if strip_theme(new) != strip_theme(old):
            raise ValueError(f"{path}: non-theme layout differences detected; pass --upgrade-layout to migrate")
    return new


def main() -> int:
    import tempfile

    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Verify all bundled HTML views are up to date")
    mode.add_argument("--out", type=Path, help="Export all views with the latest layout to a NEW directory")
    parser.add_argument(
        "--upgrade-layout",
        action="store_true",
        help="Allow structural template upgrades while still verifying data-copy-text integrity",
    )
    args = parser.parse_args()
    pages = sorted((podcast.SKILL_ROOT / "library/episodes").glob("*/cards.html"))
    pages += sorted((podcast.SKILL_ROOT / "examples/runs").glob("*/cards.html"))
    with tempfile.TemporaryDirectory() as clean:
        rendered = {path: refresh(path, Path(clean), allow_layout_upgrade=args.upgrade_layout) for path in pages}
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        for path, doc in rendered.items():
            dest = args.out / path.relative_to(podcast.SKILL_ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(doc, encoding="utf-8")
        print(f"{len(rendered)} views exported to {args.out}")
        return 0
    dirty = [path for path, doc in rendered.items() if doc != path.read_text(encoding="utf-8")]
    for path in dirty:
        print(path.relative_to(podcast.SKILL_ROOT))
        if not args.check:
            path.write_text(rendered[path], encoding="utf-8")
    print(f"{len(pages)} views checked, {len(dirty)} {'stale' if args.check else 'updated'}")
    return int(args.check and bool(dirty))


if __name__ == "__main__":
    raise SystemExit(main())
