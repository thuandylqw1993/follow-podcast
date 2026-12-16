"""Offline regression checks for layout and faithful editorial emphasis."""
import html
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('podcast', ROOT / 'scripts/podcast.py')
podcast = importlib.util.module_from_spec(spec)
spec.loader.exec_module(podcast)
refresh_spec = importlib.util.spec_from_file_location('refresh_themes', ROOT / 'scripts/refresh_themes.py')
views = importlib.util.module_from_spec(refresh_spec)
with patch.dict('sys.modules', {'podcast': podcast}):
    refresh_spec.loader.exec_module(views)


class ReadingLayout(unittest.TestCase):
    def test_short_lead_and_one_keyword_only(self):
        for body, tags, expected in [
            ('成本：上涨 15%', ['上涨'], '成本'),
            ('An AI agent uses AI', ['AI', 'AI Agent'], 'AI agent'),
            ('RAIN, then AI.', ['AI'], 'AI'),
            ('云与数据底座', ['数据', '数据底座'], '数据底座'),
            ('C++ [x] & <tag>', ['C++', '[x]'], 'C++'),
        ]:
            with self.subTest(body=body):
                output = podcast._emphasize(body, tags)
                self.assertEqual(re.findall(r'<strong>(.*?)</strong>', output), [expected])
                self.assertEqual(html.unescape(re.sub('</?strong>', '', output)), body)

    def test_no_guessing_or_interpreting_html(self):
        for value in ['https://example.org', '10:30', 'A plain term', '<script>run()</script>']:
            self.assertEqual(podcast._emphasize(value, []), html.escape(value))
        self.assertNotIn('<img', podcast._keywords(['<img onerror=alert()>'], 'en'))
        self.assertEqual(podcast._keywords([], 'zh'), '')

    def test_followup_preserves_text_and_escapes_input(self):
        for question in ['谁出预算？谁来验收？', 'Who pays? Who signs off?', '谁做主？<img onerror=alert()>？']:
            out = podcast._question_heading(question)
            self.assertIn('class="fp-followup"', out)
            self.assertNotIn('<img', out)
            self.assertEqual(html.unescape(re.sub(r'</?span[^>]*>', '', out)), question)
        for question in ['谁出预算？', 'What is https://example.org/?q=1 about?']:
            self.assertEqual(podcast._question_heading(question), html.escape(question))

    def test_archive_cannot_hide_edited_content(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'cards.html'
            path.write_text('edited', encoding='utf-8')
            path.with_name('package.json').write_text('{}', encoding='utf-8')
            with patch.dict(views.ARCHIVE, {path.parent.name: '0' * 64}):
                self.assertFalse(views.is_archived(path))

    def test_public_and_sample_views(self):
        paths = list(ROOT.glob('library/episodes/*/cards.html')) + list(ROOT.glob('examples/runs/*/cards.html'))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(view=path.parent.name):
                with tempfile.TemporaryDirectory() as clean:
                    page = views.refresh(path, Path(clean))
                if not views.is_archived(path):
                    self.assertEqual(page, path.read_text(encoding='utf-8'))
                data = json.loads(path.with_name('package.json').read_text(encoding='utf-8'))
                contents = page.split('<!-- [插槽 C]')[1].split('<!-- [插槽 D]')[0]
                questions = data.get('question_cards') or []
                stories = data.get('narrative_cards') or []
                cards = questions + stories
                self.assertEqual(contents.count('class="fp-answer"'), len(questions))
                self.assertEqual(contents.count('class="fp-points"'), len(questions))
                self.assertEqual(contents.count('<details class="fp-context"><summary>'), len(questions))
                self.assertEqual(contents.count('<details class="fp-longform"><summary>'), len(stories))
                self.assertEqual(contents.count('class="fp-sources"'), len(stories))
                self.assertEqual(contents.count('class="fp-stage"'), 5 * len(stories))
                self.assertEqual(contents.count('class="fp-keywords"'), sum(bool(c.get('topic_tags')) for c in cards))
                self.assertEqual(contents.count('data-copy-text='), len(cards))
                self.assertEqual(contents.count('class="fp-opening"'), len(cards))
                self.assertEqual(contents.count('class="fp-detail"'), len(cards))
                anchors = re.findall(r'id="([qs]-\d+)"', contents)
                self.assertEqual(len(anchors), len(set(anchors)))
                self.assertEqual(len(anchors), len({c['card_id'] for c in questions}) +
                                 len({c['story_id'] for c in stories}))
                for card in cards:
                    self.assertIn(f'data-locale="{card["locale"]}" lang="{card["locale"]}"', contents)
                    title = card.get('question') or card['editorial_title']
                    headings = contents.replace('<span class="fp-followup">', '')
                    self.assertIn('<h3 class="fp-card-title">' + html.escape(title) + '</h3>',
                                  headings.replace('</span></h3>', '</h3>'))
                    for tag in card.get('topic_tags') or []:
                        self.assertIn('<li>' + html.escape(tag) + '</li>', contents)
                for c in stories:
                    for ref in c.get('source_question_ids') or []:
                        self.assertIn('← ' + html.escape(ref), contents)

    def test_no_remote_fonts_or_hidden_dependency(self):
        css = (ROOT / 'templates/card-theme.css').read_text(encoding='utf-8')
        self.assertNotIn('@import', css)
        self.assertNotIn('url(', css)
        self.assertIn('.fp-card[lang="en"]', css)
        self.assertIn('grid-template-rows: subgrid', css)
        shell = (ROOT / 'templates/card-shell.html').read_text(encoding='utf-8')
        self.assertNotIn('innerHTML', shell)
        self.assertIn('{{CONTENT}}', shell)
