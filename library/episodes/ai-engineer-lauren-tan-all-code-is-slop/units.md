# All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI · 讨论问题单元卡 / Question Cards

YouTube · AI Engineer · Lauren Tan (Potato)（Speaker · Grokbot / SpaceXSI） · 2026-11-14  
本次核对范围 / Reviewed range · P1–P61

## Q1 · Shipping 3,000 PRs a Month Solo: What Is the Engineer's Meta-Job and True Agent Trust?

草稿 / Draft · `slop-into-gold-and-trust-meta` · `en` · 叙事潜力 `medium` · `AI Engineering` · `Software Factory` · `Agent Trust` · [P2–P7 · 00:12–01:58](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=12s)

**核心回应 / Core Answer：** Agents turn any developer into a 'coding machine.' The engineer's meta-job is maintaining or raising code quality at massive volume—not via blind trust, but by investing in an environment where agents do the right thing by default.

- Lauren shipped 3,000 production PRs solo last month—many overnight—after 6 months of environment investment. (C1)
- Rather than hype around 'software factories,' high velocity boils down to engineering a high-trust environment. (C2)

> “I did something crazy last month and I shipped 3,000 pull requests to production.” — Lauren Tan (Potato) ([P3 · 00:00:31.700–00:00:50.500](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=31s))

**结论边界 / Boundary：** Reflects Lauren's six-month journey on Grokbot; timelines will vary across legacy codebases.

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q1 · 一个人一个月向生产合并 3,000 个 PR：Agent 时代工程师的“元职责”与信任本质是什么？

草稿 / Draft · `slop-into-gold-and-trust-meta` · `zh` · 叙事潜力 `medium` · `AI工程` · `软件工厂` · `信任体系` · [P2–P7 · 00:12–01:58](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=12s)

**核心回应 / Core Answer：** Agent 让任何人都能成为昔日极少数“代码机器”；工程师的元职责转为在产量暴增的同时保质提质。关键不是盲信，而是花时间投资 Agent 环境，让系统默认做对事。

- Lauren 上月个人合并 3,000 个生产 PR（不少在睡梦中合入），前期花了 6 个月打磨环境。 (C1)
- 所谓“软件工厂”的本质其实是信任——通过工程化护栏而非口头叮嘱让 Agent 可信赖。 (C2)

> “I did something crazy last month and I shipped 3,000 pull requests to production.” — Lauren Tan (Potato) ([P3 · 00:00:31.700–00:00:50.500](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=31s))
>
> 上个月我干了件疯狂的事：我向生产环境交付了 3,000 个 PR。

**结论边界 / Boundary：** 演讲分享的是个人在 Grokbot 项目上的 6 个月实践路径，未承诺所有传统遗留系统都能同等速度见效。

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q2 · Why Invest in an Inverse Trust Pyramid & Codebase Gardening Instead of Bloating agents.md?

草稿 / Draft · `trust-pyramid-and-codebase-gardening` · `en` · 叙事潜力 `high` · `Trust Pyramid` · `Codebase Gardening` · `agents.md` · `Determinism` · [P8–P16 · 01:56–04:59](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=116s)

**核心回应 / Core Answer：** Your codebase is an agent's largest input. Invest first in deterministic foundations (architecture, APIs, lint, types, tests), reserve prose (rules/agents.md) for judgment calls, and weed out anti-patterns before agents clone them everywhere.

- Inverse pyramid priority: deterministic code/API design -> lint/types/compilers/tests -> runtime & formal verification -> minimal prose rules. (C3)
- Turn every agent correction into a deterministic check rather than appending prose to agents.md. (C4)
- As daily PR flow jumps from ~3 to ~300, uncleaned tech debt spreads like weeds because agents copy existing patterns. (C5)

> “the job of being a software engineer is kind of becoming like gardening.” — Lauren Tan (Potato) ([P15 · 00:04:18.094–00:04:43.294](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=258s))

**结论边界 / Boundary：** Gardening and the inverse pyramid are architectural heuristics; teams still decide which judgment calls stay in prose.

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q2 · 为什么不该狂写 agents.md，而要做“倒金字塔”投资与“代码库园艺”？

草稿 / Draft · `trust-pyramid-and-codebase-gardening` · `zh` · 叙事潜力 `high` · `倒金字塔` · `代码园艺` · `agents.md` · `确定性约束` · [P8–P16 · 01:56–04:59](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=116s)

