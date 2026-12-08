# First to Prototype, Late to Ship: Why Meta Waited Seven Months to Launch Muse

草稿 / Draft · `muse-wait-seven-months` · `en` · r1

When rival consumer AI agents ship in two to three months, should a team race to launch first or hold for safety gates?

Meta Muse 幕后：从周末实验到 App Store 第一 · #1

关联问题单元 / Source questions: `muse-q01`, `muse-q02`

## 列表故事线 / Preview

**Start** After a ping from Nat Friedman in early 2026, Mona ran OpenClaw on a spare Raspberry Pi and kicked off Muse.

**Obstacle** Mainstream users needed far stronger safety, and new features like a browser kept adding attack surfaces.

**Conflict** Rivals shipped in a couple of months, pitting speed-to-market directly against fragile user trust.

**Turn** The team adopted a strict 'trust is a must' quality gate, testing internally and with alphas all summer.

**Development** Seven months later it launched with no catastrophic incident so far, though unknown unknowns remain.

## 详情 / Story

**Start** In late January 2026, Nat Friedman urged colleagues to try OpenClaw, pulling forward plans originally penciled for late 2026 or 2027. With Mac Minis sold out, Mona ran it all weekend on a Raspberry Pi; a magical Monday school briefing convinced a small group to peel off and start building Muse.

**Obstacle** An end-to-end build worked by spring, yet scaling beyond tinkerers changed everything. Because Muse held personal context and took external actions, industry benchmarks fell short. Adding core features such as a browser opened fresh security vectors that demanded custom eval bars and heavy red-teaming.

**Conflict** Competing agents such as Grok Bot, Duet, and Dots reportedly went from idea to launch in a couple of months, creating obvious pressure to ship sooner. The counter-argument was stark: launch too early with repeated failures, and users lose trust and never return to the agent.

**Turn** Rather than chasing competitor dates, the team stayed quality-gated under the motto 'trust is a must.' They closed each new security vector sequentially while collecting feedback throughout the summer from internal dogfooders and external alpha testers.

**Development** After roughly seven months, Muse shipped and, as of the recording date, had avoided any catastrophic incident—leaving Mona confident in the wait while acknowledging many unknown unknowns remain across an early industry. Editorial inference: for high-permission agents, trust gates outweigh a few months of head start, though smaller startups face tighter runway trade-offs than Meta.

## Source

