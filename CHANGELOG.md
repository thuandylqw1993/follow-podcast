# Changelog

记录 prompt、数据契约与脚本的每次变更，方便使用者评估对输出的影响。

## [0.15.0] - 2026-12-30

### 新增第 22 期现货故事卡（a16z × Sam Altman）+ B 站/小宇宙原生多平台架构升级
- **第 22 期 `a16z-sam-altman-where-ai-takes-us-next`**（*a16z* · Sam Altman / Ben Horowitz / Erik Torenberg，`oXqDllZfe5g`，`2026-12-06` 发布，`2026-W53` 精选）：
  - 原生采用左文右图 16:9 YouTube 官方封面 + 三组五行点缀色工具栏，含 **9 组双语问题卡 + 3 组五段故事卡**（28 条全量逐字证据）：
    1. 天生加速派为何踩刹车：后量子加密警报、「机器时间 vs 人类时间」与动态人机智力差/困惑度上限；
    2. 10,000 个零自尊 Agent 蜂群（Swarms）：数小时千万行 Lean 形式化验证、通缩型「新文艺复兴」与 3 人配 Agent 舰队；
    3. 「别把美国人当快乐宠物养」：美国 AI 公众情绪低谷复盘、10 年投资锁仓动摇与创始人「别发疯」法则。
  - 公共库总计 **22 期现货双语故事卡**（181 组问题卡 · 61 组五段叙事卡）+ **166 期⚡可点播生成池**（总表 188 期零重复）。
- **B 站与小宇宙原生多平台架构升级**（`scripts/fetch_cn_podcast.py`、`scripts/catalog_rules.py`、`scripts/ingest_csv.py`、`scripts/publish_to_library.py`、`scripts/search_library.py`、`scripts/podcast.py`）：
  - 目录主键、导入、周报排序与发布升格全面支持 **YouTube (`yt:`) + B 站 (`bili:BV...`) + 小宇宙 (`xyz:<episode_id>`)**；
  - 新增零依赖抓取脚本 `scripts/fetch_cn_podcast.py`，支持抓取小宇宙节目/单集与 B 站 UP 主/BV 视频的精确日期、频道名、官方封面，并支持直接配对 `.docx`/`.txt`/`.md`/`.srt`/`.vtt` 本地转写稿；
  - 卡片渲染层新增 `▶ 小宇宙原节目` 官方封面角标与 B 站 `?t=<秒>` 证据秒级跳转链接，并补充多平台端到端回归测试（50/50 单元测试全绿）。

## [0.14.0] - 2026-12-26

### `@20VC` 频道长播客首批入库（现货 19 → 21 期 + 13 期长播客点播池）& 频道抓取修复
- **现货双语故事卡扩充（`2026-W52`，19 → 21 期）**，原生配备 `v0.13.0` 左文右图 16:9 YouTube 官方封面 + 三组五行点缀色工具栏：
  - **第 20 期 `20vc-2026-startup-awards`**（*20VC with Harry Stebbings* · Harry Stebbings / Jason Lemkin / Rory O'Driscoll，`utTTa5vPlrw`，`2026-12-22`）：9 组双语问题卡 + 3 组五段故事卡（2026 年度创业奥斯卡：Perplexity 9 个月冲破 10 亿美元逆袭、SaaSpocalypse 下 1,600 小时 AI 销售拆穿 Vibe Coding 谎言、与顶级二号位杠杆）。
  - **第 21 期 `20vc-meta-agent-wars`**（*20VC with Harry Stebbings* · Harry Stebbings / Jason Lemkin / Rory O'Driscoll，`twwbpWMRvv8`，`2026-12-17`）：9 组双语问题卡 + 3 组五段故事卡（Meta 封杀 Instinct 与横向 Agent 平台绞杀战、Exa/ClickHouse/Rogo 投委会“Agent 优先”新铁律、与网安危机税/Adobe 0% 增长警示）。
- **新增 13 期 `@20VC` 长播客（54–91 分钟，零 Shorts）进入⚡可点播生成池**：
  - 公共库总计 **21 期现货双语故事卡**（172 组问题卡 · 58 组五段叙事卡）+ **166 期⚡可点播生成池**（总表 187 期零重复）。
