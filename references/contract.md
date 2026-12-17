# 输入与交付格式 2.0（Data Contract）

所有 prompt 共用本文件的字段定义，请勿在其他文件中另起字段名。路径均以本 Skill 根目录为基准，每批 `render` 处理一集播客。

## 1. CLI 命令

```bash
# 静默自检（环境、公共库期数、抓取工具与可用主题）
python3 scripts/doctor.py [--check-remote]

# 公共精选库检索（0 Token 过滤，远端 GitHub Raw 优先 + 本地随包兜底）
python3 scripts/search_library.py catalog
python3 scripts/search_library.py weekly [--week 2026-W50] --limit 2
python3 scripts/search_library.py list
python3 scripts/search_library.py search --query "OpenClaw 安全" --stage all --locale both --limit 5 --format markdown
python3 scripts/search_library.py get --episode lenny-metas-muse --story-id muse-jolly-avatar --format markdown

# 策展人一键入库（仅复制卡片与短摘录，自动重建 library/index.json 与 library/CATALOG.md）
python3 scripts/publish_to_library.py --run runs/ep1-full-r1 --slug ep1-slug [--week 2026-W50] [--editor-note "一句话看点"] [--reviewed-by thuandylqw1993]

# 查看生效配置、Prompt 与 UI 模板路径（用户目录 ~/.follow-podcast/ 优先于内置默认）
python3 scripts/podcast.py config
python3 scripts/podcast.py prompts
python3 scripts/podcast.py templates

# 发现频道/播放列表最近视频（零 API Key）
python3 scripts/fetch_youtube.py list --channel "https://www.youtube.com/@SomePodcast" --limit 5
python3 scripts/fetch_youtube.py list --channels-file ~/.follow-podcast/channels.json --new-only

# 本地抓取单集字幕与章节（优先 yt-dlp，其次 youtube-transcript-api，失败返回 needs_input）
python3 scripts/fetch_youtube.py episode --url "https://www.youtube.com/watch?v=VIDEO_ID" --out work/ep1

# 批量抓取频道最新未读单集
python3 scripts/fetch_youtube.py channel-fetch --channel "https://www.youtube.com/@SomePodcast" --limit 1 --out work/

# 准备与段落编号（TXT / Markdown / SRT / WebVTT，自动清洗 YouTube 滚动重复 VTT）
python3 scripts/podcast.py prepare --source work/ep1/source.json --transcript work/ep1/transcript.vtt [--chapters work/ep1/chapters.json]

# 校验并原子输出（每次必须指定新目录，防止覆盖人工稿）
python3 scripts/podcast.py render --source work/ep1/source.json --transcript work/ep1/transcript.vtt --draft work/ep1/draft.json --out runs/ep1-r1

# 打印对话交付预览（故事卡正文优先 + 文件清单 + 精简审稿摘要，避免只贴 review.md）
python3 scripts/podcast.py preview --dir runs/ep1-r1

# 缺料交付（无逐字稿时直接产出 needs_input 报告）
python3 scripts/podcast.py render --source work/ep1/source.json --out runs/ep1-missing-r1
```

---

## 2. 输入：`source.json`

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `source_id` | string | 是 | 单集唯一标识，如 `yt-GRoU1T4E9rQ` |
| `original_title` | string | 是 | 原单集标题，保留原语言 |
| `platform` | string | 是 | 平台与节目名，如 `YouTube · Show Name` |
| `source_url` | URL | 是 | 必须指向**具体单集页面**，不能是频道主页（本地文稿配合 `source_origin: "local_transcript"` 可为 `null`） |
| `cover_url` | URL \| null | 否 | 可选官方平台封面图（如 Bilibili、小宇宙、RSS 封面）；YouTube 链接未填时自动引用官方 `i.ytimg.com` 封面，离线/加载失败自动回退文字封面 |
| `transcript_url` | URL \| null | 否 | 若提供且同为 YouTube 链接，视频 ID 与 `source_url` 不一致会返回 `needs_input` |
| `participants` | list[object] | 是 | 每项含 `name`（必填）、`transcript_label`（可 `null`）、`role`（可 `null`，未知不要猜） |
| `source_published_at` | `YYYY-MM-DD` \| null | 否 | 发布日期，未知填 `null` |
| `kind` | enum | 是 | `creator_transcript` \| `platform_captions` \| `auto_captions` \| `uploaded_transcript`；二手文章填 `secondary` 会触发 `needs_input` |
| `caption_language` | string \| null | 否 | 字幕语言代码，如 `en`、`zh-Hans` |
| `has_speaker_labels` | bool \| null | 否 | 原始文稿是否含可靠说话人标签；YouTube 自动字幕为 `false` |
| `material_scope` | enum | 是 | `full_episode` \| `excerpt` |
| `clock_note` | string \| null | 否 | 时间戳来源说明 |

