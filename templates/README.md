# 🎨 故事卡 UI 风格编辑指南

`follow-podcast` 把**内容规则**、**数据结构**、**Markdown 排版**和**网页卡片 UI**完全分开，按你想改的内容直接打开对应文件即可：

| 你想改什么 | 打开哪个文件 | 找哪个标记 |
|---|---|---|
| 三组五行点缀色与工具栏控件 | `templates/reading-themes.json`、`reading.css`、`reading-picker.html` | [使用说明](STYLE_PRESETS.md) |
| 切换三套经典皮肤（暖纸 / 报刊 / 暗夜） | `templates/STYLE_PRESETS.md`、`templates/themes/*.css` | `--theme` 或 `config.output.theme` |
| 配色、字体、字号、圆角、阴影、卡片宽度、深色模式 | `templates/card-theme.css` | `[窗口 1]` ~ `[窗口 7]` |
| 五段叙事小标题颜色（起点/阻力/冲突/转折/发展） | `templates/card-theme.css` | `--stage-start` ~ `--stage-development` |
| 顶部 Brand Logo、头部布局、页脚署名/二维码 | `templates/card-shell.html` | `[插槽 A]` ~ `[插槽 D]` |
| 单张卡片的 HTML 内部 DOM 结构 | `scripts/podcast.py` | `[UI 编辑窗口 · HTML 卡片结构]` |
| `units.md` / `stories.md` 的 Markdown 排版 | `scripts/podcast.py` | `[UI 编辑窗口 · Markdown 排版]` |
| 卡片文案语气、长度、禁用开头 | `prompts/2-qa-cards.md`、`prompts/4-narrative-story.md` | `写作规则` / `篇幅约束` |
| 品牌标签、精选标签、是否导出 `cards.html` | `~/.follow-podcast/config.json`（参考 `config/config.example.json`） | `labels` / `output` |

## 极简暖纸双语布局

- **左文右图 16:9 封面头图**：头部左侧展示单集标题与元信息，右侧为 16:9 封面区（窄屏自动置顶）。优先加载视频平台官方封面（YouTube 自动从单集 ID 引用官方缩略图，Bilibili 等可通过 `source.cover_url` 指定官方封面）并叠标「▶ 原视频」点击跳转；无视频源的本地文稿或断网/外链受限时，无缝展示同尺寸**极简文字封面**（左侧 5px 色带随当前五行色实时联动），绝无破图。
- **浅色默认**：暖纸底（`#f6f4ef`）+ 纯白圆角卡（`#ffffff`）+ 暖炭黑衬线标题（`#1c1917`），无侧边目录栏与弹出框干扰；双语默认左右并排对照，窄屏自动上下堆叠。
- **阶段 A（问题卡）**：直接展示核心回应、讨论要点、原文金句引用与结论边界，顶部配秒级跳转徽章与一键复制按钮。
- **阶段 B（五段叙事卡）**：上方 5 行速览提要 + 下方**直接展开的五段彩色竖条正文**（起点 / 阻力 / 冲突 / 转折 / 发展），底部提供可折叠的「查看原文溯源」证据抽屉（打印时自动展开）。
- **三组五行点缀 + 深浅色对称切换**：工具栏右上角内置 `[ A · 宋瓷 ▾ | ● ● ● ● ● ]`（支持 A 宋瓷 / B 唐卡 / C 纸刊，默认亮起 A 组·金）与 `[ 🌙 深色 / ☀️ 浅色 ]` 按钮。深色模式下自动启用同色相双 Token 矿物色校准，全页使用系统离线字体，零外部依赖。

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

改完样式后重新运行 `render` 或 `python3 scripts/refresh_themes.py` 即可刷新 `cards.html` 并在浏览器中预览效果。