- **修复 `scripts/fetch_youtube.py` 频道主页解析缺陷**（`extract_channel_id_from_html`）：
  - 优先匹配 `<link rel="canonical">`、Atom RSS `channel_id=`、`<meta itemprop>` 与 `"externalId"`，修复 YouTube 频道主页将推荐/关联子频道（如 `Business of Sport`）误识别为主频道 ID 的问题，并补充回归单元测试（`tests/test_workflow.py`）。
- **收紧隐私扫描规则避免误拦商业播客公司名**（`scripts/auto_update.py`、`tests/test_workflow.py`）：将泛匹配 `shopify` 精确为 `@shopify\.com`，避免将商业播客正常讨论上市公司（如 Shopify 总裁 Harley Finkelstein）误判为个人隐私泄露。

## [0.13.0] - 2026-12-17

### 左文右图 16:9 平台官方封面 + 离线/本地文稿文字封面自动兜底
- **单集头图升级为左文右图 16:9 杂志版式**（`templates/card-shell.html`、`templates/card-theme.css`、`scripts/podcast.py`、`scripts/digest.py`）：
  - 优先展示视频平台官方封面：YouTube 单集自动引用官方 `i.ytimg.com` 封面（`maxresdefault.jpg` 优先，遇 120×90 占位或缺失自动降级 `hqdefault.jpg`），并开放 `source.cover_url` / `thumbnail_url` 字段支持 Bilibili、小宇宙、Podcast RSS 等其他平台官方封面；封面右下角叠标「▶ 原视频 / ▶ B站原视频」点击直达原片。
  - **零破图渐进呈现与离线兜底**：文字封面默认铺底，官方封面图仅在真实加载校验通过后平滑淡入；断网、外链受限或无视频源的本地文稿（12 期）无缝显示同尺寸 16:9 **极简文字封面**（含当前五行色 5px 左侧色带、频道标签、日期、主题、嘉宾与卡片计数），同步响应三组五行配色与深浅色模式。
- **全量刷新全部 19 期现货卡片 + 3 份示例视图**：7 期 YouTube 单集启用官方封面 + 文字封面兜底，12 期本地文稿启用纯离线文字封面，全部 `package.json`、`units.md`、`stories.md` 与 `data-copy-text` 零改动。

## [0.12.0] - 2026-12-16

### 极简暖纸故事卡回归 + 三组五行点缀色自选 & 深浅色保真校准
- **回归极简暖纸白卡骨架**（`templates/card-theme.css`、`templates/card-shell.html`、`scripts/podcast.py`）：
  - 恢复轻量暖纸底（`#f6f4ef`）+ 纯白圆角卡（`#ffffff`）+ 直接展开的五段彩色竖条正文 + 底部可折叠原文溯源，移除侧边目录栏、十色弹窗与正文折叠层。
  - 修正旧版亮蓝标题问题，主标题与卡面标题统一为暖炭黑衬线体（`#1c1917`），悬停轻染当前五行点缀色。
- **内嵌三组五行点缀色配方（共 15 色，默认 A 组·金）**（`templates/reading-themes.json` v07、`templates/reading-picker.html`、`templates/reading.css`）：
  - 工具栏右上角新增极简内嵌控件 `[ A · 宋瓷 ▾ | ● ● ● ● ● ]`，支持用户在 **A · 宋瓷矿石（`song-*`）**、**B · 藏地唐卡（`tibet-*`）**、**C · 莫兰迪纸刊（`editorial-*`）** 三组方案与金木水火土 5 颗圆点间零弹窗自选，默认打开为 **A · 宋瓷 · 金（鎏金青铜 `song-metal`）**，并兼容旧版 `nature-*` 别名与三套经典 CSS 皮肤。
- **深色模式同色相双 Token 矿物色校准 & 对称主题按钮**：
  - 彻底修复深色模式下五行颜色发粉/发白失真问题：每色配备 `dark_fill`（按钮/圆点保持深沉原色 + `#f7f4ee` 暖白字，对比度 ≥ 4.6:1）与 `dark_text`（标签/链接文字适度提亮，对比度 ≥ 5.3:1），并同步校准深色五段竖条配色。
  - 修复深浅色切换按钮文案不对称问题：浅色模式下固定显示 `🌙 深色`，深色模式下固定显示 `☀️ 浅色`。
