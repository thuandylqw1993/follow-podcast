# 编辑审稿单 / Editorial Review Checklist

本次核对范围 / Reviewed range · P1–P274

合并同场直播前后两段转写文稿并去除重叠部分（含少量术语 ASR 谐音，核验卡中已注明校正）。

- [ ] 原始字幕不含说话人标签，需人工逐条确认说话人归属 / Source has no speaker diarization

## 已跳过片段 / Skipped Segments

- [ ] P1–P1 · `intro_banter` — 文稿标题行

## 阶段 A：讨论问题单元卡 / Stage A Question Cards

### Q1 · Why did the Tiangong marathon-winning team pivot to building robot brains—and where does imitation learning fall short? · en

- 要点 1 → C1

### Q1 · 天宫马拉松冠军团队为何转向“为机器人造脑”？模仿学习为什么造不出真正聪明的机器人？ · zh

- 要点 1 → C1

### Q2 · How do VLM ('brain') and VLA ('cerebellum') divide work—and why can't today's VLAs make breakfast? · en

- 要点 1 → C2

- 要点 2 → C3

### Q2 · VLM 和 VLA 两条造脑路线到底怎么分工？为什么现在让纯 VLA 做早餐根本行不通？ · zh

- 要点 1 → C2

- 要点 2 → C3

### Q3 · Why do frontier VLMs that write poetry and ace physics fail to stack three Lego blocks on a robot? · en

- 要点 1 → C4

### Q3 · 为什么能写诗解物理题的世界顶尖大模型，接到机器人上却连三块乐高积木都搭不好？ · zh

- 要点 1 → C4

### Q4 · How does DPPO ('exam prep') stop catastrophic forgetting—and why reject brute-force 'elephant' scaling? · en

- 要点 1 → C5

- 要点 2 → C6

### Q4 · DPPO“高考刷错题”训练法怎么防止模型学新忘旧？为什么团队拒绝做“日吃几十公斤的大象”？ · zh

- 要点 1 → C5

- 要点 2 → C6

### Q5 · What did the 'sushi completion test' (which tripped up GPT-5) reveal about Pelican-VL? · en

- 要点 1 → C7

- 要点 2 → C8

### Q5 · 连 GPT-5 都判错的“夹寿司测试”说明什么？Pelican-VL 在长程规划与物理推理上强在哪？ · zh

- 要点 1 → C7

- 要点 2 → C8

### Q6 · Why are soft objects so hard to grasp—and how do Affordance and tactile force-memory beat teleop VLAs? · en

- 要点 1 → C9

- 要点 2 → C10

### Q6 · 为什么抓软物体比抓硬物体难？“可供性”与“触觉记忆力控”如何破解 VLA 遥操短板？ · zh

- 要点 1 → C9

- 要点 2 → C10

### Q7 · How did a modest 1.8M-sample dataset produce a top open-source brain—and why do interns and women engineers lead? · en

- 要点 1 → C11

### Q7 · 180 万条数据量不算大，团队靠什么训出领先开源大脑？为何“实习生与女性工程师”成核心战力？ · zh

- 要点 1 → C11

## 阶段 B：五段叙事故事卡 / Stage B Narrative Cards

### Writes Poetry, Fails 3 Lego Blocks: How DPPO 'Exam Prep' Built an Embodied Brain · en

English word limit is not configured.

- Start → C1, C2

- Obstacle → C4

- Conflict → C5, C6

- Turn → C2, C5

- Development → C3, C6, C11

### 能写诗解物理题，却搭不好三块乐高：北京人形团队如何用“高考刷错题法（DPPO）”造具身大脑？ · zh

- 起点 → C1, C2

- 阻力 → C4

- 冲突 → C5, C6

- 转折 → C2, C5

- 发展 → C3, C6, C11

### The 'Sushi Test' Even GPT-5 Failed: How Affordance & Tactile Force Memory Tame Robot Grips · en

English word limit is not configured.

- Start → C7

- Obstacle → C10

- Conflict → C8, C9

- Turn → C9, C10

- Development → C10

### 连 GPT-5 都判错的“夹寿司测试”：可供性与触觉记忆力控如何让机器人不再“暴力捏碎一切”？ · zh

- 起点 → C7

- 阻力 → C10

- 冲突 → C8, C9

- 转折 → C9, C10

- 发展 → C10

### Refusing the 'Elephant' Compute Trap: How 1.8M Curated Samples & Interns Built Pelican-VL · en

English word limit is not configured.

- Start → C6

- Obstacle → C11