### `prepare` 输出的段落格式

每段包含：`paragraph`（`P1`, `P2`…）、`speaker`（`string | null`）、`time`（`string | null`）、`start_sec`（`int | null`）、`jump_url`（YouTube 秒级链接或 `null`）、`text`（清洗后的纯文本）。`transcript_sha256` 始终基于**原始输入文件字节**计算。

- 支持 TXT / Markdown（`[01:05]`、`说话人 [01:05]`、`**说话人 01:05**`、空行分段）、SRT、WebVTT。
- 对 YouTube 自动 `.vtt` 字幕（含 `Kind: captions`、`<c>` 词级标签或滚动重叠行），`merge_vtt=auto` 会自动去重、剥离标签、识别 `>>` 换人标记，并按停顿和句末合并为可读段落。

---

## 3. 草稿：`draft.json`

顶层字段：

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `status` | enum | 是 | `"draft"` 或 `"needs_input"` |
| `source_id` | string | draft 必填 | 须与 `source.json` 一致 |
| `transcript_sha256` | string | draft 必填 | 须与 `prepare` 输出一致 |
| `reviewed_ranges` | list[[int,int]] | draft 必填 | 闭区间列表，如 `[[1, 45]]` |
| `skipped_segments` | list[object] | 否 | 跳过的寒暄/广告/片尾：`{"range":[4,6],"reason":"sponsor_ad","note":"..."}` |
| `claims` | list[Claim] | draft 必填 | 阶段 A 与阶段 B 共享的证据主张库 |
| `series` | object \| null | 多篇叙事卡必填 | `{"series_id":"...","series_title":"...","source_id":"..."}` |
| `question_cards` | list[QuestionCard] | 二选一或全填 | **阶段 A**：按原文讨论问题拆出的双语单元卡 |
| `narrative_cards` | list[NarrativeCard] | 二选一或全填 | **阶段 B**：五段叙事双语故事卡 |
| `missing` | list[string] | needs_input 必填 | 缺料原因列表（`status="draft"` 时不得出现） |
| `model` / `model_version` / `tokens` | optional | 否 | 可核对时填写，不可获取时留 `null` |

### 3.1 `Claim`（共享主张）

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `claim_id` | string | 是 | 唯一 ID，如 `C1`, `C2` |
| `source_id` | string | 是 | 同 `source.source_id` |
| `claim` | string | 是 | 对该句主张的精炼陈述 |
| `speaker` | string | 是 | 须在 `participants` 中（若 `speaker_inferred: true` 且该段无标签，也可填 `"未知说话人"` / `"Unknown speaker"`） |
| `speaker_inferred` | bool | 否 | 默认 `false`；无说话人标签的自动字幕中根据上下文推断说话人时设为 `true`，审稿单会自动标红核对 |
| `attribution` | enum | 是 | `speaker_statement` \| `independently_checked` \| `editor_inference` |
| `paragraph` | string | 是 | `P` 段号，须落在 `reviewed_ranges` 内 |
| `excerpt` | string | 是 | **逐字**出现在指定 `P` 段 `text` 中的原文短句；建议中文 ≤ 40 字 / 英文 ≤ 25 词（超出触发非阻断警告） |
| `condition` | string | 是 | 适用前提、限定范围或缺少的证据 |
| `asr_correction_note` | string \| null | 否 | 若字幕有识别错词（如把 Claude Code 识别成 Cloud Code），保留 `excerpt` 原样并在此注明 |
| `verification_url` | URL | 条件必填 | 仅 `attribution="independently_checked"` 时必填 |

> 所有 `claims` 都必须至少被一张 `question_card` 或 `narrative_card` 引用；未引用的主张须删除。