- **全量刷新公共库全部 19 期现货卡片 + 3 份示例视图**：
  - 通过 `scripts/refresh_themes.py` 同步刷新 `library/episodes/*/cards.html`（全部 19 期）与 `examples/runs/*/cards.html`（3 份示例），同时校验全部 `package.json`、`units.md`、`stories.md` 与 `data-copy-text` 零改动。

## [0.11.0] - 2026-12-16

### PRD v3.2 推荐排序、严格时间口径与订阅周报引擎
- **升级 `scripts/search_library.py weekly` 统一排序引擎**：
  - 成品与可点播池按可靠身份去重合并，仅按共享字段（`title`、`title_zh`、`channel`）及公开双语同义词表计算兴趣匹配数，排序为「命中兴趣项数降序 → 原发布日期降序 → 稳定 ID 升序」，成品状态不抬升排名。
  - 严格区分 `--basis published`（默认，支持 `--window week|7d|30d` 与 ISO 跨年周，排除未知/未来日期且绝不跨周回退）与 `--basis curated` / `latest-curated`（显式展示 `YYYY-MM-DD 发布 · YYYY-Www 精选`）。
  - 区分空结果原因（`empty_window`、`no_topic_match`、部分索引缺失、离线不可用），JSON 与 Markdown 严格同序。
- **新增 `scripts/digest.py`、`scripts/theme_manager.py` 与 `scripts/auto_update.py`**：
  - 读者侧周报订阅（支持夏令时顺延/防重复、同日发送后补录、试读预览、无缝复用 `v0.10.0` 十套五行配色选择器）全部仅写 `~/.follow-podcast/`；
  - 主题清单校验与按组增量缓存同步（兼容 `templates/reading-themes.json` 与老版 3 套主题，校验失败自动回退）；
  - 维护端暂存批量发布严格区分人工审核与白名单自动审核，拒绝未授权写入/残缺字幕并在校验或隐私扫描失败时原子回滚。
- **更新 `SKILL.md`、`prompts/6-library-query.md`、`README.md`、`README.en.md`、`config/config.example.json`**：纳入来源严格隔离红线（禁止外部全网搜索结果混入公共库推荐列表）。

### 现货故事卡扩充（18 → 19 期）与全量回归测试（T01–T27）
- **第 19 期 `ai-engineer-lauren-tan-all-code-is-slop`**（*AI Engineer* · Lauren Tan / Potato，SpaceXSI / Grokbot，`O_zcc6Xl12g`，`2026-W51`）：原生使用 `v0.10.0` 双语对齐阅读器渲染，含 8 组双语问题卡 + 3 组五段故事卡（单月 11,000 PR / 0.5% 回滚率背后的“代码园艺” / 封禁 99% 注释与 React `useEffect` / 70% 日常 Token 投入 CDP + Feature Map + TLA+/Lean/Bombadil 验证与先打地基再造软件工厂）。
- 公共库同步更新至 **19 期现货双语故事卡**（154 组问题卡 · 52 组五段叙事卡）+ **153 期⚡可点播生成池**（`O_zcc6Xl12g` 自动从点播池升格，总表 172 期零重复）；18 期 v0.9 归档视图保持原样通过 `refresh_themes.py --check`。

## [0.10.0] - 2026-12-16

- 阅读器升级为问题前置、双语卡片网格对齐、响应式目录与可折叠证据溯源，保留十套五行阅读配色与本地归档导出能力（`tests/test_reading_layout.py`）。

## [0.9.0] - 2026-12-15

- 五行阅读主题现有自然与藏地两系，共十套离线配色。新导出默认使用 `auto`，无偏好时从自然·水开始。
- 故事卡工具栏支持临时试色、撤销及保存浏览器偏好。保留三套经典皮肤与本地 CSS 覆盖。
- 修正技能描述中冒号导致的 YAML 解析错误。
- 同步随包故事卡和示例的主题控件。新增色彩对比度、主题覆盖、内容一致性测试和 `scripts/refresh_themes.py --check`。内容协议及库索引不变。

## [0.8.0] - 2026-12-10