[Meta’s Muse: Inside the launch of the most successful consumer product this year | Mona Sarantakos](https://www.youtube.com/watch?v=WY0cdD4gNoQ)

YouTube · Lenny's Podcast · Lenny Rachitsky（Host, Lenny's Podcast）、Mona Sarantakos（VP of Product, Meta Superintelligence Labs） · 2026-11-15

本次核对范围 / Reviewed range · P1–P337

时间戳来自 YouTube 自动字幕（youtube-transcript-api 拉取），不含可靠说话人标签；参考页面 https://www.lennysnewsletter.com/p/metas-muse-how-we-launched-the-most（Substack 全文为付费订阅可见，本批次使用官方公开 YouTube 视频字幕）。

- [P22 · 00:03:18.092–00:03:48.592](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=198s) · Mona Sarantakos（推断） · C1

- [P23 · 00:03:46.492–00:04:08.894](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=226s) · Mona Sarantakos（推断） · C2

- [P24 · 00:04:06.094–00:04:21.194](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=246s) · Mona Sarantakos（推断） · C3

- [P28 · 00:05:20.294–00:05:43.894](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=320s) · Mona Sarantakos（推断） · C4

- [P33 · 00:07:15.195–00:07:38.995](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=435s) · Mona Sarantakos（推断） · C5

- [P49 · 00:11:19.598–00:11:44.398](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=679s) · Mona Sarantakos（推断） · C7

- [P51 · 00:12:07.798–00:12:21.499](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=727s) · Mona Sarantakos（推断） · C8

- [P44 · 00:09:55.097–00:10:15.898](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=595s) · Lenny Rachitsky（推断） · C6

- [P53 · 00:12:47.399–00:13:00.799](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=767s) · Mona Sarantakos（推断） · C10

- [P52 · 00:12:19.899–00:12:48.899](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=739s) · Mona Sarantakos（推断） · C9

- [P55 · 00:13:19.299–00:13:49.999](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=799s) · Mona Sarantakos（推断） · C11

- [P52 · 00:12:19.899–00:12:48.899](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=739s) · Mona Sarantakos（推断） · C56

# 明明最早跑出原型，Meta Muse 为什么宁愿等 7 个月才发？

草稿 / Draft · `muse-wait-seven-months` · `zh` · r1

面对竞品两三个月抢先上线消费级 AI Agent，团队该抢首发，还是按安全门槛延期？

Meta Muse 幕后：从周末实验到 App Store 第一 · #1

关联问题单元 / Source questions: `muse-q01`, `muse-q02`

## 列表故事线 / Preview

**起点** Nat 提醒试用 OpenClaw，Mona 用树莓派跑出周末原型后拉起小队。

**阻力** 大众版安全门槛更高，浏览器等新功能不断打开新攻击面。

**冲突** 外部竞品两三个月纷纷上线，内部却面临「抢时间窗口」与「防信任崩塌」的正面冲突。

**转折** 团队坚持「trust is a must」质量门控，把发布从抢日期改成按安全与可靠性达标放行。

**发展** 历经约 7 个月上线后尚未出现灾难性事故，但讲者坦言行业仍早期、未知风险仍在。

## 详情 / Story

**起点** 2026 年 1 月底，Nat Friedman 发消息让几位同事试用 OpenClaw，打破了原本排到年底或 2027 年的计划。买不到 Mac Mini，Mona 用旧 Raspberry Pi 跑了一周末，周一靠极短提示词收到自动汇总的学校简报后，拉起小团队启动 Muse。

**阻力** 春季团队就做出端到端可用版本，但面对大众消费者，现有行业基准远远不够。Muse 握有个人上下文，还能执行外部操作；后来加入浏览器等关键能力时，每增一项就会冒出新的安全攻击面，团队不得不自建评测标准并反复红队测试。

**冲突** 外部 Grok Bot、Duet、Dots 等产品传闻两三个月就相继发布，连 Mona 的丈夫都问过她是否后悔没早点发。但内部认为，只要过早上线并频发事故，用户一旦失去信任就会彻底放弃这个 Agent。

**转折** 团队没有为了追赶竞品强行卡日期，而是确立「trust is a must」原则，实行严格质量门控：一边逐个封堵新增攻击面，一边用整个夏季推进内部员工 dogfooding 与外部 Alpha 小范围测试。

**发展** 等满约七个月发布后，截至录制时 Muse 尚未发生灾难性事故，Mona 也表示重来一次不会改这个决定，同时承认行业仍存大量未知风险、不可能完美。编辑判断：高权限 Agent 的质量门控比首发时间差更关键，但不同体量团队能承受的延期成本各不相同。

## Source

[Meta’s Muse: Inside the launch of the most successful consumer product this year | Mona Sarantakos](https://www.youtube.com/watch?v=WY0cdD4gNoQ)

YouTube · Lenny's Podcast · Lenny Rachitsky（Host, Lenny's Podcast）、Mona Sarantakos（VP of Product, Meta Superintelligence Labs） · 2026-11-15

本次核对范围 / Reviewed range · P1–P337

时间戳来自 YouTube 自动字幕（youtube-transcript-api 拉取），不含可靠说话人标签；参考页面 https://www.lennysnewsletter.com/p/metas-muse-how-we-launched-the-most（Substack 全文为付费订阅可见，本批次使用官方公开 YouTube 视频字幕）。

- [P22 · 00:03:18.092–00:03:48.592](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=198s) · Mona Sarantakos（推断） · C1

- [P23 · 00:03:46.492–00:04:08.894](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=226s) · Mona Sarantakos（推断） · C2

- [P24 · 00:04:06.094–00:04:21.194](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=246s) · Mona Sarantakos（推断） · C3

- [P28 · 00:05:20.294–00:05:43.894](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=320s) · Mona Sarantakos（推断） · C4

- [P33 · 00:07:15.195–00:07:38.995](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=435s) · Mona Sarantakos（推断） · C5

- [P49 · 00:11:19.598–00:11:44.398](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=679s) · Mona Sarantakos（推断） · C7

- [P51 · 00:12:07.798–00:12:21.499](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=727s) · Mona Sarantakos（推断） · C8

- [P44 · 00:09:55.097–00:10:15.898](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=595s) · Lenny Rachitsky（推断） · C6

- [P53 · 00:12:47.399–00:13:00.799](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=767s) · Mona Sarantakos（推断） · C10

- [P52 · 00:12:19.899–00:12:48.899](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=739s) · Mona Sarantakos（推断） · C9

- [P55 · 00:13:19.299–00:13:49.999](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=799s) · Mona Sarantakos（推断） · C11

- [P52 · 00:12:19.899–00:12:48.899](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=739s) · Mona Sarantakos（推断） · C56

# One Week Before Launch: How a Temporary Plush Avatar Beat a Corporate Logo

草稿 / Draft · `muse-jolly-avatar` · `en` · r1

When a giant company ships a personal AI agent, should it lead with a corporate logo or a personalizable character?

Meta Muse 幕后：从周末实验到 App Store 第一 · #2

关联问题单元 / Source questions: `muse-q05`

## 列表故事线 / Preview

**Start** Lead designer Alex Cornell dropped a one-shot prompt creature named Jollybot into an early prototype.

**Obstacle** Inside a massive corporation, skeptics warned every few months that a stuffed animal would never ship.

**Conflict** An alternative logo nearly killed Jolly right after an entire custom-avatar system grew around it.

**Turn** Defending user ownership as a core principle—backed by employees and Zuckerberg—saved Jolly a week before launch.

**Development** Jolly became an iconic differentiator post-launch, though no quantitative A/B test against a logo is cited.

## 详情 / Story

**Start** When lead designer Alex Cornell built an early Muse prototype, he added a creature created with a one-shot prompt as a placeholder at the top of the screen, naming it Jollybot after his daughter's nickname, Jolly Bug. Everyone assumed it was temporary.

**Obstacle** Inside Meta, the team expected corporate marketing to eventually require a standard logo. Every few months someone walked in insisting there was no way they would launch with a stuffed animal at the top—earning Jolly the nickname 'our cockroach.'

**Conflict** Over time, animations and user-customizable avatars grew into a full system around Jollybot. Yet an alternative logo was prepared and there was a moment the team thought Jolly was truly dead. Putting a corporate logo over deeply personal conversations broke the spell.

**Turn** Instead of accepting corporate default, the team stood on an explicit product principle: Muse belongs to the user, so Meta's brand must fade away. With internal dogfooders loving their avatars and Mark Zuckerberg backing it, the call to keep Jolly landed roughly a week before launch.

**Development** Post-launch, Jolly became an unexpected icon—aided in part by Alex Wang's social amplification—though the interview reports no A/B conversion test against the alternative logo. Editorial inference: framing the choice around a pre-stated product principle rather than taste gave a small team leverage against corporate standardization.

## Source

[Meta’s Muse: Inside the launch of the most successful consumer product this year | Mona Sarantakos](https://www.youtube.com/watch?v=WY0cdD4gNoQ)

YouTube · Lenny's Podcast · Lenny Rachitsky（Host, Lenny's Podcast）、Mona Sarantakos（VP of Product, Meta Superintelligence Labs） · 2026-11-15

本次核对范围 / Reviewed range · P1–P337

时间戳来自 YouTube 自动字幕（youtube-transcript-api 拉取），不含可靠说话人标签；参考页面 https://www.lennysnewsletter.com/p/metas-muse-how-we-launched-the-most（Substack 全文为付费订阅可见，本批次使用官方公开 YouTube 视频字幕）。

- [P101 · 00:24:36.408–00:24:53.307](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1476s) · Mona Sarantakos（推断） · C19

- [P99 · 00:23:52.906–00:24:14.806](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1432s) · Mona Sarantakos（推断） · C18

- [P105 · 00:25:53.207–00:26:21.307](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1553s) · Mona Sarantakos（推断） · C20

- [P106 · 00:26:18.908–00:26:35.109](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1578s) · Mona Sarantakos（推断） · C21

- [P108 · 00:27:01.409–00:27:29.209](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1621s) · Mona Sarantakos（推断） · C22

- [P106 · 00:26:18.908–00:26:35.109](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1578s) · Mona Sarantakos（推断） · C57

# 差点被企业 Logo 替换，一只临时毛绒玩偶如何活成 Muse 的招牌？

草稿 / Draft · `muse-jolly-avatar` · `zh` · r1

大公司做面向个人的 AI 产品，该用统一企业 Logo 显专业，还是把个人化角色放在最前面？

Meta Muse 幕后：从周末实验到 App Store 第一 · #2

关联问题单元 / Source questions: `muse-q05`

## 列表故事线 / Preview

**起点** 设计师 Alex Cornell 在早期原型里用单次提示词生成了临时玩偶 Jollybot。

**阻力** 在大公司语境下，每隔几个月就有人质疑不可能顶着毛绒玩偶正式上线。

**冲突** 角色已长出头像系统，发版前替代 Logo 备好，品牌与私人感对撞。

**转折** 团队凭“属于用户”的产品原则力争，加上 Mark 支持，前一周保留。

**发展** Jolly 上线后意外成为产品最具辨识度的符号，但缺少与企业 Logo 版本的定量对比数据。

## 详情 / Story

**起点** 首席设计师 Alex Cornell 搭建 Muse 早期原型时，用一次提示词随手生成了一只小生物放在顶部占位，并用自己对女儿的昵称 Jolly Bug 给它取名 Jollybot。当时所有人默认它只是临时素材。

**阻力** 在 Meta 这样体量的公司里，团队原本就预期市场或品牌部门迟早会要求换成正式 Logo。果然每隔几个月就有人跳出来说“绝不可能顶着一只毛绒玩偶发版”，Jolly 因此被戏称为“打不死的小强”。

**冲突** 随着使用深入，团队不仅给它加了工作动画，还做出允许用户自定义头像的整套系统。可发布前仍一度准备好替代 Logo，大家几乎以为 Jolly 已被彻底砍掉。团队感到极不舒服：对着如此私人的 Agent 说话，用户最不想面对一枚冰冷的企业 Logo。

**转折** 团队没有顺从大公司默认惯性，而是拿出从一开始确立的产品原则据理力争：Muse 属于用户本人，Meta 品牌应当退后。配合内测员工对头像的喜爱以及 Mark Zuckerberg 本人的支持，发布前约一周最终拍板留下 Jolly。

**发展** 上线后 Jolly 迅速走红（部分也得益于 Alex Wang 的社交传播），如今看来成了顺理成章的选择，不过节目未披露与 Logo 方案的定量转化对比。编辑判断：把角色存废绑定到“清晰的产品原则”而非审美偏好，是小团队在大厂顶住品牌压力的关键杠杆。

## Source

[Meta’s Muse: Inside the launch of the most successful consumer product this year | Mona Sarantakos](https://www.youtube.com/watch?v=WY0cdD4gNoQ)

YouTube · Lenny's Podcast · Lenny Rachitsky（Host, Lenny's Podcast）、Mona Sarantakos（VP of Product, Meta Superintelligence Labs） · 2026-11-15

本次核对范围 / Reviewed range · P1–P337

时间戳来自 YouTube 自动字幕（youtube-transcript-api 拉取），不含可靠说话人标签；参考页面 https://www.lennysnewsletter.com/p/metas-muse-how-we-launched-the-most（Substack 全文为付费订阅可见，本批次使用官方公开 YouTube 视频字幕）。

- [P101 · 00:24:36.408–00:24:53.307](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1476s) · Mona Sarantakos（推断） · C19

- [P99 · 00:23:52.906–00:24:14.806](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1432s) · Mona Sarantakos（推断） · C18

- [P105 · 00:25:53.207–00:26:21.307](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1553s) · Mona Sarantakos（推断） · C20

- [P106 · 00:26:18.908–00:26:35.109](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1578s) · Mona Sarantakos（推断） · C21

- [P108 · 00:27:01.409–00:27:29.209](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1621s) · Mona Sarantakos（推断） · C22

- [P106 · 00:26:18.908–00:26:35.109](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=1578s) · Mona Sarantakos（推断） · C57

# One Endless Thread or Separate Chats? The Most Polarizing Design Bet Inside Muse

草稿 / Draft · `muse-main-chat-debate` · `en` · r1

Once an AI agent has long-running memory, should the interface drop separate threads for one endless chat?

Meta Muse 幕后：从周末实验到 App Store 第一 · #3

关联问题单元 / Source questions: `muse-q10`

## 列表故事线 / Preview

**Start** Bucking large canvas AI layouts, Muse chose chat bubbles and launched internally with a single Main Chat.

**Obstacle** Users were conditioned to open separate threads per topic, while chat bubbles tightened visual space.

**Conflict** Employee dogfooding erupted into the team's most polarizing debate yet.

**Turn** The core leads compromised: add Side Chats for mental separation while keeping shared agent memory underneath.

**Development** Both modes now coexist, though Mona stays undecided, uses only Main Chat, and cites no public usage split.

## 详情 / Story

**Start** While major AI apps including Meta AI pursued large canvas essay layouts, Muse bet on familiar messaging-style chat bubbles. Because the agent retained long-running context, early builds offered only one 'Main Chat'—mirroring how you text a single human assistant.

**Obstacle** Earlier AI tools forced separate threads due to short context windows, yet that pattern also trained users to compartment work. Meanwhile, narrow chat bubbles constrained screen space and raised downstream questions about splitting long replies.

**Conflict** Opening the single-thread build to Meta employees triggered the most polarizing reception of the entire project. Dogfooders argued fiercely in comment threads—one camp insisting threads were mandatory for work, the other calling separate chats the 'Stone Age.'

**Turn** Seeing sustained user demand, the Muse leads group decided autonomously to add Side Chats so people could separate topics mentally. Crucially, the underlying agent stayed aware across every conversation regardless of which window a user opened.

**Development** Main Chat and Side Chats both ship today, yet Mona admits she still isn't sure how she feels about the compromise and expects further iteration—personally staying 'ride or die' for Main Chat. No public adoption split is reported. Editorial inference: decoupling shared agent memory from UI-level mental separation avoids forcing one habit onto all users.

## Source

[Meta’s Muse: Inside the launch of the most successful consumer product this year | Mona Sarantakos](https://www.youtube.com/watch?v=WY0cdD4gNoQ)

YouTube · Lenny's Podcast · Lenny Rachitsky（Host, Lenny's Podcast）、Mona Sarantakos（VP of Product, Meta Superintelligence Labs） · 2026-11-15

本次核对范围 / Reviewed range · P1–P337

时间戳来自 YouTube 自动字幕（youtube-transcript-api 拉取），不含可靠说话人标签；参考页面 https://www.lennysnewsletter.com/p/metas-muse-how-we-launched-the-most（Substack 全文为付费订阅可见，本批次使用官方公开 YouTube 视频字幕）。

- [P199 · 00:52:05.125–00:52:30.325](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3125s) · Mona Sarantakos（推断） · C37

- [P204 · 00:53:48.627–00:54:18.627](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3228s) · Mona Sarantakos（推断） · C38

- [P206 · 00:54:39.727–00:55:07.327](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3279s) · Mona Sarantakos（推断） · C39

- [P208 · 00:55:26.128–00:55:43.928](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3326s) · Mona Sarantakos（推断） · C40

- [P209 · 00:55:42.928–00:56:00.843](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3342s) · Mona Sarantakos（推断） · C41

- [P208 · 00:55:26.128–00:55:43.928](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3326s) · Mona Sarantakos（推断） · C58

# 一个聊天框还是多开线程？Muse 内部撕裂最严重的设计之争

草稿 / Draft · `muse-main-chat-debate` · `zh` · r1

当 AI Agent 拥有长程记忆后，界面该取消多开线程、只留一个聊天框，还是保留分区？

Meta Muse 幕后：从周末实验到 App Store 第一 · #3

关联问题单元 / Source questions: `muse-q10`

## 列表故事线 / Preview

**起点** Muse 逆行业“大画布”潮流选了聊天气泡，并决定只保留唯一一个主对话窗口。

**阻力** 用户早已被传统聊天机器人训练出“按主题新开线程”的习惯，聊天气泡本身也压缩了阅读空间。

**冲突** 开放给公司员工内测后，单主对话引发了整个项目最剧烈的两极争吵。

**转折** 核心小组自主拍板折中：补上侧边对话做心理分区，但底层 Agent 依然跨窗口共享全部记忆。

**发展** 双方并行方案已上线，但 Mona 坦言尚未定论且个人仍只用主对话，缺少公开使用占比数据。

## 详情 / Story

**起点** 当包括 Meta AI 在内的主流产品都走向大画布长文体验时，Muse 选择了像短信一样的聊天气泡。因为拥有长程记忆和多轮上下文，团队最初决定只做一个“主对话（Main Chat）”，模拟人们和真人助理在同一个窗口沟通。

**阻力** 早期 AI 之所以需要不断开新线程，是因为上下文短；但用户也因此养成了按任务分窗的思维习惯。同时，聊天气泡本身会收窄展示空间，长回复拆分与富媒体摆放都带来额外交互难题。

**冲突** 把单主对话版本放给 Meta 员工内测时，收到了项目启动以来最两极分化的反馈。员工在评论区互相争论：一派坚称必须有线程和侧边对话才能工作，另一派则嘲讽那是“石器时代”用法。

**转折** 看到要求分区的声音足够强烈，Muse 核心小组没有硬扛，自主拍板增加了侧边对话（Side Chats），让用户能按话题做心理隔离；但与传统机器人不同，底层 Agent 仍然知晓所有对话里发生的事。

**发展** 目前主对话与侧边对话并存，但 Mona 坦言自己至今不确定这是否最佳解，团队还会继续迭代，她本人依然是“主对话死忠粉”，节目也未公布大众用户的实际使用比例。编辑判断：把底层统一记忆与前端心理分区解耦，比强推单一界面更能兼容不同心智模型。

## Source

[Meta’s Muse: Inside the launch of the most successful consumer product this year | Mona Sarantakos](https://www.youtube.com/watch?v=WY0cdD4gNoQ)

YouTube · Lenny's Podcast · Lenny Rachitsky（Host, Lenny's Podcast）、Mona Sarantakos（VP of Product, Meta Superintelligence Labs） · 2026-11-15

本次核对范围 / Reviewed range · P1–P337

时间戳来自 YouTube 自动字幕（youtube-transcript-api 拉取），不含可靠说话人标签；参考页面 https://www.lennysnewsletter.com/p/metas-muse-how-we-launched-the-most（Substack 全文为付费订阅可见，本批次使用官方公开 YouTube 视频字幕）。

- [P199 · 00:52:05.125–00:52:30.325](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3125s) · Mona Sarantakos（推断） · C37

- [P204 · 00:53:48.627–00:54:18.627](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3228s) · Mona Sarantakos（推断） · C38

- [P206 · 00:54:39.727–00:55:07.327](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3279s) · Mona Sarantakos（推断） · C39

- [P208 · 00:55:26.128–00:55:43.928](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3326s) · Mona Sarantakos（推断） · C40

- [P209 · 00:55:42.928–00:56:00.843](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3342s) · Mona Sarantakos（推断） · C41

- [P208 · 00:55:26.128–00:55:43.928](https://www.youtube.com/watch?v=WY0cdD4gNoQ&t=3326s) · Mona Sarantakos（推断） · C58

---
*Generated with Follow Podcast · https://github.com/thuandylqw1993/follow-podcast (inspired by Follow Builders)*
