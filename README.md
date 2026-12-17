# Follow Podcast

**公共精选双语播客故事卡库 + YouTube 两阶段故事卡生成 Agent Skill（支持 WorkBuddy、ChatGPT、Claude Code、Codex）。**

- **模式 1 · 关键词查公共库（默认，策展人边际 API 成本 \$0）**：用户在对话框输入关键词、话题或嘉宾名，零 Token 检索脚本优先同步 GitHub 最新 `library/index.json`（离线自动回退随包本地库），直接展示可逐句回溯的中英双语故事卡。
- **模式 2 · 贴链接/逐字稿现生成（按需扩展 & 策展人更新库）**：输入 YouTube 单集/频道链接或本地逐字稿，先按原文讨论问题输出**阶段 A（双语多卡系列）**，再按话题提炼**阶段 B（「起点 → 阻力 → 冲突 → 转折 → 发展」五段叙事卡）**，两层共享同一份逐字校验的证据库。

中文 | [English](README.en.md)

## 核心工作流

```mermaid
flowchart LR
  U["用户输入关键词"] --> S["search_library.py<br/>0 Token 检索<br/>GitHub 最新索引优先 + 本地兜底"]
  S --> OUT["直接展示双语故事卡<br/>（或跨卡重组五段叙事卡）"]

  A["YouTube 单集 / 频道<br/>或本地逐字稿"] --> B["fetch_youtube.py<br/>本地拉取字幕与章节"]
  B --> C["podcast.py prepare<br/>清洗滚动VTT + P段编号<br/>SHA-256 + 秒级跳转链接"]
  C --> D["阶段 A · 问题单元卡<br/>中英双语多卡系列"]
  D --> E{"按话题筛选/合并<br/>（默认停下确认，可全自动）"}
  E --> F["阶段 B · 五段叙事卡<br/>起点-阻力-冲突-转折-发展"]
  D --> G["podcast.py render + preview<br/>确定性校验 + cards.html"]
  F --> G
  G --> P["publish_to_library.py<br/>一键入库并重建 index.json"]
```

### 为什么分两层？
- **阶段 A（`units.md` / `question_cards`）**：播客里大量问答是概念解释、趋势判断或简短观点，本来就没有戏剧冲突。按原节目顺序逐问题拆成中英双语卡片，信息完整、不强行编造冲突，还能按秒数跳回原视频。
- **阶段 B（`stories.md` / `narrative_cards`）**：从阶段 A 中按话题筛选或**跨问答合并**真正有阻碍、取舍与变化的内容，写成「起点-阻力-冲突-转折-发展」五段双语故事卡。
- **共享证据底座（`claims`）**：两层卡片共用 `claim_ids`。脚本离线校验每条 `excerpt` 逐字出自原文 `P` 段、中英文版逐条/逐段绑定相同证据、中文正文不超字数上限。

## 安装（WorkBuddy / ChatGPT / Claude Code / Codex）

本仓库遵循开放 `SKILL.md` Agent Skills 标准：

```bash
# WorkBuddy / CodeBuddy 项目级目录（或在 WorkBuddy 界面「Skills → Add Skill」上传 zip）
git clone https://github.com/thuandylqw1993/follow-podcast .codebuddy/skills/follow-podcast

# Claude Code / 通用 ~/.claude/skills
git clone https://github.com/thuandylqw1993/follow-podcast ~/.claude/skills/follow-podcast

# Codex 项目级目录
git clone https://github.com/thuandylqw1993/follow-podcast .agents/skills/follow-podcast
```

> **ChatGPT 用户**：直接下载仓库 zip 导入支持 `SKILL.md` 的 Agent Skills 入口即可。模式 1（查公共库）支持离线随包索引与 GitHub 远端最新索引自动回退。

### 依赖说明
- **公共库检索、CSV 片单导入与校验脚本（`search_library.py` / `ingest_csv.py` / `publish_to_library.py` / `podcast.py`）**：零第三方依赖，仅需 **Python 3.9+** 标准库。
- **本地 YouTube 字幕抓取（`scripts/fetch_youtube.py`，仅模式 2 需要）**：零 API Key。频道视频列表用纯标准库；拉取单集字幕需在本机安装以下**任一**工具：
  ```bash
  pip3 install youtube-transcript-api     # 推荐：轻量、抗限流表现稳
  # 或
  brew install yt-dlp                     # 同时获取字幕、完整元数据与 YouTube Chapters
  ```
  > 提示：若未安装抓取工具、遇到付费墙或视频关闭了字幕，脚本会返回 `needs_input`，可在 YouTube 视频下方点「显示转录稿」复制粘贴，或用本地免费 Whisper 转写纯音视频为 `.vtt`/`.srt` 后继续离线运行。

