# 五行阅读主题 / Reading palettes

打开下载后的 `cards.html`，点击右侧色条选择金、木、水、火、土。每行左侧为自然，右侧为藏地。藏地系列从山川与松赞空间取意，属于独立配色。HTML 内嵌颜色与控件，离线可用。

| 五行 | 自然五行 · Nature | 松赞 · 藏地 · Tibet |
| --- | --- | --- |
| 金 | 雪脊银光 · Silver ridge `nature-metal` | 金顶白墙 · Gilded roof `tibet-metal` |
| 木 | 竹林透日 · Bamboo light `nature-wood` | 青墙木窗 · Teal & timber `tibet-wood` |
| 水 | 深海白浪 · Ocean swell `nature-water` | 拉萨暮云 · Blue hour `tibet-water` |
| 火 | 云海流火 · Sky on fire `nature-fire` | 朱墙金檐 · Sunlit eaves `tibet-fire` |
| 土 | 土林岩影 · Clay cliffs `nature-earth` | 藤椅石庭 · Under the canopy `tibet-earth` |

## 试读与保存

- 「仅此页」保留当前页的选择，重新打开时恢复原设置。「设为默认」在当前浏览器的同一存储域保存选择，供 `auto` 页面读取。按 Esc 或 × 恢复打开选择器前的配色。浏览器禁用存储时仍可在当前页试色。部分浏览器会隔离各个本地文件。
- 自动模式沿用 `arya.five.04`，兼容 `arya.window.03`，无记录时使用 `nature-water`。指定 `--theme` 优先于本地配置。固定 ID 决定页面打开时的颜色，仍可在页内切换。浏览器不会写入本地配置文件。
- 例如，生成时固定为藏地·火「朱墙金檐」。

```bash
python3 scripts/podcast.py render --source examples/trade-demo/source.json \
  --transcript examples/trade-demo/transcript.md --draft examples/trade-demo/draft-full.json \
  --out runs/reading-demo-r1 --theme tibet-fire
```

要将此配色用于以后的导出，只需在 `~/.follow-podcast/config.json` 的 `output` 中设置 `"theme": "tibet-fire"`。保留其他配置。改回 `"auto"` 后重新导出即可使用浏览器偏好。

## 更新色值

[reading-themes.json](reading-themes.json) 管理版本、默认 ID 和十套色值。每套的 `paper`、`ink`、`accent` 对应页面、文字和操作。四个色样按 `swatches` 的排列展示。细线与辅助文字取同组颜色的混合值。交互由 [reading-picker.html](reading-picker.html) 提供，样式见 [reading.css](reading.css)。

修改色值后，维护者在仓库根目录依次运行以下命令。刷新脚本只处理仓库内的成品和示例，检测到主题之外的内容变化时停止。私人导出与旧版本的独立 HTML 保持原样。v0.9 的 18 期旧版页面和数据由 `archive-v0.9.json` 中的 SHA-256 校验。检查时核对其复制内容与链接。使用 `--out <新目录>` 在本地按当前模板生成全部阅读页，保留原始文件。

```bash
python3 scripts/refresh_themes.py
python3 scripts/refresh_themes.py --check
python3 -m unittest discover -s tests
```

## 经典与自定义 CSS

经典皮肤仍使用原深浅色控件，仅五行主题提供十色选择器。已指定的旧皮肤和自定义 CSS 继续生效。

| 主题名（`--theme`） | 视觉气质 | 适合场景 |
|---|---|---|
| `warm-editorial` | 暖米白纸感底色 + 衬线标题 + 柔和阴影 | 人物深度访谈、公众号/长文阅读、通用播客 |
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