### 现货故事卡扩充（11 → 18 期）
- 从新上传的 11 份本地文稿中去重合并为 7 期独立播客/精华片段（原始转写文稿均保留于本地 gitignored `work/`，公共库 `library/` 仅同步核验后的双语故事卡与短摘录）：
- **第 12 期 `salad-ep06-physical-ai-lvmm`**（*《沙拉看世界》Ep06* · Andy × Sunyi）：7 组双语问题卡 + 3 组五段故事卡（Physical AI 空间智能与世界模型 3D 记忆 / LVMM 显式视觉记事本与机器人真机泛化 / 重读《苦涩的教训》与 AI 作为 Thought Partner）。
- **第 13 期 `lenny-feifei-li-world-models`**（*Lenny’s Podcast* · 李飞飞 Fei-Fei Li）：8 组双语问题卡 + 3 组五段故事卡（ImageNet 逆流破局与“三体物理”法则 / World Labs 商业世界模型 Marble 与空间智能商业化 / 北极星原则、以人为本 AI 与“不要怕提出大问题”）。
- **第 14 期 `minghao-ai-2026-landscape-investing`**（*明浩 2026 AI 格局复盘*）：9 组双语问题卡 + 3 组五段故事卡（Agent 基础设施范式与全模态融合 / 五层蛋糕模型与中国算电-硬件优势 / 投资人眼中的“西游记”团队结构与反共识定价）。
- **第 15 期 `beijing-humanoid-pelican-vl`**（*《商业漫谈》× 北京人形机器人创新中心*）：7 组双语问题卡 + 3 组五段故事卡（三块乐高惨案与 DPPO“高考刷错题法” / 夹寿司测试、可供性 Affordance 与触觉记忆力控 / 拒绝做“日吃几十公斤的大象”：180 万精洗数据与北大研二实习生打造开源 72B 具身大脑）。
- **第 16 期 `shenme-radio-warner-bros-history`**（*《什么电台》* · 孔老师 × 小宋老师）：8 组双语问题卡 + 3 组五段故事卡（网飞/派拉蒙天价竞购华纳的 IP 价值底层 / 从卖马放电影到《爵士歌王》影史第一句有声对白与山姆悲情谢幕 / 华纳兄弟在好莱坞孤勇反纳粹拍出《卡萨布兰卡》）。
- **第 17 期 `acquired-3-criteria-partnership`**（*Acquired 创始人精华片段* · `excerpt`）：2 组双语问题卡 + 1 组五段故事卡（打造爆款商业播客的三条铁律与“五年半 50/50 合伙人”绝对信任观）。
- **第 18 期 `buffett-sixth-wish-energy`**（*新春特辑（下）精华* · 杨汝晴 · `excerpt`）：2 组双语问题卡 + 1 组五段故事卡（警惕人生“第六个愿望”与小精力人群用巴菲特 25/5 法则守住人生刀刃）。
- 公共库同步更新至 **18 期现货双语故事卡**（146 组问题卡 · 49 组五段叙事卡）+ **154 期⚡可点播生成池**（总表 172 期，1:1 同步 `catalog.csv` 与 `CATALOG.md`）。

## [0.7.0] - 2026-12-09

