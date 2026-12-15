# 🎨 故事卡 UI 风格编辑指南

`follow-podcast` 把**内容规则**、**数据结构**、**Markdown 排版**和**网页卡片 UI**完全分开，按你想改的内容直接打开对应文件即可：

| 你想改什么 | 打开哪个文件 | 找哪个标记 |
|---|---|---|
| 五行的十套配色与阅读选择器 | `templates/reading-themes.json`、`reading.css`、`reading-picker.html` | [使用说明](STYLE_PRESETS.md) |
| 切换三套经典皮肤（暖纸 / 报刊 / 暗夜） | `templates/STYLE_PRESETS.md`、`templates/themes/*.css` | `--theme` 或 `config.output.theme` |
| 配色、字体、字号、圆角、阴影、卡片宽度、深色模式 | `templates/card-theme.css` | `[窗口 1]` ~ `[窗口 7]` |
| 五段叙事专属色条（起点/阻力/冲突/转折/发展） | `templates/card-theme.css` | `--stage-start` ~ `--stage-development` |
| 顶部 Brand Logo、头部布局、页脚署名/二维码 | `templates/card-shell.html` | `[插槽 A]` ~ `[插槽 D]` |
| 单张卡片的 HTML 内部 DOM 结构 | `scripts/podcast.py` | `[UI 编辑窗口 · HTML 卡片结构]` |
| `units.md` / `stories.md` 的 Markdown 排版 | `scripts/podcast.py` | `[UI 编辑窗口 · Markdown 排版]` |
| 卡片文案语气、长度、禁用开头 | `prompts/2-qa-cards.md`、`prompts/4-narrative-story.md` | `写作规则` / `篇幅约束` |
| 品牌标签、精选标签、是否导出 `cards.html` | `~/.follow-podcast/config.json`（参考 `config/config.example.json`） | `labels` / `output` |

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
