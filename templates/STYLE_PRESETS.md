# 五行点缀主题与经典皮肤 / Five-Element Accent Palettes

默认采用**极简暖纸白卡**（浅色 `#f6f4ef` 暖纸底 + `#ffffff` 白卡 + `#1c1917` 暖炭黑衬线标题；深色 `#141311` 炭黑底 + `#1d1b18` 深卡），并在右上角工具栏内嵌 **A / B / C 三组五行点缀色系 × 5 颗圆点**（无需弹窗，单文件离线可用），默认打开为 **A · 宋瓷矿石 · 金（`song-metal`）**。

点缀色仅作用于激活胶囊、跳转时间戳徽章、引用竖线与链接悬停色，保持卡片底色与正文的纯净纸刊阅读感；深色模式下采用**同色相双 Token 矿物校准**（按钮与圆点保留深沉原色 + 暖白字，标签与链接文字适度提亮至 WCAG AA ≥ 5.3:1），彻底消除深色偏粉发白失真。

## 三组五行点缀色表（共 15 色）

| 五行 | A · 宋瓷矿石（默认）`song-*` | B · 藏地唐卡 `tibet-*` | C · 莫兰迪纸刊 `editorial-*` |
|---|---|---|---|
| **金**（默认） | 鎏金青铜 `song-metal` (`#7D6333` / 深填 `#856A36` / 深字 `#B89A60`) | 佛顶暗金 `tibet-metal` (`#8A5A16` / 深填 `#96641C` / 深字 `#C29046`) | 铂灰银锡 `editorial-metal` (`#565E68` / 深填 `#626B77` / 深字 `#8E98A4`) |
| **木** | 竹影青苔 `song-wood` (`#2F5D46` / 深填 `#3A7156` / 深字 `#64A585`) | 藏青绿松 `tibet-wood` (`#1F5E54` / 深填 `#277568` / 深字 `#4DA899`) | 鼠尾草墨 `editorial-wood` (`#3F6152` / 深填 `#4C7563` / 深字 `#709D89`) |
| **水** | 远山徽靛 `song-water` (`#2C4E6E` / 深填 `#3B6891` / 深字 `#6D99C1`) | 拉萨暮青 `tibet-water` (`#34506B` / 深填 `#466A8E` / 深字 `#7294B6`) | 雾海灰蓝 `editorial-water` (`#3A5F78` / 深填 `#46718E` / 深字 `#709BB7`) |
| **火** | 哑光朱砂 `song-fire` (`#9B3B2E` / 深填 `#AD4234` / 深字 `#D07C70`) | 宫墙绛紫 `tibet-fire` (`#7A2E46` / 深填 `#A13E5D` / 深字 `#C57890`) | 枯玫瑰陶 `editorial-fire` (`#8F4742` / 深填 `#9E4F49` / 深字 `#C27E79`) |
| **土** | 赭石茶棕 `song-earth` (`#6E4B32` / 深填 `#8A5E3E` / 深字 `#B68866`) | 庭院藤褐 `tibet-earth` (`#7B4326` / 深填 `#9B5531` / 深字 `#C47F5B`) | 焦糖胡桃 `editorial-earth` (`#6F533E` / 深填 `#86644B` / 深字 `#AF8C72`) |

> 兼容旧参数：旧版 `nature-*` 会自动映射到 `song-*`（如 `--theme nature-wood` → `song-wood`）。

## 切换、深浅色与偏好记忆

- **页内切换**：在工具栏右侧直接切换下拉色系（`A · 宋瓷` / `B · 唐卡` / `C · 纸刊`）与 5 颗五行圆点，自动保存至浏览器本地存储 `follow-podcast.five.v1`（仅在 `--theme auto` 时自动恢复）。
- **深浅色对称切换**：浅色模式下按钮显示 `🌙 深色`，切至深色模式后显示 `☀️ 浅色`，偏好保存在 `follow-podcast.mode.v1`。
- **命令行指定默认打开色**：
  ```bash
  python3 scripts/podcast.py render --source examples/trade-demo/source.json \
    --transcript examples/trade-demo/transcript.md --draft examples/trade-demo/draft-full.json \
    --out runs/reading-demo-r1 --theme tibet-fire
  ```
- **持久化个人默认主题**：运行 `python3 scripts/theme_manager.py set --theme song-wood`（或 `--theme fire --landscape tibet`），或在 `~/.follow-podcast/config.json` 中设置 `"output": { "theme": "tibet-fire" }`；改回 `"auto"` 恢复浏览器偏好。

## 更新色值与刷新现货卡片

[reading-themes.json](reading-themes.json) 是 3 组 × 5 色（15 套）的唯一数据源，控件模板见 [reading-picker.html](reading-picker.html)，样式见 [reading.css](reading.css)。

修改色值或模板后，在仓库根目录运行：

```bash
python3 scripts/theme_manager.py verify
python3 scripts/refresh_themes.py
python3 scripts/refresh_themes.py --check
python3 -m unittest discover -s tests
```

## 经典 CSS 皮肤与自定义覆盖

经典全页皮肤仍通过 `--theme` 或 `~/.follow-podcast/config.json` 继续生效：

| 主题名（`--theme`） | 视觉气质 | 适合场景 |
|---|---|---|
| `warm-editorial` | 暖米白纸感底色 + 鎏金青铜点缀 + 衬线标题 | 人物深度访谈、公众号/长文阅读 |
| `ink-minimal` | 纯白底 + 1.5px 黑墨细线 + 0 阴影 + 利落方角 | 商业研报、打印/PDF 导出、极简报刊风截图 |
| `night-studio` | 深炭黑底 + 柔光深蓝卡片 + 青蓝/琥珀色条 | AI / 开发者 / 科技播客、夜间阅读、演示投屏 |

如需自定义皮肤而不改仓库代码，复制任意一份皮肤到 `~/.follow-podcast/templates/themes/my-brand.css`，传 `--theme my-brand` 即可。运行 `python3 scripts/podcast.py templates` 查看所有可用主题。
