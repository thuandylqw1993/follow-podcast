"""Offline regression checks for minimal warm-paper layout, 5-stage expansion, and escaping."""
import html
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("podcast", ROOT / "scripts/podcast.py")
podcast = importlib.util.module_from_spec(spec)
spec.loader.exec_module(podcast)
refresh_spec = importlib.util.spec_from_file_location("refresh_themes", ROOT / "scripts/refresh_themes.py")
views = importlib.util.module_from_spec(refresh_spec)
with patch.dict("sys.modules", {"podcast": podcast}):
    refresh_spec.loader.exec_module(views)


class ReadingLayout(unittest.TestCase):
    def test_short_lead_and_one_keyword_only(self):
        for body, tags, expected in [
            ("成本：上涨 15%", ["上涨"], "成本"),
            ("An AI agent uses AI", ["AI", "AI Agent"], "AI agent"),
            ("RAIN, then AI.", ["AI"], "AI"),
            ("云与数据底座", ["数据", "数据底座"], "数据底座"),
            ("C++ [x] & <tag>", ["C++", "[x]"], "C++"),
        ]:
            with self.subTest(body=body):
                output = podcast._emphasize(body, tags)
                self.assertEqual(re.findall(r"<strong>(.*?)</strong>", output), [expected])
                self.assertEqual(html.unescape(re.sub("</?strong>", "", output)), body)

    def test_no_guessing_or_interpreting_html(self):
        for value in ["https://example.org", "10:30", "A plain term", "<script>run()</script>"]:
            self.assertEqual(podcast._emphasize(value, []), html.escape(value))
        self.assertNotIn("<img", podcast._keywords(["<img onerror=alert()>"], "en"))
        self.assertEqual(podcast._keywords([], "zh"), "")

    def test_followup_preserves_text_and_escapes_input(self):
        for question in ["谁出预算？谁来验收？", "Who pays? Who signs off?", "谁做主？<img onerror=alert()>？"]:
            out = podcast._question_heading(question)
            self.assertIn('class="fp-followup"', out)
            self.assertNotIn("<img", out)
            self.assertEqual(html.unescape(re.sub(r"</?span[^>]*>", "", out)), question)
        for question in ["谁出预算？", "What is https://example.org/?q=1 about?"]:
            self.assertEqual(podcast._question_heading(question), html.escape(question))

    def test_public_and_sample_views(self):
        paths = list(ROOT.glob("library/episodes/*/cards.html")) + list(ROOT.glob("examples/runs/*/cards.html"))
        self.assertEqual(len(paths), 25)
        for path in paths:
            with self.subTest(view=path.parent.name):
                with tempfile.TemporaryDirectory() as clean:
                    page = views.refresh(path, Path(clean))
                self.assertEqual(page, path.read_text(encoding="utf-8"))
                data = json.loads(path.with_name("package.json").read_text(encoding="utf-8"))
                contents = page.split("<!-- [插槽 C]")[1].split("<!-- [插槽 D]")[0]
                questions = data.get("question_cards") or []
                stories = data.get("narrative_cards") or []
                cards = questions + stories
                self.assertEqual(contents.count('class="fp-answer"'), len(questions))
                self.assertEqual(contents.count('class="fp-points"'), len(questions))
                self.assertEqual(contents.count('class="fp-quote"'), len(questions))
                self.assertEqual(contents.count('class="fp-boundary"'), len(questions))
                self.assertEqual(contents.count('class="fp-preview-box"'), len(stories))
                self.assertEqual(contents.count('class="fp-stages"'), len(stories))
                self.assertNotIn('class="fp-longform"', contents)
                self.assertEqual(contents.count('class="fp-sources"'), len(stories))
                self.assertEqual(contents.count('class="fp-stage"'), 5 * len(stories))
                self.assertEqual(contents.count("data-copy-text="), len(cards))
                anchors = re.findall(r'id="([qs]-\d+)"', contents)
                self.assertEqual(len(anchors), len(set(anchors)))
                self.assertEqual(
                    len(anchors),
                    len({c["card_id"] for c in questions}) + len({c["story_id"] for c in stories}),
                )
                for card in cards:
                    self.assertIn(f'data-locale="{card["locale"]}" lang="{card["locale"]}"', contents)
                    title = card.get("question") or card["editorial_title"]
                    headings = contents.replace('<span class="fp-followup">', "")
                    self.assertIn(
                        '<h3 class="fp-card-title">' + html.escape(title) + "</h3>",
                        headings.replace("</span></h3>", "</h3>"),
                    )
                    for tag in card.get("topic_tags") or []:
                        self.assertIn('<span class="fp-pill">' + html.escape(tag) + "</span>", contents)
                for c in stories:
                    for ref in c.get("source_question_ids") or []:
                        self.assertIn("← " + html.escape(ref), contents)

    def test_no_remote_fonts_or_hidden_dependency(self):
        css = (ROOT / "templates/card-theme.css").read_text(encoding="utf-8")
        reading_css = (ROOT / "templates/reading.css").read_text(encoding="utf-8")
        for sheet in (css, reading_css):
            self.assertNotIn("@import", sheet)
            self.assertNotIn("url(", sheet)
        self.assertIn("--bg-page: #f6f4ef;", css)
        self.assertIn("--text-primary: #1c1917;", css)
        self.assertNotIn("#2563eb", css)
        shell = (ROOT / "templates/card-shell.html").read_text(encoding="utf-8")
        picker = (ROOT / "templates/reading-picker.html").read_text(encoding="utf-8")
        self.assertNotIn("innerHTML", shell)
        self.assertNotIn("innerHTML", picker)
        self.assertIn("{{CONTENT}}", shell)
        self.assertIn("{{HEADER_COVER}}", shell)

    def test_platform_cover_and_typographic_fallback(self):
        # 1) YouTube episode -> 16:9 official thumbnail + hqdefault fallback + embedded typographic cover
        yt_src = {
            "source_id": "yt-test",
            "original_title": "Test YT Episode",
            "platform": "YouTube · Demo Show",
            "source_url": "https://www.youtube.com/watch?v=GRoU1T4E9rQ",
            "participants": [{"name": "Alice"}],
            "source_published_at": "2026-12-10",
        }
        yt_html = podcast._render_header_cover({"series": None}, yt_src, [], [], False)
        self.assertIn('class="fp-cover-link"', yt_html)
        self.assertIn("https://i.ytimg.com/vi/GRoU1T4E9rQ/maxresdefault.jpg", yt_html)
        self.assertIn('data-fallback-src="https://i.ytimg.com/vi/GRoU1T4E9rQ/hqdefault.jpg"', yt_html)
        self.assertIn("▶ 原视频", yt_html)
        self.assertIn('class="fp-typo-cover"', yt_html)

        # 2) Bilibili explicit cover_url -> official cover + B站 badge + typographic fallback
        bili_src = {
            "source_id": "bili-test",
            "original_title": "B站访谈测试",
            "platform": "Bilibili · 硅谷101",
            "source_url": "https://www.bilibili.com/video/BV1xx411c7mD",
            "cover_url": "https://i0.hdslb.com/bfs/archive/demo.jpg",
            "participants": [{"name": "泓君"}],
            "source_published_at": "2026-12-12",
        }
        bili_html = podcast._render_header_cover({"series": None}, bili_src, [], [], False)
        self.assertIn('class="fp-cover-link"', bili_html)
        self.assertIn("https://i0.hdslb.com/bfs/archive/demo.jpg", bili_html)
        self.assertIn("▶ B站原视频", bili_html)
        self.assertIn('class="fp-typo-cover"', bili_html)

        # 2b) Xiaoyuzhou explicit cover_url -> official cover + 小宇宙 badge + typographic fallback
        xyz_src = {
            "source_id": "xyz-test",
            "original_title": "小宇宙测试单集",
            "platform": "小宇宙 · 晚点聊 LateTalk",
            "source_url": "https://www.xiaoyuzhoufm.com/episode/674d1234567890abcdef1234",
            "cover_url": "https://image.xyzcdn.net/demo-cover.jpg",
            "participants": [{"name": "张璐"}],
            "source_published_at": "2026-12-20",
        }
        xyz_html = podcast._render_header_cover({"series": None}, xyz_src, [], [], False)
        self.assertIn('class="fp-cover-link"', xyz_html)
        self.assertIn("https://image.xyzcdn.net/demo-cover.jpg", xyz_html)
        self.assertIn("▶ 小宇宙原节目", xyz_html)
        self.assertIn('referrerpolicy="no-referrer"', xyz_html)
        self.assertIn('class="fp-typo-cover"', xyz_html)

        # Jump URL helpers across YouTube, Bilibili, and Xiaoyuzhou
        self.assertEqual(
            podcast.make_jump_url("https://www.bilibili.com/video/BV1xx411c7mD?p=1", 95),
            "https://www.bilibili.com/video/BV1xx411c7mD?t=95",
        )
        self.assertEqual(
            podcast.make_jump_url("https://www.xiaoyuzhoufm.com/episode/674d1234567890abcdef1234?s=abc", 95),
            "https://www.xiaoyuzhoufm.com/episode/674d1234567890abcdef1234",
        )

        # 3) Local transcript without video URL -> pure offline typographic cover (zero <img>)
        local_src = {
            "source_id": "local-test",
            "original_title": "本地文稿测试",
            "platform": "商业漫谈",
            "source_url": None,
            "source_origin": "local_transcript",
            "participants": [{"name": "鞠少竹"}],
            "source_published_at": "2026-12-10",
        }
        local_html = podcast._render_header_cover({"series": None}, local_src, [], [], False)
        self.assertIn('class="fp-cover-box"', local_html)
        self.assertIn('class="fp-typo-cover"', local_html)
        self.assertIn("📄 文稿精读", local_html)
        self.assertNotIn("<img", local_html)

        # 4) Verify bundled 22 library episodes: 10 YouTube covers + 12 pure typographic covers
        yt_count = 0
        local_count = 0
        for p in sorted((ROOT / "library/episodes").glob("*/cards.html")):
            doc = p.read_text(encoding="utf-8")
            self.assertIn('class="fp-typo-cover"', doc, p.parent.name)
            if 'class="fp-cover-link"' in doc:
                self.assertIn("https://i.ytimg.com/vi/", doc, p.parent.name)
                yt_count += 1
            else:
                self.assertIn('class="fp-cover-box"', doc, p.parent.name)
                self.assertNotIn("<img", doc, p.parent.name)
                local_count += 1
        self.assertEqual(yt_count, 10)
        self.assertEqual(local_count, 12)
