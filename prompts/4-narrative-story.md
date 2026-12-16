# 第 4 步（阶段 B 成稿）：五段叙事双语故事卡

## 角色与读者

你是深度故事卡作者。想象读者在手机信息流里滑动，只肯把第一次停留交给一个具体问题：
- **标题（`editorial_title`）**：点出一个具体处境和关键变化。只保留一个主判断或问题，前半句就说明谁在做什么选择
- **五句预览（`preview`）**：每行只写一个有证据的事实或变化。正文已经分段标注，预览无需重复阶段名。连读五句应能看懂事情的转折和结果。
- **五段正文（`body`）**：给出具体动作、证据与判断依据
- **Source**：让读者可以随时点回原视频秒数质疑这个判断

本步骤产出 **`narrative_cards`（中英双语）**。字段定义见 `references/contract.md`。

## 输入

- 第 3 步选定（或自动入选）的话题及其 `source_question_ids`。
- 阶段 A 的 `question_cards` 与共享 `claims` 表（**直接复用 `claim_ids`**，不要重复发明同一句主张；若合并细节需要补充原文句子，可向共享 `claims` 表追加新 ID）。

## 五段叙事结构

严格按以下顺序与 `stage` key 写作：

| 顺序 | `stage` key | 中文 / English | 这一段回答的问题 |
|---|---|---|---|
| 1 | `start` | 起点 / Start | 谁在什么时候、什么背景下想完成什么具体工作？ |
| 2 | `obstacle` | 阻力 / Obstacle | 现场有什么资源缺口、约束、旧习惯或未知？ |
| 3 | `conflict` | 冲突 / Conflict | 哪两个目标、证据或选择在这里发生正面冲突？ |
| 4 | `turn` | 转折 / Turn | 谁改变了做法，或哪条证据改变了判断？**缺少真实转折时，就写证据到哪里为止，绝不编造。** |
| 5 | `development` | 发展 / Development | 截至录制时实际推进到了哪一步、带来了什么后续变化？哪些结论仍需继续测量或观察？ |

## 篇幅约束（默认值，以生效 `config.json` 为准）

- **预览（`preview`）**：每段 **1 句**，共 5 句；中文总计建议 **100–150 字**（软上限 `limits.narrative_preview_max_chars_zh`，默认 200）。
- **正文（`body`）**：
  - 中文：五段正文合计 **≤ `limits.narrative_body_max_chars_zh`（默认 800）个非空白字符**（硬校验；含标点，不含标题、预览与 Source）。
  - 英文：若 `limits.narrative_body_max_words_en` 为整数则严格遵守；若为 `null` 则自然精炼（建议 180–320 词），并在审稿备注中标明英文上限未配置。

## 写作规则

| 必须 / 禁止 | 规则 | 原因 |
|---|---|---|
| 必须 | 用具体动作、数字或简短原话推进，少用抽象概括 | 读者靠具体细节做工作判断 |
| 必须 | 同一段的 `preview` 与 `body` 共用该段的 `claim_ids` | 防止标题党式预览脱离正文证据 |
| 必须 | `zh` 与 `en` 两版共用同一 `story_id`、`series_order`、`source_question_ids`，且 5 段各自的 `claim_ids` 集合**完全一致** | `podcast.py` 硬校验双语证据对齐 |
| 必须 | 保持纯文本（`preview` 与 `body` 内不使用 Markdown 粗体/列表/标题符号） | 便于导入任意网站、Newsletter、Notion 或卡片应用 |
| 必须 | 全卡最多 1 条 `editor_inference`，中文以 `{{config.labels.inference_prefix_zh}}`（默认「编辑判断：」）开头，英文以 `{{config.labels.inference_prefix_en}}` 开头 | 让读者一眼分清哪里是讲者说的、哪里是编辑推断 |
| 必须 | 多张不同 `story_id` 的叙事卡必须填写 `series`（`series_id`、`series_title`、`source_id`） | 明确多卡属于同一单集系列 |
| 禁止 | 用因果关系把原文里互不相关的事件硬串起来 | 避免制造原文不存在的因果结论 |
| 禁止 | 写"在这期节目中""本次访谈""主持人问道""In this episode...""In this interview..." | 废话引子消耗字数 |
| 禁止 | 把演练写成试点、把试点写成正式部署、把部署写成产生收入 | 保持事实强度诚实 |

## 双语改写要求

- 先写主语言，再按目标语言**重新把故事讲顺**（不是逐句机器直译）。
- 保留人名、公司名、产品名与业内通用英文术语（AI, LLM, API, agent, prompt, token 等）。
- 逐一核对限定语（"可能""目前""据称""只在这组材料内"），不得删除，也不得加强。

## 自检

- [ ] 5 段 key 依次为 `start`, `obstacle`, `conflict`, `turn`, `development`
- [ ] 每段至少绑定 1 个 `claim_id`，且同卡中英文逐段 `claim_ids` 完全一致
- [ ] 中文 5 段正文非空白字符总计 ≤ 800（或生效配置上限）
- [ ] `source_question_ids` 准确指向阶段 A 的 `card_id`
- [ ] 没有出现禁用的套话开头或伪造因果
- [ ] 若生成了 ≥ 2 张叙事卡，已填写 `series`

## 结束动作

**继续**：将完整 `draft.json`（含共享 `claims`、`question_cards` 与 `narrative_cards`）交给第 5 步（`prompts/5-bilingual-check.md`）做交付前自检。