- Conflict → C6, C11

- Turn → C11

- Development → C6, C11

### 拒绝做“日吃几十公斤的大象”：180 万精洗数据与北大研二实习生如何炼出开源最大具身大脑？ · zh

- 起点 → C6

- 阻力 → C11

- 冲突 → C6, C11

- 转折 → C11

- 发展 → C6, C11

## 共享主张核查表 / Shared Claims Trace

- [ ] `C1` · `speaker_statement` · 鞠少竹 · **speaker_inferred** · P21 · 01:05
  > 强化学习的方法，战胜了这种传统的心理建模的方法，然后得到了比赛的第一名

  判断：2019 年美国 DARPA 挑战赛强化学习战胜传统机理建模后，机器人逐步攻克了跑跳翻跟头等运控难题；但 ACT 系列模仿学习只造出“没感情的任务执行机器”（有人捣乱也不懂停下思考），由此催生“为机器人造脑”热潮。

  条件或缺证：北京人形机器人创新中心具身大模型负责人鞠少竹回顾从运控迈向造脑的转折（结合 P19–P27）。

  ASR 校对备注：转写将“机理建模”误识为“心理建模”，DARPA 误识为“大坝”，ACT 误识为“art”。

- [ ] `C2` · `speaker_statement` · 赵伟 · **speaker_inferred** · P35 · 01:05
  > 我们通常把vom和VOA比喻成大脑和小脑

  判断：VLM 是“大脑”负责感知环境、理解变化并输出高层可执行指令，VLA 是下游“小脑”执行动作；目前纯 VLA 因缺具身场景数据连“做早餐”都完不成，因此团队主张先做好 VLM 大脑、再接 Action Head 泛化出更强 VLA。

  条件或缺证：具身强化学习研究员赵伟科普 VLM 与 VLA 技术分工（结合 P36–P49）。

  ASR 校对备注：转写将 VLM 误识为“vom/CRM/vrm”，VLA 误识为“VOA/Bo a/VIP”。

- [ ] `C3` · `speaker_statement` · 鞠少竹 · **speaker_inferred** · P57 · 01:05
  > 苹果对他来说就是一堆数字，它永远也不会是一个苹果

  判断：通用大模型虽能看图聊天，但要成为机器人大脑必须具备时序与空间智能、函数调用（Function Call）以及借身体与物理世界交互的能力——否则苹果与水杯永远只是数字；示范中 Pelican 还要根据双手状态规划“左臂开洗衣机门、右臂放衣服”并自检关门是否成功。

  条件或缺证：团队展示 Pelican 长程任务规划并解释通用模型与具身大脑的鸿沟（结合 P52–P70）。

  ASR 校对备注：转写将 Function Call 误识为“防身扣/方式靠”，Pelican 误识为“拍了肯/派了可能”。

- [ ] `C4` · `speaker_statement` · 赵伟 · **speaker_inferred** · P72 · 01:05
  > 就算是简单的3块积木4块积木摞出来的形状，其实两三岁的小孩他就可以参考

  判断：过往 VLM 严重偏向语言先验（蒙上双眼照样靠语言幻觉编答案）；团队曾拿全球顶尖多模态模型接上机器人复现仅 3–4 块简单积木形状，结果能写诗解物理题的大模型连最大一块积木都挑不出来，印证二维互联网训练出的模型空间感知不及两三岁小孩。

  条件或缺证：团队回顾“三层乐高积木”惨痛实测，与李飞飞空间智能数据集同步发现同一短板（结合 P71–P90）。

- [ ] `C5` · `speaker_statement` · 赵伟 · **speaker_inferred** · P91 · 01:05
  > 我们自己有提出一个算法，它叫dppo这个算法的话它起源于人类的认知心理学

  判断：为把通用模型炼成具身大脑又不遗忘旧能力，团队提出源自认知心理学的 DPPO 算法——如同高考学生先自主刷题找错题（RL 强化学习自我探索），再把 20 道死活不会的难题请“名师一对一讲解”（SFT 有监督微调），逐级进阶且不会像直接猛怼数据那样造成灾难性遗忘。

  条件或缺证：赵伟详解 DPPO 的 RL+SFT 交替进阶训练机理（结合 P91–P96）。

