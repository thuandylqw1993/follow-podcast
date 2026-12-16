"""Offline three-set Five-Element palette, dark-mode contrast, and compatibility checks."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "podcast.py"
SAMPLE = ROOT / "examples" / "trade-demo"
MANIFEST = ROOT / "templates" / "reading-themes.json"
DOC = json.loads(MANIFEST.read_text(encoding="utf-8"))
THEMES = DOC["themes"]
SETS = DOC["sets"]


def luminance(color):
    def linear(channel):
        c = int(channel, 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return sum(f * linear(color[i : i + 2]) for i, f in zip((1, 3, 5), (0.2126, 0.7152, 0.0722)))


def contrast(c1, c2):
    lo, hi = sorted((luminance(c1), luminance(c2)))
    return (hi + 0.05) / (lo + 0.05)


class ReadingThemeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.user = self.root / "preferences"
        self.user.mkdir()

    def render(self, key=None):
        target = self.root / (key or "default")
        args = [
            sys.executable,
            SCRIPT,
            "render",
            "--source",
            SAMPLE / "source.json",
            "--transcript",
            SAMPLE / "transcript.md",
            "--draft",
            SAMPLE / "draft-full.json",
            "--user-dir",
            self.user,
            "--out",
            target,
        ]
        if key:
            args += ["--theme", key]
        subprocess.run(args, check=True, capture_output=True)
        return (target / "cards.html").read_text(encoding="utf-8")

    def test_three_sets_and_light_dark_contrast(self):
        self.assertEqual(list(SETS), ["song", "tibet", "editorial"])
        expected_keys = [
            f"{s}-{e}"
            for s in ("song", "tibet", "editorial")
            for e in ("metal", "wood", "water", "fire", "earth")
        ]
        self.assertEqual(list(THEMES), expected_keys)
        self.assertEqual(DOC["default"], "song-metal")
        light_card = DOC["surfaces"]["light"]["card"]
        light_ink = DOC["surfaces"]["light"]["accent_ink"]
        dark_card = DOC["surfaces"]["dark"]["card"]
        dark_ink = DOC["surfaces"]["dark"]["accent_ink"]
        for key, theme in THEMES.items():
            self.assertGreaterEqual(contrast(light_card, theme["light"]), 4.5, (key, "light vs card"))
            self.assertGreaterEqual(contrast(light_ink, theme["light"]), 4.5, (key, "light vs ink"))
            self.assertGreaterEqual(contrast(dark_ink, theme["dark_fill"]), 4.5, (key, "dark_fill vs ink"))
            self.assertGreaterEqual(contrast(dark_card, theme["dark_fill"]), 2.5, (key, "dark_fill vs dark card"))
            self.assertGreaterEqual(contrast(dark_card, theme["dark_text"]), 4.5, (key, "dark_text vs dark card"))

    def test_default_song_metal_inline_controls_and_symmetric_theme_button(self):
        page = self.render()
        self.assertIn('data-initial="song-metal" data-auto="true"', page)
        self.assertIn('<select class="fp-set-select" data-set-select', page)
        self.assertEqual(page.count('<option value="'), 3)
        self.assertEqual(page.count('class="fp-dot"'), 5)
        self.assertIn('data-element="metal"', page)
        self.assertIn('data-theme-toggle aria-pressed="false" aria-label="切换至深色主题" title="切换至深色主题">🌙 深色</button>', page)
        self.assertIn('themeBtn.textContent = dark ? "☀️ 浅色" : "🌙 深色"', page)
        self.assertNotIn("<dialog", page)
        self.assertNotIn("<script src=", page)
        for key, theme in THEMES.items():
            self.assertIn(f'html:root[data-reading="{key}"]', page)
            self.assertIn(f'html:root[data-theme="dark"][data-reading="{key}"]', page)
            self.assertIn(theme["light"], page)
            self.assertIn(theme["dark_fill"], page)
            self.assertIn(theme["dark_text"], page)

    def test_each_preset_keeps_both_stages_and_provenance(self):
        reference = self.render().split("<!-- [插槽 C]")[1]
        for key, theme in THEMES.items():
            with self.subTest(key=key):
                page = self.render(key)
                self.assertIn(f'data-initial="{key}" data-auto="false"', page)
                self.assertIn(f'html:root:not([data-reading]),html:root[data-reading="{key}"]', page)
                self.assertIn(f'html:root[data-theme="dark"]:not([data-reading]),html:root[data-theme="dark"][data-reading="{key}"]', page)
                self.assertEqual(reference, page.split("<!-- [插槽 C]")[1])

    def test_legacy_aliases_and_existing_preference_override(self):
        # Legacy nature-* alias resolves cleanly to song-*
        page_alias = self.render("nature-wood")
        self.assertIn('data-initial="song-wood" data-auto="false"', page_alias)

        cfg = self.user / "config.json"
        original = '{"output":{"theme":"warm-editorial"}}'
        cfg.write_text(original, encoding="utf-8")
        legacy_page = self.render()
        self.assertNotIn("data-set-select", legacy_page)
        self.assertIn("🌙 深色", legacy_page)
        self.assertIn('data-initial="tibet-fire"', self.render("tibet-fire"))
        self.assertEqual(cfg.read_text(encoding="utf-8"), original)

    def test_bundled_html_matches_manifest(self):
        subprocess.run(
            [sys.executable, ROOT / "scripts" / "refresh_themes.py", "--check"],
            check=True,
            capture_output=True,
        )
