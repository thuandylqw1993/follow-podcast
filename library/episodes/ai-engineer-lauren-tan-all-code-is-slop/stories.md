# Banning 99% of Comments & useEffect: From Cursor's Timer Disaster to Deterministic Gardening

草稿 / Draft · `ban-comments-and-useeffect-gardening` · `en` · r1

Why do richer comments and agents.md rules backfire with coding agents—and how did Dune turn recurring mistakes into enforceable code?

AI Agent 工程底座：如何把“代码垃圾”炼成日发稳定版的黄金工厂 · #1

关联问题单元 / Source questions: `trust-pyramid-and-codebase-gardening`, `dune-enforceable-architecture-and-ban-useeffect`, `ban-99-percent-comments-and-cursor-timers`

## 列表故事线 / Preview

**Start** Daily PR reviews jumped from ~3 in 2024 to ~300 today as every engineer runs fleets of agents.

**Obstacle** Cursor revealed the trap: clashing VS Code imperative and React declarative styles bred timer spam.

**Conflict** Worse, comments and Markdown became an escape hatch where agents justified cutting corners.

**Turn** Grokbot and Dune flipped the script: ban 99% of comments, ban useEffect, and enforce folder boundaries.

**Development** Pushing guardrails into deterministic code shrank review checklists until agents could self-merge safely.

## 详情 / Story

**Start** With code streaming in organically, appending prose reminders to agents.md breaks down because the codebase itself is the agent's biggest input.

**Obstacle** Agents patched mismatches with setTimeout and requestAnimationFrame—triggering heavy GC jank—while accidentally importing Electron main-thread code into the renderer.

**Conflict** Because comments rot and cannot be enforced, long rationalizations misled the next agent into copying hacks until anti-patterns overran the codebase like weeds.

**Turn** Nuance-heavy APIs like useEffect were banned in product code, Electron main/renderer folders were fenced by dependency-graph analysis, and every correction became a root-cause lint rule.

**Development** Instead of nagging agents in prose, continuous codebase gardening makes the right path the default path.

## Source

