"""Comprehensive offline tests for Follow Podcast v0.2.0 CLI and helpers."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples" / "trade-demo"
PODCAST = ROOT / "scripts" / "podcast.py"
FETCH = ROOT / "scripts" / "fetch_youtube.py"
PUBLISH = ROOT / "scripts" / "publish_to_library.py"
SEARCH = ROOT / "scripts" / "search_library.py"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def import_module_from(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class PodcastWorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.meta = load_json(EX / "source.json")
        self.draft = load_json(EX / "draft-full.json")
        self.words = (EX / "transcript.md").read_bytes()
        self.txt = self.dir / "source.md"

    def cli(
        self,
        cmd: str = "render",
        *,
        attach: bool = True,
        with_draft: bool = True,
        dest: str = "batch",
        extra: list[str] | None = None,
    ):
        meta_path = self.dir / "meta.json"
        meta_path.write_text(json.dumps(self.meta, ensure_ascii=False), encoding="utf-8")
        argv = [sys.executable, str(PODCAST), cmd, "--source", str(meta_path)]
        if attach:
            self.txt.write_bytes(self.words)
            argv.extend(["--transcript", str(self.txt)])
        if cmd == "render":
            argv.extend(["--out", str(self.dir / dest)])
            if with_draft:
                draft_path = self.dir / "draft.json"
                draft_path.write_text(json.dumps(self.draft, ensure_ascii=False), encoding="utf-8")
                argv.extend(["--draft", str(draft_path)])
        if extra:
            argv.extend(extra)
        return subprocess.run(argv, capture_output=True, text=True, timeout=10)

    def success(self, **kw) -> Path:
        proc = self.cli(**kw)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return self.dir / kw.get("dest", "batch")

    def reject(self, reason: str, **kw):
        proc = self.cli(**kw)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn(reason, proc.stderr)
        self.assertFalse((self.dir / kw.get("dest", "batch")).exists())

    def test_prepare_indexes_paragraphs_and_jump_links(self):
        prep = json.loads(self.cli("prepare").stdout)
        self.assertEqual(prep["status"], "ready")
        self.assertEqual(prep["transcript_sha256"], self.draft["transcript_sha256"])
        self.assertEqual(prep["paragraph_count"], 8)
        self.assertEqual(prep["paragraphs"][1]["speaker"], "周宁")
        self.assertEqual(prep["paragraphs"][1]["start_sec"], 18)
        self.assertEqual(
            prep["paragraphs"][1]["jump_url"],
            "https://www.youtube.com/watch?v=dEmO0000001&t=18s",
        )

    def test_rolling_youtube_vtt_deduplication_and_merging(self):
        self.txt = self.dir / "auto.vtt"
        self.words = (EX / "sample-auto.vtt").read_bytes()
        prep = json.loads(self.cli("prepare").stdout)
        self.assertTrue(prep["vtt_cleaned"])
        self.assertEqual(prep["paragraph_count"], 3)
        self.assertEqual(
            prep["paragraphs"][0]["text"],
            "We ran a quick rehearsal using an old inquiry email.",
        )
        self.assertEqual(prep["paragraphs"][0]["start_sec"], 1)
        self.assertEqual(prep["paragraphs"][1]["text"], "Did you send it out?")
        self.assertEqual(prep["paragraphs"][2]["text"], "No, we waited for freight quotes.")

    def test_discrete_vtt_preserves_note_speech_line(self):
        self.txt = self.dir / "sample.vtt"
        self.words = b"WEBVTT\n\nNOTE metadata\n\n1\n00:00:01.000 --> 00:00:02.000\nNOTE this is speech.\n"
        prep = json.loads(self.cli("prepare").stdout)
        self.assertFalse(prep["vtt_cleaned"])
        self.assertEqual(len(prep["paragraphs"]), 1)
        self.assertEqual(prep["paragraphs"][0]["text"], "NOTE this is speech.")
        self.assertIn("00:00:02.000", prep["paragraphs"][0]["time"])

    def test_stage_a_only_render(self):
        self.draft = load_json(EX / "draft-stage-a.json")
        out = self.success(dest="stage-a")
        self.assertEqual(
            {f.name for f in out.iterdir()},
            {"package.json", "run.json", "review.md", "units.md", "cards.html"},
        )
        run = load_json(out / "run.json")
        self.assertEqual(run["stage_mode"], "stage_a_only")
        self.assertEqual(run["counts"]["unique_questions"], 2)
        self.assertEqual(run["counts"]["question_cards"], 4)
        self.assertEqual(run["counts"]["narrative_cards"], 0)
        units = (out / "units.md").read_text(encoding="utf-8")
        self.assertIn("t=5s", units)
        self.assertIn("ep01-q01", units)

    def test_full_two_stage_render_and_development_label(self):
        out = self.success(dest="full")
        self.assertEqual(
            {f.name for f in out.iterdir()},
            {"package.json", "run.json", "review.md", "units.md", "stories.md", "cards.html"},
        )
        run = load_json(out / "run.json")
        self.assertEqual(run["stage_mode"], "full")
        self.assertEqual(run["warnings"], [])
        stories = (out / "stories.md").read_text(encoding="utf-8")
        self.assertIn("**发展**", stories)
        self.assertIn("**Development**", stories)
        self.assertIn("ep01-q01", stories)
        self.assertIn("ep01-q02", stories)
        html_text = (out / "cards.html").read_text(encoding="utf-8")
        self.assertEqual(html_text.count("<article "), 6)
        self.assertIn('data-stage="development"', html_text)
        self.assertIn("https://www.youtube.com/watch?v=dEmO0000001&amp;t=5s", html_text)
        review = (out / "review.md").read_text(encoding="utf-8")
        self.assertIn("sponsor_ad", review)
        self.assertIn("editor_inference", review)
        self.assertIn("English word limit is not configured.", review)

    def test_no_html_flag_and_template_override_and_escaping(self):
        out_no = self.success(dest="no-html", extra=["--no-html"])
        self.assertFalse((out_no / "cards.html").exists())

        user_dir = self.dir / "user_tpl"
        custom_css = user_dir / "templates" / "card-theme.css"
        custom_css.parent.mkdir(parents=True)
        custom_css.write_text("/* CUSTOM_THEME_MARKER */\n", encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(PODCAST), "templates", "--user-dir", str(user_dir)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        items = {x["name"]: x for x in json.loads(proc.stdout)["templates"]}
        self.assertEqual(items["card-theme.css"]["source"], "user_override")
        self.assertEqual(items["card-shell.html"]["source"], "skill_default")

        self.draft["narrative_cards"][0]["editorial_title"] = '<script>alert("x")</script> {{FOOTER}}'
        out_esc = self.success(dest="esc", extra=["--user-dir", str(user_dir)])
        html_text = (out_esc / "cards.html").read_text(encoding="utf-8")
        self.assertIn("CUSTOM_THEME_MARKER", html_text)
        self.assertNotIn('<script>alert("x")</script>', html_text)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt; {{FOOTER}}", html_text)

    def test_preview_subcommand_puts_story_cards_first(self):
        out = self.success(dest="prev")
        proc = subprocess.run(
            [sys.executable, str(PODCAST), "preview", "--dir", str(out)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text_out = proc.stdout
        self.assertIn("阶段 B · 五段叙事故事卡", text_out)
        self.assertIn("阶段 A · 讨论问题单元卡", text_out)
        self.assertIn("英文邮件两分钟写好，为什么报价要等到第二天？", text_out)
        self.assertIn("cards.html", text_out)
        self.assertIn("人工审稿摘要", text_out)
        self.assertNotIn("共享主张核查表", text_out)
        self.assertLess(text_out.index("阶段 B · 五段叙事故事卡"), text_out.index("人工审稿摘要"))

    def test_link_only_and_secondary_return_needs_input(self):
        for source_kind in ("creator_transcript", "secondary"):
            self.meta["kind"] = source_kind
            out = self.success(
                attach=(source_kind == "secondary"),
                with_draft=False,
                dest=source_kind,
            )
            pkg = load_json(out / "package.json")
            self.assertEqual(pkg["status"], "needs_input")
            self.assertEqual(pkg["question_cards"], [])
            self.assertEqual(pkg["narrative_cards"], [])
            self.assertTrue(pkg["missing"])

    def test_unlabeled_transcript_allows_inferred_speaker_with_warning(self):
        self.words = b"We ran a rehearsal.\n\nNo emails were sent.\n"
        self.meta["has_speaker_labels"] = False
        self.draft = {
            "status": "draft",
            "source_id": self.meta["source_id"],
            "transcript_sha256": hashlib.sha256(self.words).hexdigest(),
            "reviewed_ranges": [[1, 2]],
            "claims": [
                {
                    "claim_id": "C1",
                    "source_id": self.meta["source_id"],
                    "claim": "Only a rehearsal was run.",
                    "speaker": "Unknown speaker",
                    "speaker_inferred": True,
                    "attribution": "speaker_statement",
                    "paragraph": "P1",
                    "excerpt": "We ran a rehearsal.",
                    "condition": "No email sent.",
                    "asr_correction_note": "Clean sample line.",
                }
            ],
            "question_cards": [
                {
                    "card_id": "q1",
                    "locale": "en",
                    "episode_order": 1,
                    "revision": 1,
                    "paragraph_range": [1, 2],
                    "question": "Was this live?",
                    "topic_tags": ["pilot"],
                    "core_answer": "No, only a rehearsal.",
                    "discussion_points": [{"point": "Ran a rehearsal.", "claim_ids": ["C1"]}],
                    "key_quote": {
                        "excerpt": "We ran a rehearsal.",
                        "paragraph": "P1",
                        "speaker": "Unknown speaker",
                        "translation": None,
                    },
                    "boundary_note": "Unlabeled auto-caption.",
                    "narrative_potential": "low",
                }
            ],
        }
        out = self.success(dest="inferred")
        run = load_json(out / "run.json")
        self.assertTrue(any("inferred" in w for w in run["warnings"]))
        review = (out / "review.md").read_text(encoding="utf-8")
        self.assertIn("speaker_inferred", review)
        self.assertIn("ASR 校对备注", review)

    def test_rejects_old_progress_stage_name(self):
        self.draft["narrative_cards"][0]["stages"][4]["stage"] = "progress"
        self.reject("expected development")

    def test_rejects_unknown_source_question_id(self):
        self.draft["narrative_cards"][0]["source_question_ids"] = ["ep01-q99"]
        self.reject("unknown source_question_id")

    def test_bilingual_question_card_evidence_drift_rejected(self):
        self.draft["question_cards"][1]["discussion_points"][0]["claim_ids"] = ["C2"]
        self.reject("translated question_card points")

    def test_bilingual_narrative_card_evidence_drift_rejected(self):
        self.draft["narrative_cards"][1]["stages"][0]["claim_ids"] = ["C2"]
        self.reject("translated stages")

    def test_chinese_and_english_length_limits(self):
        zh_stages = self.draft["narrative_cards"][0]["stages"]
        for s in zh_stages:
            s["body"] = "界" * 160
        self.success(dest="at-limit")
        zh_stages[-1]["body"] += "。"
        self.reject("Chinese body exceeds 800")

        # Also test configurable English word limit via --config
        self.draft = load_json(EX / "draft-full.json")
        cfg_path = self.dir / "cfg.json"
        cfg_path.write_text(
            json.dumps({"limits": {"narrative_body_max_words_en": 10}}),
            encoding="utf-8",
        )
        self.reject("English body exceeds 10", extra=["--config", str(cfg_path)])

    def test_wrong_quote_and_speaker_disagreement(self):
        self.draft["claims"][0]["excerpt"] = "never said"
        self.reject("excerpt differs")

        self.draft = load_json(EX / "draft-full.json")
        self.draft["claims"][0]["speaker"] = "林岚"
        self.reject("speaker disagrees")

    def test_unreferenced_claim_rejected(self):
        self.draft["claims"].append(
            {
                "claim_id": "C99",
                "source_id": self.meta["source_id"],
                "claim": "Unused claim",
                "speaker": "林岚",
                "attribution": "speaker_statement",
                "paragraph": "P1",
                "excerpt": "今天聊聊外贸报价。",
                "condition": "unused",
            }
        )
        self.reject("Remove unreferenced claims")

    def test_multiple_narrative_cards_require_series(self):
        extra = copy.deepcopy(self.draft["narrative_cards"][0])
        extra["story_id"] = "demo-second"
        extra["series_order"] = 2
        self.draft["narrative_cards"].append(extra)
        self.reject("invalid series order")

    def test_changed_transcript_and_mismatched_youtube_ids(self):
        self.words += b"\nEdited after indexing.\n"
        self.reject("Transcript changed")

        self.meta["source_url"] = "https://www.youtube.com/watch?v=firstVideo1"
        self.meta["transcript_url"] = "https://youtu.be/secondVid22"
        prep = json.loads(self.cli("prepare").stdout)
        self.assertEqual(prep["status"], "needs_input")

    def test_revision_protects_existing_output_directory(self):
        out = self.success()
        (out / "stories.md").write_text("人工审定稿", encoding="utf-8")
        proc = self.cli()
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual((out / "stories.md").read_text(encoding="utf-8"), "人工审定稿")

    def test_prompt_override_resolution(self):
        user_dir = self.dir / "user_home"
        override = user_dir / "prompts" / "2-qa-cards.md"
        override.parent.mkdir(parents=True)
        override.write_text("# custom qa prompt\n", encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(PODCAST), "prompts", "--user-dir", str(user_dir)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        items = {x["name"]: x for x in json.loads(proc.stdout)["prompts"]}
        self.assertEqual(items["2-qa-cards.md"]["source"], "user_override")
        self.assertEqual(items["1-segment-claims.md"]["source"], "skill_default")


class FetchYouTubeUnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fy = import_module_from(FETCH, "fetch_youtube")

    def test_extract_video_id_variants(self):
        cases = [
            ("https://www.youtube.com/watch?v=abc123XYZ_-", "abc123XYZ_-"),
            ("https://youtu.be/abc123XYZ_-?t=30", "abc123XYZ_-"),
            ("https://www.youtube.com/live/liveID999", "liveID999"),
            ("https://www.youtube.com/shorts/shortID11", "shortID11"),
            ("https://example.com/not-youtube", None),
        ]
        for url, expected in cases:
            self.assertEqual(self.fy.extract_video_id(url), expected)

    def test_parse_atom_feed(self):
        xml = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns="http://www.w3.org/2005/Atom">
          <title>Sample Pod</title>
          <entry>
            <yt:videoId>vid001</yt:videoId>
            <title>AI &amp; Pricing</title>
            <published>2026-11-18T10:00:00+00:00</published>
          </entry>
        </feed>"""
        videos = self.fy.parse_atom_feed(xml)
        self.assertEqual(len(videos), 1)
        self.assertEqual(videos[0]["title"], "AI & Pricing")
        self.assertEqual(videos[0]["published_at"], "2026-11-18")
        self.assertEqual(videos[0]["url"], "https://www.youtube.com/watch?v=vid001")

    def test_parse_yt_initial_data_fallback(self):
        payload = {
            "metadata": {"channelMetadataRenderer": {"title": "Grid Pod"}},
            "contents": {
                "twoColumnBrowseResultsRenderer": {
                    "tabs": [
                        {
                            "tabRenderer": {
                                "content": {
                                    "richGridRenderer": {
                                        "contents": [
                                            {
                                                "richItemRenderer": {
                                                    "content": {
                                                        "videoRenderer": {
                                                            "videoId": "gridVid1",
                                                            "title": {"runs": [{"text": "Ep 1"}]},
                                                        }
                                                    }
                                                }
                                            }
                                        ]
                                    }
                                }
                            }
                        }
                    ]
                }
            },
        }
        html = f"<html><script>var ytInitialData = {json.dumps(payload)};</script></html>"
        videos = self.fy.parse_yt_initial_data(html)
        self.assertEqual(len(videos), 1)
        self.assertEqual(videos[0]["video_id"], "gridVid1")
        self.assertEqual(videos[0]["channel"], "Grid Pod")

    def test_resolve_atom_feed_url_without_network(self):
        self.assertEqual(
            self.fy.resolve_atom_feed_url("https://www.youtube.com/playlist?list=PL123"),
            "https://www.youtube.com/feeds/videos.xml?playlist_id=PL123",
        )
        self.assertEqual(
            self.fy.resolve_atom_feed_url("https://www.youtube.com/channel/UC1234567890123456789012"),
            "https://www.youtube.com/feeds/videos.xml?channel_id=UC1234567890123456789012",
        )
        fake_html = '{"channelId":"UCaaaaaaaaaaaaaaaaaaaaaa"}'
        self.assertEqual(
            self.fy.resolve_atom_feed_url(
                "https://www.youtube.com/@demo",
                fetcher=lambda _u: fake_html,
            ),
            "https://www.youtube.com/feeds/videos.xml?channel_id=UCaaaaaaaaaaaaaaaaaaaaaa",
        )
        # Canonical / RSS link must win over a featured/sister channel's channelId appearing earlier
        sister_html = (
            '{"featured":{"channelId":"UCwrongSisterChannel1234"}}'
            '<link rel="canonical" href="https://www.youtube.com/channel/UCcorrectOwnerChannel123">'
        )
        self.assertEqual(
            self.fy.resolve_atom_feed_url(
                "https://www.youtube.com/@20VC",
                fetcher=lambda _u: sister_html,
            ),
            "https://www.youtube.com/feeds/videos.xml?channel_id=UCcorrectOwnerChannel123",
        )

    def test_parse_description_chapters(self):
        desc = "Intro line\n00:00 Intro\n05:12 Question One\n12:40 Question Two\n"
        chapters = self.fy.parse_description_chapters(desc)
        self.assertEqual(len(chapters), 3)
        self.assertEqual(chapters[0]["end_sec"], 312)
        self.assertEqual(chapters[1]["title"], "Question One")

        paren_desc = "(00:00) Teaser\n(01:24) Intro\n(01:01:54) Closing\n"
        p_chapters = self.fy.parse_description_chapters(paren_desc)
        self.assertEqual(len(p_chapters), 3)
        self.assertEqual(p_chapters[2]["start_sec"], 3714)

    def test_choose_caption_track_prefers_manual_and_regional(self):
        lang, kind = self.fy.choose_caption_track(
            {"en-US": [{}]}, {"en": [{}]}, ("en", "zh"), prefer_manual=True
        )
        self.assertEqual((lang, kind), ("en-US", "platform_captions"))
        lang2, kind2 = self.fy.choose_caption_track(
            {}, {"zh-Hans": [{}]}, ("en", "zh-Hans"), prefer_manual=True
        )
        self.assertEqual((lang2, kind2), ("zh-Hans", "auto_captions"))


class PublicLibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = import_module_from(PUBLISH, "publish_to_library")
        cls.srch = import_module_from(SEARCH, "search_library")

    def test_publish_search_and_remote_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_dir = root / "demo-full-r1"
            lib_dir = root / "library"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(PODCAST),
                    "render",
                    "--source",
                    str(EX / "source.json"),
                    "--transcript",
                    str(EX / "transcript.md"),
                    "--draft",
                    str(EX / "draft-full.json"),
                    "--out",
                    str(run_dir),
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            # Drop a fake raw transcript next to deliverables to verify publish ignores it.
            (run_dir / "transcript.vtt").write_text("WEBVTT\n", encoding="utf-8")

            pub_res = self.pub.publish_run(
                run_dir, lib_dir, slug="trade-ep01", reviewed_by="thuandylqw1993"
            )
            self.assertEqual(pub_res["review_status"], "reviewed")
            ep_dir = lib_dir / "episodes" / "trade-ep01"
            self.assertFalse((ep_dir / "transcript.vtt").exists())
            self.assertTrue((ep_dir / "package.json").exists())
            self.assertTrue((lib_dir / "index.json").exists())

            # Test auto mode falling back to local_fallback when remote fails.
            def fail_remote(_url, _timeout):
                raise OSError("offline")

            idx, used, err = self.srch.load_library_json(
                "index.json",
                source_mode="auto",
                remote_base="https://example.invalid/library",
                local_dir=lib_dir,
                fetcher=fail_remote,
            )
            self.assertEqual(used, "local_fallback")
            self.assertIsNotNone(err)
            self.assertEqual(idx["episode_count"], 1)

            # Test mixed Chinese/English search + hydration.
            hits = self.srch.search_index(idx, "运价 freight", stage="all", limit=5)
            self.assertTrue(hits)
            self.assertEqual({h["card_type"] for h in hits}, {"question_unit", "narrative_story"})
            story_hits = self.srch.search_index(idx, "英文邮件两分钟", stage="all", limit=5)
            self.assertEqual(story_hits[0]["card_type"], "narrative_story")
            hydrated = self.srch.hydrate_hits(hits, locale="both", source_mode="local", local_dir=lib_dir)
            self.assertEqual(len(hydrated[0]["cards"]), 2)
            self.assertTrue(hydrated[0]["claims"])

            # Test CLI list & zero-hit fallback output.
            cli_zero = subprocess.run(
                [
                    sys.executable,
                    str(SEARCH),
                    "search",
                    "--source",
                    "local",
                    "--local-dir",
                    str(lib_dir),
                    "--query",
                    "不存在的话题XYZ",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(cli_zero.returncode, 0, cli_zero.stderr)
            self.assertIn("公共库现有话题标签", cli_zero.stdout)

    def test_publish_rejects_needs_input_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_dir = root / "missing-r1"
            lib_dir = root / "library"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(PODCAST),
                    "render",
                    "--source",
                    str(EX / "source.json"),
                    "--out",
                    str(run_dir),
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with self.assertRaises(ValueError):
                self.pub.publish_run(run_dir, lib_dir)


class V04ExperienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = import_module_from(PUBLISH, "publish_to_library")
        cls.srch = import_module_from(SEARCH, "search_library")

    def test_themes_and_copy_button_in_html(self):
        proc_tpl = subprocess.run(
            [sys.executable, str(PODCAST), "templates"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc_tpl.returncode, 0, proc_tpl.stderr)
        tpl_info = json.loads(proc_tpl.stdout)
        theme_names = {t["name"] for t in tpl_info.get("themes", [])}
        self.assertTrue({"warm-editorial", "ink-minimal", "night-studio"} <= theme_names)

        with tempfile.TemporaryDirectory() as tmp:
            for theme, marker in (("night-studio", "#0d1016"), ("ink-minimal", "Theme Preset: ink-minimal")):
                run_dir = Path(tmp) / f"run-{theme}"
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(PODCAST),
                        "render",
                        "--theme",
                        theme,
                        "--source",
                        str(EX / "source.json"),
                        "--transcript",
                        str(EX / "transcript.md"),
                        "--draft",
                        str(EX / "draft-full.json"),
                        "--out",
                        str(run_dir),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                html = (run_dir / "cards.html").read_text(encoding="utf-8")
                self.assertIn(marker, html)
                self.assertIn("data-copy-card", html)
                self.assertIn("data-copy-text=", html)

    def test_doctor_reports_themes_and_local_library(self):
        doctor_script = ROOT / "scripts" / "doctor.py"
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, str(doctor_script), "--user-dir", tmp],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            report = json.loads(proc.stdout)
            self.assertTrue(report["first_run"])
            self.assertIn("warm-editorial", report["available_themes"])
            self.assertIn("ink-minimal", report["available_themes"])
            self.assertIn("night-studio", report["available_themes"])
            local_info = report["mode_1_public_library"]["local"]
            self.assertTrue(local_info["available"])
            self.assertTrue(local_info["catalog_exists"])
            self.assertGreaterEqual(local_info["episode_count"], 2)

    def test_catalog_and_weekly_recommendations_round_robin_and_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_a = root / "run-a"
            lib_dir = root / "library"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(PODCAST),
                    "render",
                    "--source",
                    str(EX / "source.json"),
                    "--transcript",
                    str(EX / "transcript.md"),
                    "--draft",
                    str(EX / "draft-full.json"),
                    "--out",
                    str(run_a),
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)

            res1 = self.pub.publish_run(
                run_a,
                lib_dir,
                slug="demo-ep01",
                week="2026-W50",
                editor_note="第一期看点：海运涨价与工厂报价实战。",
            )
            res2 = self.pub.publish_run(
                run_a,
                lib_dir,
                slug="demo-ep02",
                week="2026-W50",
                editor_note="第二期看点：同样模板验证双集轮转推荐。",
            )
            self.assertEqual(res1["week"], "2026-W50")
            self.assertEqual(res2["episode_count"], 2)

            catalog_md = (lib_dir / "CATALOG.md").read_text(encoding="utf-8")
            self.assertIn("## 2026-W50", catalog_md)
            self.assertIn("第一期看点：海运涨价与工厂报价实战。", catalog_md)
            self.assertIn("第二期看点：同样模板验证双集轮转推荐。", catalog_md)

            idx = json.loads((lib_dir / "index.json").read_text(encoding="utf-8"))
            self.assertEqual(idx["schema_version"], "3.1")
            self.assertEqual(idx["latest_week"], "2026-W50")
            self.assertEqual(idx["weeks"], ["2026-W50"])

            # Round-robin across both episodes in weekly recommendations
            actual_week, eps, hits = self.srch.select_weekly_hits(idx, week="2026-W50", limit=2)
            self.assertEqual(actual_week, "2026-W50")
            self.assertEqual(len(eps), 2)
            self.assertEqual({h["episode_slug"] for h in hits}, {"demo-ep01", "demo-ep02"})

            # Strict non-fallback when requested week does not exist (PRD v3.2 T13)
            fb_week, _, fb_hits = self.srch.select_weekly_hits(idx, week="2099-W01", limit=1)
            self.assertEqual(fb_week, "2099-W01")
            self.assertEqual(len(fb_hits), 0)

            # CLI smoke test for catalog & curated weekly
            cli_cat = subprocess.run(
                [sys.executable, str(SEARCH), "catalog", "--source", "local", "--local-dir", str(lib_dir)],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(cli_cat.returncode, 0, cli_cat.stderr)
            self.assertIn("demo-ep01", cli_cat.stdout)
            self.assertIn("demo-ep02", cli_cat.stdout)

            cli_wk = subprocess.run(
                [
                    sys.executable,
                    str(SEARCH),
                    "weekly",
                    "--basis",
                    "curated",
                    "--week",
                    "2026-W50",
                    "--source",
                    "local",
                    "--local-dir",
                    str(lib_dir),
                    "--limit",
                    "2",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(cli_wk.returncode, 0, cli_wk.stderr)
            self.assertIn("本周精选 · 2026-W50", cli_wk.stdout)


class V05CsvWatchlistTests(unittest.TestCase):
    """Tests for v0.5.0 CSV watchlist ingest, CATALOG sync, pick, and search."""

    def setUp(self):
        self.ingest = ROOT / "scripts" / "ingest_csv.py"
        self.pub = import_module_from(PUBLISH, "publish_to_library")
        self.srch = import_module_from(SEARCH, "search_library")

    def test_csv_ingest_dedup_filter_sync_and_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lib_dir = root / "library"
            lib_dir.mkdir()
            # Start with an empty index
            (lib_dir / "index.json").write_text(
                json.dumps(
                    {
                        "schema_version": "3.1",
                        "updated_at": "2026-12-09T00:00:00+00:00",
                        "episode_count": 0,
                        "latest_week": None,
                        "weeks": [],
                        "all_tags": [],
                        "episodes": [],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            # 1) Create sample YouTube channel CSV + Bilibili trace CSV (matching real schemas)
            yt_csv = root / "svg.csv"
            yt_csv.write_text(
                "发布日期,视频标题,视频链接,频道,播放量,时长(秒),简介\n"
                "2026-12-08,AI Frontier Chat with Alice,https://www.youtube.com/watch?v=VID11111111,Silicon Valley Girl,1000,2100,Raw sponsor description should never leak\n"
                "2025-01-01,Old Episode Before Cutoff,https://www.youtube.com/watch?v=VID22222222,Silicon Valley Girl,500,2400,Old desc\n",
                encoding="utf-8",
            )
            bili_csv = root / "bili.csv"
            bili_csv.write_text(
                "发布日期,B站视频标题,BVID,B站链接,来源类型,来源节目/频道,匹配可信度,原始来源链接,原始来源标题\n"
                "2026/12/09,AI 前沿访谈（重复ID应合并中文标题）,BV1AAA,https://www.bilibili.com/video/BV1AAA,播客/访谈,Demo Channel,精确,https://www.youtube.com/watch?v=VID11111111,AI Frontier Chat with Alice\n"
                "2026/12/07,量子计算新突破,BV1BBB,https://www.bilibili.com/video/BV1BBB,播客/访谈,Lab Pod,较高,https://www.youtube.com/watch?v=VID33333333,Quantum Computing Breakthrough\n"
                "2026/12/06,某公司Q3财报电话会实录,BV1CCC,https://www.bilibili.com/video/BV1CCC,财报电话会,Acme IR,精确,https://www.youtube.com/watch?v=VID44444444,Acme Q3 Earnings Call\n"
                "2026/12/05,未核对链接应过滤,BV1DDD,https://www.bilibili.com/video/BV1DDD,播客/访谈,Other,需核对,https://www.youtube.com/watch?v=VID55555555,Unverified Clip\n",
                encoding="utf-8",
            )

            proc = subprocess.run(
                [
                    sys.executable,
                    str(self.ingest),
                    "import",
                    str(yt_csv),
                    str(bili_csv),
                    "--library",
                    str(lib_dir),
                    "--since",
                    "2026-10-01",
                    "--exclude-non-podcast",
                    "--replace",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            summary = json.loads(proc.stdout)
            # VID11111111 deduplicated across CSVs + VID33333333 kept; old, earnings call, and unverified excluded
            self.assertEqual(summary["total_items"], 2)

            wl = json.loads((lib_dir / "watchlist.json").read_text(encoding="utf-8"))
            by_id = {it["video_id"]: it for it in wl["items"]}
            self.assertEqual(set(by_id.keys()), {"VID11111111", "VID33333333"})
            # Merged Chinese reference title from Bilibili CSV, raw sponsor description never stored
            self.assertEqual(by_id["VID11111111"]["title_zh"], "AI 前沿访谈（重复ID应合并中文标题）")
            self.assertNotIn("Raw sponsor description", (lib_dir / "watchlist.json").read_text(encoding="utf-8"))

            cat_text = (lib_dir / "CATALOG.md").read_text(encoding="utf-8")
            self.assertIn("VID11111111", cat_text)
            self.assertIn("VID33333333", cat_text)
            self.assertIn("⚡ 可点播生成", cat_text)

            # 2) Test `pick` returns ready-to-run fetch_youtube command
            pick_proc = subprocess.run(
                [sys.executable, str(self.ingest), "pick", "--library", str(lib_dir), "--limit", "2"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(pick_proc.returncode, 0, pick_proc.stderr)
            picks = json.loads(pick_proc.stdout)["picks"]
            self.assertEqual(len(picks), 2)
            self.assertIn("fetch_youtube.py episode", picks[0]["fetch_cmd"])

            # 3) Test search_library surfaces queued watchlist hits honestly labeled as unverified
            srch_proc = subprocess.run(
                [
                    sys.executable,
                    str(SEARCH),
                    "search",
                    "--source",
                    "local",
                    "--local-dir",
                    str(lib_dir),
                    "--query",
                    "Quantum",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(srch_proc.returncode, 0, srch_proc.stderr)
            self.assertIn("可点播生成故事卡（命中精选池）", srch_proc.stdout)
            self.assertIn("Quantum Computing Breakthrough", srch_proc.stdout)
            self.assertIn("生成 #1", srch_proc.stdout)

            # 3b) Test `recommend` command surfaces numbered on-demand recommendations with fetch_cmd in JSON
            rec_proc = subprocess.run(
                [
                    sys.executable,
                    str(SEARCH),
                    "recommend",
                    "--source",
                    "local",
                    "--local-dir",
                    str(lib_dir),
                    "--query",
                    "Quantum",
                    "--format",
                    "json",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(rec_proc.returncode, 0, rec_proc.stderr)
            rec_data = json.loads(rec_proc.stdout)
            self.assertEqual(len(rec_data["on_demand_recommendations"]), 1)
            self.assertIn("fetch_youtube.py episode", rec_data["on_demand_recommendations"][0]["fetch_cmd"])

            # 4) Publish a run matching VID11111111 and verify automatic queued -> published flip
            src_mod = json.loads((EX / "source.json").read_text(encoding="utf-8"))
            src_mod["source_url"] = "https://www.youtube.com/watch?v=VID11111111"
            src_path = root / "source.json"
            src_path.write_text(json.dumps(src_mod, ensure_ascii=False), encoding="utf-8")
            run_dir = root / "run-vid1"
            r_proc = subprocess.run(
                [
                    sys.executable,
                    str(PODCAST),
                    "render",
                    "--source",
                    str(src_path),
                    "--transcript",
                    str(EX / "transcript.md"),
                    "--draft",
                    str(EX / "draft-full.json"),
                    "--out",
                    str(run_dir),
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(r_proc.returncode, 0, r_proc.stderr)

            self.pub.publish_run(
                run_dir,
                lib_dir,
                slug="demo-vid1",
                week="2026-W50",
                editor_note="验证自动翻转待精读状态。",
            )
            wl_after = json.loads((lib_dir / "watchlist.json").read_text(encoding="utf-8"))
            after_by_id = {it["video_id"]: it for it in wl_after["items"]}
            self.assertEqual(after_by_id["VID11111111"]["status"], "published")
            self.assertEqual(after_by_id["VID11111111"]["episode_slug"], "demo-vid1")
            self.assertEqual(after_by_id["VID33333333"]["status"], "on_demand")

            cat_after = (lib_dir / "CATALOG.md").read_text(encoding="utf-8")
            self.assertIn("✅ 已出故事卡", cat_after)
            self.assertIn("episodes/demo-vid1/stories.md", cat_after)
            # Published item is promoted out of the On-Demand pool table (no duplicate row)
            self.assertIn("## 可点播生成池 / On-Demand Story-Card Pool (1)", cat_after)
            # catalog.csv stays 1:1 synced with CATALOG.md in canonical 7-column format
            csv_path = lib_dir / "catalog.csv"
            self.assertTrue(csv_path.exists())
            import csv as _csv
            with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
                reader = _csv.DictReader(fh)
                self.assertEqual(
                    reader.fieldnames,
                    ["date", "channel", "title", "url", "note", "status", "cards"],
                )
                csv_rows = list(reader)
            self.assertEqual(len(csv_rows), 2)
            by_url = {r["url"]: r for r in csv_rows}
            self.assertEqual(by_url["https://www.youtube.com/watch?v=VID11111111"]["status"], "published")
            self.assertEqual(by_url["https://www.youtube.com/watch?v=VID11111111"]["cards"], "episodes/demo-vid1/stories.md")
            self.assertEqual(by_url["https://www.youtube.com/watch?v=VID33333333"]["status"], "on_demand")
            self.assertEqual(by_url["https://www.youtube.com/watch?v=VID33333333"]["cards"], "")

    def test_v06_canonical_roundtrip_minimal_url_csv_and_unified_rules(self):
        rules = import_module_from(ROOT / "scripts" / "catalog_rules.py", "catalog_rules")
        # Unified rule checks: shorts URL, <180s duration, earnings call title all filtered
        self.assertEqual(
            rules.check_filter_rules(
                title="Quick Clip",
                url="https://www.youtube.com/shorts/SHRT1234567",
                video_id="SHRT1234567",
                published_at="2026-12-08",
            ),
            "short_url",
        )
        self.assertEqual(
            rules.check_filter_rules(
                title="Short Teaser",
                url="https://www.youtube.com/watch?v=TEAS1234567",
                video_id="TEAS1234567",
                published_at="2026-12-08",
                duration_sec=90,
            ),
            "too_short",
        )
        self.assertEqual(
            rules.check_filter_rules(
                title="Acme Q4 Earnings Call",
                url="https://www.youtube.com/watch?v=EARN1234567",
                video_id="EARN1234567",
                published_at="2026-12-08",
                duration_sec=3600,
            ),
            "non_podcast",
        )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lib_dir = root / "library"
            # Minimal 1-column URL CSV + canonical 7-column CSV round-trip
            min_csv = root / "urls_only.csv"
            min_csv.write_text(
                "url\n"
                "https://youtu.be/MIN11111111?t=42\n"
                "https://www.youtube.com/shorts/BAD22222222\n",
                encoding="utf-8",
            )
            norm_out = root / "clean.csv"
            n_proc = subprocess.run(
                [sys.executable, str(self.ingest), "normalize", str(min_csv), "--out", str(norm_out)],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(n_proc.returncode, 0, n_proc.stderr)
            n_info = json.loads(n_proc.stdout)
            self.assertEqual(n_info["row_count"], 1)
            self.assertEqual(n_info["columns"], ["date", "channel", "title", "url", "note", "status", "cards"])

            # Feed normalized canonical CSV straight into import without conversion
            i_proc = subprocess.run(
                [sys.executable, str(self.ingest), "import", str(norm_out), "--library", str(lib_dir)],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(i_proc.returncode, 0, i_proc.stderr)
            res = json.loads(i_proc.stdout)
            self.assertEqual(res["imports"][0]["schema"], "canonical")
            self.assertEqual(res["total_items"], 1)
            self.assertIn("https://www.youtube.com/watch?v=MIN11111111", (lib_dir / "catalog.csv").read_text(encoding="utf-8"))
            self.assertIn("https://www.youtube.com/watch?v=MIN11111111", (lib_dir / "CATALOG.md").read_text(encoding="utf-8"))

    def test_v07_local_transcript_without_source_url(self):
        """Local transcripts (source_origin='local_transcript', source_url=None) render, publish, and search without broken '(None)' links."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lib_dir = root / "library"
            src_mod = json.loads((EX / "source.json").read_text(encoding="utf-8"))
            src_mod["source_origin"] = "local_transcript"
            src_mod["source_url"] = None
            src_mod["transcript_url"] = None
            src_path = root / "source.json"
            src_path.write_text(json.dumps(src_mod, ensure_ascii=False), encoding="utf-8")

            run_dir = root / "run-local"
            r_proc = subprocess.run(
                [
                    sys.executable,
                    str(PODCAST),
                    "render",
                    "--source",
                    str(src_path),
                    "--transcript",
                    str(EX / "transcript.md"),
                    "--draft",
                    str(EX / "draft-full.json"),
                    "--out",
                    str(run_dir),
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(r_proc.returncode, 0, r_proc.stderr)
            for fname in ("units.md", "stories.md", "cards.html", "review.md"):
                content = (run_dir / fname).read_text(encoding="utf-8")
                self.assertNotIn("](None)", content)

            self.pub.publish_run(
                run_dir,
                lib_dir,
                slug="local-demo",
                week="2026-W50",
                editor_note="线下讲座本地转写测试。",
            )
            self.assertNotIn("](None)", (lib_dir / "CATALOG.md").read_text(encoding="utf-8"))

            for sub_args in (
                ["search", "--query", "freight"],
                ["weekly", "--basis", "curated", "--week", "2026-W50", "--limit", "1"],
                ["catalog"],
                ["recommend", "--query", "freight"],
            ):
                s_proc = subprocess.run(
                    [sys.executable, str(SEARCH), *sub_args, "--source", "local", "--local-dir", str(lib_dir)],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                self.assertEqual(s_proc.returncode, 0, s_proc.stderr)
                self.assertNotIn("](None)", s_proc.stdout)


class V09Prd32Tests(unittest.TestCase):
    """Comprehensive acceptance tests covering PRD v3.2 T01–T27 & Five-Element themes."""

    @classmethod
    def setUpClass(cls):
        cls.srch = import_module_from(SEARCH, "search_library")
        cls.pub = import_module_from(PUBLISH, "publish_to_library")
        cls.tm = import_module_from(ROOT / "scripts" / "theme_manager.py", "theme_manager")
        cls.dig = import_module_from(ROOT / "scripts" / "digest.py", "digest")
        cls.au = import_module_from(ROOT / "scripts" / "auto_update.py", "auto_update")
        cls.digest_script = ROOT / "scripts" / "digest.py"
        cls.tm_script = ROOT / "scripts" / "theme_manager.py"

    def _build_prd_sample_library(self, lib_dir: Path, *, promote_a: bool = False) -> tuple[dict, dict]:
        """Build exact PRD v3.2 §6.1 fixture A–H (now = 2026-12-16 12:00 Asia/Taipei, W51)."""
        lib_dir.mkdir(parents=True, exist_ok=True)
        eps_dir = lib_dir / "episodes"
        eps_dir.mkdir(exist_ok=True)

        def write_pkg(slug: str, title: str, url: str, pub_at: str) -> dict:
            ep_d = eps_dir / slug
            ep_d.mkdir(parents=True, exist_ok=True)
            pkg = {
                "schema_version": "2.0",
                "status": "draft",
                "sources": [
                    {
                        "source_id": slug,
                        "original_title": title,
                        "platform": "YouTube · Demo Channel",
                        "source_url": url,
                        "source_published_at": pub_at,
                        "material_scope": "full_episode",
                    }
                ],
                "claims": [
                    {
                        "claim_id": "C1",
                        "paragraph": "P1",
                        "speaker": "Host",
                        "excerpt": "Real verified excerpt",
                        "time": "01:00",
                        "jump_url": f"{url}&t=60s",
                    }
                ],
                "question_cards": [],
                "narrative_cards": [
                    {
                        "story_id": f"{slug}-s1",
                        "series_order": 1,
                        "revision": 1,
                        "locale": "zh",
                        "editorial_title": f"{title} 故事卡",
                        "core_question": "核心问题？",
                        "source_question_ids": [],
                        "topic_tags": ["AI"],
                        "stages": [
                            {"stage": st, "preview": f"第{i}句预览内容用于测试展示。", "body": f"第{i}段正文。", "claim_ids": ["C1"]}
                            for i, st in enumerate(("start", "obstacle", "conflict", "turn", "development"), 1)
                        ],
                    },
                    {
                        "story_id": f"{slug}-s1",
                        "series_order": 1,
                        "revision": 1,
                        "locale": "en",
                        "editorial_title": f"{title} Story",
                        "core_question": "Core question?",
                        "source_question_ids": [],
                        "topic_tags": ["AI"],
                        "stages": [
                            {"stage": st, "preview": f"Stage {i} verified preview line for digest display.", "body": f"Stage {i} body.", "claim_ids": ["C1"]}
                            for i, st in enumerate(("start", "obstacle", "conflict", "turn", "development"), 1)
                        ],
                    },
                ],
            }
            (ep_d / "package.json").write_text(json.dumps(pkg, ensure_ascii=False), encoding="utf-8")
            (ep_d / "stories.md").write_text("# Story\n", encoding="utf-8")
            return {
                "id": slug,
                "episode_slug": slug,
                "source_id": slug,
                "original_title": title,
                "title_zh": None,
                "platform": "YouTube · Demo Channel",
                "source_url": url,
                "published_at": pub_at,
                "week": "2026-W51",
                "review_status": "reviewed",
                "files": {"package": f"episodes/{slug}/package.json", "stories": f"episodes/{slug}/stories.md"},
                "story_summaries": [{"story_id": f"{slug}-s1", "title_zh": f"{title} 故事卡", "tags": ["AI"]}],
                "question_summaries": [],
            }

        episodes = [
            write_pkg("B", "Enterprise AI Evaluation", "https://www.youtube.com/watch?v=VIDBBBBBBBB", "2026-12-16"),
            write_pkg("C", "Consumer Product Design", "https://www.youtube.com/watch?v=VIDCCCCCCCC", "2026-12-15"),
            write_pkg("D", "Enterprise AI GTM Deep Dive", "https://www.youtube.com/watch?v=VIDDDDDDDDD", "2026-12-13"),
        ]
        if promote_a:
            episodes.append(
                write_pkg("A", "Enterprise AI GTM Playbook", "https://www.youtube.com/watch?v=VIDAAAAAAAA", "2026-12-14")
            )

        wl_items = [
            {
                "id": "A",
                "video_id": "VIDAAAAAAAA",
                "youtube_url": "https://www.youtube.com/watch?v=VIDAAAAAAAA",
                "title": "Enterprise AI GTM Playbook",
                "title_zh": None,
                "channel": "Channel A",
                "published_at": "2026-12-14",
                "status": "on_demand",
            },
            {
                "id": "E",
                "video_id": "VIDEEEEEEEE",
                "youtube_url": "https://www.youtube.com/watch?v=VIDEEEEEEEE",
                "title": "Enterprise AI GTM Archive",
                "title_zh": None,
                "channel": "Channel E",
                "published_at": "2026-11-26",
                "status": "on_demand",
            },
            {
                "id": "F",
                "video_id": "VIDFFFFFFFF",
                "youtube_url": "https://www.youtube.com/watch?v=VIDFFFFFFFF",
                "title": "Enterprise AI Unknown Date",
                "title_zh": None,
                "channel": "Channel F",
                "published_at": "",
                "status": "on_demand",
            },
            {
                "id": "G",
                "video_id": "VIDGGGGGGGG",
                "youtube_url": "https://www.youtube.com/watch?v=VIDGGGGGGGG",
                "title": "Enterprise AI Future Stream",
                "title_zh": None,
                "channel": "Channel G",
                "published_at": "2026-12-16T13:00:00+08:00",
                "status": "on_demand",
            },
            {
                "id": "H",
                "video_id": "VIDHHHHHHHH",
                "youtube_url": "https://www.youtube.com/watch?v=VIDHHHHHHHH",
                "title": "GTM Strategy Fundamentals",
                "title_zh": None,
                "channel": "Channel H",
                "published_at": "2026-12-13T16:00:00Z",
                "status": "on_demand",
            },
        ]
        index_doc = {
            "schema_version": "3.1",
            "updated_at": "2026-12-16T04:00:00+00:00",
            "latest_week": "2026-W51",
            "weeks": ["2026-W51"],
            "episode_count": len(episodes),
            "episodes": episodes,
            "all_tags": ["AI"],
        }
        wl_doc = {
            "schema_version": "2.0",
            "updated_at": "2026-12-16T04:00:00+00:00",
            "items": wl_items,
        }
        (lib_dir / "index.json").write_text(json.dumps(index_doc, ensure_ascii=False), encoding="utf-8")
        (lib_dir / "watchlist.json").write_text(json.dumps(wl_doc, ensure_ascii=False), encoding="utf-8")
        return index_doc, wl_doc

    def _run_weekly(self, lib_dir: Path, extra_args: list[str], *, user_dir: Path | None = None, fmt: str = "json") -> subprocess.CompletedProcess:
        cmd = [
            sys.executable, str(SEARCH), "weekly",
            "--source", "local",
            "--local-dir", str(lib_dir),
            "--tz", "Asia/Taipei",
            "--now", "2026-12-16T12:00:00+08:00",
            "--format", fmt,
            *extra_args,
        ]
        if user_dir:
            cmd.extend(["--user-dir", str(user_dir)])
        else:
            cmd.append("--no-user-profile")
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10)

    def test_T01_to_T15_weekly_ranking_dates_and_fallbacks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lib_dir = root / "library"
            udir = root / "user"
            self._build_prd_sample_library(lib_dir)

            # T01: 推荐本周播客，关注企业 AI、GTM -> A, B, H (A=#1 on_demand, B=#2 published)
            p1 = self._run_weekly(lib_dir, ["--query", "企业 AI,GTM"])
            self.assertEqual(p1.returncode, 0, p1.stderr)
            d1 = json.loads(p1.stdout)
            self.assertEqual([x["id"] for x in d1["items"]], ["A", "B", "H"])
            self.assertEqual(d1["items"][0]["status"], "on_demand")
            self.assertEqual(d1["items"][1]["status"], "published")
            self.assertEqual(d1["expanded_item"]["rank"], 2)

            # T02: 无偏好查本周 -> B, C, A, H (A/H tied on 12-14 -> ID asc)
            p2 = self._run_weekly(lib_dir, [])
            d2 = json.loads(p2.stdout)
            self.assertEqual([x["id"] for x in d2["items"]], ["B", "C", "A", "H"])

            # T03 & T04: 保存 GTM 偏好；本次指定消费产品仅出 C 且不改配置；查本周分匹配区 A,H 与其他区 B,C 共 4 期
            self.dig.manage_profile("set-interests", user_dir=udir, interests=["GTM"])
            p3 = self._run_weekly(lib_dir, ["--query", "消费产品"], user_dir=udir)
            d3 = json.loads(p3.stdout)
            self.assertEqual([x["id"] for x in d3["items"]], ["C"])
            self.assertEqual(self.dig.load_user_config(udir)["profile"]["interests"], ["GTM"])

            p4 = self._run_weekly(lib_dir, [], user_dir=udir)
            d4 = json.loads(p4.stdout)
            self.assertEqual([x["id"] for x in d4["items"]], ["A", "H", "B", "C"])
            self.assertEqual([x["section"] for x in d4["items"]], ["matched", "matched", "other_new", "other_new"])
            self.assertEqual([x["rank"] for x in d4["items"]], [1, 2, 3, 4])

            # T05: 本周同时涉及企业 AI 与 GTM -> 仅 A
            p5 = self._run_weekly(lib_dir, ["--query", "企业 AI,GTM", "--match", "all"])
            self.assertEqual([x["id"] for x in json.loads(p5.stdout)["items"]], ["A"])

            # T06: 本周精选，无偏好 -> B, C, D；D 显示 2026-12-13 发布 · 2026-W51 精选
            p6_json = self._run_weekly(lib_dir, ["--basis", "curated", "--week", "2026-W51"])
            self.assertEqual([x["id"] for x in json.loads(p6_json.stdout)["items"]], ["B", "C", "D"])
            p6_md = self._run_weekly(lib_dir, ["--basis", "curated", "--week", "2026-W51"], fmt="markdown")
            self.assertIn("2026-12-13 发布 · 2026-W51 精选", p6_md.stdout)

            # T07: 近 7 天，关注企业 AI、GTM -> A, D, B, H (E excluded)
            p7 = self._run_weekly(lib_dir, ["--window", "7d", "--query", "企业 AI,GTM"])
            self.assertEqual([x["id"] for x in json.loads(p7.stdout)["items"]], ["A", "D", "B", "H"])

            # T08: A 转成品且保留旧点播记录 -> 去重且顺序仍为 A, B, H，动作从 生成 #1 变 看 #1
            lib_promoted = root / "lib_promoted"
            self._build_prd_sample_library(lib_promoted, promote_a=True)
            p8 = self._run_weekly(lib_promoted, ["--query", "企业 AI,GTM"])
            d8 = json.loads(p8.stdout)
            self.assertEqual([x["id"] for x in d8["items"]], ["A", "B", "H"])
            self.assertEqual(d8["items"][0]["status"], "published")
            self.assertEqual(d8["items"][0]["action"], "看 #1")

            # T09: 本周医药 -> no_topic_match；空本周 -> empty_window；均不跨周
            p9a = self._run_weekly(lib_dir, ["--query", "医药"])
            d9a = json.loads(p9a.stdout)
            self.assertEqual(d9a["items"], [])
            self.assertEqual(d9a["empty_reason"], "no_topic_match")

            # T10: F(未知), G(未来) 不进，H(UTC周一0点) 进
            all_w51_ids = [x["id"] for x in d2["items"]]
            self.assertNotIn("F", all_w51_ids)
            self.assertNotIn("G", all_w51_ids)
            self.assertIn("H", all_w51_ids)

            # T11: 离线回退 / 缺失点播索引 / 全部不可用
            p11_off = subprocess.run(
                [
                    sys.executable, str(SEARCH), "weekly",
                    "--source", "auto",
                    "--remote-base", "http://127.0.0.1:1/unreachable",
                    "--local-dir", str(lib_dir),
                    "--tz", "Asia/Taipei",
                    "--now", "2026-12-16T12:00:00+08:00",
                    "--no-user-profile",
                    "--format", "json",
                ],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(p11_off.returncode, 0)
            self.assertEqual(json.loads(p11_off.stdout)["source_used"], "local_fallback")

            lib_no_wl = root / "lib_no_wl"
            lib_no_wl.mkdir()
            shutil.copy2(lib_dir / "index.json", lib_no_wl / "index.json")
            p11_part = self._run_weekly(lib_no_wl, ["--no-expand"])
            d11_part = json.loads(p11_part.stdout)
            self.assertTrue(d11_part["partial_data"])
            self.assertEqual(d11_part["missing_sources"], ["watchlist"])
            self.assertEqual([x["id"] for x in d11_part["items"]], ["B", "C"])

            lib_empty = root / "lib_empty"
            lib_empty.mkdir()
            p11_fail = self._run_weekly(lib_empty, [])
            self.assertNotEqual(p11_fail.returncode, 0)

            # T12: Markdown 与 JSON 顺序一致，#1 绑定 A 且无编造正文
            p12_md = self._run_weekly(lib_dir, ["--query", "企业 AI,GTM"], fmt="markdown")
            self.assertLess(p12_md.stdout.index("#1　[Enterprise AI GTM Playbook]"), p12_md.stdout.index("#2　[Enterprise AI Evaluation]"))
            self.assertLess(p12_md.stdout.index("#2　[Enterprise AI Evaluation]"), p12_md.stdout.index("#3　[GTM Strategy Fundamentals]"))
            self.assertIn("生成 #1", p12_md.stdout)
            self.assertIn("展开 #2 现货双语故事卡", p12_md.stdout)

            # T13: 指定空历史周 -> 不回退
            p13 = self._run_weekly(lib_dir, ["--basis", "curated", "--week", "2026-W01"])
            d13 = json.loads(p13.stdout)
            self.assertEqual(d13["items"], [])
            self.assertEqual(d13["target_week"], "2026-W01")

            # T14: 2027-01-01 -> ISO 2026-W53 (12-28 IN, 12-27 OUT)
            lib_iso = root / "lib_iso"
            lib_iso.mkdir()
            (lib_iso / "index.json").write_text(json.dumps({"episodes": []}), encoding="utf-8")
            (lib_iso / "watchlist.json").write_text(
                json.dumps(
                    {
                        "items": [
                            {"id": "DEC28", "video_id": "VID28282828", "youtube_url": "https://www.youtube.com/watch?v=VID28282828", "title": "In W53", "channel": "Ch", "published_at": "2026-12-28", "status": "on_demand"},
                            {"id": "DEC27", "video_id": "VID27272727", "youtube_url": "https://www.youtube.com/watch?v=VID27272727", "title": "Out W52", "channel": "Ch", "published_at": "2026-12-27", "status": "on_demand"},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            p14 = subprocess.run(
                [sys.executable, str(SEARCH), "weekly", "--source", "local", "--local-dir", str(lib_iso), "--tz", "Asia/Taipei", "--now", "2027-01-01T12:00:00+08:00", "--no-user-profile", "--format", "json"],
                capture_output=True, text=True, timeout=10,
            )
            d14 = json.loads(p14.stdout)
            self.assertEqual(d14["target_week"], "2026-W53")
            self.assertEqual([x["id"] for x in d14["items"]], ["DEC28"])

            # T15: 真实仓库 Lulu (2025-09-24, 2026-W50 精选) -> 仅在精选可见，不在 W50 新发布
            real_lib = ROOT / "library"
            p15_cur = subprocess.run(
                [sys.executable, str(SEARCH), "weekly", "--basis", "curated", "--week", "2026-W50", "--limit", "30", "--no-expand", "--source", "local", "--local-dir", str(real_lib), "--no-user-profile", "--format", "json"],
                capture_output=True, text=True, timeout=10,
            )
            cur_slugs = [x["episode_slug"] for x in json.loads(p15_cur.stdout)["items"]]
            self.assertIn("uncapped-25-lulu", cur_slugs)

            p15_pub = subprocess.run(
                [sys.executable, str(SEARCH), "weekly", "--basis", "published", "--week", "2026-W50", "--limit", "30", "--no-expand", "--source", "local", "--local-dir", str(real_lib), "--now", "2026-12-13T23:00:00+08:00", "--no-user-profile", "--format", "json"],
                capture_output=True, text=True, timeout=10,
            )
            pub_slugs = [x["episode_slug"] for x in json.loads(p15_pub.stdout)["items"]]
            self.assertNotIn("uncapped-25-lulu", pub_slugs)

    def test_T16_T17_T20_T21_T22_subscriptions_digests_and_dst(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lib_dir = root / "library"
            self._build_prd_sample_library(lib_dir)
            lib_before = sorted((p.name, p.stat().st_mtime_ns) for p in lib_dir.rglob("*") if p.is_file())

            # T16: 两人各自时区订阅，无公共库写入
            u1, u2 = root / "u1", root / "u2"
            s1 = self.dig.configure_subscription(user_dir=u1, weekday="mon", hhmm="08:00", tz_name="Asia/Taipei", now_dt=self.srch.resolve_now("2026-12-15T10:00:00+08:00", self.srch.resolve_timezone("Asia/Taipei")))
            s2 = self.dig.configure_subscription(user_dir=u2, weekday="fri", hhmm="18:00", tz_name="America/New_York", now_dt=self.srch.resolve_now("2026-12-15T10:00:00-05:00", self.srch.resolve_timezone("America/New_York")))
            self.assertEqual(s1["status"], "active")
            self.assertEqual(s2["status"], "active")
            self.assertIn("+08:00", s1["next_run_at"])
            self.assertIn("-05:00", s2["next_run_at"])

            self.dig.manage_profile("set-interests", user_dir=u1, interests=["企业 AI", "GTM"])
            # T17: 试读不占周配额；暂停/取消不交付；单计划
            prev_res = self.dig.run_digest(user_dir=u1, preview=True, source_mode="local", local_dir=lib_dir, now_str="2026-12-16T12:00:00+08:00")
            self.assertEqual(prev_res["status"], "preview")
            self.assertTrue(Path(prev_res["html_path"]).exists())
            self.assertTrue(Path(prev_res["markdown_path"]).exists())

            # T21: #1 为点播(A)，#2 为成品(D, 在 7d 窗口内 2 项匹配) — 保留原排名，#1 无编造故事，#2 有预览与回听
            self.assertEqual([x["id"] for x in prev_res["items"][:2]], ["A", "D"])
            self.assertIsNone(prev_res["items"][0]["preview"])
            self.assertIsNotNone(prev_res["items"][1]["preview"])
            self.assertIn("t=60s", prev_res["items"][1]["preview"]["jump_url"])

            # 正式交付一次，随后同周重复触发跳过 (T20)
            deliv = self.dig.run_digest(user_dir=u1, preview=False, source_mode="local", local_dir=lib_dir, now_str="2026-12-16T12:00:00+08:00")
            self.assertEqual(deliv["status"], "delivered")
            dup = self.dig.run_digest(user_dir=u1, preview=False, source_mode="local", local_dir=lib_dir, now_str="2026-12-16T12:05:00+08:00")
            self.assertEqual(dup["status"], "skipped_duplicate")

            # Pause -> skipped_inactive; Resume -> active; Cancel -> releases task_id & keeps history
            self.dig.transition_subscription("pause", user_dir=u1)
            paused_run = self.dig.run_digest(user_dir=u1, preview=False, source_mode="local", local_dir=lib_dir, now_str="2026-12-23T08:00:00+08:00")
            self.assertEqual(paused_run["status"], "skipped_inactive")
            self.dig.transition_subscription("resume", user_dir=u1)
            canc = self.dig.transition_subscription("cancel", user_dir=u1)
            self.assertIsNone(canc["task_id"])
            self.assertTrue(Path(deliv["html_path"]).exists())

            # T20: 缺少调度权限不显示启用成功；DST 跳过时间顺延；无可用库报 failed
            no_sched = self.dig.configure_subscription(user_dir=root / "u_nosched", scheduler_mode="none")
            self.assertEqual(no_sched["status"], "not_enabled")
            spring_dt = self.dig.compute_next_run(6, 2, 30, "America/New_York", after_dt=self.srch.resolve_now("2026-03-07T12:00:00-05:00", self.srch.resolve_timezone("America/New_York")))
            self.assertEqual((spring_dt.month, spring_dt.day, spring_dt.hour), (3, 8, 3))
            empty_dir = root / "no_lib"
            empty_dir.mkdir()
            failed_res = self.dig.run_digest(user_dir=u2, preview=False, source_mode="local", local_dir=empty_dir, now_str="2026-12-16T12:00:00-05:00")
            self.assertEqual(failed_res["status"], "failed")
            self.assertEqual(failed_res["retry_after_minutes"], [15, 60])

            # T22: 同日发送后补录进独立 catchup_items（不计入新增；严格自然周不附加）
            u3 = root / "u3"
            self.dig.configure_subscription(user_dir=u3, weekday="wed", hhmm="08:00", tz_name="Asia/Taipei", window="7d")
            self.dig.run_digest(user_dir=u3, preview=False, source_mode="local", local_dir=lib_dir, now_str="2026-12-16T08:00:00+08:00")
            # Next week run (2026-12-23): G published 2026-12-16T13:00+08:00 (after Dec 16 08:00 send, outside Dec 17..23 7d window)
            wk2 = self.dig.run_digest(user_dir=u3, preview=False, source_mode="local", local_dir=lib_dir, now_str="2026-12-23T08:00:00+08:00")
            self.assertEqual([c["stable_id"] for c in wk2["catchup_items"]], ["G"])
            self.assertEqual(wk2["header"]["total_items"], 0)
            wk_strict = self.dig.run_digest(user_dir=u3, preview=True, source_mode="local", local_dir=lib_dir, now_str="2026-12-23T08:00:00+08:00", window_override="week")
            self.assertEqual(wk_strict["catchup_items"], [])

            # Verify zero writes to public library (T16/T27)
            lib_after = sorted((p.name, p.stat().st_mtime_ns) for p in lib_dir.rglob("*") if p.is_file())
            self.assertEqual(lib_before, lib_after)

    def test_T18_T19_maintainer_staged_auto_update_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lib_dir = root / "library"
            state_dir = root / "maintainer_state"
            run_ok1 = root / "run-ok1"
            run_ok2 = root / "run-ok2"
            run_part = root / "run-part"

            for idx, rdir in enumerate((run_ok1, run_ok2), 1):
                src = json.loads((EX / "source.json").read_text(encoding="utf-8"))
                src["source_id"] = f"auto-ep-{idx}"
                src["source_url"] = f"https://www.youtube.com/watch?v=AUTO000000{idx}"
                sp = root / f"src{idx}.json"
                sp.write_text(json.dumps(src, ensure_ascii=False), encoding="utf-8")
                dr = json.loads((EX / "draft-full.json").read_text(encoding="utf-8"))
                dr["source_id"] = f"auto-ep-{idx}"
                if isinstance(dr.get("series"), dict):
                    dr["series"]["source_id"] = f"auto-ep-{idx}"
                for c in dr["claims"]:
                    c["source_id"] = f"auto-ep-{idx}"
                dp = root / f"dr{idx}.json"
                dp.write_text(json.dumps(dr, ensure_ascii=False), encoding="utf-8")
                proc = subprocess.run(
                    [sys.executable, str(PODCAST), "render", "--source", str(sp), "--transcript", str(EX / "transcript.md"), "--draft", str(dp), "--out", str(rdir)],
                    capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)

            # Create an incomplete/partial run
            shutil.copytree(run_ok1, run_part)
            r_meta = json.loads((run_part / "run.json").read_text(encoding="utf-8"))
            r_meta["partial"] = True
            (run_part / "run.json").write_text(json.dumps(r_meta), encoding="utf-8")

            cands = [
                {"run_dir": str(run_ok1), "slug": "auto-ep-1", "allow_auto_publish": True, "editor_note": "ok1"},
                {"run_dir": str(run_ok2), "slug": "auto-ep-2", "allow_auto_publish": True, "editor_note": "ok2"},
                {"run_dir": str(run_part), "slug": "auto-ep-part", "allow_auto_publish": True, "editor_note": "part"},
            ]

            # T19a: Unauthorized write rejected, library untouched
            unauth = self.au.run_auto_update(candidates=cands, library_dir=lib_dir, state_dir=state_dir, week="2026-W51", authorized=False)
            self.assertEqual(unauth["status"], "rejected_unauthorized")
            self.assertFalse(lib_dir.exists())

            # T19b: Default review_queue holds drafts in pending_review
            held = self.au.run_auto_update(candidates=cands, library_dir=lib_dir, state_dir=state_dir, week="2026-W51", authorized=True, publish_policy="review_queue")
            self.assertEqual(held["status"], "no_changes")
            self.assertEqual(len(held["pending_review"]), 2)
            self.assertEqual(len(held["skipped"]), 1)

            # T18: Authorized allowlist_auto_publish publishes 2 valid, skips 1 incomplete
            ok = self.au.run_auto_update(
                candidates=cands, library_dir=lib_dir, state_dir=state_dir,
                week="2026-W51", authorized=True, publish_policy="allowlist_auto_publish",
            )
            self.assertEqual(ok["status"], "published")
            self.assertEqual([x["slug"] for x in ok["published"]], ["auto-ep-1", "auto-ep-2"])
            self.assertTrue(all(x["review_status"] == "auto_approved" for x in ok["published"]))
            self.assertEqual(ok["skipped"][0]["reason"], "incomplete_transcript")

            # T19c: Hygiene violation triggers atomic rollback preserving existing library
            run_bad = root / "run-bad"
            shutil.copytree(run_ok1, run_bad)
            (run_bad / "stories.md").write_text("Leaked ARYASHRI private studio text\n", encoding="utf-8")
            rb = self.au.run_auto_update(
                candidates=[{"run_dir": str(run_bad), "slug": "bad-ep", "allow_auto_publish": True}],
                library_dir=lib_dir, state_dir=state_dir, week="2026-W51",
                authorized=True, publish_policy="allowlist_auto_publish",
            )
            self.assertEqual(rb["status"], "rolled_back")
            idx_after = json.loads((lib_dir / "index.json").read_text(encoding="utf-8"))
            self.assertEqual(idx_after["episode_count"], 2)

    def test_T23_to_T27_five_element_themes_sync_rollback_a11y_and_privacy(self):
        # T23: Verify reading-themes.json (3 sets × 5 elements = 15 mineral accents) + offline switching without mutating package.json
        ver = self.tm.verify_manifest(ROOT / "templates")
        self.assertTrue(ver["valid"])
        self.assertEqual(ver["verified_count"], 15)
        self.assertEqual(ver["default"], "song-metal")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            udir = root / "user"
            run_dir = root / "run-wood"
            proc = subprocess.run(
                [sys.executable, str(PODCAST), "render", "--theme", "song-wood", "--source", str(EX / "source.json"), "--transcript", str(EX / "transcript.md"), "--draft", str(EX / "draft-full.json"), "--out", str(run_dir)],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            html_wood = (run_dir / "cards.html").read_text(encoding="utf-8")
            pkg_hash_before = self.tm.sha256_file(run_dir / "package.json")

            # All 3 sets (A/B/C), 5 dots, and calibrated light/dark mineral hexes embedded offline
            self.assertIn('data-initial="song-wood" data-auto="false"', html_wood)
            self.assertEqual(html_wood.count('<option value="'), 3)
            self.assertEqual(html_wood.count('class="fp-dot"'), 5)
            for hex_marker in ("#7D6333", "#856A36", "#B89A60", "#2F5D46", "#3A7156", "#8A5A16", "#A13E5D", "#565E68", "#8F4742"):
                self.assertIn(hex_marker, html_wood)

            # T26: Minimal warm-paper layout, inline picker (no dialog modal), symmetric theme toggle, evidence drawer
            self.assertNotIn("<dialog", html_wood)
            self.assertIn("🌙 深色", html_wood)
            self.assertIn("☀️ 浅色", html_wood)
            self.assertIn("<details class=\"fp-sources\"", html_wood)

            # Save water theme in Tibet set -> next digest uses tibet-water while package hash stays untouched (T23)
            self.tm.set_user_theme_preference("water", landscape="tibet", user_dir=udir)
            self.assertEqual(self.dig.load_user_config(udir)["output"]["theme"], "tibet-water")
            lib_dir = root / "lib_t23"
            self._build_prd_sample_library(lib_dir)
            d_res = self.dig.run_digest(user_dir=udir, preview=True, source_mode="local", local_dir=lib_dir, now_str="2026-12-16T12:00:00+08:00")
            dig_html = Path(d_res["html_path"]).read_text(encoding="utf-8")
            self.assertIn('data-initial="tibet-water"', dig_html)
            self.assertEqual(pkg_hash_before, self.tm.sha256_file(run_dir / "package.json"))

            # T24: Incremental sync updates ONLY changed song-wood palette, reuses the other 14
            src_tpl = root / "remote_templates"
            src_tpl.mkdir()
            for fn in ("reading-themes.json", "reading.css", "reading-picker.html"):
                shutil.copy2(ROOT / "templates" / fn, src_tpl / fn)
            s_init = self.tm.sync_themes(src_tpl, user_dir=udir)
            self.assertEqual(s_init["status"], "updated")
            self.assertEqual(len(s_init["updated_palettes"]), 15)

            m_doc = json.loads((src_tpl / "reading-themes.json").read_text(encoding="utf-8"))
            m_doc["themes"]["song-wood"]["name"] = "竹影青苔 · 精调"
            (src_tpl / "reading-themes.json").write_text(json.dumps(m_doc, ensure_ascii=False, indent=2), encoding="utf-8")

            s_inc = self.tm.sync_themes(src_tpl, user_dir=udir)
            self.assertEqual(s_inc["status"], "updated")
            self.assertEqual(s_inc["updated_palettes"], ["song-wood"])
            self.assertEqual(len(s_inc["reused_palettes"]), 14)

            # T25: Corrupted dark/light contrast or incompatible min_renderer_version fall back safely; legacy user preserved
            m_doc["themes"]["song-wood"]["dark_text"] = "#1D1B18"  # contrast 1:1 on dark card -> rejected
            (src_tpl / "reading-themes.json").write_text(json.dumps(m_doc, ensure_ascii=False, indent=2), encoding="utf-8")
            s_bad = self.tm.sync_themes(src_tpl, user_dir=udir)
            self.assertTrue(s_bad["fallback_used"])
            self.assertEqual(s_bad["fallback_source"], "previous_cache")

            m_doc["themes"]["song-wood"]["dark_text"] = "#64A585"
            m_doc["min_renderer_version"] = "9.9"
            (src_tpl / "reading-themes.json").write_text(json.dumps(m_doc, ensure_ascii=False, indent=2), encoding="utf-8")
            s_incompat = self.tm.sync_themes(src_tpl, user_dir=udir)
            self.assertTrue(s_incompat["fallback_used"])
            self.assertEqual(s_incompat["fallback_source"], "previous_cache")

            u_leg = root / "u_legacy"
            self.tm.set_user_theme_preference("warm-editorial", user_dir=u_leg)
            run_leg = root / "run-leg"
            subprocess.run(
                [sys.executable, str(PODCAST), "render", "--user-dir", str(u_leg), "--source", str(EX / "source.json"), "--transcript", str(EX / "transcript.md"), "--draft", str(EX / "draft-full.json"), "--out", str(run_leg)],
                check=True, capture_output=True, text=True, timeout=10,
            )
            self.assertNotIn("data-set-select", (run_leg / "cards.html").read_text(encoding="utf-8"))

        # T27: Privacy & copyright audit on public repo library/ & templates/
        forbidden_re = re.compile(r"aryashri|@shopify\.com|<your-username>|\[Your Name|\[\[FILL|<!-- EDIT|\]\(None\)", re.IGNORECASE)
        for sub_dir in (ROOT / "library", ROOT / "templates"):
            for fp in sub_dir.rglob("*"):
                if not fp.is_file():
                    continue
                self.assertNotIn(fp.suffix.lower(), {".vtt", ".srt", ".txt", ".docx", ".pdf", ".epub"}, f"Raw file in {fp}")
                txt = fp.read_text(encoding="utf-8", errors="ignore")
                self.assertIsNone(forbidden_re.search(txt), f"Forbidden string in {fp}")

    def test_v015_bilibili_and_xiaoyuzhou_multiplatform_pipeline(self):
        """Native Bilibili + Xiaoyuzhou metadata parsing, CSV ingest, search/weekly merge, and promotion."""
        cn = import_module_from(ROOT / "scripts" / "fetch_cn_podcast.py", "fetch_cn_podcast")
        ingest_mod = import_module_from(ROOT / "scripts" / "ingest_csv.py", "ingest_csv_mp")
        pub_mod = import_module_from(ROOT / "scripts" / "publish_to_library.py", "pub_mp")
        search_mod = import_module_from(ROOT / "scripts" / "search_library.py", "search_mp")

        # 1) Offline Xiaoyuzhou episode & podcast homepage HTML parsing
        xyz_eid = "674d1234567890abcdef1234"
        xyz_ep_html = (
            '<html><head><script id="__NEXT_DATA__" type="application/json">'
            + json.dumps(
                {
                    "props": {
                        "pageProps": {
                            "episode": {
                                "eid": xyz_eid,
                                "title": "深度对谈：AI Agent 与开源模型",
                                "pubDate": "2026-12-24T01:00:00.000Z",
                                "duration": 3600,
                                "image": {"picUrl": "https://image.xyzcdn.net/ep-cover.jpg"},
                                "podcast": {
                                    "pid": "600000000000000000000001",
                                    "title": "科技早知道",
                                    "author": "主播甲",
                                },
                            }
                        }
                    }
                },
                ensure_ascii=False,
            )
            + "</script></head></html>"
        )
        ep_meta = cn.parse_xiaoyuzhou_episode_html(xyz_ep_html, f"https://www.xiaoyuzhoufm.com/episode/{xyz_eid}")
        self.assertEqual(ep_meta["platform_type"], "xiaoyuzhou")
        self.assertEqual(ep_meta["published_at"], "2026-12-24")
        self.assertEqual(ep_meta["channel"], "小宇宙 · 科技早知道")
        self.assertEqual(ep_meta["cover_url"], "https://image.xyzcdn.net/ep-cover.jpg")

        xyz_pod_html = (
            '<html><head><script id="__NEXT_DATA__" type="application/json">'
            + json.dumps(
                {
                    "props": {
                        "pageProps": {
                            "podcast": {
                                "pid": "600000000000000000000001",
                                "title": "科技早知道",
                                "image": {"picUrl": "https://image.xyzcdn.net/pod.jpg"},
                                "episodes": [
                                    {"eid": xyz_eid, "title": "深度对谈：AI Agent 与开源模型", "pubDate": "2026-12-24T01:00:00.000Z", "duration": 3600},
                                    {"eid": "674d1234567890abcdef9999", "title": "30秒预告", "pubDate": "2026-12-25T01:00:00.000Z", "duration": 30},
                                ],
                            }
                        }
                    }
                },
                ensure_ascii=False,
            )
            + "</script></head></html>"
        )
        pod_meta, pod_eps = cn.parse_xiaoyuzhou_podcast_html(xyz_pod_html, "https://www.xiaoyuzhoufm.com/podcast/600000000000000000000001")
        kept_xyz, skipped_xyz = cn.filter_fetched_episodes(pod_eps)
        self.assertEqual(pod_meta["show_name"], "科技早知道")
        self.assertEqual(len(kept_xyz), 1)
        self.assertEqual(skipped_xyz.get("too_short"), 1)

        # 2) Offline Bilibili view & space JSON parsing
        bili_bvid = "BV1xx411c7mD"
        bili_meta = cn.parse_bilibili_view_json(
            {
                "code": 0,
                "data": {
                    "bvid": bili_bvid,
                    "cid": 123456,
                    "title": "硅谷101：多模态芯片与算力新周期",
                    "pubdate": 1798156800,  # 2026-12-25 UTC+8
                    "duration": 2700,
                    "pic": "http://i0.hdslb.com/bfs/archive/demo.jpg",
                    "owner": {"name": "硅谷101"},
                },
            }
        )
        self.assertEqual(bili_meta["platform_type"], "bilibili")
        self.assertEqual(bili_meta["cover_url"], "https://i0.hdslb.com/bfs/archive/demo.jpg")
        self.assertEqual(bili_meta["channel"], "B站 · 硅谷101")

        # 3) Pure-stdlib .docx staging + CSV ingest + pick + search + weekly + publish promotion
        import zipfile as _zf
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lib_dir = root / "library"
            lib_dir.mkdir(parents=True)
            (lib_dir / "index.json").write_text(
                json.dumps({"schema_version": "3.1", "episode_count": 0, "total_question_cards": 0, "total_narrative_cards": 0, "weeks": [], "all_tags": [], "episodes": []}),
                encoding="utf-8",
            )

            # Build a tiny valid .docx to verify stdlib extraction
            docx_path = root / "demo.docx"
            doc_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>第一段访谈原文。</w:t></w:r></w:p>'
                '<w:p><w:r><w:t>第二段访谈原文。</w:t></w:r></w:p></w:body></w:document>'
            )
            with _zf.ZipFile(docx_path, "w") as zf:
                zf.writestr("word/document.xml", doc_xml)

            ws_report = cn.write_episode_workspace(ep_meta, root / "work-xyz", source_id="xyz-demo", transcript_path=docx_path)
            self.assertEqual(ws_report["status"], "ready_for_prepare")
            staged_txt = Path(ws_report["transcript_path"]).read_text(encoding="utf-8")
            self.assertIn("第一段访谈原文。", staged_txt)
            self.assertIn("第二段访谈原文。", staged_txt)

            # Write canonical CN CSV & ingest into library
            cn_csv = cn.write_cn_catalog_csv(root / "cn_eps.csv", [ep_meta, bili_meta])
            imp = ingest_mod.ingest_csvs([cn_csv], lib_dir)
            self.assertEqual(imp["total_items"], 2)
            self.assertEqual(imp["queued_count"], 2)

            wl = json.loads((lib_dir / "watchlist.json").read_text(encoding="utf-8"))
            self.assertEqual({it["platform"] for it in wl["items"]}, {"xiaoyuzhou", "bilibili"})
            picks = ingest_mod.pick_next(lib_dir, limit=2)
            self.assertEqual(len(picks), 2)
            self.assertTrue(all("fetch_cn_podcast.py episode" in p["fetch_cmd"] for p in picks))

            # Weekly recommendation surfaces native Bilibili & Xiaoyuzhou items cleanly
            from datetime import datetime as _dt
            from zoneinfo import ZoneInfo as _zi
            idx_doc = json.loads((lib_dir / "index.json").read_text(encoding="utf-8"))
            w_res = search_mod.select_weekly_v32(
                idx_doc,
                wl,
                basis="published",
                window="7d",
                now_dt=_dt(2026, 12, 27, 12, 0, tzinfo=_zi("Asia/Shanghai")),
                limit=5,
            )
            self.assertEqual(len(w_res["items"]), 2)
            self.assertEqual(
                {it["identity_key"] for it in w_res["items"]},
                {f"xyz:{xyz_eid}", f"bili:{bili_bvid}"},
            )
            self.assertTrue(all("fetch_cn_podcast.py episode" in it["fetch_cmd"] for it in w_res["items"]))

            # Publish a rendered Xiaoyuzhou run -> auto-promotes out of on-demand pool with zero duplicates
            src_mod = json.loads((EX / "source.json").read_text(encoding="utf-8"))
            src_mod["source_id"] = "xyz-demo"
            src_mod["platform"] = ep_meta["channel"]
            src_mod["source_url"] = ep_meta["url"]
            src_mod["cover_url"] = ep_meta["cover_url"]
            src_mod["source_published_at"] = ep_meta["published_at"]
            src_path = root / "xyz_source.json"
            src_path.write_text(json.dumps(src_mod, ensure_ascii=False), encoding="utf-8")
            dr = json.loads((EX / "draft-full.json").read_text(encoding="utf-8"))
            dr["source_id"] = "xyz-demo"
            if isinstance(dr.get("series"), dict):
                dr["series"]["source_id"] = "xyz-demo"
            for c in dr["claims"]:
                c["source_id"] = "xyz-demo"
            dr_path = root / "xyz_draft.json"
            dr_path.write_text(json.dumps(dr, ensure_ascii=False), encoding="utf-8")
            run_dir = root / "run-xyz"
            proc = subprocess.run(
                [sys.executable, str(PODCAST), "render", "--source", str(src_path), "--transcript", str(EX / "transcript.md"), "--draft", str(dr_path), "--out", str(run_dir)],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("▶ 小宇宙原节目", (run_dir / "cards.html").read_text(encoding="utf-8"))

            pub_mod.publish_run(run_dir, lib_dir, slug="xyz-demo", week="2026-W52", editor_note="小宇宙实测入库")
            wl_after = json.loads((lib_dir / "watchlist.json").read_text(encoding="utf-8"))
            self.assertEqual(wl_after["published_count"], 1)
            self.assertEqual(wl_after["queued_count"], 1)
            by_plat = {it["platform"]: it for it in wl_after["items"]}
            self.assertEqual(by_plat["xiaoyuzhou"]["status"], "published")
            self.assertEqual(by_plat["xiaoyuzhou"]["episode_slug"], "xyz-demo")
            self.assertEqual(by_plat["bilibili"]["status"], "on_demand")

            cat_md = (lib_dir / "CATALOG.md").read_text(encoding="utf-8")
            self.assertIn("## 可点播生成池 / On-Demand Story-Card Pool (1)", cat_md)
            self.assertIn("https://www.bilibili.com/video/BV1xx411c7mD", cat_md)
            self.assertIn("https://www.xiaoyuzhoufm.com/episode/" + xyz_eid, cat_md)


if __name__ == "__main__":
    unittest.main()
