# Follow Podcast

**Curated bilingual (`zh` / `en`) podcast story-card library & two-stage card generator Agent Skill (WorkBuddy, ChatGPT, Claude Code, Codex).**

- **Mode 1 — Keyword Search over Curated Public Library (default, \$0 marginal creator API cost)**: Users type any keyword, topic, or guest name; `scripts/search_library.py` searches the lightweight `library/index.json` (syncing live from GitHub Raw with offline bundled fallback) using zero LLM tokens and returns traceable bilingual story cards directly in chat.
- **Mode 2 — Bring Your Own YouTube Link / Transcript**: Fetch captions locally and split any episode into **Stage A — Question Unit Cards (`units.md`)** and **Stage B — 5-Stage Narrative Story Cards (`stories.md`: Start → Obstacle → Conflict → Turn → Development)** backed by one verified `claims` table.

[中文](README.md) | English

## Pipeline

```mermaid
flowchart LR
  A["YouTube Video / Channel<br/>or Local Transcript"] --> B["fetch_youtube.py<br/>Local captions & chapters"]
  B --> C["podcast.py prepare<br/>Rolling VTT cleanup + P-index<br/>SHA-256 + jump links"]
  C --> D["Stage A · Question Cards<br/>Per discussion question<br/>Bilingual multi-card series"]
  D --> E{"Pick / Merge Topics<br/>(semi-auto by default)"}
  E --> F["Stage B · Narrative Cards<br/>Start-Obstacle-Conflict-<br/>Turn-Development (zh/en)"]
  D --> G["podcast.py render<br/>Deterministic checks & export"]
  F --> G
```

## Key Features

- **Zero API keys**: Discovers recent channel/playlist videos via YouTube Atom RSS with an HTML `ytInitialData` fallback, and downloads captions locally via `yt-dlp` (preferred, includes chapters) or `youtube-transcript-api`. Gracefully returns `needs_input` with manual paste instructions when unavailable.
- **Rolling VTT cleanup**: Deduplicates overlapping YouTube auto-caption cues, strips inline `<00:01:02><c>` tags, recognizes `>>` speaker breaks, and merges fragments into readable `P1..Pn` paragraphs.
- **No fabricated drama**: Straightforward Q&A stays in Stage A; only topics with real obstacles, conflict, or turns move to Stage B (and if a topic lacks a real turn, the prompt instructs the model to state where the evidence stops).
- **Strict deterministic verification**: `scripts/podcast.py` (Python 3.9+ stdlib only) verifies verbatim substring excerpts, SHA-256 transcript integrity, speaker tags (plus `speaker_inferred` tracking for unlabeled auto-captions), identical bilingual `claim_ids` across every point and stage, configurable length caps, and atomic non-overwriting revision directories.
- **User-overridable prompts**: Drop customized prompt files into `~/.follow-podcast/prompts/` to override built-in defaults safely across upgrades.

## Installation

Clone into your agent client's local skills directory:

```bash
# WorkBuddy / CodeBuddy (or upload zip via WorkBuddy -> Skills -> Add Skill)
git clone https://github.com/thuandylqw1993/follow-podcast .codebuddy/skills/follow-podcast
# Claude Code
git clone https://github.com/thuandylqw1993/follow-podcast ~/.claude/skills/follow-podcast
# Codex
git clone https://github.com/thuandylqw1993/follow-podcast .agents/skills/follow-podcast
```

Search the curated library (see [library/CATALOG.md](library/CATALOG.md)) from CLI or chat:
```bash
python3 scripts/doctor.py
python3 scripts/search_library.py catalog
python3 scripts/search_library.py weekly --basis published --query "Enterprise AI,GTM" --limit 5
python3 scripts/search_library.py weekly --basis curated --week 2026-W51 --limit 5
python3 scripts/search_library.py search --query "Jolly logo" --format markdown
```

Personal interests, scheduled weekly digests & theme manifest verification (stored strictly under `~/.follow-podcast/`, never written to `library/`):
```bash
python3 scripts/digest.py profile set-interests --interests "Enterprise AI,GTM,Robotics"
python3 scripts/digest.py subscribe configure --weekday mon --time 08:00 --window 7d --theme song-wood
python3 scripts/digest.py run --preview
python3 scripts/theme_manager.py verify
```

Unified 7-column URL CSV (`date,channel,title,url,note,status,cards`, template at [templates/urls.template.csv](templates/urls.template.csv)) stays 1:1 synced with `library/catalog.csv` and `library/CATALOG.md` under shared filtering rules (`scripts/catalog_rules.py` — skips Shorts, `<3` min clips, earnings calls, and unverified rows automatically):
```bash
python3 scripts/fetch_youtube.py list --channels-file ~/.follow-podcast/channels.json --since 2025-01-01 --out-csv work/imports/urls.csv
python3 scripts/ingest_csv.py import work/imports/*.csv --since 2025-01-01
python3 scripts/ingest_csv.py pick --limit 2
python3 scripts/publish_to_library.py --run runs/<ep>-full-r1 --slug <slug> --week 2026-W50 --editor-note "One-line takeaway" --reviewed-by thuandylqw1993
```

Optional local transcript fetcher (pick one; core `podcast.py` needs only Python 3.9+):

```bash
brew install yt-dlp
# or
pip install youtube-transcript-api
```

## Quick Start (Offline Demo)

