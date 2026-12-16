#!/usr/bin/env python3
"""Refresh the bundled HTML views without changing content or consulting user preferences."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from pathlib import Path

import podcast


ARCHIVE = json.loads((podcast.SKILL_ROOT / "templates/archive-v0.9.json").read_text(encoding="utf-8"))


def is_archived(path: Path) -> bool:
    """Only recognize unchanged public v0.9 HTML and data pairs, including on CRLF checkouts."""
    expected = ARCHIVE.get(path.parent.name)
    if not expected:
        return False
    old = path.read_text(encoding="utf-8")
    data = path.with_name("package.json").read_text(encoding="utf-8")
    return hashlib.sha256((old + "\0" + data).encode()).hexdigest() == expected


def refresh(path: Path, clean_templates: Path) -> str:
    old = path.read_text(encoding="utf-8")
    package = podcast.load_json(path.with_name("package.json"))
    rows = {claim["paragraph"]: claim for claim in package.get("claims", [])}
    # These two review notes live in the exported page, not the public package.
    note = re.search(r'<p class="fp-episode-meta">.*?((?:本次核对范围|覆盖部分材料) / .+?)</p>', old)
    clock = re.search(r'<p style="margin:6px 0 4px;">(.*?)</p>', old)
    new = podcast.render_cards_html(
        package, rows, html.unescape(note[1]) if note else "",
        html.unescape(clock[1]) if clock else "", podcast.DEFAULT_CONFIG, clean_templates,
    )
    if new and is_archived(path):
        # Only export to a new location. Refuse changes to copyable text or source links.
        for key in ("data-copy-text", "href"):
            pattern = rf'{key}="([^"]*)"'
            if re.findall(pattern, old) != re.findall(pattern, new):
                raise ValueError(f"{path}: changed {key} in archived view")
        return new
    # Current views must match outside the theme and selector.
    def content(doc: str) -> str:
        doc = re.sub(r"<style>.*?</style>", "", doc, count=1, flags=re.S)
        return re.sub(r'(<nav class="fp-toolbar".*?</div></div>).*?</nav>', r"\1</nav>",
                      doc, count=1, flags=re.S)

    if not new or content(new) != content(old):
        raise ValueError(f"{path}: non-theme differences, review the export manually")
    return new


def main() -> int:
    import tempfile

    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Validate archives and report stale current views")
    mode.add_argument("--out", type=Path, help="Export all views with the latest layout to a NEW directory")
    args = parser.parse_args()
    pages = sorted((podcast.SKILL_ROOT / "library/episodes").glob("*/cards.html"))
    pages += sorted((podcast.SKILL_ROOT / "examples/runs").glob("*/cards.html"))
    with tempfile.TemporaryDirectory() as clean:
        rendered = {path: refresh(path, Path(clean)) for path in pages}
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        for path, doc in rendered.items():
            dest = args.out / path.relative_to(podcast.SKILL_ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(doc, encoding="utf-8")
        print(f"{len(rendered)} current views exported to {args.out}")
        return 0
    frozen = {path for path in pages if is_archived(path)}
    if frozen:
        print(f"{len(frozen)} verified v0.9 archives kept intact. Use --out DIR for new copies.")
    dirty = [path for path, doc in rendered.items()
             if path not in frozen and doc != path.read_text(encoding="utf-8")]
    for path in dirty:
        print(path.relative_to(podcast.SKILL_ROOT))
        if not args.check:
            path.write_text(rendered[path], encoding="utf-8")
    print(f"{len(pages)} views checked, {len(dirty)} {'stale' if args.check else 'updated'}")
    return int(args.check and bool(dirty))


if __name__ == "__main__":
    raise SystemExit(main())