### 现货故事卡扩充（6 → 11 期）与本地转写文稿支持
- **支持 `source_origin: "local_transcript"` 无链接本地转写文稿入库**：`scripts/podcast.py` 与 `scripts/search_library.py` 优雅兼容 `source_url: null` 的线下讲座/本地转写文稿，全链路校验、渲染、检索与目录输出均无 `[title](None)` 断链；原始转写文稿仍严格仅留本地 `work/`（gitignored），绝不进入公共库 `library/`。
- **第 7 期 `wandian-zhanglu-anthropic-s1`**（*晚点聊 LateTalk* · Fusion Fund 张璐 × 曼琪）：9 组双语问题卡 + 3 组五段故事卡（Anthropic S-1 NRR 900% 与单月 5 亿美元账单 / 80% 算力转向推理与高监管医疗创业 / SpaceX 招股书三大板块与星舰 V3 附段）。
- **第 8 期 `hbs-brooks-talk-framework`**（*Harvard Business School Talk* · Prof. Alison Wood Brooks）：9 组双语问题卡 + 3 组五段故事卡（哈佛《Talk Gooder》与 30 秒话题预备 / 倾听三步法、共识锚定与话题金字塔 / 话霸疏导、职场搭子应对打断与“自我分身术”化解贬损）。
- **第 9 期 `fupeng-ai-cycle-wealth`**（*不会就问* · 付鹏）：8 组双语问题卡 + 3 组五段故事卡（15 年股灾十倍场外杠杆与小红书指数/泡泡玛特代际观察 / 大厂自由现金流转负与英伟达 CDS 裂痕 / AI 漫剧全线亏损揭示旧生产关系与财富三阶段）。
- **第 10 期 `aws-yu-ai-life-sciences`**（*AWS 生命科学专题分享* · 于老师）：7 组双语问题卡 + 3 组五段故事卡（业务部门直接买单与本体论+双知识库治 Agent 失控 / 抗体发现、确定性工程与黑灯实验室 Physical AI / 月烧 3 万美元 Token 悟透“经验没有压缩算法”）。
- **第 11 期 `gavin-sunrise-sell-tokens-us`**（*出海 AI 访谈录 Ep.64* · Gavin · Sunrise）：10 组双语问题卡 + 3 组五段故事卡（避开旧金山红海去美国中部抓缺人 SMB / Oura Ring 美式 Premium 与 Kimi 隐匿广告翻车教训 / 3 个月 To B 破冰手册：行业小展、扫街与付费 Demo）。
- 公共库同步更新至 **11 期现货双语故事卡**（103 组问题卡 · 32 组五段叙事卡）+ **154 期⚡可点播生成池**（总表 165 期，1:1 同步 `catalog.csv` 与 `CATALOG.md`）。

## [0.6.2] - 2026-12-09

### 现货故事卡扩充（4 → 6 期）
- **第 5 期 `svg-claude-eng-lead`**（*Silicon Valley Girl* · Anthropic Claude 工程负责人 Felix Rieseberg，`D-SVFneJ_Nk`）：10 组双语问题卡 + 3 组五段故事卡（拆掉 2024 角色人设与“传送带”陷阱 / 红队对抗评审 + 裁判模型双层防错 / 3 步提炼隐性品味 + 并行盲测破老板瓶颈）。
- **第 6 期 `svg-brian-chesky`**（*Silicon Valley Girl* · Airbnb CEO Brian Chesky，`iJlyNupMOzA`）：8 组双语问题卡 + 3 组五段故事卡（押注 Agent 否定 Chatbot / 废掉 Token 排行榜与年写 30 万字“烂笔记”配 AI 筛点子 / “梵高无法刷信息流”与屏幕尺寸专注定律）。
- `library/catalog.csv`、`library/CATALOG.md` 与 `library/watchlist.json` 自动同步：现货故事卡扩充至 **6 期**（60 组问题卡 · 17 组五段故事卡），可点播生成池同步减至 **154 期**（总表仍为 160 期、无重复行）。

## [0.6.1] - 2026-12-09

### 体验升级
- **将可点播生成池扩展至近两年（2025–2026）全量有效 YouTube 链接（160 期总表：4 期现货故事卡 + 156 期⚡可点播生成池）**：取消 `limit-per-feed` 条数截断，完整收录 Silicon Valley Girl 2025–2026 全部 121 期 + B 站已核验 YouTube 37 期（同步更新 `catalog.csv`、`CATALOG.md` 与 `watchlist.json`）。
- **搜索 / 推荐一键触发生成故事卡**：升级 `search_library.py`（`search`、`weekly`、`catalog` 与新增 `recommend` 子命令）与 `prompts/6-library-query.md`，用户搜关键词或看推荐命中池内任意播客时，直接展示编号候选与一键生成提示，回复编号即可自动拉取原版 YouTube 字幕进入模式 2 生成双语故事卡（零脑补、零策展人 API 消耗）。

## [0.6.0] - 2026-12-09

### 统一与简化
- **统一 7 列极简 CSV 结构 ↔ `CATALOG.md` 1:1 同构同步**：新增单一真相源 `scripts/catalog_rules.py` 与标准模板 `templates/urls.template.csv`，统一采用 7 列精简字段（`date, channel, title, url, note, status, cards`）。`library/catalog.csv` 与 `library/CATALOG.md` 每次导入或发布自动双向同步，已发布与待精读两区采用完全一致的 6 列展示表头且零重复行。
- **统一内容抓取与过滤规则**：`fetch_youtube.py list` 新增 `--since` 与 `--out-csv` 直接输出标准 7 列简化 CSV，与 `ingest_csv.py` 共用同一套过滤规则（默认规范化 YouTube 链接、跳过 `/shorts/`、`<180` 秒短片、财报电话会与未核对溯源条目、按 `video_id` 去重），彻底省去手工删列与表格格式转换步骤。
- **兼容与归一化**：`ingest_csv.py` 支持直接导入标准 7 列 CSV、极简纯 `url` 单列表以及历史多列 YouTube/B 站导出表，并新增 `normalize` 子命令可一键洗出标准 7 列简化 CSV。