## 快速上手（对话示例）

### 模式 1：查看每周播客总表 / 推荐本周播客 / 关键词查卡（默认，零成本即时出卡）
> 推荐本周播客，给我双语五段故事卡。

> 给我看公共库里按周整理好的播客链接总表（详见 [library/CATALOG.md](library/CATALOG.md)）。

> 用 follow-podcast 搜一下公共库里关于 `Jolly` 或 `PR` 的故事卡。

### 模式 2：贴新链接现场生成两阶段卡片
> 使用 follow-podcast 处理这期播客：`https://www.youtube.com/watch?v=VIDEO_ID`。先按原文讨论问题输出中英双语问题单元卡，并给我 3 个最有张力的悬念话题让我挑一个写成五段叙事卡。

### 策展人极简更新公共库（统一 7 列 CSV ↔ `CATALOG.md` 零转换闭环）

`library/catalog.csv` 与 `library/CATALOG.md` 严格保持 **1:1 同构 7 列**（`date, channel, title, url, note, status, cards`，空模板见 [templates/urls.template.csv](templates/urls.template.csv)），所有抓取与导入共用 `scripts/catalog_rules.py` 统一规则（自动跳过 Shorts、`<3` 分钟短片、财报电话会与未核对条目，按 YouTube ID 去重，绝不写入简介或逐字稿）：

```bash
# 1. 从关注频道直接抓成 7 列简化 CSV（或直接往 work/imports/urls.csv 贴链接，旧多列 CSV 亦可免转换直喂）
python3 scripts/fetch_youtube.py list --channels-file ~/.follow-podcast/channels.json --since 2025-01-01 --out-csv work/imports/urls.csv
python3 scripts/ingest_csv.py import work/imports/*.csv --since 2025-01-01

# 2. （可选）从待精读片单挑 1–2 期出双语故事卡；入库自动移入「✅ 已出故事卡」并同步 catalog.csv & CATALOG.md
python3 scripts/ingest_csv.py pick --limit 2
python3 scripts/publish_to_library.py \
  --run runs/<episode>-full-r1 \
  --slug <episode-slug> \
  --week 2026-W50 \
  --editor-note "一句话看点" \
  --reviewed-by thuandylqw1993

# 3. 推送 library/ 到 GitHub（联网用户无需重装 Skill，立刻就能查到新片单与新故事卡）
git add library/ && git commit -m "content: sync catalog & publish <episode-slug>" && git push
```

也可以直接命令行体验公共库检索与自检：
```bash
python3 scripts/doctor.py
python3 scripts/search_library.py catalog
python3 scripts/search_library.py weekly --basis published --query "AI,GTM" --limit 5
python3 scripts/search_library.py weekly --basis curated --week 2026-W51 --limit 5
python3 scripts/search_library.py search --query "Jolly Logo" --format markdown
```

个人常用兴趣保存、每周订阅周报与主题清单校验（均仅存于 `~/.follow-podcast/`，绝不写入公共库）：
```bash
python3 scripts/digest.py profile set-interests --interests "企业 AI,GTM,具身智能"
python3 scripts/digest.py subscribe configure --weekday mon --time 08:00 --window 7d --theme song-wood
python3 scripts/digest.py run --preview
python3 scripts/theme_manager.py verify
```

## 本地离线复现示例

仓库内置了一份完全原创的虚构双语示例（含中插模拟广告跳过、2 个讨论问题、YouTube 滚动 `.vtt` 样例）：