- [ ] `C6` · `speaker_statement` · 鞠少竹 · **speaker_inferred** · P106 · 01:05
  > 可能现在更多的是像一个大象对吧？

  判断：面对行业“狂怼数据与卡”的风气（红杉报告已从 2,000 亿追问到 6,000 亿美元 ROI 难题，团队每天盯卡账单晚上不敢睡），他们拒绝做“日吃几十公斤才长一点智商的大象”，而是精雕 DPPO 配方最大化数据效率；并同步开源 72B（家庭商业泛化云脑）与 7B（固定工业与科研端侧），计划再推 3B 赋能 VLA。

  条件或缺证：团队剖析算力 ROI 压力、高效数据配方与 7B/72B 开源策略（结合 P108–P138）。

- [ ] `C7` · `speaker_statement` · Selina · **speaker_inferred** · P146 · 01:05
  > 那么只有我们的模型判断出来，就是说这个任务他已经完全的完成了

  判断：基于 Qwen2.5-VL-72B 经 DPPO 训练的 Pelican-VL 在多项具身基准全面刷新开源与闭源表现：在英伟达 Cosmos 物理常识推理测试中，机械手早已把锅里寿司夹出，连 GPT-5 在内的其他模型都判断失误，唯独 Pelican 准确判出任务已完成（Done），避免二次抓错。

  条件或缺证：多模态算法工程师 Selina 展示基准对比与“夹寿司完工判断”实测（结合 P139–P155）。

  ASR 校对备注：转写将 Qwen2.5-VL 72B 误识为“千万别2.57 12b”，Cosmos 误识为“康复莫斯/cos模式”，Done 误识为“到”。

- [ ] `C8` · `speaker_statement` · 赵伟 · **speaker_inferred** · P181 · 01:05
  > 假如说现在你有个机机器人，他如果不知道杯子倒了水就洒了

  判断：除了通过函数调用拆解“上班前收鞋、扔垃圾、洗衣服”等跨家庭/商超/实验室长程任务外，模型还攻克高中物理常识推理（懂重力、加速度、电热规律才能预判避让突然跑出的小鸭子）以及三维空间定点与移动轨迹预测（精准把面包放进盘子中央）。

  条件或缺证：团队演示长程函数调用、物理常识题评测与面包抓取轨迹预测（结合 P158–P195）。

- [ ] `C9` · `speaker_statement` · 悠悠 · **speaker_inferred** · P196 · 01:05
  > 这边我们首先需要引入一个非常核心的自身智能的概念叫可控性

  判断：抓软物体和复杂工具的关键在 1977 年心理学提出的“可供性（Affordance）”——空垃圾袋两指拎、装满水果需托举、长条门把下压而圆形需拧、倒茶要握壶柄而非壶嘴；Pelican 结合多视角 2D-to-3D 三角化与开放词汇理解，自主输出精确边界框与最优交互点。

  条件或缺证：团队用生活实例拆解可供性（Affordance）及多视角三维抓取原理（结合 P196–P207）。

  ASR 校对备注：转写将 Affordance（可供性）误识为“可控性/Of course/福尔登斯/阿佛顿”。

- [ ] `C10` · `speaker_statement` · 悠悠 · **speaker_inferred** · P210 · 01:05
  > 大脑根据经验给一个预估的力量，同时立处那边的算法会根据手指的触觉

  判断：针对力控难题，传统遥操 VLA 毫无力感（一律捏到底且换个颜色形状就过拟合失忆），而 Pelican 大脑先凭视觉与物理常识预估力度，再由手指触觉传感器实时修正并存入 Memory 模块供下次复用；且 VLM 自主探索还能 24 小时不间断采数据反哺端侧小巧的 VLA。

  条件或缺证：团队对比大脑+触觉记忆闭环力控与遥操 VLA 的本质差异（结合 P209–P235）。

- [ ] `C11` · `speaker_statement` · 赵伟 · **speaker_inferred** · P238 · 53:15
  > 算是中等偏低，相对来说我们应该和之前的支撑模型有两点区别

  判断：Pelican-VL 仅用约 180 万条数据（行业中等偏低）就做到领先，秘诀是高占比长视频数据加人机结合的严苛精洗；被戏称“首席小工”的北大研二实习生悠悠（浙大数学本科、竞赛出身）与三位优秀女性工程师挑起核心代码与清洗大梁，印证“实习生与年轻力量正成大模型第一生产力”。

  条件或缺证：团队揭秘 180 万精洗数据集构成及年轻工程师与女性科技工作者的关键贡献（结合 P238–P274）。

## 人工签核记录 / Human Sign-off

| 语言 / Locale | 结果（通过 / 退回） | 审核人 | 日期 | 备注 |
|---|---|---|---|---|
| zh | | | | |
| en | | | | |