### 3.2 `QuestionCard`（阶段 A：原文讨论问题单元卡）

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `card_id` | string | 是 | 同一问题的 `zh` 与 `en` 必须共用同一 `card_id`，如 `ep01-q01` |
| `locale` | enum | 是 | `"zh"` 或 `"en"` |
| `episode_order` | int (≥1) | 是 | 在本集中的讨论顺序号，与 `card_id` 一一对应 |
| `revision` | int (≥1) | 是 | 修订号，初稿为 `1` |
| `paragraph_range` | [int, int] | 是 | 该讨论单元起止 `P` 段，双语版本须一致 |
| `question` | string | 是 | 本段讨论的问题（贴近原节目提问或核心议题） |
| `topic_tags` | list[string] | 是 | 1–3 个话题标签，用于阶段 B 聚类 |
| `core_answer` | string | 是 | 1–2 句核心回应（中文建议 ≤ 160 字） |
| `discussion_points` | list[object] | 是 | 逐条要点：`{"point":"...","claim_ids":["C1"]}`；双语版本条目数与 `claim_ids` 集合须逐条一致 |
| `key_quote` | object | 是 | `{"excerpt":"逐字原句","paragraph":"P...","speaker":"...","translation":"可选译文或null"}` |
| `boundary_note` | string | 是 | 结论边界、讲者分歧或尚未验证之处 |
| `narrative_potential` | enum | 是 | `"high"` \| `"medium"` \| `"low"`（是否具备阻力/冲突/转折，供阶段 B 筛选） |

### 3.3 `NarrativeCard`（阶段 B：五段叙事故事卡）

| 字段 | 类型 | 必需 | 说明 |
|---|---|---|---|
| `story_id` | string | 是 | 同一故事卡的 `zh` 与 `en` 共用同一 `story_id` |
| `locale` | enum | 是 | `"zh"` 或 `"en"` |
| `series_order` | int (≥1) | 是 | 系列序号，单卡为 `1`；多张不同 `story_id` 时必须提供 `series` |
| `revision` | int (≥1) | 是 | 修订号，初稿为 `1` |
| `source_question_ids` | list[string] | 推荐 | 来源问题单元 `card_id` 列表（如 `["ep01-q02","ep01-q04"]`）；同批含 `question_cards` 时会校验存在性，双语须一致 |
| `topic_tags` | list[string] | 否 | 话题标签 |
| `core_question` | string | 是 | 本张叙事卡回答的核心工作决定/问题 |
| `editorial_title` | string | 是 | 面向读者的具体标题 |
| `stages` | list[5] | 是 | 严格按顺序包含 5 项：`start`（起点）、`obstacle`（阻力）、`conflict`（冲突）、`turn`（转折）、`development`（发展） |

每项 `stage` 包含：`stage`、`preview`（1 句纯文本预览）、`body`（纯文本正文）、`claim_ids`（非空列表；双语版本逐段 `claim_ids` 集合须一致）。

- **篇幅限制**（均可在 `config.json` 的 `limits` 中调整）：
  - 中文正文 5 段合计非空白字符 ≤ `800`（硬校验）
  - 英文正文 5 段合计词数：默认 `null`（未配置，会在 `review.md` 提醒）；填入正整数后自动硬校验

---

## 4. 易混淆术语表（全流程共用）

| 术语 | 定义 | 不要与……混淆 |
|---|---|---|
| **演练（rehearsal）** | 用旧数据或模拟场景测试流程，未触达真实客户 | 试点、正式部署 |
| **试点（pilot）** | 小范围真实使用，通常有边界条件或结束日期 | 演练、正式部署 |
| **正式部署（production）** | 成为团队日常持续运行的生产流程 | 演练、试点 |
| **产生收入（revenue）** | 已有真实客户为该能力下单付款 | 听众反馈、假设客户、意向咨询 |
| **讲者陈述（`speaker_statement`）** | 讲者口述的观点、经历或自报数字（职位不能证明事实） | `independently_checked` |
| **编辑推断（`editor_inference`）** | 编辑基于原句作出的延伸判断，仍须绑定原句与原说话人 | `speaker_statement` |

---

## 5. 交付文件

每次 `render` 原子写入一个新目录：

| 文件 | 说明 |
|---|---|
| `package.json` | 完整结构化数据（来源、章节、跳过片段、共享主张、两类卡片、警告、指纹） |
| `cards.html` | 单文件可视化双语故事卡（内联 `templates/card-theme.css` 与 `templates/card-shell.html`，支持阶段/语言/深浅色切换；可通过 `--no-html` 或 `output.render_html: false` 关闭） |
| `units.md` | 阶段 A 读者稿：中英双语讨论问题单元卡（含 YouTube 秒级跳转链接） |
| `stories.md` | 阶段 B 读者稿：中英双语五段叙事故事卡（含列表预览、详情与溯源列表） |
| `review.md` | 人工审稿单：缺失项、跳过广告范围、推断说话人提醒、非阻断警告、逐卡主张映射、共享主张原文表、双语签核表 |
| `run.json` | 本次运行的 `stage_mode`、SHA-256、段落覆盖范围、计数、配置上限、警告与校验状态 |
