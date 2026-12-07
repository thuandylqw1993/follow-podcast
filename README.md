# Follow Podcast

**抓取 YouTube 播客视频文稿（或读取本地逐字稿），把每期播客拆成可逐句溯源的中英双语两层故事卡。**

不是"一键糊成一段摘要"，而是面向内容编辑与研究者的开源 Agent Skill：先忠实按原文讨论问题输出多卡系列，再按话题提炼「**起点 → 阻力 → 冲突 → 转折 → 发展**」五段叙事卡，两层共享同一份逐字校验的证据库。

中文 | [English](README.en.md)

## 核心工作流

```mermaid
flowchart LR
  A["YouTube 单集 / 频道<br/>或本地逐字稿"] --> B["fetch_youtube.py<br/>本地拉取字幕与章节"]
  B --> C["podcast.py prepare<br/>清洗滚动VTT + P段编号<br/>SHA-256 + 秒级跳转链接"]
  C --> D["阶段 A · 问题单元卡<br/>按原文逐问题输出<br/>中英双语多卡系列"]
  D --> E{"按话题筛选/合并<br/>（默认停下确认，可全自动）"}
  E --> F["阶段 B · 五段叙事卡<br/>起点-阻力-冲突-转折-发展<br/>中英双语故事卡"]
  D --> G["podcast.py render<br/>确定性校验 + 交付"]
  F --> G
```

### 为什么分两层？
- **阶段 A（`units.md` / `question_cards`）**：播客里大量问答是概念解释、趋势判断或简短观点，本来就没有戏剧冲突。按原节目顺序逐问题拆成中英双语卡片，信息完整、不强行编造冲突，还能按秒数跳回原视频。
- **阶段 B（`stories.md` / `narrative_cards`）**：从阶段 A 中按话题筛选或**跨问答合并**真正有阻碍、取舍与变化的内容，写成「起点-阻力-冲突-转折-发展」五段双语故事卡。
- **共享证据底座（`claims`）**：两层卡片共用 `claim_ids`。脚本离线校验每条 `excerpt` 逐字出自原文 `P` 段、中英文版逐条/逐段绑定相同证据、中文正文不超字数上限。

## 安装

将本仓库放到你使用的 Agent 客户端本地 Skills 目录中，例如：

```bash
# Claude Code / 通用 ~/.claude/skills
git clone https://github.com/thuandylqw1993/follow-podcast ~/.claude/skills/follow-podcast

# 或 Codex 项目级目录
git clone https://github.com/thuandylqw1993/follow-podcast .agents/skills/follow-podcast
```

### 依赖说明
- **核心准备与校验脚本（`scripts/podcast.py`）**：零第三方依赖，仅需 **Python 3.9+** 标准库。
- **本地 YouTube 字幕抓取（`scripts/fetch_youtube.py`）**：零 API Key。频道视频列表用纯标准库（YouTube Atom RSS + HTML 回退）；拉取单集字幕需在本机安装以下**任一**工具：
  ```bash
  brew install yt-dlp                     # 推荐：同时获取字幕、完整元数据与 YouTube Chapters
  # 或
  pip install youtube-transcript-api      # 轻量 Python 替代方案
  ```
  > 提示：若未安装抓取工具或视频关闭了字幕，脚本会返回 `needs_input`，你也可以直接在 YouTube 视频下方点击「显示转录稿」复制保存为 TXT / MD / VTT 后继续离线运行。

## 快速上手（对话示例）

### 1. 抓单集（默认半自动：先出问题单元卡，选话题后再出五段卡）
> 使用 follow-podcast 处理这期播客：`https://www.youtube.com/watch?v=VIDEO_ID`。先按原文讨论问题输出中英双语问题单元卡，并推荐适合写成五段叙事卡的话题，等我选好再写。

选好话题后继续：
> 把 Q1 和 Q3 合并写成一张中英双语五段叙事故事卡（起点-阻力-冲突-转折-发展）。

### 2. 抓指定频道
> 使用 follow-podcast 看看 `https://www.youtube.com/@SomePodcast` 最近 5 期视频，抓最新一期并做两阶段双语故事卡。

### 3. 一键全自动
> 使用 follow-podcast **全自动模式**处理这个链接，直接输出阶段 A 双语问题单元卡和阶段 B 高叙事潜力的五段故事卡。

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
| `cards.html` | **单文件可视化双语故事卡**（支持阶段筛选、双语对照/单语切换、深浅色切换、秒级跳转与打印导出；可用 `--no-html` 关闭） |
| `units.md` | **阶段 A**：按原文顺序排列的中英双语讨论问题单元卡（含秒级跳转链接） |
| `stories.md` | **阶段 B**：按「起点-阻力-冲突-转折-发展」重构的中英双语叙事故事卡 |
| `review.md` | 人工审稿单：跳过广告范围、推断说话人提醒、引文长度警告、共享主张核查表、双语签核表 |
| `package.json` | 完整结构化数据，含两类卡片与 `claims` 的双向引用 |
| `run.json` | 审读范围、SHA-256 指纹、VTT 清洗状态、计数、配置上限与校验结果 |

## 🎨 自定义故事卡 UI 风格

视觉样式与内容规则完全解耦，所有编辑窗口已用醒目注释标出（详见 [templates/README.md](templates/README.md)）：
- **[templates/card-theme.css](templates/card-theme.css)**：配色、五段叙事专属色条（`--stage-start` ~ `--stage-development`）、字体、圆角、阴影、卡片宽度与深色模式。
- **[templates/card-shell.html](templates/card-shell.html)**：顶部 Brand Logo、页头、切换栏与页脚署名插槽。
- 复制到 `~/.follow-podcast/templates/` 即可在不改动仓库代码的情况下覆盖默认样式（运行 `python3 scripts/podcast.py templates` 查看生效路径）。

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
