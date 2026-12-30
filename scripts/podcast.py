#!/usr/bin/env python3
"""Prepare podcast transcripts and validate/render two-stage story card packages.

Zero external dependencies (Python 3.9+ standard library only).

Supports:
  - ``prepare``: index TXT / Markdown / SRT / WebVTT (with automatic YouTube
    rolling-caption deduplication and second-level jump links) + SHA-256.
  - ``render``: validate and atomically export Stage A (``question_cards``),
    Stage B (``narrative_cards``: Start-Obstacle-Conflict-Turn-Development),
    or both sharing one verified ``claims`` layer.
  - ``prompts``: resolve active prompt files (user overrides > skill defaults).
  - ``config``: inspect the effective merged configuration JSON.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import html as html_lib
import json
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

VERSION = "2.0"
SKILL_ROOT = Path(__file__).resolve().parents[1]
USER_DIR = Path.home() / ".follow-podcast"

STAGES = ("start", "obstacle", "conflict", "turn", "development")
LABELS = {
    "zh": ("起点", "阻力", "冲突", "转折", "发展"),
    "en": ("Start", "Obstacle", "Conflict", "Turn", "Development"),
}
POTENTIALS = ("high", "medium", "low")
KINDS = {
    "creator_transcript",
    "platform_captions",
    "auto_captions",
    "uploaded_transcript",
}
SCOPES = {"full_episode", "excerpt"}
ATTRIBUTIONS = {"speaker_statement", "independently_checked", "editor_inference"}
UNKNOWN_SPEAKERS = {"未知说话人", "Unknown speaker", "Unknown"}

PROMPT_FILES = (
    "1-segment-claims.md",
    "2-qa-cards.md",
    "3-narrative-pitch.md",
    "4-narrative-story.md",
    "5-bilingual-check.md",
    "6-library-query.md",
)
TEMPLATE_FILES = (
    "card-theme.css",
    "card-shell.html",
)

TIME_RE_STR = r"(?:\d{1,3}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?"
CUE_RE = re.compile(rf"^({TIME_RE_STR})\s+-->\s+({TIME_RE_STR})(?:\s+.*)?$")
MARKER_RE = re.compile(
    rf"^(?:(?P<speaker>[^\[\]*:]{{1,56}}?)\s+)?\[?(?P<time>{TIME_RE_STR})\]?(?:\s+|$)(?P<text>.*)$"
)
INLINE_TAG_RE = re.compile(r"</?(?:c|b|i|u|v|lang|ruby|rt)(?:\.[^>\s]+)?(?:\s+[^>]*)?>", re.I)
INLINE_TIME_RE = re.compile(rf"<{TIME_RE_STR}>")
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]")
SENTENCE_END_RE = re.compile(r"[.?!。？！…][\"'”’)\]]*$")

DEFAULT_CONFIG: dict[str, Any] = {
    "workflow": {
        "mode": "semi_auto",
        "bilingual": True,
        "locales": ["zh", "en"],
        "stop_after_stage_a": True,
    },
    "library": {
        "remote_base": "https://raw.githubusercontent.com/thuandylqw1993/follow-podcast/main/library",
        "source_mode": "auto",
        "timeout_sec": 6,
    },
    "youtube": {
        "preferred_langs": ["en", "zh-Hans", "zh-Hant", "zh"],
        "prefer_manual_captions": True,
        "merge_vtt": "auto",
    },
    "limits": {
        "quote_max_chars_zh": 40,
        "quote_max_words_en": 25,
        "qa_core_answer_max_chars_zh": 160,
        "narrative_preview_max_chars_zh": 200,
        "narrative_body_max_chars_zh": 800,
        "narrative_body_max_words_en": None,
        "max_narrative_candidates": 5,
    },
    "labels": {
        "brand_label": "Follow Podcast · Story Cards",
        "curated_tag": None,
        "inference_prefix_zh": "编辑判断：",
        "inference_prefix_en": "Editorial inference: ",
    },
    "output": {
        "render_html": True,
        "theme": "auto",
        "include_attribution": True,
        "attribution_text": "Generated with Follow Podcast · https://github.com/thuandylqw1993/follow-podcast (inspired by Follow Builders)",
        "include_jump_links": True,
        "publish_target": None,
    },
}


def check(ok: Any, message: str) -> None:
    if not ok:
        raise ValueError(message)


def text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k] = deep_merge(merged[k], v)
        else:
            merged[k] = copy.deepcopy(v)
    return merged


def load_config(config_path: str | Path | None = None, user_dir: Path | None = None) -> dict[str, Any]:
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    default_file = SKILL_ROOT / "config" / "config.example.json"
    if default_file.exists():
        data = load_json(default_file)
        if isinstance(data, dict):
            cfg = deep_merge(cfg, data)
    udir = user_dir if user_dir is not None else USER_DIR
    user_file = udir / "config.json"
    if user_file.exists():
        data = load_json(user_file)
        if isinstance(data, dict):
            cfg = deep_merge(cfg, data)
    if config_path is not None:
        data = load_json(config_path)
        check(isinstance(data, dict), "Config file must be a JSON object")
        cfg = deep_merge(cfg, data)
    return cfg


def resolve_prompts(user_dir: Path | None = None) -> list[dict[str, Any]]:
    udir = user_dir if user_dir is not None else USER_DIR
    resolved = []
    for filename in PROMPT_FILES:
        user_path = udir / "prompts" / filename
        default_path = SKILL_ROOT / "prompts" / filename
        if user_path.exists():
            resolved.append(
                {
                    "name": filename,
                    "source": "user_override",
                    "path": str(user_path),
                    "default_path": str(default_path),
                }
            )
        else:
            resolved.append(
                {
                    "name": filename,
                    "source": "skill_default",
                    "path": str(default_path),
                    "exists": default_path.exists(),
                }
            )
    return resolved


def resolve_templates(user_dir: Path | None = None) -> list[dict[str, Any]]:
    udir = user_dir if user_dir is not None else USER_DIR
    resolved = []
    for filename in TEMPLATE_FILES:
        user_path = udir / "templates" / filename
        default_path = SKILL_ROOT / "templates" / filename
        if user_path.exists():
            resolved.append(
                {
                    "name": filename,
                    "source": "user_override",
                    "path": str(user_path),
                    "default_path": str(default_path),
                }
            )
        else:
            resolved.append(
                {
                    "name": filename,
                    "source": "skill_default",
                    "path": str(default_path),
                    "exists": default_path.exists(),
                }
            )
    return resolved


# The packaged manifest is the single source for the three Five-Element accent sets
# (A Song Mineral / B Tibetan Thangka / C Morandi Print) and calibrated dark tokens.
# A generated page contains only CSS and static controls, no external assets.
READING_THEMES = SKILL_ROOT / "templates" / "reading-themes.json"
ELEMENTS = {"metal": "金", "wood": "木", "water": "水", "fire": "火", "earth": "土"}
PALETTE_SETS = {"song": "A · 宋瓷", "tibet": "B · 唐卡", "editorial": "C · 纸刊"}
LEGACY_FAMILY_ALIASES = {"nature": "song"}


def _hex_rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha:.2f})"


def _normalize_palette_key(name: str) -> str:
    low = (name or "").strip().lower()
    for old, new in LEGACY_FAMILY_ALIASES.items():
        if low.startswith(old + "-"):
            return new + low[len(old):]
    return low


def reading_themes(manifest_path: Path | None = None) -> dict[str, Any]:
    manifest = load_json(manifest_path or READING_THEMES)
    themes = manifest["themes"]
    sets = manifest["sets"]
    required_sets = set(PALETTE_SETS)
    required_keys = {f"{s}-{e}" for s in PALETTE_SETS for e in ELEMENTS}
    check(set(sets) == required_sets, "Invalid reading theme sets")
    check(set(themes) == required_keys and manifest["default"] in themes, "Invalid reading themes")
    for key, theme in themes.items():
        check(text(theme.get("name")) and text(theme.get("en")), f"Invalid label for {key}")
        colors = [theme.get(role, "") for role in ("light", "dark_fill", "dark_text")]
        check(all(re.fullmatch(r"#[a-fA-F0-9]{6}", str(c)) for c in colors),
              f"Invalid reading colors for {key}")
    return manifest


def reading_ui(requested: str, user_dir: Path | None = None) -> tuple[str, str]:
    """Return CSS and inline 3-set Five-Element dot picker + symmetric dark/light toggle."""
    legacy_button = (
        '<div class="fp-btn-group">'
        '<button class="fp-btn" type="button" data-theme-toggle aria-pressed="false" '
        'aria-label="切换至深色主题" title="切换至深色主题">🌙 深色</button>'
        '</div>'
    )
    # Keep classic/custom CSS overrides independent of the Five-Element accent picker.
    if requested != "auto":
        override = _read_theme_css(requested, user_dir=user_dir)
        if override:
            return override, legacy_button

    template_dir = SKILL_ROOT / "templates"
    try:
        manifest = reading_themes()
        css = (template_dir / "reading.css").read_text(encoding="utf-8")
        picker = (template_dir / "reading-picker.html").read_text(encoding="utf-8")
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as error:
        import warnings
        warnings.warn(f"Reading themes unavailable ({error}). Using warm-editorial.")
        return _read_theme_css("warm-editorial", user_dir=user_dir), legacy_button

    themes = manifest["themes"]
    sets = manifest["sets"]
    initial = manifest["default"] if requested == "auto" else _normalize_palette_key(requested)
    check(initial in themes, f"Unknown theme {requested!r}. Run podcast.py templates for available names.")
    init_set, init_el = initial.split("-", 1)

    rules: list[str] = []
    # 1) Pure-CSS dot colors for each set in both light and dark modes (zero hue distortion).
    for set_key in PALETTE_SETS:
        light_dots = "".join(
            f"--dot-{el}:{themes[f'{set_key}-{el}']['light']};" for el in ELEMENTS
        )
        dark_dots = "".join(
            f"--dot-{el}:{themes[f'{set_key}-{el}']['dark_fill']};" for el in ELEMENTS
        )
        fb_l = "html:root:not([data-palette-set])," if set_key == init_set else ""
        fb_d = 'html:root[data-theme="dark"]:not([data-palette-set]),' if set_key == init_set else ""
        rules.append(f'{fb_l}html:root[data-palette-set="{set_key}"]{{{light_dots}}}')
        rules.append(f'{fb_d}html:root[data-theme="dark"][data-palette-set="{set_key}"]{{{dark_dots}}}')

    # 2) Per-palette light & dark dual-token accent rules (fill + text + soft tint).
    for set_key in PALETTE_SETS:
        for el in ELEMENTS:
            key = f"{set_key}-{el}"
            item = themes[key]
            l_col = item["light"]
            df_col = item["dark_fill"]
            dt_col = item["dark_text"]
            l_vars = (
                f"--accent:{l_col};--accent-text:{l_col};"
                f"--accent-soft:{_hex_rgba(l_col, 0.10)};"
                f"--accent-border:{_hex_rgba(l_col, 0.22)};"
                f"--accent-ink:#ffffff;"
            )
            d_vars = (
                f"--accent:{df_col};--accent-text:{dt_col};"
                f"--accent-soft:{_hex_rgba(df_col, 0.22)};"
                f"--accent-border:{_hex_rgba(df_col, 0.42)};"
                f"--accent-ink:#f7f4ee;"
            )
            fb_l = "html:root:not([data-reading])," if key == initial else ""
            fb_d = 'html:root[data-theme="dark"]:not([data-reading]),' if key == initial else ""
            rules.append(f'{fb_l}html:root[data-reading="{key}"]{{{l_vars}}}')
            rules.append(f'{fb_d}html:root[data-theme="dark"][data-reading="{key}"]{{{d_vars}}}')

    set_options = "".join(
        f'<option value="{sk}"{" selected" if sk == init_set else ""}>'
        f'{_esc(sets[sk]["short"])}</option>'
        for sk in PALETTE_SETS
    )
    dot_buttons = []
    for el, glyph in ELEMENTS.items():
        init_item = themes[f"{init_set}-{el}"]
        init_label = f"{sets[init_set]['short']} · {glyph} {init_item['name']}"
        label_attrs = "".join(
            f' data-label-{sk}="{_esc(sets[sk]["short"] + " · " + glyph + " " + themes[f"{sk}-{el}"]["name"])}"'
            for sk in PALETTE_SETS
        )
        dot_buttons.append(
            f'<button type="button" class="fp-dot" data-element="{el}"{label_attrs} '
            f'title="{_esc(init_label)}" aria-label="{_esc(init_label)}" '
            f'aria-pressed="{str(el == init_el).lower()}"></button>'
        )

    picker = (
        picker.replace("{{INITIAL}}", initial)
        .replace("{{AUTO}}", str(requested == "auto").lower())
        .replace("{{SET_OPTIONS}}", set_options)
        .replace("{{DOT_BUTTONS}}", "".join(dot_buttons))
    )
    return "\n" + "\n".join(rules) + "\n" + css, picker


def resolve_themes(user_dir: Path | None = None) -> list[dict[str, Any]]:
    udir = user_dir if user_dir is not None else USER_DIR
    found: dict[str, dict[str, Any]] = {}
    default_dir = SKILL_ROOT / "templates" / "themes"
    if default_dir.exists():
        for f in sorted(default_dir.glob("*.css")):
            found[f.stem] = {
                "name": f.stem,
                "source": "skill_default",
                "path": str(f),
            }
    try:
        palettes = reading_themes()["themes"]
    except (OSError, KeyError, ValueError, TypeError, AttributeError):
        palettes = {}
    for key, palette in palettes.items():
        found[key] = {"name": key, "source": "skill_default", "path": str(READING_THEMES),
                      "label": palette["name"]}
    user_themes = udir / "templates" / "themes"
    if user_themes.exists():
        for f in sorted(user_themes.glob("*.css")):
            found[f.stem] = {
                "name": f.stem,
                "source": "user_override",
                "path": str(f),
            }
    return [found[k] for k in sorted(found.keys())]


def _read_template(filename: str, user_dir: Path | None = None) -> str | None:
    udir = user_dir if user_dir is not None else USER_DIR
    for candidate in (udir / "templates" / filename, SKILL_ROOT / "templates" / filename):
        if candidate.exists():
            return candidate.read_text(encoding="utf-8")
    return None


def _read_theme_css(theme_name: str | None, user_dir: Path | None = None) -> str:
    if not theme_name:
        return ""
    safe = re.sub(r"[^A-Za-z0-9_-]", "", theme_name.strip())
    if not safe:
        return ""
    udir = user_dir if user_dir is not None else USER_DIR
    for candidate in (
        udir / "templates" / "themes" / f"{safe}.css",
        SKILL_ROOT / "templates" / "themes" / f"{safe}.css",
    ):
        if candidate.exists():
            return "\n\n" + candidate.read_text(encoding="utf-8")
    return ""


def stamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def web_url(value: Any) -> bool:
    if not text(value):
        return False
    url = urlsplit(value)
    return url.scheme in ("http", "https") and bool(url.hostname)


def video_id(value: Any) -> str | None:
    if not web_url(value):
        return None
    url = urlsplit(value)
    host = (url.hostname or "").lower()
    if host in ("youtu.be", "www.youtu.be"):
        return url.path.strip("/").split("/")[0] or None
    if host in (
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "www.youtube-nocookie.com",
    ):
        if url.path == "/watch":
            return parse_qs(url.query).get("v", [None])[0]
        if url.path.startswith(("/shorts/", "/embed/", "/live/")):
            parts = url.path.strip("/").split("/")
            return parts[1] if len(parts) > 1 and parts[1] else None
    return None


def bilibili_bvid(raw: str | None) -> str | None:
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    if re.fullmatch(r"BV[0-9A-Za-z]{10}", s):
        return s
    url = urlsplit(s)
    if (url.hostname or "").lower().endswith("bilibili.com"):
        m = re.search(r"/video/(BV[0-9A-Za-z]{10})(?:/|$|\?)", url.path)
        if m:
            return m.group(1)
    return None


def xiaoyuzhou_episode_id(raw: str | None) -> str | None:
    if not raw or not isinstance(raw, str):
        return None
    url = urlsplit(raw.strip())
    if (url.hostname or "").lower().endswith("xiaoyuzhoufm.com"):
        m = re.search(r"/episodes?/([0-9a-fA-F]{24})(?:/|$|\?)", url.path)
        if m:
            return m.group(1).lower()
    return None


def make_jump_url(source_url: str | None, start_sec: int | None) -> str | None:
    if start_sec is None:
        return None
    vid = video_id(source_url)
    if vid:
        return f"https://www.youtube.com/watch?v={vid}&t={max(0, int(start_sec))}s"
    bvid = bilibili_bvid(source_url)
    if bvid:
        return f"https://www.bilibili.com/video/{bvid}?t={max(0, int(start_sec))}"
    eid = xiaoyuzhou_episode_id(source_url)
    if eid:
        return f"https://www.xiaoyuzhoufm.com/episode/{eid}"
    return None


def parse_clock_seconds(ts: str | None) -> float | None:
    if not ts:
        return None
    head = ts.split("–", 1)[0].strip().replace(",", ".")
    parts = head.split(":")
    try:
        if len(parts) == 2:
            return int(parts[0]) * 60 + float(parts[1])
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    except ValueError:
        return None
    return None


def format_short_clock(seconds: int | None) -> str | None:
    if seconds is None:
        return None
    total = max(0, int(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def clean_caption_line(raw: str) -> tuple[str, bool, bool]:
    """Strip VTT inline timing/style tags and detect ``>>`` speaker chevrons.

    Returns ``(cleaned_text, had_inline_tags, is_speaker_break)``.
    """
    had_tags = bool(INLINE_TIME_RE.search(raw) or INLINE_TAG_RE.search(raw))
    cleaned = INLINE_TIME_RE.sub("", raw)
    cleaned = INLINE_TAG_RE.sub("", cleaned)
    cleaned = html_lib.unescape(cleaned).replace("\u00a0", " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    speaker_break = False
    if cleaned.startswith(">>"):
        speaker_break = True
        cleaned = cleaned.lstrip(">").strip()
    return cleaned, had_tags, speaker_break


def _is_cjk_heavy(sample: str) -> bool:
    cjk = len(CJK_CHAR_RE.findall(sample))
    return cjk >= max(1, len(sample.replace(" ", "")) // 3)


def _join_caption_lines(parts: list[str]) -> str:
    out = ""
    for part in parts:
        p = part.strip()
        if not p:
            continue
        if not out:
            out = p
        elif CJK_CHAR_RE.search(out[-1]) and CJK_CHAR_RE.search(p[0]):
            out += p
        else:
            out += " " + p
    return out


def _index_vtt(decoded: str, merge_vtt: str = "auto") -> tuple[list[dict[str, Any]], bool]:
    """Parse WebVTT, deduplicating YouTube auto-generated rolling cues."""
    blocks = re.split(r"\n[ \t]*\n", decoded.strip())
    has_kind_header = False
    had_inline_tags = False
    raw_cues: list[dict[str, Any]] = []

    for block in blocks:
        rows = block.splitlines()
        if not rows:
            continue
        first = rows[0].strip()
        if re.match(r"^(?:WEBVTT|NOTE|STYLE|REGION)(?:\s|$)", first):
            if any(r.strip().lower().startswith("kind: captions") for r in rows[1:]):
                has_kind_header = True
            continue
        if len(rows) > 1 and CUE_RE.match(rows[1].strip()):
            rows = rows[1:]
        cue = CUE_RE.match(rows[0].strip())
        if not cue:
            continue
        start_str, end_str = cue.group(1), cue.group(2)
        start_s = parse_clock_seconds(start_str) or 0.0
        end_s = parse_clock_seconds(end_str) or start_s
        cue_lines: list[tuple[str, bool]] = []
        for row in rows[1:]:
            cleaned, tagged, spk_break = clean_caption_line(row)
            if tagged:
                had_inline_tags = True
            if cleaned:
                cue_lines.append((cleaned, spk_break))
        if cue_lines:
            raw_cues.append(
                {
                    "start_str": start_str,
                    "end_str": end_str,
                    "start_s": start_s,
                    "end_s": end_s,
                    "lines": cue_lines,
                }
            )

    if not raw_cues:
        return [], False

    # Detect rolling overlap / flash cues typical of YouTube auto-captions.
    overlap_hits = 0
    for prev, cur in zip(raw_cues, raw_cues[1:]):
        prev_texts = [t for t, _ in prev["lines"]]
        cur_texts = [t for t, _ in cur["lines"]]
        if cur["end_s"] - cur["start_s"] <= 0.08 and set(cur_texts) <= set(prev_texts):
            overlap_hits += 1
        elif prev_texts and cur_texts and (
            cur_texts[0] == prev_texts[-1]
            or (cur["start_s"] <= prev["end_s"] + 0.05 and cur_texts[0].startswith(prev_texts[-1]))
        ):
            overlap_hits += 1

    is_rolling = has_kind_header or had_inline_tags or overlap_hits > 0
    should_merge = merge_vtt == "always" or (merge_vtt == "auto" and is_rolling)

    if not is_rolling and not should_merge:
        segments = []
        for cue in raw_cues:
            txt = "\n".join(t for t, _ in cue["lines"])
            segments.append(
                {
                    "paragraph": f"P{len(segments) + 1}",
                    "speaker": None,
                    "time": f"{cue['start_str']}–{cue['end_str']}",
                    "start_sec": int(cue["start_s"]),
                    "end_sec": int(cue["end_s"]),
                    "text": txt,
                }
            )
        return segments, False

    # Deduplicate rolling lines across cues into sequential atomic units.
    emitted: list[dict[str, Any]] = []
    for cue in raw_cues:
        dur = cue["end_s"] - cue["start_s"]
        recent = [e["text"] for e in emitted[-3:]]
        cur_texts = [t for t, _ in cue["lines"]]
        if dur <= 0.08 and cur_texts and all(t in recent for t in cur_texts):
            continue
        for line_text, spk_break in cue["lines"]:
            if emitted:
                last = emitted[-1]
                if line_text == last["text"]:
                    last["end_s"] = max(last["end_s"], cue["end_s"])
                    last["end_str"] = cue["end_str"]
                    continue
                if len(emitted) >= 2 and line_text == emitted[-2]["text"]:
                    continue
                if (
                    cue["start_s"] <= last["end_s"] + 0.08
                    and line_text.startswith(last["text"])
                    and len(line_text) > len(last["text"])
                ):
                    last["text"] = line_text
                    last["end_s"] = max(last["end_s"], cue["end_s"])
                    last["end_str"] = cue["end_str"]
                    continue
                if last["text"].endswith(line_text) and cue["start_s"] <= last["end_s"] + 0.08:
                    continue
            emitted.append(
                {
                    "start_str": cue["start_str"],
                    "end_str": cue["end_str"],
                    "start_s": cue["start_s"],
                    "end_s": cue["end_s"],
                    "text": line_text,
                    "speaker_break": spk_break,
                }
            )

    if not should_merge:
        segments = []
        for item in emitted:
            segments.append(
                {
                    "paragraph": f"P{len(segments) + 1}",
                    "speaker": None,
                    "time": f"{item['start_str']}–{item['end_str']}",
                    "start_sec": int(item["start_s"]),
                    "end_sec": int(item["end_s"]),
                    "text": item["text"],
                }
            )
        return segments, True

    # Group sequential caption units into readable paragraphs.
    segments: list[dict[str, Any]] = []
    buf: list[dict[str, Any]] = []

    def flush_buf() -> None:
        if not buf:
            return
        body = _join_caption_lines([b["text"] for b in buf])
        if body:
            segments.append(
                {
                    "paragraph": f"P{len(segments) + 1}",
                    "speaker": None,
                    "time": f"{buf[0]['start_str']}–{buf[-1]['end_str']}",
                    "start_sec": int(buf[0]["start_s"]),
                    "end_sec": int(buf[-1]["end_s"]),
                    "text": body,
                }
            )
        buf.clear()

    for item in emitted:
        if buf:
            gap = item["start_s"] - buf[-1]["end_s"]
            current_text = _join_caption_lines([b["text"] for b in buf])
            cur_len = len(current_text)
            soft_limit = 110 if _is_cjk_heavy(current_text) else 180
            hard_limit = 260 if _is_cjk_heavy(current_text) else 420
            if (
                item["speaker_break"]
                or gap >= 2.0
                or (cur_len >= soft_limit and SENTENCE_END_RE.search(current_text))
                or cur_len >= hard_limit
            ):
                flush_buf()
        buf.append(item)
    flush_buf()
    return segments, True


def index_file(path: str | Path, merge_vtt: str = "auto") -> tuple[list[dict[str, Any]], str, bool]:
    check(merge_vtt in ("auto", "always", "never"), "merge_vtt must be auto, always, or never")
    data = Path(path).read_bytes()
    fingerprint = hashlib.sha256(data).hexdigest()
    decoded = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    is_vtt = Path(path).suffix.lower() == ".vtt" or decoded.lstrip().startswith("WEBVTT")
    if is_vtt:
        segments, cleaned = _index_vtt(decoded, merge_vtt=merge_vtt)
        return segments, fingerprint, cleaned

    segments: list[dict[str, Any]] = []
    lines: list[str] = []
    speaker: str | None = None
    clock: str | None = None

    def flush() -> None:
        if lines:
            start_s = parse_clock_seconds(clock)
            segments.append(
                {
                    "paragraph": f"P{len(segments) + 1}",
                    "speaker": speaker,
                    "time": clock,
                    "start_sec": int(start_s) if start_s is not None else None,
                    "text": "\n".join(lines),
                }
            )
            lines.clear()

    for block in re.split(r"\n[ \t]*\n", decoded.strip()):
        rows = block.splitlines()
        if not rows:
            continue
        if len(rows) > 1 and CUE_RE.match(rows[1].strip()):
            rows = rows[1:]  # SRT index
        cue = CUE_RE.match(rows[0].strip())
        if cue:
            speaker, clock = None, f"{cue.group(1)}–{cue.group(2)}"
            rows = rows[1:]
        for row in rows:
            if row.lstrip().startswith("#"):
                continue
            line = row.strip()
            if line.startswith("**"):
                head, close, tail = line[2:].partition("**")
                if close and MARKER_RE.fullmatch(head):
                    line = head + " " + tail.lstrip()
            marker = MARKER_RE.fullmatch(line)
            if marker:
                flush()
                speaker = marker.group("speaker")
                clock = marker.group("time")
                if marker.group("text"):
                    lines.append(marker.group("text"))
            elif row.strip():
                lines.append(row)
        flush()
    return segments, fingerprint, False


def prepare(
    source: dict[str, Any],
    transcript: str | Path | None,
    chapters: list[dict[str, Any]] | None = None,
    merge_vtt: str = "auto",
) -> dict[str, Any]:
    check(isinstance(source, dict), "Source metadata must be a JSON object")
    missing: list[str] = []
    for key in ("source_id", "original_title", "platform"):
        if not text(source.get(key)):
            missing.append(key)
    if not web_url(source.get("source_url")) and source.get("source_origin") != "local_transcript":
        missing.append("original episode URL")
    if not text(source.get("kind")) or source["kind"] not in KINDS:
        missing.append("primary transcript or captions")
    if not text(source.get("material_scope")) or source["material_scope"] not in SCOPES:
        missing.append("full_episode or excerpt")

    people = source.get("participants")
    if (
        not isinstance(people, list)
        or not people
        or not all(isinstance(p, dict) and text(p.get("name")) for p in people)
    ):
        missing.append("participants (known speaker or original label)")
    else:
        labels: set[str] = set()
        for person in people:
            for field in ("role", "transcript_label"):
                check(
                    person.get(field) is None or text(person[field]),
                    f"Invalid participant {field}",
                )
            label = person.get("transcript_label") or person["name"]
            check(label not in labels, f"Duplicate transcript label: {label}")
            labels.add(label)

    for field in ("source_published_at", "clock_note", "caption_language"):
        check(source.get(field) is None or text(source[field]), f"Invalid source {field}")
    for field in ("cover_url", "thumbnail_url"):
        val = source.get(field)
        check(val is None or web_url(val), f"Invalid source {field}")
    if "has_speaker_labels" in source and source["has_speaker_labels"] is not None:
        check(isinstance(source["has_speaker_labels"], bool), "Invalid has_speaker_labels")

    other = source.get("transcript_url")
    if other is not None and not web_url(other):
        missing.append("valid transcript_url")
    first, second = video_id(source.get("source_url")), video_id(other)
    if first and second and first != second:
        missing.append("matching episode and transcript (different YouTube video IDs)")

    paragraphs: list[dict[str, Any]] = []
    fingerprint: str | None = None
    vtt_cleaned = False
    if transcript is not None:
        paragraphs, fingerprint, vtt_cleaned = index_file(transcript, merge_vtt=merge_vtt)
        for p in paragraphs:
            p["jump_url"] = make_jump_url(source.get("source_url"), p.get("start_sec"))
    if not paragraphs:
        missing.append("readable primary transcript")

    norm_chapters = chapters if isinstance(chapters, list) else []
    return {
        "schema_version": VERSION,
        "status": "needs_input" if missing else "ready",
        "source": source,
        "chapters": norm_chapters,
        "missing": missing,
        "transcript_sha256": fingerprint,
        "vtt_cleaned": vtt_cleaned,
        "paragraph_count": len(paragraphs),
        "paragraphs": paragraphs,
    }


def _check_int_pair(pair: Any, count: int, label: str) -> tuple[int, int]:
    check(
        isinstance(pair, list) and len(pair) == 2 and all(type(v) is int for v in pair),
        f"{label} must have two integer paragraph numbers",
    )
    lo, hi = pair
    check(1 <= lo <= hi <= count, f"{label} outside transcript")
    return lo, hi


def coverage(draft: dict[str, Any], count: int) -> set[int]:
    ranges = draft.get("reviewed_ranges")
    check(isinstance(ranges, list) and ranges, "Specify reviewed_ranges, e.g. [[1, 4]]")
    covered: set[int] = set()
    for pair in ranges:
        lo, hi = _check_int_pair(pair, count, "Each reviewed range")
        covered.update(range(lo, hi + 1))
    return covered


def _quote_length_warning(cid: str, excerpt: str, limits: dict[str, Any]) -> str | None:
    if _is_cjk_heavy(excerpt):
        max_zh = limits.get("quote_max_chars_zh")
        if isinstance(max_zh, int) and max_zh > 0:
            n = sum(not ch.isspace() for ch in excerpt)
            if n > max_zh:
                return f"{cid}: quote has {n} non-space chars (recommended <= {max_zh} for brief excerpting)"
    else:
        max_en = limits.get("quote_max_words_en")
        if isinstance(max_en, int) and max_en > 0:
            words = len(excerpt.split())
            if words > max_en:
                return f"{cid}: quote has {words} words (recommended <= {max_en} for brief excerpting)"
    return None


def validate(prep: dict[str, Any], draft: dict[str, Any], cfg: dict[str, Any]) -> list[str]:
    warnings: list[str] = []
    check(isinstance(draft, dict), "Draft must be an object")
    if "missing" in draft:
        check(
            isinstance(draft["missing"], list) and all(map(text, draft["missing"])),
            "Invalid missing-material list",
        )
    if draft.get("status") == "needs_input":
        reasons = draft.get("missing")
        check(isinstance(reasons, list) and reasons and all(map(text, reasons)), "List missing materials")
        check(
            not draft.get("question_cards")
            and not draft.get("narrative_cards")
            and not draft.get("stories")
            and not draft.get("claims")
            and not draft.get("series"),
            "Blocked batches must have zero cards and claims",
        )
        return warnings

    check(not draft.get("missing"), "A draft cannot declare blocking missing material")
    check(prep["status"] == "ready", "Missing input: " + ", ".join(prep["missing"]))
    check(draft.get("status") == "draft", "Expected draft or needs_input")
    check(
        draft.get("transcript_sha256") == prep["transcript_sha256"],
        "Transcript changed; re-index and recheck evidence",
    )
    source = prep["source"]
    check(draft.get("source_id") == source["source_id"], "Episode source_id mismatch")

    rows = {p["paragraph"]: p for p in prep["paragraphs"]}
    total_p = len(rows)
    covered = coverage(draft, total_p)

    skipped = draft.get("skipped_segments") or []
    check(isinstance(skipped, list), "skipped_segments must be a list")
    for idx, seg in enumerate(skipped, 1):
        check(isinstance(seg, dict) and text(seg.get("reason")), f"skipped_segments[{idx}]: reason required")
        _check_int_pair(seg.get("range"), total_p, f"skipped_segments[{idx}].range")
        if seg.get("note") is not None:
            check(text(seg.get("note")), f"skipped_segments[{idx}]: invalid note")

    people = source["participants"]
    names = {p["name"] for p in people}
    aliases = {(p.get("transcript_label") or p["name"]): p["name"] for p in people}
    limits = cfg.get("limits", {})

    claims = draft.get("claims")
    check(isinstance(claims, list) and claims, "Supply shared claims")
    claim_ids: set[str] = set()
    for c in claims:
        check(
            isinstance(c, dict)
            and all(text(c.get(k)) for k in ("claim_id", "claim", "speaker", "paragraph", "excerpt", "condition")),
            "Incomplete claim",
        )
        cid, pid = c["claim_id"], c["paragraph"]
        check(cid not in claim_ids, f"Duplicate claim {cid}")
        claim_ids.add(cid)
        check(c.get("source_id") == source["source_id"], f"{cid}: wrong source_id")
        check(pid in rows and int(pid[1:]) in covered, f"{cid}: paragraph outside reviewed material")
        check(c["excerpt"] in rows[pid]["text"], f"{cid}: excerpt differs from {pid}")

        inferred = bool(c.get("speaker_inferred", False))
        if "speaker_inferred" in c:
            check(isinstance(c["speaker_inferred"], bool), f"{cid}: speaker_inferred must be boolean")
        row_label = rows[pid]["speaker"]
        if row_label in aliases:
            check(aliases[row_label] == c["speaker"], f"{cid}: speaker disagrees with {pid}")
        elif inferred and row_label is None:
            check(
                c["speaker"] in names or c["speaker"] in UNKNOWN_SPEAKERS,
                f"{cid}: speaker missing from participants",
            )
            warnings.append(f"{cid}: speaker '{c['speaker']}' is inferred from unlabeled transcript ({pid})")
        else:
            check(c["speaker"] in names, f"{cid}: speaker missing from participants")

        check(c.get("attribution") in ATTRIBUTIONS, f"{cid}: attribution needed")
        if c["attribution"] == "independently_checked":
            check(web_url(c.get("verification_url")), f"{cid}: provide independent verification URL")
        if c.get("asr_correction_note") is not None:
            check(text(c["asr_correction_note"]), f"{cid}: invalid asr_correction_note")

        q_warn = _quote_length_warning(cid, c["excerpt"], limits)
        if q_warn:
            warnings.append(q_warn)

    check("stories" not in draft, "v2.0 drafts use 'narrative_cards' (and/or 'question_cards') instead of 'stories'")
    q_cards = draft.get("question_cards") or []
    n_cards = draft.get("narrative_cards") or []
    check(isinstance(q_cards, list) and isinstance(n_cards, list), "Card collections must be lists")
    check(q_cards or n_cards, "Supply at least one question_card or narrative_card")

    used_claims: set[str] = set()

    # -- Validate Stage A: question_cards ------------------------------------
    q_locales: set[tuple[str, str]] = set()
    q_order_by_id: dict[str, int] = {}
    q_id_by_order: dict[int, str] = {}
    q_range_by_id: dict[str, tuple[int, int]] = {}
    q_anchors: dict[str, list[frozenset[str]]] = {}

    qa_ans_limit_zh = limits.get("qa_core_answer_max_chars_zh")

    for card in q_cards:
        check(
            isinstance(card, dict)
            and all(text(card.get(k)) for k in ("card_id", "question", "core_answer", "boundary_note")),
            "Missing question_card identity, question, core_answer, or boundary_note",
        )
        qid = card["card_id"]
        loc = card.get("locale")
        order = card.get("episode_order")
        check(isinstance(loc, str) and loc in LABELS and (qid, loc) not in q_locales, f"{qid}: duplicate or unknown locale")
        q_locales.add((qid, loc))
        check(type(card.get("revision")) is int and card["revision"] >= 1, f"{qid}: revision must be positive")
        check(type(order) is int and order >= 1, f"{qid}: invalid episode_order")
        check(
            q_order_by_id.setdefault(qid, order) == order and q_id_by_order.setdefault(order, qid) == qid,
            f"{qid}: conflicting episode_order",
        )

        lo, hi = _check_int_pair(card.get("paragraph_range"), total_p, f"{qid}.paragraph_range")
        check(all(n in covered for n in range(lo, hi + 1)), f"{qid}: paragraph_range outside reviewed material")
        check(
            q_range_by_id.setdefault(qid, (lo, hi)) == (lo, hi),
            f"{qid}: translated question_cards must share the same paragraph_range",
        )

        tags = card.get("topic_tags")
        check(isinstance(tags, list) and tags and all(map(text, tags)), f"{qid}: supply non-empty topic_tags")
        check(card.get("narrative_potential") in POTENTIALS, f"{qid}: narrative_potential must be high, medium, or low")

        points = card.get("discussion_points")
        check(isinstance(points, list) and points, f"{qid}: supply non-empty discussion_points")
        refs: list[frozenset[str]] = []
        for idx, pt in enumerate(points, 1):
            check(isinstance(pt, dict) and text(pt.get("point")), f"{qid}/point {idx}: point text required")
            ids = pt.get("claim_ids")
            check(
                isinstance(ids, list) and ids and all(text(x) and x in claim_ids for x in ids),
                f"{qid}/point {idx}: unknown or missing evidence",
            )
            refs.append(frozenset(ids))
            used_claims.update(ids)
        check(
            q_anchors.setdefault(qid, refs) == refs,
            f"{qid}: translated question_card points must reference the same claims",
        )

        kq = card.get("key_quote")
        check(
            isinstance(kq, dict) and all(text(kq.get(k)) for k in ("excerpt", "paragraph", "speaker")),
            f"{qid}: incomplete key_quote",
        )
        kpid = kq["paragraph"]
        check(kpid in rows and int(kpid[1:]) in covered, f"{qid}: key_quote paragraph outside reviewed material")
        check(kq["excerpt"] in rows[kpid]["text"], f"{qid}: key_quote excerpt differs from {kpid}")
        if kq.get("translation") is not None:
            check(text(kq["translation"]), f"{qid}: invalid key_quote translation")
        if loc == "zh" and isinstance(qa_ans_limit_zh, int) and qa_ans_limit_zh > 0:
            ans_len = sum(not ch.isspace() for ch in card["core_answer"])
            if ans_len > qa_ans_limit_zh:
                warnings.append(f"{qid} (zh): core_answer is {ans_len} chars (recommended <= {qa_ans_limit_zh})")

    # -- Validate Stage B: narrative_cards -----------------------------------
    series = draft.get("series")
    if series is not None:
        check(
            isinstance(series, dict)
            and all(text(series.get(k)) for k in ("series_id", "series_title"))
            and series.get("source_id") == source["source_id"],
            "Invalid series metadata",
        )

    n_locales: set[tuple[str, str]] = set()
    n_order_by_id: dict[str, int] = {}
    n_id_by_order: dict[int, str] = {}
    n_anchors: dict[str, list[frozenset[str]]] = {}
    n_src_q: dict[str, tuple[str, ...]] = {}

    zh_body_limit = limits.get("narrative_body_max_chars_zh")
    zh_prev_limit = limits.get("narrative_preview_max_chars_zh")
    en_word_limit = limits.get("narrative_body_max_words_en")
    known_q_ids = set(q_order_by_id.keys())

    for story in n_cards:
        check(
            isinstance(story, dict)
            and all(text(story.get(k)) for k in ("story_id", "core_question", "editorial_title")),
            "Missing narrative_card identity, core_question, or editorial_title",
        )
        sid = story["story_id"]
        loc = story.get("locale")
        order = story.get("series_order")
        check(isinstance(loc, str) and loc in LABELS and (sid, loc) not in n_locales, f"{sid}: duplicate or unknown locale")
        n_locales.add((sid, loc))
        check(type(story.get("revision")) is int and story["revision"] >= 1, f"{sid}: revision must be positive")
        check(
            type(order) is int and order >= 1 and (series is not None or order == 1),
            f"{sid}: invalid series order",
        )
        check(
            n_order_by_id.setdefault(sid, order) == order and n_id_by_order.setdefault(order, sid) == sid,
            "Conflicting series order",
        )

        if "source_question_ids" in story and story["source_question_ids"] is not None:
            sq = story["source_question_ids"]
            check(isinstance(sq, list) and all(map(text, sq)), f"{sid}: invalid source_question_ids")
            if known_q_ids:
                for qref in sq:
                    check(qref in known_q_ids, f"{sid}: unknown source_question_id '{qref}'")
            check(
                n_src_q.setdefault(sid, tuple(sq)) == tuple(sq),
                f"{sid}: translated narrative_cards must share source_question_ids",
            )
        if "topic_tags" in story and story["topic_tags"] is not None:
            check(
                isinstance(story["topic_tags"], list) and all(map(text, story["topic_tags"])),
                f"{sid}: invalid topic_tags",
            )

        parts = story.get("stages")
        check(isinstance(parts, list) and len(parts) == 5, f"{sid}: five stages required")
        refs: list[frozenset[str]] = []
        body_chars = 0
        body_words = 0
        preview_chars = 0
        for key, part in zip(STAGES, parts):
            check(
                isinstance(part, dict)
                and part.get("stage") == key
                and all(text(part.get(k)) for k in ("preview", "body")),
                f"{sid}: expected {key}",
            )
            ids = part.get("claim_ids")
            check(
                isinstance(ids, list) and ids and all(text(x) and x in claim_ids for x in ids),
                f"{sid}/{key}: unknown or missing evidence",
            )
            refs.append(frozenset(ids))
            used_claims.update(ids)
            body_chars += sum(not ch.isspace() for ch in part["body"])
            body_words += len(part["body"].split())
            preview_chars += sum(not ch.isspace() for ch in part["preview"])

        if loc == "zh" and isinstance(zh_body_limit, int) and zh_body_limit > 0:
            check(body_chars <= zh_body_limit, f"{sid}: Chinese body exceeds {zh_body_limit} characters ({body_chars})")
        if loc == "zh" and isinstance(zh_prev_limit, int) and zh_prev_limit > 0 and preview_chars > zh_prev_limit:
            warnings.append(f"{sid} (zh): preview is {preview_chars} chars (recommended <= {zh_prev_limit})")
        if loc == "en" and isinstance(en_word_limit, int) and en_word_limit > 0:
            check(body_words <= en_word_limit, f"{sid}: English body exceeds {en_word_limit} words ({body_words})")

        check(
            n_anchors.setdefault(sid, refs) == refs,
            f"{sid}: translated stages must reference the same claims",
        )

    if len(n_order_by_id) > 1:
        check(series is not None, "Multiple narrative stories require a series")

    check(used_claims == claim_ids, "Remove unreferenced claims from this delivery")
    return warnings


def _esc(value: Any) -> str:
    return html_lib.escape("" if value is None else str(value), quote=True)


def _safe_href(value: Any) -> str:
    return _esc(value) if web_url(value) else "#"


def _locale_rank(loc: str) -> int:
    return 0 if loc == "zh" else 1


# =============================================================================
# [UI 编辑窗口 · HTML 卡片结构]
# 配色、字体、圆角、五段色条请优先改 templates/card-theme.css；
# 页面头部/页脚/Logo 插槽请优先改 templates/card-shell.html；
# 仅当你需要调整单张卡片内部的 HTML 标签顺序时，再修改下面这个函数。
# =============================================================================
def _emphasize(value: str, tags: list[str]) -> str:
    """Emphasize an authored lead-in or the first literal topic, never a paraphrase."""
    # Do not treat timestamps or URL schemes as section labels.
    lead = re.match(r"([^。！？；.!?;：:\n]{2,24})(?:：|: )", value)
    if lead and not lead[1].isdigit():
        return f"<strong>{_esc(lead[1])}</strong>" + _esc(value[len(lead[1]):])
    words = sorted({t.strip() for t in tags if 2 <= len(t.strip()) <= 28}, key=len, reverse=True)
    if words:
        pattern = r"(?<![a-zA-Z0-9])(?:" + "|".join(map(re.escape, words)) + r")(?![a-zA-Z0-9])"
        match = re.search(pattern, value, re.I)
        if match:
            return (_esc(value[:match.start()]) + f"<strong>{_esc(match[0])}</strong>"
                    + _esc(value[match.end():]))
    return _esc(value)


def _keywords(tags: list[str], locale: str) -> str:
    if not tags:
        return ""
    label = "关键词" if locale == "zh" else "Keywords"
    terms = "".join(f"<li>{_esc(tag)}</li>" for tag in tags)
    return (f'<div class="fp-keywords"><span>{label}</span>'
            f'<ul aria-label="{label}">{terms}</ul></div>')


def _question_heading(value: str) -> str:
    """Give a follow-up question less visual weight without dropping source text."""
    first = re.match(r"^(.+?(?:？|[?](?=\s)))(.+[？?]\s*)$", value)
    if first and len(first[1].strip()) >= 4 and len(first[2].strip()) >= 4:
        return _esc(first[1]) + f'<span class="fp-followup">{_esc(first[2])}</span>'
    return _esc(value)


def _copy_button(locale: str) -> str:
    label = "复制" if locale == "zh" else "Copy"
    return ('<button class="fp-copy-btn" type="button" data-copy-card>'
            '<span aria-live="polite">' + label + '</span></button>')


def _detect_platform_badge(source: dict[str, Any]) -> str:
    url = str(source.get("source_url") or "").lower()
    plat = str(source.get("platform") or "").lower()
    if "bilibili.com" in url or "b23.tv" in url or "bilibili" in plat or "b站" in plat:
        return "▶ B站原视频"
    if "xiaoyuzhoufm.com" in url or "xiaoyuzhou" in plat or "小宇宙" in plat:
        return "▶ 小宇宙原节目"
    if video_id(source.get("source_url")) or "youtube" in plat:
        return "▶ 原视频"
    return "▶ 原节目"


def _resolve_platform_cover(source: dict[str, Any]) -> dict[str, Any] | None:
    """Resolve official platform cover URL (explicit cover_url/thumbnail_url > YouTube thumbnail)."""
    src_url = source.get("source_url")
    link_url = src_url if web_url(src_url) else None
    vid = video_id(src_url)
    explicit = source.get("cover_url") or source.get("thumbnail_url")
    if web_url(explicit):
        fb = ""
        min_w = 1
        if vid and "i.ytimg.com" in explicit and "maxresdefault" in explicit:
            fb = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            min_w = 121
        return {
            "primary_url": explicit,
            "fallback_url": fb,
            "min_width": min_w,
            "badge": _detect_platform_badge(source),
            "link_url": link_url,
        }
    if vid:
        return {
            "primary_url": f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg",
            "fallback_url": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
            "min_width": 121,
            "badge": "▶ 原视频",
            "link_url": link_url,
        }
    return None


def _render_typographic_cover(
    tag: str,
    date_label: str,
    headline: str,
    subtitle: str,
    foot_left: str,
    foot_right: str,
) -> str:
    return (
        '<div class="fp-typo-cover">'
        '<span class="fp-typo-bar" aria-hidden="true"></span>'
        '<div class="fp-typo-top">'
        f'<span class="fp-typo-tag">{_esc(tag)}</span>'
        f'<span>{_esc(date_label)}</span>'
        "</div>"
        '<div class="fp-typo-main">'
        f'<p class="fp-typo-channel">{_esc(headline)}</p>'
        f'<p class="fp-typo-sub">{_esc(subtitle)}</p>'
        "</div>"
        '<div class="fp-typo-foot">'
        f'<span>{_esc(foot_left)}</span>'
        f'<span>{_esc(foot_right)}</span>'
        "</div>"
        "</div>"
    )


def _render_header_cover(
    package: dict[str, Any],
    source: dict[str, Any],
    q_cards: list[dict[str, Any]],
    n_cards: list[dict[str, Any]],
    blocked: bool,
) -> str:
    raw_plat = str(source.get("platform") or "Follow Podcast").strip()
    tag = re.sub(r"^(?:YouTube|Bilibili|B站|小宇宙|Xiaoyuzhou)\s*[·|/\-]\s*", "", raw_plat, flags=re.IGNORECASE).strip() or raw_plat
    date_label = str(source.get("source_published_at") or "").strip()
    series = package.get("series") or {}
    headline = str(series.get("series_title") or source.get("original_title") or source.get("source_id") or "").strip()
    subtitle = " · ".join(p["name"] for p in (source.get("participants") or []) if p.get("name"))
    if blocked:
        foot_left = "待补材料 · Needs Input"
    else:
        uq = len({c["card_id"] for c in q_cards})
        un = len({s["story_id"] for s in n_cards})
        parts = []
        if uq:
            parts.append(f"{uq} 问题卡")
        if un:
            parts.append(f"{un} 故事卡")
        foot_left = " · ".join(parts) or "双语故事卡"

    cover = _resolve_platform_cover(source)
    if cover:
        typo_html = _render_typographic_cover(
            tag=tag,
            date_label=date_label,
            headline=headline,
            subtitle=subtitle,
            foot_left=foot_left,
            foot_right=f"{cover['badge']} · 离线封面",
        )
        fb_attr = f' data-fallback-src="{_safe_href(cover["fallback_url"])}"' if cover.get("fallback_url") else ""
        img_html = (
            f'<img class="fp-cover-img" src="{_safe_href(cover["primary_url"])}"{fb_attr} '
            f'data-min-width="{int(cover["min_width"])}" '
            f'alt="{_esc(source.get("original_title") or headline)}" '
            'loading="lazy" referrerpolicy="no-referrer" />'
            '<span class="fp-cover-scrim" aria-hidden="true"></span>'
            f'<span class="fp-play-badge" aria-hidden="true">{_esc(cover["badge"])}</span>'
        )
        href = _safe_href(cover["link_url"]) if cover.get("link_url") else "#"
        return (
            f'<a class="fp-cover-link" href="{href}" target="_blank" rel="noopener noreferrer" '
            f'title="{_esc(cover["badge"] + " · " + (source.get("original_title") or headline))}" '
            'data-loaded="false">'
            f"{img_html}{typo_html}</a>"
        )

    has_link = web_url(source.get("source_url"))
    typo_html = _render_typographic_cover(
        tag=tag,
        date_label=date_label,
        headline=headline,
        subtitle=subtitle,
        foot_left=foot_left,
        foot_right="🔗 原节目" if has_link else "📄 文稿精读",
    )
    if has_link:
        return (
            f'<a class="fp-cover-box" href="{_safe_href(source.get("source_url"))}" '
            'target="_blank" rel="noopener noreferrer" '
            f'aria-label="{_esc(tag + " · " + headline)}">{typo_html}</a>'
        )
    return f'<div class="fp-cover-box" role="img" aria-label="{_esc(tag + " · " + headline)}">{typo_html}</div>'


def render_cards_html(
    package: dict[str, Any],
    rows: dict[str, dict[str, Any]],
    meta_note: str,
    clock_note: str,
    cfg: dict[str, Any],
    user_dir: Path | None = None,
) -> str | None:
    shell = _read_template("card-shell.html", user_dir=user_dir)
    base_css = _read_template("card-theme.css", user_dir=user_dir)
    if shell is None or base_css is None:
        return None
    theme_name = cfg.get("output", {}).get("theme") or "auto"
    theme_css, theme_control = reading_ui(theme_name, user_dir=user_dir)
    css = base_css + theme_css

    source = package["sources"][0]
    q_cards = package.get("question_cards") or []
    n_cards = package.get("narrative_cards") or []
    claims = package.get("claims") or []
    by_id = {c["claim_id"]: c for c in claims}
    include_jump = bool(cfg.get("output", {}).get("include_jump_links", True))
    include_attr = bool(cfg.get("output", {}).get("include_attribution", True))
    attr_text = cfg.get("output", {}).get("attribution_text") or "Generated with Follow Podcast"
    brand_label = cfg.get("labels", {}).get("brand_label") or "Follow Podcast · Story Cards"

    title_raw = source.get("original_title") or source.get("source_id") or "Follow Podcast"
    people_line = "、".join(
        p["name"] + (f"（{p['role']}）" if p.get("role") else "")
        for p in source.get("participants", [])
    )
    ep_meta_parts = [
        source.get("platform"),
        people_line,
        source.get("source_published_at"),
        meta_note,
    ]
    ep_meta = " · ".join(filter(None, ep_meta_parts))

    sections: list[str] = []
    blocked = package.get("status") == "needs_input"

    if blocked:
        items = "".join(f"<li>{_esc(m)}</li>" for m in package.get("missing", []))
        sections.append(
            f'<section class="fp-empty"><h2>待补材料 · Needs Input</h2><ul>{items}</ul></section>'
        )
        toolbar_html = ""
    else:
        has_both_stages = bool(q_cards and n_cards)
        stage_group = ""
        if has_both_stages:
            stage_group = (
                '<div class="fp-btn-group" role="group" aria-label="Stage filter">'
                '<button class="fp-btn" type="button" data-stage-btn data-value="all" aria-pressed="true">全部 / All</button>'
                '<button class="fp-btn" type="button" data-stage-btn data-value="a" aria-pressed="false">阶段 A · 问题卡</button>'
                '<button class="fp-btn" type="button" data-stage-btn data-value="b" aria-pressed="false">阶段 B · 五段叙事卡</button>'
                "</div>"
            )
        all_locales = {c["locale"] for c in q_cards} | {s["locale"] for s in n_cards}
        locale_group = ""
        if len(all_locales) > 1:
            locale_group = (
                '<div class="fp-btn-group" role="group" aria-label="Language filter">'
                '<button class="fp-btn" type="button" data-locale-btn data-value="both" aria-pressed="true" aria-label="双语对照 / Bilingual">双语对照</button>'
                '<button class="fp-btn" type="button" data-locale-btn data-value="zh" aria-pressed="false">中文</button>'
                '<button class="fp-btn" type="button" data-locale-btn data-value="en" aria-pressed="false">EN</button>'
                "</div>"
            )
        toolbar_html = (
            '<nav class="fp-toolbar" aria-label="Card view controls">'
            f'<div class="fp-filters">{stage_group}{locale_group}</div>'
            f"{theme_control}"
            "</nav>"
        )

        # Stage A: Question Unit Cards (clean warm-paper editorial cards)
        if q_cards:
            grouped_q: dict[tuple[int, str], list[dict[str, Any]]] = {}
            for c in sorted(q_cards, key=lambda x: (x["episode_order"], _locale_rank(x["locale"]))):
                grouped_q.setdefault((c["episode_order"], c["card_id"]), []).append(c)
            pairs_html: list[str] = []
            for seq, group in enumerate(grouped_q.values(), 1):
                cards_html: list[str] = []
                for c in group:
                    loc = c["locale"]
                    lo, hi = c["paragraph_range"]
                    loc_label = f"P{lo}–P{hi}" + (f" · {c['time_range']}" if c.get("time_range") else "")
                    if include_jump and web_url(c.get("jump_url")):
                        loc_pill = (
                            f'<a class="fp-pill fp-pill--jump" href="{_safe_href(c["jump_url"])}" '
                            f'target="_blank" rel="noopener noreferrer">▶ {_esc(loc_label)}</a>'
                        )
                    else:
                        loc_pill = f'<span class="fp-pill fp-pill--jump">{_esc(loc_label)}</span>'
                    pot = c["narrative_potential"]
                    pot_txt = (
                        {"high": "高潜力", "medium": "中潜力", "low": "低潜力"}[pot]
                        if loc == "zh"
                        else f"potential: {pot}"
                    )
                    tags_html = "".join(f'<span class="fp-pill">{_esc(t)}</span>' for t in c["topic_tags"])
                    pts_html = "".join(
                        f'<li>{_esc(pt["point"])}'
                        f'<span class="fp-claim-tag">({_esc(", ".join(pt["claim_ids"]))})</span></li>'
                        for pt in c["discussion_points"]
                    )
                    kq = c["key_quote"]
                    kq_row = rows.get(kq["paragraph"], {})
                    kq_loc = kq["paragraph"] + (f" · {kq_row['time']}" if kq_row.get("time") else "")
                    if include_jump and web_url(kq_row.get("jump_url")):
                        kq_loc_html = (
                            f'<a href="{_safe_href(kq_row["jump_url"])}" '
                            f'target="_blank" rel="noopener noreferrer">{_esc(kq_loc)}</a>'
                        )
                    else:
                        kq_loc_html = _esc(kq_loc)
                    trans_html = (
                        f'<p class="fp-quote-trans">{_esc(kq["translation"])}</p>'
                        if kq.get("translation")
                        else ""
                    )
                    ans_lbl = "核心回应" if loc == "zh" else "Core Answer"
                    bnd_lbl = "结论边界" if loc == "zh" else "Boundary"
                    copy_lbl = "📋 复制" if loc == "zh" else "📋 Copy"
                    copy_lines = [
                        f"Q{c['episode_order']} · {c['question']}",
                        f"{ans_lbl}：{c['core_answer']}",
                        *[f"- {pt['point']}" for pt in c["discussion_points"]],
                        f"“{kq['excerpt']}” — {kq['speaker']} ({kq_loc})",
                        f"{bnd_lbl}：{c['boundary_note']}",
                        f"Source: {c.get('jump_url') or source.get('source_url') or ''}",
                    ]
                    cards_html.append(
                        f'<article class="fp-card" data-locale="{_esc(loc)}" lang="{_esc(loc)}" data-copy-text="{_esc(chr(10).join(copy_lines))}">'
                        f'<div class="fp-card-top">'
                        f'<span class="fp-pill fp-pill--mono">Q{c["episode_order"]} · {_esc(loc.upper())}</span>'
                        f'<span class="fp-pill fp-pill--{_esc(pot)}">{_esc(pot_txt)}</span>'
                        f'{loc_pill}{tags_html}'
                        f'<button class="fp-copy-btn" type="button" data-copy-card>{copy_lbl}</button>'
                        f"</div>"
                        f'<h3 class="fp-card-title">{_question_heading(c["question"])}</h3>'
                        f'<p class="fp-answer"><strong>{ans_lbl}：</strong>{_esc(c["core_answer"])}</p>'
                        f'<ul class="fp-points">{pts_html}</ul>'
                        f'<blockquote class="fp-quote">“{_esc(kq["excerpt"])}”{trans_html}'
                        f'<cite class="fp-quote-cite">— {_esc(kq["speaker"])} ({kq_loc_html})</cite></blockquote>'
                        f'<p class="fp-boundary"><strong>{bnd_lbl}：</strong>{_esc(c["boundary_note"])}</p>'
                        f"</article>"
                    )
                pairs_html.append(f'<div class="fp-pair" id="q-{seq}">{"".join(cards_html)}</div>')
            sections.append(
                '<section class="fp-section" data-stage-section="a">'
                f'<h2 class="fp-section-title"><span class="fp-section-badge">STAGE A</span>'
                f'讨论问题单元卡 / Question Unit Cards ({len(grouped_q)})</h2>'
                f'{"".join(pairs_html)}'
                "</section>"
            )

        # Stage B: 5-Stage Narrative Story Cards (directly expanded colored bars + bottom evidence drawer)
        if n_cards:
            series = package.get("series")
            grouped_n: dict[tuple[int, str], list[dict[str, Any]]] = {}
            for s in sorted(n_cards, key=lambda x: (x["series_order"], _locale_rank(x["locale"]))):
                grouped_n.setdefault((s["series_order"], s["story_id"]), []).append(s)
            pairs_html = []
            for seq, group in enumerate(grouped_n.values(), 1):
                cards_html = []
                for s in group:
                    loc = s["locale"]
                    provenance = []
                    if series:
                        provenance.append(_esc(series["series_title"]))
                    for qref in s.get("source_question_ids") or []:
                        provenance.append(f"← {_esc(qref)}")
                    source_notes = "<br>".join(provenance)
                    tags = s.get("topic_tags") or []
                    used_ids = list(dict.fromkeys(i for p in s["stages"] for i in p["claim_ids"]))
                    first_row = rows.get(by_id[used_ids[0]]["paragraph"], {}) if used_ids and used_ids[0] in by_id else {}
                    first_clock = first_row.get("time") or format_short_clock(first_row.get("start_sec"))
                    s_badge_txt = f"S{s['series_order']} · {first_clock}" if first_clock else f"S{s['series_order']} · r{s['revision']}"
                    if include_jump and web_url(first_row.get("jump_url")):
                        s_badge_html = (
                            f'<a class="fp-pill fp-pill--jump" href="{_safe_href(first_row["jump_url"])}" '
                            f'target="_blank" rel="noopener noreferrer">▶ {_esc(s_badge_txt)}</a>'
                        )
                    else:
                        s_badge_html = f'<span class="fp-pill fp-pill--jump">{_esc(s_badge_txt)}</span>'
                    tags_html = "".join(f'<span class="fp-pill">{_esc(t)}</span>' for t in tags)

                    prev_rows = "".join(
                        f'<p class="fp-preview-row"><strong>{_esc(lbl)}</strong> {_esc(part["preview"])}</p>'
                        for lbl, part in zip(LABELS[loc], s["stages"])
                    )
                    stage_rows = "".join(
                        f'<div class="fp-stage" data-stage="{_esc(part["stage"])}">'
                        f'<span class="fp-stage-label">{_esc(lbl)}</span>'
                        f'<span class="fp-claim-tag">{_esc(", ".join(part["claim_ids"]))}</span>'
                        f'<p class="fp-stage-body">{_esc(part["body"])}</p>'
                        f"</div>"
                        for lbl, part in zip(LABELS[loc], s["stages"])
                    )
                    trace_items = []
                    for cid in used_ids:
                        cl = by_id[cid]
                        r = rows.get(cl["paragraph"], {})
                        lbl_txt = cl["paragraph"] + (f" · {r['time']}" if r.get("time") else "")
                        if include_jump and web_url(r.get("jump_url")):
                            loc_html = (
                                f'<a href="{_safe_href(r["jump_url"])}" '
                                f'target="_blank" rel="noopener noreferrer">{_esc(lbl_txt)}</a>'
                            )
                        else:
                            loc_html = _esc(lbl_txt)
                        inf = "（推断）" if cl.get("speaker_inferred") else ""
                        trace_items.append(
                            f'<li><code>{_esc(cid)}</code> · {loc_html} · {_esc(cl["speaker"])}{inf} — “{_esc(cl["excerpt"])}”</li>'
                        )
                    src_summary = (
                        f"查看原文溯源（{len(used_ids)} 条主张）"
                        if loc == "zh"
                        else f"Trace evidence ({len(used_ids)} claims)"
                    )
                    copy_lbl = "📋 复制" if loc == "zh" else "📋 Copy"
                    copy_lines = [
                        s["editorial_title"],
                        s["core_question"],
                        "",
                        *[f"【{lbl}】{part['body']}" for lbl, part in zip(LABELS[loc], s["stages"])],
                        "",
                        f"Source: {source.get('original_title')} ({source.get('source_url') or source.get('platform')})",
                    ]
                    cards_html.append(
                        f'<article class="fp-card" data-locale="{_esc(loc)}" lang="{_esc(loc)}" data-copy-text="{_esc(chr(10).join(copy_lines))}">'
                        f'<div class="fp-card-top">{s_badge_html}{tags_html}'
                        f'<button class="fp-copy-btn" type="button" data-copy-card>{copy_lbl}</button></div>'
                        f'<h3 class="fp-card-title">{_esc(s["editorial_title"])}</h3>'
                        f'<p class="fp-core-q">{_esc(s["core_question"])}</p>'
                        f'<div class="fp-preview-box">{prev_rows}</div>'
                        f'<div class="fp-stages">{stage_rows}</div>'
                        f'<details class="fp-sources"><summary>{src_summary}</summary>'
                        f'<p style="margin:6px 0 4px;">{_esc(clock_note)}</p>'
                        f'<ul>{"".join(trace_items)}</ul>'
                        f'<div class="fp-provenance">{source_notes}</div></details>'
                        f"</article>"
                    )
                pairs_html.append(f'<div class="fp-pair" id="s-{seq}">{"".join(cards_html)}</div>')
            sections.append(
                '<section class="fp-section" data-stage-section="b">'
                f'<h2 class="fp-section-title"><span class="fp-section-badge">STAGE B</span>'
                f'五段叙事故事卡 / 5-Stage Narrative Cards ({len(grouped_n)})</h2>'
                f'{"".join(pairs_html)}'
                "</section>"
            )

    header_cover_html = _render_header_cover(package, source, q_cards, n_cards, blocked)
    footer_html = _esc(attr_text) if include_attr else ""
    replacements = {
        "{{PAGE_TITLE}}": _esc(f"{title_raw} · Story Cards"),
        "{{THEME_CSS}}": css,
        "{{BRAND_LABEL}}": _esc(brand_label),
        "{{EPISODE_TITLE}}": _esc(title_raw),
        "{{EPISODE_URL}}": _safe_href(source.get("source_url")),
        "{{EPISODE_META}}": _esc(ep_meta),
        "{{HEADER_COVER}}": header_cover_html,
        "{{TOOLBAR}}": toolbar_html,
        "{{CONTENT}}": "\n".join(sections),
        "{{FOOTER}}": footer_html,
    }
    pattern = re.compile("|".join(re.escape(k) for k in replacements))
    return pattern.sub(lambda m: replacements[m.group(0)], shell)


def _format_locator(row: dict[str, Any], include_jump: bool) -> str:
    pid = row["paragraph"]
    clock = row.get("time") or format_short_clock(row.get("start_sec"))
    label = f"{pid} · {clock}" if clock else pid
    if include_jump and row.get("jump_url"):
        return f"[{label}]({row['jump_url']})"
    return label


def build(
    prep: dict[str, Any],
    draft: dict[str, Any] | None,
    run_id: str,
    cfg: dict[str, Any],
    user_dir: Path | None = None,
) -> dict[str, Any]:
    if draft is None:
        check(prep["status"] == "needs_input", "Supply an Agent-authored draft JSON")
        draft = {"status": "needs_input", "missing": prep["missing"]}

    warnings = validate(prep, draft, cfg)
    source = prep["source"]
    now = stamp()
    blocked = draft["status"] == "needs_input"
    missing = list(dict.fromkeys(prep["missing"] + draft.get("missing", [])))
    rows = {p["paragraph"]: p for p in prep["paragraphs"]}
    include_jump = bool(cfg.get("output", {}).get("include_jump_links", True))
    include_attr = bool(cfg.get("output", {}).get("include_attribution", True))
    attr_text = cfg.get("output", {}).get("attribution_text") or "Generated with Follow Podcast"
    curated_tag = cfg.get("labels", {}).get("curated_tag")
    en_word_limit = cfg.get("limits", {}).get("narrative_body_max_words_en")

    claims = []
    for item in draft.get("claims", []):
        row = rows[item["paragraph"]]
        claims.append(
            dict(
                item,
                speaker_inferred=bool(item.get("speaker_inferred", False)),
                time=row.get("time"),
                start_sec=row.get("start_sec"),
                jump_url=row.get("jump_url") if include_jump else None,
            )
        )

    series = draft.get("series")
    skipped = draft.get("skipped_segments") or []

    question_cards = []
    for card in draft.get("question_cards", []):
        lo, hi = card["paragraph_range"]
        lo_row = rows[f"P{lo}"]
        hi_row = rows[f"P{hi}"]
        start_label = format_short_clock(lo_row.get("start_sec")) or lo_row.get("time")
        end_label = format_short_clock(hi_row.get("end_sec") or hi_row.get("start_sec")) or hi_row.get("time")
        time_range = f"{start_label}–{end_label}" if start_label and end_label and start_label != end_label else start_label
        question_cards.append(
            dict(
                card,
                schema_version=VERSION,
                card_type="question_unit",
                source_id=source["source_id"],
                status="draft",
                time_range=time_range,
                jump_url=lo_row.get("jump_url") if include_jump else None,
                reviewer=None,
                reviewed_at=None,
                updated_at=now,
            )
        )

    narrative_cards = []
    for story in draft.get("narrative_cards", []):
        narrative_cards.append(
            dict(
                story,
                schema_version=VERSION,
                card_type="narrative_story",
                source_id=source["source_id"],
                status="draft",
                series_id=series["series_id"] if series else None,
                curated_tag=None,
                reviewer=None,
                reviewed_at=None,
                updated_at=now,
                audio_url=None,
            )
        )

    if blocked:
        stage_mode = "needs_input"
    elif question_cards and narrative_cards:
        stage_mode = "full"
    elif question_cards:
        stage_mode = "stage_a_only"
    else:
        stage_mode = "stage_b_only"

    package = {
        "schema_version": VERSION,
        "status": draft["status"],
        "stage_mode": stage_mode,
        "sources": [source],
        "chapters": prep.get("chapters", []),
        "skipped_segments": skipped,
        "series": series,
        "claims": claims,
        "question_cards": question_cards,
        "narrative_cards": narrative_cards,
        "missing": missing,
        "warnings": warnings,
        "transcript_sha256": prep["transcript_sha256"],
    }

    ranges = draft.get("reviewed_ranges", [])
    partial = not blocked and (
        len(coverage(draft, len(rows))) < len(rows) or source["material_scope"] == "excerpt"
    )
    run: dict[str, Any] = {
        "schema_version": VERSION,
        "run_id": run_id,
        "timestamp": now,
        "status": draft["status"],
        "stage_mode": stage_mode,
        "transcript_sha256": prep["transcript_sha256"],
        "vtt_cleaned": prep.get("vtt_cleaned", False),
        "paragraph_count": len(rows),
        "reviewed_ranges": ranges,
        "skipped_segments": skipped,
        "partial": partial if not blocked else None,
        "counts": {
            "claims": len(claims),
            "question_cards": len(question_cards),
            "unique_questions": len({c["card_id"] for c in question_cards}),
            "narrative_cards": len(narrative_cards),
            "unique_stories": len({s["story_id"] for s in narrative_cards}),
        },
        "limits": cfg.get("limits"),
        "model": draft.get("model"),
        "model_version": draft.get("model_version"),
        "tokens": draft.get("tokens"),
        "warnings": warnings,
        "errors": missing,
        "validation": "needs_input" if blocked else "passed",
    }

    units_md: list[str] = []
    stories_md: list[str] = []
    reviews: list[str] = ["# 编辑审稿单 / Editorial Review Checklist"]

    if blocked:
        blocked_lines = ["# 待补材料 · Needs input"] + [f"- {reason}" for reason in missing]
        units_md = list(blocked_lines)
        stories_md = list(blocked_lines)
        reviews.extend(f"- [ ] {reason}" for reason in missing)
    else:
        clock = source.get("clock_note") or (
            "工作转写稿时间，尚未与原音视频逐句对齐 / transcript clock, alignment unverified"
        )
        if not any(p.get("time") for p in rows.values()):
            clock = "按实有段落定位 / transcript paragraphs only"
        scope = ", ".join(f"P{lo}–P{hi}" for lo, hi in ranges)
        note = (
            "覆盖部分材料 / Partial coverage" if partial else "本次核对范围 / Reviewed range"
        ) + f" · {scope}"
        run["clock_note"] = clock

        people_line = "、".join(
            p["name"] + (f"（{p['role']}）" if p.get("role") else "")
            for p in source["participants"]
        )
        source_meta = " · ".join(
            filter(None, [source["platform"], people_line, source.get("source_published_at")])
        )

        reviews.extend([note, clock])
        if source.get("has_speaker_labels") is False:
            reviews.append("- [ ] 原始字幕不含说话人标签，需人工逐条确认说话人归属 / Source has no speaker diarization")
        if not source.get("source_published_at"):
            reviews.append("- [ ] 发布日期未知 / Publish date unknown")
        for person in source["participants"]:
            if not person.get("role"):
                reviews.append(f"- [ ] 待核对角色 / Role unknown · {person['name']}")
        if skipped:
            reviews.append("## 已跳过片段 / Skipped Segments")
            for seg in skipped:
                lo, hi = seg["range"]
                extra = f" — {seg['note']}" if seg.get("note") else ""
                reviews.append(f"- [ ] P{lo}–P{hi} · `{seg['reason']}`{extra}")
        if warnings:
            reviews.append("## 自动提示 / Non-blocking Warnings")
            for w in warnings:
                reviews.append(f"- [ ] {w}")

        by_id = {c["claim_id"]: c for c in claims}

        # =====================================================================
        # [UI 编辑窗口 · Markdown 排版]
        # 若你想修改 units.md / stories.md 的标题、标签、引号或分段格式，修改下方两段。
        # =====================================================================
        # -- Render Stage A: units.md ----------------------------------------
        if question_cards:
            units_md.append(f"# {source['original_title']} · 讨论问题单元卡 / Question Cards")
            units_md.append(f"{source_meta}  \n{note}")
            reviews.append("## 阶段 A：讨论问题单元卡 / Stage A Question Cards")
            for c in sorted(question_cards, key=lambda x: (x["episode_order"], x["locale"])):
                loc = c["locale"]
                lo, hi = c["paragraph_range"]
                tags = " · ".join(f"`{t}`" for t in c["topic_tags"])
                loc_tag = f"P{lo}–P{hi}" + (f" · {c['time_range']}" if c.get("time_range") else "")
                if c.get("jump_url"):
                    loc_display = f"[{loc_tag}]({c['jump_url']})"
                else:
                    loc_display = loc_tag
                units_md.append(f"## Q{c['episode_order']} · {c['question']}")
                units_md.append(
                    f"草稿 / Draft · `{c['card_id']}` · `{loc}` · 叙事潜力 `{c['narrative_potential']}` · {tags} · {loc_display}"
                )
                units_md.append(f"**核心回应 / Core Answer：** {c['core_answer']}")
                pt_lines = [
                    f"- {pt['point']} ({', '.join(pt['claim_ids'])})"
                    for pt in c["discussion_points"]
                ]
                units_md.append("\n".join(pt_lines))
                kq = c["key_quote"]
                kq_loc = _format_locator(rows[kq["paragraph"]], include_jump)
                quote_block = f"> “{kq['excerpt']}” — {kq['speaker']} ({kq_loc})"
                if kq.get("translation"):
                    quote_block += f"\n>\n> {kq['translation']}"
                units_md.append(quote_block)
                units_md.append(f"**结论边界 / Boundary：** {c['boundary_note']}")
                units_md.append(
                    f"Source: [{source['original_title']}]({source['source_url']})"
                    if source.get("source_url")
                    else f"Source: {source['original_title']} ({source['platform']})"
                )

                reviews.append(f"### Q{c['episode_order']} · {c['question']} · {loc}")
                for idx, pt in enumerate(c["discussion_points"], 1):
                    reviews.append(f"- 要点 {idx} → {', '.join(pt['claim_ids'])}")

            if include_attr:
                units_md.append(f"---\n*{attr_text}*")

        # -- Render Stage B: stories.md --------------------------------------
        if narrative_cards:
            reviews.append("## 阶段 B：五段叙事故事卡 / Stage B Narrative Cards")
            for s in sorted(narrative_cards, key=lambda x: (x["series_order"], x["locale"])):
                loc = s["locale"]
                stories_md.extend(
                    [
                        f"# {s['editorial_title']}",
                        f"草稿 / Draft · `{s['story_id']}` · `{loc}` · r{s['revision']}",
                        s["core_question"],
                    ]
                )
                if series:
                    stories_md.append(f"{series['series_title']} · #{s['series_order']}")
                if s.get("source_question_ids"):
                    refs_str = ", ".join(f"`{q}`" for q in s["source_question_ids"])
                    stories_md.append(f"关联问题单元 / Source questions: {refs_str}")
                stories_md.append("## 列表故事线 / Preview")
                stories_md.extend(
                    f"**{label}** {part['preview']}"
                    for label, part in zip(LABELS[loc], s["stages"])
                )
                stories_md.append("## 详情 / Story")
                stories_md.extend(
                    f"**{label}** {part['body']}"
                    for label, part in zip(LABELS[loc], s["stages"])
                )
                stories_md.extend(
                    [
                        "## Source",
                        (
                            f"[{source['original_title']}]({source['source_url']})"
                            if source.get("source_url")
                            else f"{source['original_title']} ({source['platform']})"
                        ),
                        source_meta,
                        note,
                        clock,
                    ]
                )
                used_in_story = list(
                    dict.fromkeys(i for part in s["stages"] for i in part["claim_ids"])
                )
                for cid in used_in_story:
                    c = by_id[cid]
                    locator = _format_locator(rows[c["paragraph"]], include_jump)
                    spk = c["speaker"] + ("（推断）" if c.get("speaker_inferred") else "")
                    stories_md.append(f"- {locator} · {spk} · {cid}")

                reviews.append(f"### {s['editorial_title']} · {loc}")
                if loc == "en" and en_word_limit is None:
                    reviews.append("English word limit is not configured.")
                for label, part in zip(LABELS[loc], s["stages"]):
                    reviews.append(f"- {label} → {', '.join(part['claim_ids'])}")

            if include_attr:
                stories_md.append(f"---\n*{attr_text}*")

        # -- Full claim traceability section in review.md --------------------
        reviews.append("## 共享主张核查表 / Shared Claims Trace")
        for c in claims:
            locator = _format_locator(rows[c["paragraph"]], include_jump)
            inferred_tag = " · **speaker_inferred**" if c.get("speaker_inferred") else ""
            block = (
                f"- [ ] `{c['claim_id']}` · `{c['attribution']}` · {c['speaker']}{inferred_tag} · {locator}\n"
                f"  > {c['excerpt']}\n\n"
                f"  判断：{c['claim']}\n\n"
                f"  条件或缺证：{c['condition']}"
            )
            if c.get("asr_correction_note"):
                block += f"\n\n  ASR 校对备注：{c['asr_correction_note']}"
            if c.get("verification_url"):
                block += f"\n\n  验证来源：{c['verification_url']}"
            reviews.append(block)

        if curated_tag:
            reviews.append(
                f"注：只有编辑明确选中的卡片，发布时才加精选标签 `{curated_tag}`。"
            )
        reviews.extend(
            [
                "## 人工签核记录 / Human Sign-off",
                "| 语言 / Locale | 结果（通过 / 退回） | 审核人 | 日期 | 备注 |\n|---|---|---|---|---|\n| zh | | | | |\n| en | | | | |",
            ]
        )

    outputs: dict[str, Any] = {
        "package.json": package,
        "run.json": run,
        "review.md": "\n\n".join(reviews) + "\n",
    }
    if units_md:
        outputs["units.md"] = "\n\n".join(units_md) + "\n"
    if stories_md:
        outputs["stories.md"] = "\n\n".join(stories_md) + "\n"
    if cfg.get("output", {}).get("render_html", True):
        meta_note = "" if blocked else note
        clock_val = "" if blocked else clock
        html_doc = render_cards_html(package, rows, meta_note, clock_val, cfg, user_dir=user_dir)
        if html_doc is not None:
            outputs["cards.html"] = html_doc
    return outputs


def build_chat_preview(run_dir: Path, max_units: int = 5) -> str:
    """Build a chat-ready Markdown deliverable putting story cards first (not review.md)."""
    pkg_path = run_dir / "package.json"
    run_path = run_dir / "run.json"
    check(pkg_path.exists() and run_path.exists(), f"Missing package.json or run.json in {run_dir}")
    pkg = load_json(pkg_path)
    run = load_json(run_path)

    if pkg.get("status") == "needs_input":
        lines = ["# 待补材料 · Needs Input"] + [f"- {m}" for m in pkg.get("missing", [])]
        return "\n".join(lines) + "\n"

    parts: list[str] = []
    stories_path = run_dir / "stories.md"
    units_path = run_dir / "units.md"

    if pkg.get("narrative_cards") and stories_path.exists():
        parts.append("## 阶段 B · 五段叙事故事卡 / Narrative Story Cards\n\n" + stories_path.read_text(encoding="utf-8").strip())

    q_cards = pkg.get("question_cards") or []
    if q_cards and units_path.exists():
        unique_orders = sorted({c["episode_order"] for c in q_cards})
        if len(unique_orders) <= max_units:
            parts.append("## 阶段 A · 讨论问题单元卡 / Question Unit Cards\n\n" + units_path.read_text(encoding="utf-8").strip())
        else:
            raw_units = units_path.read_text(encoding="utf-8")
            cutoff_order = unique_orders[max_units]
            marker = f"\n## Q{cutoff_order} · "
            idx = raw_units.find(marker)
            shown = raw_units[:idx].strip() if idx != -1 else raw_units.strip()
            rest_orders = unique_orders[max_units:]
            rest_rows = []
            for order in rest_orders:
                zh = next((c for c in q_cards if c["episode_order"] == order and c["locale"] == "zh"), None)
                en = next((c for c in q_cards if c["episode_order"] == order and c["locale"] == "en"), None)
                title = (zh or en)["question"]
                pot = (zh or en)["narrative_potential"]
                rest_rows.append(f"| Q{order} | {title} | `{pot}` |")
            rest_block = (
                f"\n\n### 其余 {len(rest_orders)} 组问题单元（完整双语正文见 `units.md` 与 `cards.html`）\n\n"
                "| 序号 | 讨论问题 | 叙事潜力 |\n|---|---|---|\n"
                + "\n".join(rest_rows)
            )
            parts.append("## 阶段 A · 讨论问题单元卡（前 " + str(max_units) + " 组完整预览）\n\n" + shown + rest_block)

    file_lines = ["## 交付文件 / Deliverables"]
    for fname, desc in (
        ("cards.html", "浏览器可视化双语故事卡（推荐直接打开）"),
        ("stories.md", "阶段 B 五段叙事双语卡（Markdown）"),
        ("units.md", "阶段 A 问题单元双语卡（Markdown）"),
        ("review.md", "完整人工审稿单与原文主张核查表"),
        ("package.json", "结构化双语卡片与主张双向引用数据"),
        ("run.json", "校验结果、指纹与覆盖范围"),
    ):
        fpath = run_dir / fname
        if fpath.exists():
            file_lines.append(f"- `{fname}` — {desc}：`{fpath.resolve()}`")
    parts.append("\n".join(file_lines))

    claims = pkg.get("claims") or []
    inferred_cnt = sum(1 for c in claims if c.get("speaker_inferred"))
    inf_cnt = sum(1 for c in claims if c.get("attribution") == "editor_inference")
    ranges = ", ".join(f"P{lo}–P{hi}" for lo, hi in run.get("reviewed_ranges", []))
    skipped_cnt = len(run.get("skipped_segments") or [])
    non_inferred_warns = [w for w in (run.get("warnings") or []) if "inferred" not in w]
    review_lines = [
        "## 人工审稿摘要 / Review Summary",
        f"- 核对范围：{ranges}（{'部分覆盖' if run.get('partial') else '全集覆盖'}）；跳过片段：{skipped_cnt} 处；主张总数：{len(claims)} 条（含推断说话人 {inferred_cnt} 条、编辑推断 {inf_cnt} 条）。",
        f"- 结构校验：`{run.get('validation')}`；其他自动提示：{len(non_inferred_warns)} 条。",
        "- 发布前请按 `review.md` 与 `docs/human-review.md` 逐语言核对语义、说话人与限定语。",
    ]
    parts.append("\n".join(review_lines))
    return "\n\n---\n\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)

    for command in ("prepare", "render"):
        p = sub.add_parser(command)
        p.add_argument("--source", required=True, help="Path to source.json")
        p.add_argument("--transcript", help="Path to TXT, Markdown, SRT, or WebVTT transcript")
        p.add_argument("--chapters", help="Optional path to chapters.json")
        p.add_argument("--config", help="Optional override config.json")
        p.add_argument("--merge-vtt", choices=("auto", "always", "never"), help="WebVTT cue merging mode")
        if command == "render":
            p.add_argument("--draft", help="Path to Agent-authored draft.json")
            p.add_argument("--out", required=True, help="New output revision directory")
            p.add_argument("--theme", help="HTML theme: auto (default song-metal), song-*, tibet-*, editorial-*, or legacy CSS preset. See templates.")
            p.add_argument("--no-html", action="store_true", help="Skip generating cards.html preview")
            p.add_argument("--user-dir", help="Override ~/.follow-podcast directory for config/templates")

    p_prompts = sub.add_parser("prompts", help="Show resolved prompt paths (user overrides > defaults)")
    p_prompts.add_argument("--user-dir", help="Override ~/.follow-podcast directory")

    p_templates = sub.add_parser("templates", help="Show resolved UI template paths (user overrides > defaults)")
    p_templates.add_argument("--user-dir", help="Override ~/.follow-podcast directory")

    p_cfg = sub.add_parser("config", help="Print effective merged configuration JSON")
    p_cfg.add_argument("--config", help="Optional override config.json")
    p_cfg.add_argument("--user-dir", help="Override ~/.follow-podcast directory")

    p_prev = sub.add_parser("preview", help="Print chat-ready story cards (cards first, compact review summary last)")
    p_prev.add_argument("--dir", required=True, help="Output directory created by render")
    p_prev.add_argument("--max-units", type=int, default=5, help="Max Stage A question units to print in full")

    args = parser.parse_args(argv)
    try:
        if args.mode == "preview":
            print(build_chat_preview(Path(args.dir), max_units=max(1, args.max_units)), end="")
            return 0
        if args.mode == "prompts":
            udir = Path(args.user_dir).expanduser() if args.user_dir else None
            print(json.dumps({"prompts": resolve_prompts(udir)}, ensure_ascii=False, indent=2))
            return 0
        if args.mode == "templates":
            udir = Path(args.user_dir).expanduser() if args.user_dir else None
            print(
                json.dumps(
                    {"templates": resolve_templates(udir), "themes": resolve_themes(udir)},
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0
        if args.mode == "config":
            udir = Path(args.user_dir).expanduser() if args.user_dir else None
            print(json.dumps(load_config(args.config, user_dir=udir), ensure_ascii=False, indent=2))
            return 0

        udir = Path(args.user_dir).expanduser() if getattr(args, "user_dir", None) else None
        cfg = load_config(args.config, user_dir=udir)
        if getattr(args, "no_html", False):
            cfg.setdefault("output", {})["render_html"] = False
        if getattr(args, "theme", None):
            cfg.setdefault("output", {})["theme"] = args.theme
        merge_mode = args.merge_vtt or cfg.get("youtube", {}).get("merge_vtt", "auto")
        chapters = load_json(args.chapters) if args.chapters else None
        prep = prepare(load_json(args.source), args.transcript, chapters=chapters, merge_vtt=merge_mode)
        if args.mode == "prepare":
            print(json.dumps(prep, ensure_ascii=False, indent=2))
            return 0

        out = Path(args.out)
        check(not out.exists(), "Choose a new revision directory; the target already exists")
        draft = load_json(args.draft) if args.draft else None
        files = build(prep, draft, out.name, cfg, user_dir=udir)
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            stage = Path(tmp) / "batch"
            stage.mkdir()
            for name, value in files.items():
                body = (
                    value
                    if isinstance(value, str)
                    else json.dumps(value, ensure_ascii=False, indent=2) + "\n"
                )
                (stage / name).write_text(body, encoding="utf-8")
            stage.rename(out)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