**核心回应 / Core Answer：** 代码库本身才是 Agent 最大的输入源：应优先把时间投向倒金字塔底部的确定性代码约束（架构、API、Lint、类型、测试），顶层才留少量自然语言规则，并像除草一样持续清扫技术债。

- 倒金字塔四层优先级：代码架构与 API → Lint/类型/编译/测试 → 运行时与形式化验证 → 少量自然语言 rules/skills/agents.md。 (C3)
- 每次纠正 Agent 都应优先转为确定性代码检查，比往 agents.md 加一句规则更可复现、更可信。 (C4)
- 日审 PR 从 2024 年 3 个暴涨到约 300 个，旧的权宜代码会被 Agent 当成规范迅速蔓延，工程变成“园艺除草”。 (C5)

> “the job of being a software engineer is kind of becoming like gardening.” — Lauren Tan (Potato) ([P15 · 00:04:18.094–00:04:43.294](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=258s))
>
> 在很多方面，软件工程师的工作正越来越像做园艺。

**结论边界 / Boundary：** “园艺”与倒金字塔为方法论抽象，具体哪些规则需要自然语言判断仍取决于团队边界。

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q3 · How Does Dune Eliminate Review Overhead by Banning useEffect and Enforcing Directory Boundaries?

草稿 / Draft · `dune-enforceable-architecture-and-ban-useeffect` · `en` · 叙事潜力 `high` · `Dune Framework` · `useEffect` · `Architecture Constraints` · `Electron` · [P17–P24 · 04:58–07:15](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=298s)

**核心回应 / Core Answer：** APIs requiring deep nuance breed agent slop. Dune bans React's useEffect in product code (allowing it only inside framework primitives) and separates Electron main/renderer via explicit top-level directories enforced by dependency-graph lint rules.

- Dune acts like Next.js for Electron, banning React's nuanced useEffect in product code so reviewers never chase it again. (C6)
- 'Context through directory structure' prevents Cursor-style main-into-renderer leaks via explicit top-level folders and dependency-graph linting. (C7)

> “anything that requires nuance to use well often leads to slop.” — Lauren Tan (Potato) ([P18 · 00:05:15.894–00:05:35.694](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=315s))

**结论边界 / Boundary：** Examples target Electron/React desktop apps; other stacks should identify their own high-nuance footguns.

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q3 · Dune 框架如何通过禁用 useEffect 和目录边界，把审查痛点从源头“归零”？

草稿 / Draft · `dune-enforceable-architecture-and-ban-useeffect` · `zh` · 叙事潜力 `high` · `Dune框架` · `useEffect` · `目录架构` · `Electron` · [P17–P24 · 04:58–07:15](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=298s)

**核心回应 / Core Answer：** 凡需要“博士级微妙分寸”才能用好的机制都会被 Agent 写成垃圾。Dune 在业务层彻底封禁 React useEffect，并用顶层目录命名加依赖图分析硬隔离主线程与渲染线程，彻底省去反复审查。

- Dune 定位为 Electron 版的 Next.js，把桌面端教训固化成框架约束：业务代码彻底封禁 useEffect。 (C6)
- “用目录结构传递上下文”：吸取 Cursor 渲染线程误引主线程导致卡顿的教训，建立 Electron renderer / Electron main 顶层隔离并由依赖图 Lint 拦截。 (C7)

> “anything that requires nuance to use well often leads to slop.” — Lauren Tan (Potato) ([P18 · 00:05:15.894–00:05:35.694](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=315s))
>
> 任何需要高度细腻分寸才能用好的东西，往往都会产出垃圾代码。

**结论边界 / Boundary：** 上述约束面向 Electron/React 桌面端栈；其他技术栈需替换为各自易误用的高风险 API 与线程边界。

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q4 · Why Ban 99% of Code Comments—and Replace Them with Actionable Lint Errors?

草稿 / Draft · `ban-99-percent-comments-and-cursor-timers` · `en` · 叙事潜力 `high` · `Ban Comments` · `Lint Rules` · `Cursor Lessons` · `Auto-Merge` · [P24–P33 · 06:46–09:52](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=406s)

**核心回应 / Core Answer：** Comments rot, aren't enforceable, and give agents an escape hatch to rationalize hacks—like Cursor's proliferation of timers causing GC jank. Replacing comments with actionable lint errors forces root-cause fixes until little remains for human review.

