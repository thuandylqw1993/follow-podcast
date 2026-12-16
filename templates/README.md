# 🎨 故事卡 UI 风格编辑指南

`follow-podcast` 把**内容规则**、**数据结构**、**Markdown 排版**和**网页卡片 UI**完全分开，按你想改的内容直接打开对应文件即可：

| 你想改什么 | 打开哪个文件 | 找哪个标记 |
|---|---|---|
| 五行的十套配色与阅读选择器 | `templates/reading-themes.json`、`reading.css`、`reading-picker.html` | [使用说明](STYLE_PRESETS.md) |
| 切换三套经典皮肤（暖纸 / 报刊 / 暗夜） | `templates/STYLE_PRESETS.md`、`templates/themes/*.css` | `--theme` 或 `config.output.theme` |
| 配色、字体、字号、圆角、阴影、卡片宽度、深色模式 | `templates/card-theme.css` | `--body-size`、`--line-height` 等变量 |
| 五段叙事小标题颜色（起点/阻力/冲突/转折/发展） | `templates/card-theme.css` | `--stage-start` ~ `--stage-development` |
| 顶部 Brand Logo、头部布局、页脚署名/二维码 | `templates/card-shell.html` | `[插槽 A]` ~ `[插槽 D]` |
| 单张卡片的 HTML 内部 DOM 结构 | `scripts/podcast.py` | `[UI 编辑窗口 · HTML 卡片结构]` |
| `units.md` / `stories.md` 的 Markdown 排版 | `scripts/podcast.py` | `[UI 编辑窗口 · Markdown 排版]` |
| 卡片文案语气、长度、禁用开头 | `prompts/2-qa-cards.md`、`prompts/4-narrative-story.md` | `写作规则` / `篇幅约束` |
| 品牌标签、精选标签、是否导出 `cards.html` | `~/.follow-podcast/config.json`（参考 `config/config.example.json`） | `labels` / `output` |

## 双语排版

| 内容 | 桌面 | 窄屏（≤ 47rem） |
| --- | --- | --- |
| 节目标题 | 18–22 px，行高 1.4 | 16 px，行高 1.4 |
| 卡片标题 | 30–36 px，中文行高 1.25，英文 1.14 | 26 px |
| 中文正文 | 17 px，行高 1.76 | 16 px，行高 1.75 |
| 英文正文 | 18 px，行高 1.56 | 17 px，行高 1.56 |

像素值以浏览器默认 16 px 换算。英文字体优先 Georgia、Times New Roman，中文标题用粗黑体，正文优先系统黑体。工具栏、关键词、目录与证据编号采用无衬线。全页使用本机字体，无需在线下载。

主问题是卡面最大的文字。原题含连续两问时，将完整的追问放在下一行，使用较小字号。问题卡先回答，再列关键词和要点，结论边界保持可见。可展开核对原话。故事卡的五句提要按短标签和解释对齐，窄屏英文上下排列。五段正文与原始证据分别展开。

双语卡片在 62rem 起并排，较窄时按问题上下排列。76rem 起显示侧边目录。单语正文最大宽度 46rem。关键词使用原始 `topic_tags`，正文仅为现有短引导语或一处命中的词加粗。题目、摘录与复制文本独立保存，排版标记不写入内容数据。

如果曾覆盖本地模板，请在保留原有自定义项的前提下对照新模板合并。旧版 CSS 或页面结构覆盖可能隐藏新版目录或改变行距。

## 推荐：本地覆盖（升级仓库不丢自定义样式）

```bash
mkdir -p ~/.follow-podcast/templates
cp templates/card-theme.css ~/.follow-podcast/templates/card-theme.css
cp templates/card-shell.html ~/.follow-podcast/templates/card-shell.html
```

运行以下命令可确认当前生效的是默认模板还是你的自定义模板：

```bash
python3 scripts/podcast.py templates
```

改完样式后重新运行 `render`（或只基于已有 `package.json` 导出新目录）即可在浏览器打开 `cards.html` 预览效果。