## [0.5.0] - 2026-12-09

### 新增
- **频道 CSV 极简入库流水线 `scripts/ingest_csv.py`**：零依赖自动识别 YouTube 频道导出表、B 站 AI 播客原声溯源表与通用 CSV，自动按 YouTube video ID 去重、过滤未核对条目与财报电话会、写入轻量 `library/watchlist.json` 并同步渲染 `library/CATALOG.md`；内置 `pick` 子命令跨频道轮转推荐下一批待精读条目及现成抓取命令。
- **`CATALOG.md` 双区联动与状态自动翻转**：`publish_to_library.py` 升级自动将已发布故事卡与 `watchlist.json` 关联，新单集入库后自动把片单对应条目从 `⏳ 待精读` 翻转为 `✅ 已出故事卡`；`search_library.py search` 与 `catalog` 同时支持展示待精读片单命中并明确标注“尚未生成故事卡”，杜绝看标题脑补。
- **公共库新增第 3、4 期旗舰双语故事卡**（各取自两大频道最新代表作，均已全集核验逐字稿、仅入库卡片与短摘录）：
  - 第 3 期 `svg-yossi-matias`：*Silicon Valley Girl* 对话 Google Research 负责人 Yossi Matias（`W4TATlqBD0A`，8 组问题卡 · 2 组五段故事卡）。
  - 第 4 期 `lenny-tulsee-doshi`：*Lenny's Podcast* 对话 Gemini 产品负责人 Tulsee Doshi（`qGf2Yvan4Wg`，10 组问题卡 · 3 组五段故事卡）。

## [0.4.0] - 2026-12-09

### 新增
- **每周播客链接总表 `library/CATALOG.md` 与周次推荐**：`publish_to_library.py` 新增 `--week` 与 `--editor-note`，每次入库自动生成人眼与 ChatGPT 网页工具均可直读的 `library/CATALOG.md`；`search_library.py` 新增 `weekly` 与 `catalog` 子命令。
- **公共库第 2 期**：收录 *Uncapped with Jack Altman · Ep. 25*（Lulu Cheng Meservey 聊 PR & Comms，`GRoU1T4E9rQ`）完整两阶段双语故事卡（仅卡片与短摘录，不含完整原字幕），支持跨期关键词检索。
- **3 套开源卡片主题预设（`templates/themes/`）+ 一键复制**：内置 `warm-editorial`（默认）、`ink-minimal`、`night-studio` 与 `templates/STYLE_PRESETS.md`；`podcast.py render` 支持 `--theme`；`cards.html` 每张卡新增纯前端「📋 复制」纯文本按钮。
- **Onboarding、对话即配置与 7 大场景排雷**：新增静默自检脚本 `scripts/doctor.py`，升级 `SKILL.md` 加入“先给糖再问偏好”迎新流程、自然语言改配置映射表、ChatGPT 网页工具读取 `CATALOG.md` 兜底与 7 大真实场景 Gotchas。

## [0.3.0] - 2026-12-08

### 新增
- **公共精选播客库 `library/`**：新增静态总索引 `library/index.json` 与 `library/episodes/<slug>/` 目录规范，仅收录成品双语故事卡与简短逐字摘录（绝不收录第三方完整逐字稿），并以 Lenny's Podcast · *Meta's Muse* 作为第 1 期种子内容（标记为 `draft` 待人工最终签核）。
- **`scripts/search_library.py`**（零依赖、0 Token 检索）：支持 `list` / `search` / `get`，优先拉取 GitHub Raw 最新索引并支持离线自动回退本地库；内置中英文混合分词（含中文 2 字切片）与字段加权排序，仅按需加载命中单集的卡片与关联 `claims`。
- **`scripts/publish_to_library.py`**：策展人一键将通过校验的 `runs/<ep>` 收录进 `library/`、自动过滤掉原始逐字稿并重建 `library/index.json`。
- **`prompts/6-library-query.md`**：定义公共库关键词检索、零命中同义词二次检索、以及基于真实证据跨卡重组五段叙事卡的规则。
- 更新 `SKILL.md`、`README.md`、`README.en.md`、`config/config.example.json`，将「模式 1：关键词查公共库」设为默认入口，并补充 WorkBuddy 与 ChatGPT 安装说明。