- In Cursor, clashing VS Code imperative and React declarative styles led agents to spam timers causing GC lag—and justify them in long comments. (C8)
- Grokbot banned 99% of comments in favor of lint rules with helpful root-cause error messages, shrinking review until agents self-merge most PRs. (C9)

> “we decided to just ban 99% of comments uh because they go stale easily.” — Lauren Tan (Potato) ([P28 · 00:08:20.597–00:08:35.897](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=500s))

**结论边界 / Boundary：** Banning 99% of comments targets stale/unenforceable workarounds, still leaving a tiny 1% exception window.

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q4 · 为什么团队干脆封禁了 99% 的代码注释，反而靠报错 Lint 让 Agent 自动合并 PR？

草稿 / Draft · `ban-99-percent-comments-and-cursor-timers` · `zh` · 叙事潜力 `high` · `禁止注释` · `Lint规则` · `Cursor教训` · `自动合并` · [P24–P33 · 06:46–09:52](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=406s)

**核心回应 / Core Answer：** 注释极易腐烂、不可强制执行，更会变成 Agent 为糟糕补丁写辩护词的“逃生口”（如 Cursor 中满屏定时器引发 GC 卡顿）。改用带根因修复提示的 Lint 规则后，审查项不断归零，Agent 得以自合多数 PR。

- Cursor 曾因 VS Code 命令式与 React 声明式架构冲突，导致 Agent 滥用 setTimeout/RAF 定时器触发严重 GC 卡顿，还写满注释自我辩护。 (C8)
- Grokbot 干脆禁用 99% 注释，把每次人工纠偏沉淀为报错信息直指根因的 Lint 或 API 改造，直至大部分 PR 无需深度人工审查即可自合。 (C9)

> “we decided to just ban 99% of comments uh because they go stale easily.” — Lauren Tan (Potato) ([P28 · 00:08:20.597–00:08:35.897](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=500s))
>
> 我们决定直接封禁 99% 的注释，因为它们实在太容易过时失效了。

**结论边界 / Boundary：** “封禁 99% 注释”指代禁止以注释充当不可执行的规约或权宜解释，未排除极少数必要的 1% 特殊说明。

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q5 · When Review Becomes Reviewing Artifacts: How Runtime Verification, Feature Maps & Custom CLIs Work

草稿 / Draft · `runtime-verification-and-feature-maps` · `en` · 叙事潜力 `medium` · `Runtime Verification` · `Feature Map` · `CDP` · `Custom CLI` · [P33–P36 · 09:34–10:50](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=574s)

**核心回应 / Core Answer：** Code review now centers on inspecting videos, screenshots, diagrams, and proofs. Agents self-verify via tools like Chrome DevTools Protocol, share a user-facing 'Feature Map' vocabulary, and invoke custom skill CLIs to cut tokens and stay testable.

- Review shrinks to checking videos, screenshots, and verification artifacts while agents debug live apps through Chrome DevTools Protocol. (C10)
- A user-facing Feature Map gives shared UI vocabulary, while custom CLIs inside skills reduce token burn and make verification reusable. (C10)

> “our code review process has now really shrunk into looking at verification artifacts instead.” — Lauren Tan (Potato) ([P34 · 00:09:50.697–00:10:18.898](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=590s))

**结论边界 / Boundary：** Illustrates UI/desktop runtime verification; backend services map to different debugging drivers and artifacts.

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q5 · 代码审查退化为“看验证产物”后，Runtime Verification、Feature Map 和技能 CLI 怎么配合？

草稿 / Draft · `runtime-verification-and-feature-maps` · `zh` · 叙事潜力 `medium` · `运行时验证` · `Feature Map` · `CDP` · `自定义CLI` · [P33–P36 · 09:34–10:50](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=574s)

**核心回应 / Core Answer：** 审查已转向看视频、截图、图示和验证产物：先让 Agent 借助 CDP 等调试工具自己跑代码，再用用户视角的 Feature Map 对齐交互词汇，并把操作封装成可复用的自定义 CLI 省 Token 且可测。

- 代码审查重心从逐行读 diff 转为核验运行录像、截图、图表与验证结果，并用 CDP 让 Agent 像人类开发者一样自测调试。 (C10)
- Feature Map 像面向用户的功能站点地图，免去 Agent 猜测“左侧栏那个东西”；自定义 CLI 驱动则兼顾省 Token 与可测试性。 (C10)

