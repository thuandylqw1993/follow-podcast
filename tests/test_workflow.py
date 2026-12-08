"""Comprehensive offline tests for Follow Podcast v0.2.0 CLI and helpers."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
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


if __name__ == "__main__":
    unittest.main()