```bash
# 1. 编号并查看段落
python3 scripts/podcast.py prepare \
  --source examples/trade-demo/source.json \
  --transcript examples/trade-demo/transcript.md

# 2. 仅渲染阶段 A（中英双语问题单元卡）
python3 scripts/podcast.py render \
  --source examples/trade-demo/source.json \
  --transcript examples/trade-demo/transcript.md \
  --draft examples/trade-demo/draft-stage-a.json \
  --out runs/demo-stage-a-r1

# 3. 渲染完整两阶段（阶段 A + 阶段 B 五段叙事双语卡）
python3 scripts/podcast.py render \
  --source examples/trade-demo/source.json \
  --transcript examples/trade-demo/transcript.md \
  --draft examples/trade-demo/draft-full.json \
  --out runs/demo-full-r1

# 4. 体验 YouTube 滚动自动字幕清洗
python3 scripts/podcast.py prepare \
  --source examples/trade-demo/source.json \
  --transcript examples/trade-demo/sample-auto.vtt

# 5. 运行全部离线测试
python3 -m unittest discover -s tests -v
```

也可以直接浏览已生成好的样例输出：[cards.html](examples/runs/full-r1/cards.html)（浏览器可视化双语卡片）· [units.md](examples/runs/full-r1/units.md) · [stories.md](examples/runs/full-r1/stories.md) · [review.md](examples/runs/full-r1/review.md)。

## 交付物说明

| 文件 | 用途 |
|---|---|
| `cards.html` | **单文件可视化双语故事卡**（支持阶段筛选、双语对照/单语切换、五行主题切换、秒级跳转与打印导出；可用 `--no-html` 关闭） |
| `units.md` | **阶段 A**：按原文顺序排列的中英双语讨论问题单元卡（含秒级跳转链接） |
| `stories.md` | **阶段 B**：按「起点-阻力-冲突-转折-发展」重构的中英双语叙事故事卡 |
| `review.md` | 人工审稿单：跳过广告范围、推断说话人提醒、引文长度警告、共享主张核查表、双语签核表 |
| `package.json` | 完整结构化数据，含两类卡片与 `claims` 的双向引用 |
| `run.json` | 审读范围、SHA-256 指纹、VTT 清洗状态、计数、配置上限与校验结果 |

## 极简双语卡片、16:9 平台封面与三组五行点缀色 · v0.13.0

用浏览器打开 [演示故事卡](examples/runs/full-r1/cards.html) 或公共库任意一期 `cards.html`：
- **左文右图 16:9 官方封面 + 离线文字封面兜底**：优先引用视频平台官方封面（YouTube 7 期自动引用官方 16:9 封面，Bilibili/RSS 等可通过 `source.cover_url` 传入官方封面），点击右下角「▶ 原视频」直达原片；无视频链接的 12 期本地文稿、或断网/外链加载失败时，自动无缝展示同尺寸极简文字封面（左侧 5px 色带随五行配色与深浅色联动，零破图、零仓库体积膨胀）。
- **极简暖纸白卡**：浅色 `#f6f4ef` 暖纸底 + 纯白圆角卡片 + 暖炭黑衬线标题（`#1c1917`），无侧边目录栏与弹窗干扰；双语默认左右对照，支持一键切「中文」或「EN」单栏精读。
- **正文直出 + 底部溯源**：阶段 A 问题卡直接展示核心回应、要点、原文金句与边界；阶段 B 故事卡采用「5 行速览提要 + 直接展开的五段彩色竖条正文 + 底部可折叠原文溯源」，全部 19 期公共库现货卡片已同步刷新至最新模板。
- **三组五行自选（默认 A · 宋瓷 · 金）**：右上角工具栏内嵌 `[ A · 宋瓷 ▾ | ● ● ● ● ● ]`，支持一键在 **A 宋瓷矿石 / B 藏地唐卡 / C 莫兰迪纸刊** 三套配方与金木水火土 5 颗点缀圆点间自由切换（自动记忆在浏览器本地，零弹窗、离线可用）。
- **深色保真校准 & 对称主题按钮**：工具栏右上角浅色显示 `🌙 深色`、深色显示 `☀️ 浅色`；深色模式采用同色相双 Token 矿物色校准（填充按钮/圆点保持深沉矿物原色 + 暖白字，标签/链接文字适度提亮至 WCAG AA ≥ 5.3:1），同时校准五段竖条色彩，深浅切换零失真。
- 口头指定「这次用藏地·火」或「以后默认纸刊·木」。命令行可在 `render` 后加 `--theme song-wood` / `--theme tibet-fire` / `--theme editorial-water`（兼容旧名 `nature-*` 与三套经典 CSS 皮肤），详见[三组五行配色与兼容说明](templates/STYLE_PRESETS.md)。
- **一键复制**：`cards.html` 每张卡片右上角内置「📋 复制」纯文本按钮，可直接粘贴到微信、飞书或 Notion。
- **[templates/card-theme.css](templates/card-theme.css)** & **[templates/card-shell.html](templates/card-shell.html)**：基础布局与 Logo/页脚插槽；复制到 `~/.follow-podcast/templates/` 即可安全覆盖，升级不丢（运行 `python3 scripts/podcast.py templates` 查看生效路径与全部主题）。