> “our code review process has now really shrunk into looking at verification artifacts instead.” — Lauren Tan (Potato) ([P34 · 00:09:50.697–00:10:18.898](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=590s))
>
> 如今我们的代码审查流程，实际上已经缩减为查看各类验证产物。

**结论边界 / Boundary：** 演讲展示的是桌面/Web 交互类客户端的运行时验证架构，纯后端服务会对应不同的调试协议与验证产物。

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q6 · What Do TLA+, Lean Formal Verification, and Bombadil Property Testing Catch in Production?

草稿 / Draft · `formal-verification-tla-lean-bombadil` · `en` · 叙事潜力 `high` · `Formal Verification` · `TLA+` · `Lean` · `Property Testing` · [P37–P40 · 10:50–11:51](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=650s)

**核心回应 / Core Answer：** The team layers three rigorous methods: TLA+ model checking for multi-device flows like notifications, Lean proofs for custom virtualization without flicker/jitter, and Bombadil property-based UI testing—each already catching real bugs as tools, not silver bullets.

- TLA+ model checks complex cross-device user flows such as multi-platform notifications. (C11)
- Lean proves key algorithms like custom UI virtualization stay flicker-free, and Bombadil catches UI bugs via property-based testing. (C11)

> “we now use TLA Plus to do some model checking of major user flows” — Lauren Tan (Potato) ([P37 · 00:10:50.898–00:11:04.898](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=650s))

**结论边界 / Boundary：** Explicitly framed as an ongoing experiment and one layer in the verification stack, not a silver bullet.

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q6 · TLA+、Lean 形式化验证与 Bombadil 属性测试，在真实产品代码里验证什么？

草稿 / Draft · `formal-verification-tla-lean-bombadil` · `zh` · 叙事潜力 `high` · `形式化验证` · `TLA+` · `Lean` · `属性测试` · [P37–P40 · 10:50–11:51](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=650s)

**核心回应 / Core Answer：** 团队把三类硬核工具纳入 Agent 验证层：用 TLA+ 检测跨端通知等核心状态流、用 Lean 证明自研虚拟化组件不闪烁抖动、用 Bombadil 做 UI 属性测试——均已抓出真实 Bug，定位为多层防线而非银弹。

- TLA+ 用于对跨多设备、多平台的通知等核心用户流进行模型检测。 (C11)
- Lean 用于严格证明自研虚拟化列表库等关键算法不会出现闪烁或抖动，Bombadil 用于 UI 属性测试，两者均已捕获真实线上/开发期缺陷。 (C11)

> “we now use TLA Plus to do some model checking of major user flows” — Lauren Tan (Potato) ([P37 · 00:10:50.898–00:11:04.898](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=650s))
>
> 我们现在使用 TLA+ 对跨设备的核心用户流进行模型检测。

**结论边界 / Boundary：** Lauren 明确指出形式化验证仍在实验阶段且并非银弹，仅作为验证环境中的新增一层。

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q7 · Why Spend 70% of Daily Tokens on Verification—and What Defines This Golden Age of Testing?

草稿 / Draft · `golden-age-of-verification-70-percent-tokens` · `en` · 叙事潜力 `high` · `Token Spend` · `Verification Golden Age` · `State Charts` · `Testing Economics` · [P41–P46 · 11:51–13:34](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=711s)

**核心回应 / Core Answer：** These verification techniques aren't new—they were just too costly to write and maintain. Agents slash that cost, shifting ~70% of token spend to verification and enabling user-facing state-chart visuals to confirm intent.

- Mirroring Cindy's six-month shift from distrust to spending 70% of daily tokens on verification, Lauren spends most tokens verifying too. (C12)
- Agents slash the cost of rigorous testing, ushering in a golden age—augmented by Lauren's P stack state-chart skill for reviewing user-facing state machines. (C12)

> “she says that 70% of her daily tokens go into verification.” — Lauren Tan (Potato) ([P42 · 00:12:05.198–00:12:23.699](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=725s))

**结论边界 / Boundary：** The 70% figure comes from Cindy's tweet corroborated by Lauren's personal usage, not an industry-wide survey.

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q7 · 为什么顶级开发者把 70% 日常 Token 投向验证，软件验证迎来了怎样的“黄金时代”？

草稿 / Draft · `golden-age-of-verification-70-percent-tokens` · `zh` · 叙事潜力 `high` · `Token分配` · `验证黄金时代` · `状态机` · `P stack` · [P41–P46 · 11:51–13:34](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=711s)