## [0.2.1] - 2026-12-08

### 修复与优化
- **修复 ChatGPT / Agent 客户端只贴审稿单而不展示故事卡的问题**：在 `SKILL.md`、`prompts/3-narrative-pitch.md` 与 `prompts/5-bilingual-check.md` 中新增硬性「对话交付展示规则」，要求第一屏直接完整输出故事卡正文（`stories.md` / `units.md`），第二屏提供 `cards.html` 等文件下载链接，第三屏仅给 3–5 行审稿摘要，禁止用 `review.md` 替代故事卡。
- 新增 `python3 scripts/podcast.py preview --dir <run_dir>` 子命令，一键输出“故事卡优先”的对话交付稿。
- `SKILL.md` 补充 `$SKILL_DIR` 路径定位提示，避免在其他工作目录调用脚本报找不到文件。
- 整合真机测试修复：支持 `(00:00)` 小括号章节格式、`yt-dlp` 遇 429 回退 `youtube-transcript-api` 时合并保留元数据与章节、venv 同级目录自动发现 `yt-dlp`。

## [0.2.0] - 2026-12-07

### 新增
- `scripts/fetch_youtube.py`：支持零 API Key 的本地 YouTube 频道/播放列表视频发现（Atom RSS + `ytInitialData` HTML 回退）、单集字幕与章节抓取（`yt-dlp` → `youtube-transcript-api` → `needs_input` 手动兜底）以及 `state.json` 去重。
- **两阶段双语故事卡流水线**（Data Contract v2.0）：
  - **阶段 A（`question_cards` → `units.md`）**：按原文顺序以每个讨论问题为单元，输出中英双语多卡系列。
  - **阶段 B（`narrative_cards` → `stories.md`）**：按话题筛选/合并（支持 `source_question_ids` 溯源），输出五段叙事双语故事卡。
  - 两层共享同一份 `claims` 证据表。
- `scripts/podcast.py` 升级：
  - WebVTT 滚动自动字幕去重、剥离 `<c>` / 词级时间标签、识别 `>>` 换人标记并合并为可读 `P` 段。
  - 自动生成精确到秒的 YouTube 跳转链接（`?v=ID&t=Ns`）。
  - 支持 `skipped_segments`（透明记录跳过的寒暄与赞助广告）。
  - 支持无说话人自动字幕的 `speaker_inferred: true` 标记与 `asr_correction_note` 校对备注。
  - 新增 `config` 与 `prompts` 子命令，支持 `~/.follow-podcast/` 配置与 Prompt 覆盖。
- 5 份结构化模块化 Prompt（`1-segment-claims.md` 至 `5-bilingual-check.md`），统一包含角色、输入、步骤、规则与原因、边界情况、自检清单与结束动作。
- 双语 README（`README.md` / `README.en.md`）与去私有化的人工审核 SOP（`docs/human-review.md`）。

### 变更（Breaking Changes）
- 五段叙事第 5 段由 `progress`（进展）统一重命名为 `development`（发展 / Development）。
- `draft.json` 中 `stories` 拆分为 `question_cards` 与 `narrative_cards`，主 JSON 交付物更名为 `package.json`。
- 移除所有私有品牌与特定电商平台硬编码，改为 `config.json` 可配置项。

## [0.1.0] - 2026-12-02

- 首版离线单层故事卡 Skill：支持手动提供单集逐字稿、`prepare` / `render` 校验、`pitch` / `story` / `review` 提示词与 14 项离线测试。

---

## 编辑修订记录模板

| 日期 | card_id / story_id · 语言 · 修订号 | 修改前 → 修改后 | 理由与原文位置 | 审核人 / 结果 |
|---|---|---|---|---|
| 待填写 | | | | |