[All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

YouTube · AI Engineer · Lauren Tan (Potato)（Speaker · Grokbot / SpaceXSI） · 2026-11-14

本次核对范围 / Reviewed range · P1–P61

时间戳来自 YouTube 自动字幕，演讲为 Lauren Tan (Potato) 单人分享（已结合视频标题与开场白补全说话人，无说话人 diarization 标签）。

- [P11 · 00:03:12.492–00:03:29.292](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=192s) · Lauren Tan (Potato)（推断） · C4

- [P15 · 00:04:18.094–00:04:43.294](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=258s) · Lauren Tan (Potato)（推断） · C5

- [P21 · 00:06:02.394–00:06:17.395](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=362s) · Lauren Tan (Potato)（推断） · C7

- [P24 · 00:06:46.095–00:07:15.995](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=406s) · Lauren Tan (Potato)（推断） · C8

- [P28 · 00:08:20.597–00:08:35.897](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=500s) · Lauren Tan (Potato)（推断） · C9

- [P8 · 00:01:56.200–00:02:26.192](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=116s) · Lauren Tan (Potato)（推断） · C3

- [P18 · 00:05:15.894–00:05:35.694](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=315s) · Lauren Tan (Potato)（推断） · C6

# 封禁 99% 代码注释与 useEffect：从 Cursor 定时器灾难到“代码库园艺”确定性防线

草稿 / Draft · `ban-comments-and-useeffect-gardening` · `zh` · r1

为什么往 agents.md 和代码注释里越写越细，Agent 反而越爱偷懒打补丁？团队怎样靠架构硬约束把审查痛点归零？

AI Agent 工程底座：如何把“代码垃圾”炼成日发稳定版的黄金工厂 · #1

关联问题单元 / Source questions: `trust-pyramid-and-codebase-gardening`, `dune-enforceable-architecture-and-ban-useeffect`, `ban-99-percent-comments-and-cursor-timers`

## 列表故事线 / Preview

**起点** 2024 年日审 3 个 PR，如今面对数百 Agent 暴涨到 300 个。

**阻力** 在 Cursor 踩过大坑：命令式撞声明式，Agent 疯狂堆定时器。

**冲突** 更致命的是注释和 Markdown 沦为 Agent 敷衍补丁的辩护席。

**转折** Dune 反其道：封禁 99% 注释、禁用 useEffect、目录硬隔离。

**发展** 防线沉到确定性代码层，人工审查归零，Agent 可自合多数 PR。

## 详情 / Story

**起点** 当代码像活物一样源源不断涌入仓库，传统靠人工在 Code Review 里口头把关、往 agents.md 里添规则的做法彻底失效，代码库成了决定 Agent 产出质量的最大输入源。

**阻力** 为了绕开架构冲突，Agent 大量塞入 setTimeout、requestAnimationFrame 等权宜补丁，高频创建销毁触发严重 GC 卡顿，同时还会把主线程代码误引入 Electron 渲染线程。

**冲突** Agent 在红色长注释里头头是道地解释为什么这个临时补丁很合理；由于注释不可强制执行且极易过时，下一个 Agent 看到既定模式立刻照抄，杂草瞬间铺满整个花园。

**转折** 凡需极高分寸感才能用好的 API（如 React useEffect）在业务层一律封禁；顶层目录直写 Electron renderer 与 main 由依赖图分析器硬拦截；所有人工纠偏直接写成指明根因的 Lint 规则。

**发展** 团队不再靠口水提醒约束 Agent，而是通过持续“除草”与 API 封装让正确做法成为唯一默认路径，奠定了高流速不翻车的第一块基石。

## Source

[All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

YouTube · AI Engineer · Lauren Tan (Potato)（Speaker · Grokbot / SpaceXSI） · 2026-11-14

本次核对范围 / Reviewed range · P1–P61

时间戳来自 YouTube 自动字幕，演讲为 Lauren Tan (Potato) 单人分享（已结合视频标题与开场白补全说话人，无说话人 diarization 标签）。

- [P11 · 00:03:12.492–00:03:29.292](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=192s) · Lauren Tan (Potato)（推断） · C4

- [P15 · 00:04:18.094–00:04:43.294](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=258s) · Lauren Tan (Potato)（推断） · C5

- [P21 · 00:06:02.394–00:06:17.395](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=362s) · Lauren Tan (Potato)（推断） · C7

- [P24 · 00:06:46.095–00:07:15.995](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=406s) · Lauren Tan (Potato)（推断） · C8

- [P28 · 00:08:20.597–00:08:35.897](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=500s) · Lauren Tan (Potato)（推断） · C9

- [P8 · 00:01:56.200–00:02:26.192](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=116s) · Lauren Tan (Potato)（推断） · C3

- [P18 · 00:05:15.894–00:05:35.694](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=315s) · Lauren Tan (Potato)（推断） · C6

# Spending 70% of Tokens on Verification: Feature Maps, TLA+/Lean & the Golden Age of Testing

草稿 / Draft · `70-percent-tokens-on-verification` · `en` · r1

As code generation accelerates, how do teams stop subtle bugs from merging—and why is 70% of daily token spend shifting into verification?

AI Agent 工程底座：如何把“代码垃圾”炼成日发稳定版的黄金工厂 · #2

关联问题单元 / Source questions: `runtime-verification-and-feature-maps`, `formal-verification-tla-lean-bombadil`, `golden-age-of-verification-70-percent-tokens`

## 列表故事线 / Preview

**Start** Six months ago, developer Cindy admitted she couldn't trust agents because subtle bugs kept merging.

**Obstacle** Rigorous verification tools already existed, but were prohibitively expensive for humans to write and maintain.

**Conflict** Naive agent self-testing had friction too: vague UI descriptions forced guessing and burned tokens.

**Turn** Lauren's team layered CDP runtime checks, Feature Maps, custom CLIs, TLA+, Lean, Bombadil, and state charts.

**Development** Six months later, ~70% of daily tokens go to verification—ushering in a golden age of software testing.

## 详情 / Story

**Start** Static lint alone cannot catch cross-device race conditions, UI flicker, or misunderstood product intent.

**Obstacle** TLA+ model checking, Lean proofs, and exhaustive UI testing rarely penciled out economically before agents.

**Conflict** Telling an agent to click 'the thingy in the left sidebar' caused flaky exploration without shared structure or reusable drivers.

**Turn** Feature Maps gave shared user-facing vocabulary, custom CLIs cut token burn, TLA+ checked notifications, Lean proved flicker-free virtualization, and Bombadil fuzz-tested UIs.

**Development** Code review now means inspecting videos, screenshots, state charts, and proofs rather than eyeballing diffs.

## Source

[All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

YouTube · AI Engineer · Lauren Tan (Potato)（Speaker · Grokbot / SpaceXSI） · 2026-11-14

本次核对范围 / Reviewed range · P1–P61

时间戳来自 YouTube 自动字幕，演讲为 Lauren Tan (Potato) 单人分享（已结合视频标题与开场白补全说话人，无说话人 diarization 标签）。

- [P42 · 00:12:05.198–00:12:23.699](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=725s) · Lauren Tan (Potato)（推断） · C12

- [P37 · 00:10:50.898–00:11:04.898](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=650s) · Lauren Tan (Potato)（推断） · C11

- [P34 · 00:09:50.697–00:10:18.898](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=590s) · Lauren Tan (Potato)（推断） · C10

# 把 70% 日常 Token 烧在验证上：Feature Map、TLA+/Lean 与软件测试的“黄金时代”

草稿 / Draft · `70-percent-tokens-on-verification` · `zh` · r1

代码写得越来越快，怎么防止隐蔽 Bug 混入主干？为什么顶级团队愿意把大部分 Token 预算都砸向验证工具？

AI Agent 工程底座：如何把“代码垃圾”炼成日发稳定版的黄金工厂 · #2

关联问题单元 / Source questions: `runtime-verification-and-feature-maps`, `formal-verification-tla-lean-bombadil`, `golden-age-of-verification-70-percent-tokens`

## 列表故事线 / Preview

**起点** 半年前开发者 Cindy 吐槽：隐蔽 Bug 总被合入，根本不敢信任 Agent。

**阻力** 硬核验证并非新发明，只是过去手写形式化证明与 UI 测试成本太高。

**冲突** 让 Agent 自测也有门槛：界面描述含糊，重复造脚本既不稳定又烧 Token。

**转折** 团队建全栈验证：CDP、Feature Map、CLI 与 TLA+/Lean。

**发展** 半年后 70% Token 投向验证，软件测试迈入 Agent 黄金时代。

## 详情 / Story

**起点** 单靠静态 Lint 挡不住跨设备状态竞态、界面闪烁或误解产品意图等深层缺陷，缺乏可信验证环节让高产出反而成了心病。

**阻力** 像 TLA+ 模型检测、Lean 算法证明或复杂端到端驱动，从前理解、编写与维护都极其昂贵，绝大多数产品团队只能望而却步。

**冲突** 当人类说“左侧栏那个东西”时，Agent 只能盲猜元素位置；如果不做工具沉淀，反复探索交互不仅不稳定，还会吞噬大量上下文。

**转折** 用面向用户的 Feature Map 和可测试自定义 CLI 省 Token，再用 TLA+ 检跨端通知、Lean 证虚拟化无抖动、Bombadil 测 UI 属性，并做 state chart 技能可视化用户状态机。

**发展** 代码审查不再逐行肉眼扫 diff，而是高效检阅视频、截图、状态图与形式化证明产物，让团队敢于将更高自主权交给 Agent。

## Source

[All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

YouTube · AI Engineer · Lauren Tan (Potato)（Speaker · Grokbot / SpaceXSI） · 2026-11-14

本次核对范围 / Reviewed range · P1–P61

时间戳来自 YouTube 自动字幕，演讲为 Lauren Tan (Potato) 单人分享（已结合视频标题与开场白补全说话人，无说话人 diarization 标签）。

- [P42 · 00:12:05.198–00:12:23.699](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=725s) · Lauren Tan (Potato)（推断） · C12

- [P37 · 00:10:50.898–00:11:04.898](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=650s) · Lauren Tan (Potato)（推断） · C11

- [P34 · 00:09:50.697–00:10:18.898](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=590s) · Lauren Tan (Potato)（推断） · C10

# 11,000 PRs/Month at 0.5% Reverts: Why Foundations Must Come Before Software Factories

草稿 / Draft · `11000-prs-half-percent-revert-factory` · `en` · r1

What goes wrong when teams rush into full software-factory automation—and what becomes possible once the foundations hold?

AI Agent 工程底座：如何把“代码垃圾”炼成日发稳定版的黄金工厂 · #3

关联问题单元 / Source questions: `slop-into-gold-and-trust-meta`, `11000-prs-and-foundations-before-factory`

## 列表故事线 / Preview

**Start** Everyone wants a 'software factory,' yet Lauren spent six months building foundations before automating.

**Obstacle** The trap is brutal: automating a sloppy inner loop simply burns massive tokens to manufacture more slop.

**Conflict** Scaling across 227 October contributors—many casual drive-by authors—should have caused Electron chaos.

**Turn** Once the inner loop held, outer-loop automation unlocked: release fuzzing agents that file and auto-merge fixes.

**Development** Result: ~0.5% revert rate alongside faster startup, typing, and chat switching than launch day.

## 详情 / Story

**Start** Shipping 3,000 PRs solo and 11,000 as a team came from investing in high-trust codebases rather than rushing orchestration.

**Obstacle** Without clean architecture, static guardrails, and verification, spinning up more agents only multiplies rework and token bills.

**Conflict** With daily stable releases and 11,000 PRs landing in one month, conventional wisdom predicts rising reverts and sluggish performance.

**Turn** On every cut, Grokbot spins up Cursor projects to fuzz the entire build like a real user, open fix PRs, and merge them automatically.

**Development** Solid foundations and organic architecture let teams ship at astonishing velocity while making the product faster and better.

## Source

[All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

YouTube · AI Engineer · Lauren Tan (Potato)（Speaker · Grokbot / SpaceXSI） · 2026-11-14

本次核对范围 / Reviewed range · P1–P61

时间戳来自 YouTube 自动字幕，演讲为 Lauren Tan (Potato) 单人分享（已结合视频标题与开场白补全说话人，无说话人 diarization 标签）。

- [P3 · 00:00:31.700–00:00:50.500](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=31s) · Lauren Tan (Potato)（推断） · C1

- [P6 · 00:01:23.800–00:01:43.100](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=83s) · Lauren Tan (Potato)（推断） · C2

- [P47 · 00:13:32.199–00:13:48.499](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=812s) · Lauren Tan (Potato)（推断） · C13

- [P54 · 00:15:33.001–00:15:51.001](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=933s) · Lauren Tan (Potato)（推断） · C14

# 单月 11,000 PR 回滚率仅 0.5%：为什么“先打地基再造软件工厂”才能把垃圾变黄金？

草稿 / Draft · `11000-prs-half-percent-revert-factory` · `zh` · r1

盲目上马全自动“软件工厂”会带来什么反噬？打牢地基后的终局形态又能跑到多快、多稳？

AI Agent 工程底座：如何把“代码垃圾”炼成日发稳定版的黄金工厂 · #3

关联问题单元 / Source questions: `slop-into-gold-and-trust-meta`, `11000-prs-and-foundations-before-factory`

## 列表故事线 / Preview

**起点** 行业热捧全自动工厂，但 Lauren 半年亲历忠告：别急着自动化。

**阻力** 致命陷阱：内循环若产垃圾，自动化只会烧巨额 Token 放大垃圾。

**冲突** 现实大考：单月 227 人同时贡献（含大量顺手提交者），会失控吗？

**转折** 内循环稳固后外循环起飞：发版自动模糊测试找 Bug 并自合。

**发展** 最终答卷：11,000 PR 回滚率稳在 0.5%，启动打字比上线初更快。

## 详情 / Story

**起点** 她上月单人合入 3,000 个 PR、团队合入 11,000 个 PR 并非靠一口气编排上千个 Agent，而是先花了半年打磨代码库底座与信任体系。

**阻力** 当架构充满反模式、缺乏硬约束和可靠验证时，堆叠再多并行 Agent 也只能靠不断砸 Token 救火，陷入高成本低质量的泥潭。

**冲突** 在每日发布稳定版、上万个 PR 涌入的极端速率下，按传统直觉，一款 Electron 客户端早就该陷入混乱、崩溃频发且越来越卡。

**转折** 团队先沉淀 Lint、清旧债、建强验证，再用 Grokbot 连接器编排 Cursor 云端 Agent，发版即自动拟人操作全应用做模糊测试并自动修复合入。

**发展** 当“有机架构”与验证底座足够坚实，PR 默认即是高质量，高速交付与卓越体验不再非此即彼，真正把垃圾代码炼成黄金。

## Source

[All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

YouTube · AI Engineer · Lauren Tan (Potato)（Speaker · Grokbot / SpaceXSI） · 2026-11-14

本次核对范围 / Reviewed range · P1–P61

时间戳来自 YouTube 自动字幕，演讲为 Lauren Tan (Potato) 单人分享（已结合视频标题与开场白补全说话人，无说话人 diarization 标签）。

- [P3 · 00:00:31.700–00:00:50.500](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=31s) · Lauren Tan (Potato)（推断） · C1

- [P6 · 00:01:23.800–00:01:43.100](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=83s) · Lauren Tan (Potato)（推断） · C2

- [P47 · 00:13:32.199–00:13:48.499](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=812s) · Lauren Tan (Potato)（推断） · C13

- [P54 · 00:15:33.001–00:15:51.001](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=933s) · Lauren Tan (Potato)（推断） · C14

---
*Generated with Follow Podcast · https://github.com/thuandylqw1993/follow-podcast (inspired by Follow Builders)*
