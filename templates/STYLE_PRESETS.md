# 故事卡主题预设 / Card Style Presets

借鉴渐进式风格选择思路：`templates/card-theme.css` 负责所有卡片的**基础布局与组件结构**，`templates/themes/*.css` 只覆盖 **CSS 变量（配色、五段色条、圆角、阴影、标题字体）**，零依赖、几十行即可新增一套全新皮肤。

| 主题名（`--theme`） | 视觉气质 | 适合场景 |
|---|---|---|
| `warm-editorial`（默认） | 暖米白纸感底色 + 衬线标题 + 柔和阴影 | 人物深度访谈、公众号/长文阅读、通用播客 |
| `ink-minimal` | 纯白底 + 1.5px 黑墨细线 + 0 阴影 + 利落方角 | 商业研报、打印/PDF 导出、极简报刊风截图 |
| `night-studio` | 深炭黑底 + 柔光深蓝卡片 + 青蓝/琥珀色条 | AI / 开发者 / 科技播客、夜间阅读、演示投屏 |

## 如何使用

- **临时指定主题**：
  ```bash
  python3 scripts/podcast.py render --source ... --transcript ... --draft ... --out runs/ep-r1 --theme ink-minimal
  ```
- **设为个人默认主题**：在 `~/.follow-podcast/config.json` 中设置 `"output": { "theme": "night-studio" }`（或在对话里直接说「以后卡片默认用暗夜演播室风」）。
- **新增你自己的主题（不改仓库代码）**：
  复制任意一份皮肤到 `~/.follow-podcast/templates/themes/my-brand.css`，修改 `:root` 里的颜色和圆角，然后传 `--theme my-brand` 即可。运行 `python3 scripts/podcast.py templates` 可列出所有可用主题。