**核心回应 / Core Answer：** 验证工具并非新发明，只是过去编写和维护成本过高；Agent 暴降验证成本后，开发者正将约 70% 的 Token 投入验证，并借助状态机可视化技能（state chart）核对 Agent 是否真正理解产品意图。

- 开发者 Cindy 从半年前因隐蔽 Bug 无法信任 Agent，转变为如今把 70% 日常 Token 用于验证；Lauren 表示自己的 Token 分布高度一致。 (C12)
- Agent 带来软件测试与验证的黄金时代；Lauren 在 P stack 插件中编写 state chart 技能，把用户视角状态机可视化以配合视频截图审查。 (C12)

> “she says that 70% of her daily tokens go into verification.” — Lauren Tan (Potato) ([P42 · 00:12:05.198–00:12:23.699](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=725s))
>
> 她说现在自己每天有 70% 的 Token 都花在了验证上。

**结论边界 / Boundary：** “70% 日常 Token 用于验证”出自讲者引述 Cindy 推文及自身体感，并非全行业统计均值。

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q8 · 11,000 PRs/Month at 0.5% Revert Rate: Why Foundations Must Precede Software Factories

草稿 / Draft · `11000-prs-and-foundations-before-factory` · `en` · 叙事潜力 `high` · `11,000 PRs` · `0.5% Revert Rate` · `Fuzz Testing` · `Engineering Foundations` · [P47–P59 · 13:32–17:13](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=812s)

**核心回应 / Core Answer：** Automating a sloppy inner loop just burns tokens to manufacture more slop. Build codebase constraints, static checks, and verification first—then outer-loop automation (like release fuzzing agents that file and auto-merge fixes) delivers 11,000 PRs/month at ~0.5% revert rate with faster app performance.

- Grokbot's team shipped 11,000 PRs/month, daily stable releases, and 227 October contributors at a ~0.5% revert rate—while improving Electron startup, typing, and chat-switch latency. (C13)
- Build inner-loop foundations before automating; once solid, Grokbot auto-launches Cursor fuzzing projects on every release to find bugs, open fix PRs, and auto-merge them. (C14)

> “if your inner coding loop produces slop, then automating that loop just produces more slop” — Lauren Tan (Potato) ([P54 · 00:15:33.001–00:15:51.001](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=933s))

**结论边界 / Boundary：** 11,000 PRs, ~0.5% revert rate, and speed gains are speaker-reported internal metrics for Grokbot.

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

## Q8 · 单月 11,000 个 PR、回滚率 0.5% 且越跑越快：为什么必须先打地基再造“软件工厂”？

草稿 / Draft · `11000-prs-and-foundations-before-factory` · `zh` · 叙事潜力 `high` · `11000 PR` · `0.5%回滚率` · `模糊测试` · `先打地基` · [P47–P59 · 13:32–17:13](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=812s)

**核心回应 / Core Answer：** 若内循环本身产出垃圾，自动化只会烧巨额 Token 放大垃圾。只有先夯实代码库、静态分析与验证底座，外循环（如发版自动拉起模糊测试 Agent 找 Bug、提 PR 并自合）才能实现 11,000 PR、0.5% 回滚与性能反升。

- Grokbot 团队单月合并 11,000 个 PR、约每日发稳定版、10 月吸引 227 位贡献者，回滚率稳定在约 0.5%，启动/打字/切对话性能较上线初期反而更快。 (C13)
- 必须先修内循环地基再建外循环工厂；底座成熟后，每次发版 Grokbot 自动拉起 Cursor 项目模拟真实用户模糊测试全应用，发现 Bug 自动提 PR 并自动合并。 (C14)

> “if your inner coding loop produces slop, then automating that loop just produces more slop” — Lauren Tan (Potato) ([P54 · 00:15:33.001–00:15:51.001](https://www.youtube.com/watch?v=O_zcc6Xl12g&t=933s))
>
> 如果你的编码内循环产出的是垃圾，那么把内循环自动化只会制造更多垃圾。

**结论边界 / Boundary：** 11,000 PR、0.5% 回滚率与性能提升为讲者披露的 Grokbot 内部单月及发版对比结果，无外部独立审计报告。

Source: [All Code Is Slop (Except Mine) — Lauren Tan, SpaceXSI](https://www.youtube.com/watch?v=O_zcc6Xl12g)

---
*Generated with Follow Podcast · https://github.com/thuandylqw1993/follow-podcast (inspired by Follow Builders)*