## 配置与自定义 Prompt

### 修改配置
复制 `config/config.example.json` 到 `~/.follow-podcast/config.json` 后修改（也可用 `--config` 指定）：

| 配置项 | 默认值 | 说明 |
|---|---|---|
| `workflow.mode` | `"semi_auto"` | `"semi_auto"`（阶段 A 后停下选话题）或 `"auto"`（一键全自动） |
| `workflow.locales` | `["zh", "en"]` | 输出语言列表 |
| `limits.quote_max_chars_zh` | `40` | 中文短引文建议上限（英文 `25` 词），超出在审稿单提示 |
| `limits.narrative_body_max_chars_zh` | `800` | 五段叙事中文正文合计非空白字符硬上限 |
| `limits.narrative_body_max_words_en` | `null` | 英文词数硬上限；`null` 表示不限并在审稿单提示 |
| `labels.curated_tag` | `null` | 自定义人工精选标签（如 `"编辑精选"`），仅人工选中后使用 |
| `output.theme` | `"auto"` | 读取浏览器的主题偏好，无记录时使用自然·水。指定主题 ID 可固定打开时的配色 |
| `output.publish_target` | `null` | 目标发布平台说明（用于人工审核 SOP） |

### 覆盖 Prompt（升级仓库不丢修改）
将 `prompts/` 下任意文件复制到 `~/.follow-podcast/prompts/<文件名>.md` 修改即可覆盖默认版本；删除该文件即恢复默认。运行 `python3 scripts/podcast.py prompts` 可查看当前生效路径。

### 订阅频道列表
复制 `config/channels.example.json` 到 `~/.follow-podcast/channels.json`，然后运行：
```bash
python3 scripts/fetch_youtube.py list --channels-file ~/.follow-podcast/channels.json --new-only
```

## 人工审核与注意事项

- 完整审核与发布流程见 [docs/human-review.md](docs/human-review.md)。
- 数据字段规范见 [references/contract.md](references/contract.md)。
- **为什么推荐本地抓取而非 GitHub Actions 定时抓 YouTube？** YouTube 对云端数据中心 IP 限制严格，直接请求字幕容易被拒；在本地电脑按需运行更稳定，也不需要任何 API Key。

## 多渠道扩展路线图（Roadmap）

核心引擎 `scripts/podcast.py` 与 5 份 `prompts/` **不绑定任何平台**——只要上游抓取脚本产出标准的 `source.json` 与逐字稿（TXT / MD / SRT / VTT），后续两阶段双语故事卡、逐字校验与 `cards.html` 渲染均可直接复用：

- [x] **YouTube**（`scripts/fetch_youtube.py`）：单集链接 + 频道/播放列表订阅 + 章节提取
- [x] **本地手动逐字稿**：任意平台的 TXT / Markdown / SRT / WebVTT
- [ ] **通用 Podcast RSS**（规划 `scripts/fetch_rss.py`）：RSS 订阅发现 + 音频转写（Whisper / 转写 API）
- [ ] **Bilibili**（规划 `scripts/fetch_bilibili.py`）：视频/播客字幕与分 P 提取
- [ ] **小宇宙**（规划 `scripts/fetch_xiaoyuzhou.py`）：单集解析 + 语音转写适配

## 致谢

本项目的 Skill 组织思路（信息源准备 / 独立可覆盖 `prompts/` / 确定性脚本交付）以及零 API Key 的 YouTube Atom RSS + `ytInitialData` 频道视频发现模式，受 [Zara Zhang · Follow Builders](https://github.com/zarazhangrui/follow-builders)（MIT License）启发。

## License

原创代码、提示词与原创虚构示例采用 [MIT License](LICENSE) 开源。任何第三方播客中的原句、人名、标题与原节目版权归各自权利人所有；本工具仅保留简短逐字摘录并附原始单集链接。
