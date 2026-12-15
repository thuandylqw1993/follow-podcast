"""Offline palette, export and backwards-compatibility checks."""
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
THEMES = json.loads(MANIFEST.read_text(encoding="utf-8"))["themes"]


def luminance(color):
    def linear(channel):
        c = int(channel, 16) / 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return sum(f * linear(color[i:i+2]) for i, f in zip((1, 3, 5), (.2126, .7152, .0722)))


class ReadingThemeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.user = self.root / "preferences"
        self.user.mkdir()

    def render(self, key=None):
        target = self.root / (key or "default")
        args = [sys.executable, SCRIPT, "render", "--source", SAMPLE / "source.json",
                "--transcript", SAMPLE / "transcript.md", "--draft", SAMPLE / "draft-full.json",
                "--user-dir", self.user, "--out", target]
        if key:
            args += ["--theme", key]
        subprocess.run(args, check=True, capture_output=True)
        return (target / "cards.html").read_text(encoding="utf-8")

    def test_pairs_and_contrast(self):
        self.assertEqual(list(THEMES), [f"{family}-{element}"
                         for element in ("metal", "wood", "water", "fire", "earth")
                         for family in ("nature", "tibet")])
        for key, theme in THEMES.items():
            self.assertEqual(len(theme["swatches"]), 4)
            for role in ["ink", "accent"]:
                lo, hi = sorted((luminance(theme["paper"]), luminance(theme[role])))
                self.assertGreaterEqual((hi+.05)/(lo+.05), 4.5, (key, role))

    def test_automatic_palette_and_inline_options(self):
        page = self.render()
        self.assertIn('data-initial="nature-water" data-auto="true"', page)
        self.assertEqual(page.count('data-palette="'), 10)
        self.assertNotIn("<script src=", page)
        for key, theme in THEMES.items():
            self.assertIn(f'data-palette="{key}"', page)
            for color in theme["swatches"].values():
                self.assertIn("background:" + color, page)

    def test_each_preset_keeps_both_stages_and_provenance(self):
        reference = self.render().split("<!-- [插槽 C]")[1]
        for key, theme in THEMES.items():
            with self.subTest(key=key):
                page = self.render(key)
                self.assertIn(f'data-initial="{key}" data-auto="false"', page)
                self.assertIn(f'html:root:not([data-reading]),html:root[data-reading="{key}"]'
                              f'{{--paper:{theme["paper"]};--ink:{theme["ink"]};--tone:{theme["accent"]};}}', page)
                self.assertEqual(reference, page.split("<!-- [插槽 C]")[1])

    def test_existing_preference_and_one_off_override(self):
        cfg = self.user / "config.json"
        original = '{"output":{"theme":"warm-editorial"}}'
        cfg.write_text(original, encoding="utf-8")
        self.assertNotIn('data-palette="', self.render())
        self.assertIn('data-initial="tibet-fire"', self.render("tibet-fire"))
        self.assertEqual(cfg.read_text(encoding="utf-8"), original)

    def test_bundled_html_matches_manifest(self):
        subprocess.run([sys.executable, ROOT / "scripts" / "refresh_themes.py", "--check"],
                       check=True, capture_output=True)
