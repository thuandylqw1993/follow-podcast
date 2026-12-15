#!/usr/bin/env python3
"""Refresh the bundled HTML views without changing content or consulting user preferences."""
from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

import podcast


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
    # No change to a single byte outside style and the new theme selector.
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
    parser.add_argument("--check", action="store_true", help="Report stale views without writing")
    args = parser.parse_args()
    pages = sorted((podcast.SKILL_ROOT / "library/episodes").glob("*/cards.html"))
    pages += sorted((podcast.SKILL_ROOT / "examples/runs").glob("*/cards.html"))
    with tempfile.TemporaryDirectory() as clean:
        rendered = {path: refresh(path, Path(clean)) for path in pages}
    dirty = [path for path, doc in rendered.items() if doc != path.read_text(encoding="utf-8")]
    for path in dirty:
        print(path.relative_to(podcast.SKILL_ROOT))
        if not args.check:
            path.write_text(rendered[path], encoding="utf-8")
    print(f"{len(pages)} views checked, {len(dirty)} {'stale' if args.check else 'updated'}")
    return int(args.check and bool(dirty))


if __name__ == "__main__":
    raise SystemExit(main())