```bash
python3 scripts/podcast.py prepare \
  --source examples/trade-demo/source.json \
  --transcript examples/trade-demo/transcript.md

python3 scripts/podcast.py render \
  --source examples/trade-demo/source.json \
  --transcript examples/trade-demo/transcript.md \
  --draft examples/trade-demo/draft-full.json \
  --out runs/demo-full-r1

python3 -m unittest discover -s tests -v
```

Pre-rendered sample deliverables: [cards.html](examples/runs/full-r1/cards.html) (interactive bilingual cards) · [units.md](examples/runs/full-r1/units.md) · [stories.md](examples/runs/full-r1/stories.md) · [review.md](examples/runs/full-r1/review.md).

## Minimal Bilingual Cards, 16:9 Covers & Three Five-Element Accent Sets (`v0.13.0`)

Open [the offline demo](examples/runs/full-r1/cards.html) or any of the 19 ready episodes in a browser:
- **Side-by-side 16:9 masthead cover + zero-broken-image offline fallback**: Episodes with YouTube URLs (or explicit `source.cover_url` for Bilibili/RSS/podcast platforms) progressively display the official 16:9 platform thumbnail (`maxresdefault` → `hqdefault` fallback) with a `▶ 原视频` link; local-transcript episodes and offline/blocked environments render a matching 16:9 editorial typographic cover synced to the active Five-Element accent bar.
- **Warm-paper editorial skeleton**: Warm paper (`#f6f4ef`) + crisp white rounded cards + charcoal serif headings (`#1c1917`), zero sidebars or modal dialogs; side-by-side bilingual cards on desktop with 1-click `中文` / `EN` focus modes.
- **Directly expanded 5-stage stories**: Stage A question cards display core answer, key points, direct quote, and boundary note upfront; Stage B story cards pair a 5-line preview box with directly expanded color-coded 5-stage bars and a collapsible `Trace evidence` drawer at the bottom.
- **3 Five-Element accent sets × 5 mineral dots (default `A · Song Mineral · Metal`)**: Pick between **A Song Mineral (`song-*`)**, **B Tibetan Thangka (`tibet-*`)**, and **C Morandi Print (`editorial-*`)** plus `Metal / Wood / Water / Fire / Earth` dots inline in the top-right toolbar—completely offline, persisted locally in the browser.
- **Hue-faithful dark mode & symmetric theme toggle**: Light mode shows `🌙 深色` and Dark mode shows `☀️ 浅色`. Dark mode uses calibrated dual-token mineral colors (rich matte pill fills with `#f7f4ee` text + readable stone-lit badge/link text, WCAG AA compliant) alongside dark-calibrated 5-stage bars.

The default `output.theme` is `auto` (opens on `song-metal`). Pass `--theme tibet-fire`, `--theme song-wood`, or `--theme editorial-water` to pin an opening accent (legacy `nature-*` aliases and classic CSS skins remain supported; see [templates/STYLE_PRESETS.md](templates/STYLE_PRESETS.md)).

## Card UI Customization

Visual theme files live separately under [templates/](templates/README.md) with clearly marked editing windows:
- `templates/card-theme.css` — palette, 5-stage accent colors (`--stage-start`..`--stage-development`), fonts, radii, widths, dark mode, print layout.
- `templates/card-shell.html` — page header/brand logo slot, filter toolbar, footer slot.
- Copy either file to `~/.follow-podcast/templates/` to override defaults safely across updates (`python3 scripts/podcast.py templates`).

## Multi-Channel Roadmap

`scripts/podcast.py` and `prompts/` are platform-agnostic (any fetcher producing `source.json` + TXT/MD/SRT/VTT works out of the box):
- [x] **YouTube** (`scripts/fetch_youtube.py`) & local transcripts
- [ ] **Podcast RSS** (`fetch_rss.py`)
- [ ] **Bilibili** (`fetch_bilibili.py`)
- [ ] **Xiaoyuzhou / 小宇宙** (`fetch_xiaoyuzhou.py`)

## Configuration & Prompt Overrides

- Copy `config/config.example.json` to `~/.follow-podcast/config.json` to switch `workflow.mode` (`"semi_auto"` vs `"auto"`), edit length limits, set `labels.curated_tag`, or set `output.publish_target`.
- Copy `config/channels.example.json` to `~/.follow-podcast/channels.json` to track multiple YouTube channels/playlists with deduplication via `~/.follow-podcast/state.json`.
- Copy any file from `prompts/` to `~/.follow-podcast/prompts/` to customize without touching the repository. Inspect active paths with `python3 scripts/podcast.py prompts`.

## Documentation

- [SKILL.md](SKILL.md) — Agent entry point & workflow rules
- [references/contract.md](references/contract.md) — v2.0 CLI and JSON data contract
- [docs/human-review.md](docs/human-review.md) — Human sign-off and platform-agnostic publishing SOP

## Acknowledgments

Inspired by [Zara Zhang · Follow Builders](https://github.com/zarazhangrui/follow-builders) (MIT License) for the layered skill architecture (source prep, independent user-overridable `prompts/`, deterministic output scripts) and zero-API-key YouTube Atom RSS / `ytInitialData` channel video discovery pattern.

## License

[MIT License](LICENSE) for all original code, prompts, and fictional demo fixtures. Third-party podcast transcripts, titles, quotes, and recordings remain the property of their respective copyright holders; keep excerpts brief and always link to the specific source episode.
