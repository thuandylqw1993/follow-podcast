# 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 · 讨论问题单元卡 / Question Cards

商业漫谈 · 施洁 · 鞠少竹（Guest (北京人形机器人创新中心具身大模型研发负责人)）、赵伟（Guest (具身大模型与强化学习研究员)）、Selina（Guest (多模态算法工程师)）、悠悠（Guest (北大实习生 / 强化学习研发)）、施洁（Host (《商业漫谈》主持人)） · 2026-12-10  
本次核对范围 / Reviewed range · P1–P274

## Q1 · Why did the Tiangong marathon-winning team pivot to building robot brains—and where does imitation learning fall short?

草稿 / Draft · `locomotion-to-embodied-brain` · `en` · 叙事潜力 `medium` · `Embodied Brain` · `Humanoid Robots` · `Locomotion` · `Generalization` · P2–P34 · 00:08–01:05

**核心回应 / Core Answer：** RL solved walking, running, and flips, yet pure imitation learning (ACT) builds rigid machines that keep grinding blindly even when someone interferes. Making robots genuinely useful requires brain-level reasoning, scene understanding, and generalization.

- After RL unlocked locomotion post-2019 DARPA, blind ACT imitation learning exposed the urgent need for reasoning robot brains. (C1)

> “强化学习的方法，战胜了这种传统的心理建模的方法，然后得到了比赛的第一名” — 鞠少竹 (P21 · 01:05)
>
> Reinforcement learning beat traditional physics modeling and won first place in that challenge.

**结论边界 / Boundary：** Merged from two overlapping livestream transcripts with duplicate overlap removed; ASR terminology quirks annotated.

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q1 · 天宫马拉松冠军团队为何转向“为机器人造脑”？模仿学习为什么造不出真正聪明的机器人？

草稿 / Draft · `locomotion-to-embodied-brain` · `zh` · 叙事潜力 `medium` · `具身大脑` · `人形机器人` · `运动控制` · `泛化性` · P2–P34 · 00:08–01:05

**核心回应 / Core Answer：** 强化学习已帮人形机器人跨过“能跑能跳能翻跟头”的运控关，但纯模仿学习（ACT）只造出不管别人怎么捣乱都死板执行到底的无情机器；要让机器人真正进家庭工厂干活，必须赋予大脑级规划、理解与泛化能力。

- 2019 DARPA 强化学习胜出开启运控飞跃，而 ACT 模仿学习缺乏反思与泛化，倒逼行业全力攻克具身大模型大脑。 (C1)

> “强化学习的方法，战胜了这种传统的心理建模的方法，然后得到了比赛的第一名” — 鞠少竹 (P21 · 01:05)

**结论边界 / Boundary：** 合并前后两段直播转写已去除中间约 17 分钟重复重叠部分；人名与术语 ASR 误差已在核验卡注明。

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q2 · How do VLM ('brain') and VLA ('cerebellum') divide work—and why can't today's VLAs make breakfast?

草稿 / Draft · `vlm-brain-vs-vla-cerebellum` · `en` · 叙事潜力 `high` · `VLM` · `VLA` · `Brain vs Cerebellum` · `Function Calling` · P35–P68 · 01:05

**核心回应 / Core Answer：** VLM acts as the brain perceiving scenes and issuing high-level plans while VLA acts as the cerebellum executing motor control. Because embodied data is scarce, pure VLAs fail multi-step tasks like making breakfast—making 'strong VLM + Action Head' the reliable path.

- VLM perceives and plans while VLA executes; scarce embodied data favors building strong VLMs first and attaching an action head. (C2)
- General models need spatiotemporal grounding, function calling, and physical interaction—like coordinating left/right arms at a washer—or apples remain mere numbers. (C3)

> “我们通常把vom和VOA比喻成大脑和小脑” — 赵伟 (P35 · 01:05)
>
> We usually compare VLM and VLA to the cerebrum (brain) and the cerebellum.

**结论边界 / Boundary：** The center runs complementary VLM and VLA teams, distilling general VLM understanding into smaller edge-ready VLAs.

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q2 · VLM 和 VLA 两条造脑路线到底怎么分工？为什么现在让纯 VLA 做早餐根本行不通？

草稿 / Draft · `vlm-brain-vs-vla-cerebellum` · `zh` · 叙事潜力 `high` · `VLM` · `VLA` · `大脑与小脑` · `函数调用` · P35–P68 · 01:05

**核心回应 / Core Answer：** VLM 是“大脑”负责感知万物、推理规划并下发高层指令，VLA 是下游“小脑”负责执行动作；因三维具身数据极稀缺，当下纯 VLA 完不成复杂任务，最稳妥路线是先炼好 VLM 大脑，再接 Action Head 泛化出更强 VLA。

- VLM 与 VLA 如大脑配小脑，当下纯 VLA 缺复杂具身数据连做早餐都难完成，先做好 VLM 再接 Action Head 才能提升泛化。 (C2)
- 通用大模型变身具身大脑必须补齐时序空间感知、函数调用与真实物理交互（如双臂协同开洗衣机门放衣服并自检关门），否则苹果永远只是一堆数字。 (C3)

> “我们通常把vom和VOA比喻成大脑和小脑” — 赵伟 (P35 · 01:05)

**结论边界 / Boundary：** 团队内部同时保留 VLM 与 VLA 两个互补小组，由大模型大脑向端侧小尺寸 VLA 输送泛化知识。

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q3 · Why do frontier VLMs that write poetry and ace physics fail to stack three Lego blocks on a robot?

草稿 / Draft · `why-top-vlms-fail-lego` · `en` · 叙事潜力 `high` · `Spatial Perception` · `Lego Test` · `Language Bias` · `3D Understanding` · P69–P90 · 01:05

**核心回应 / Core Answer：** Legacy VLMs suffer severe language bias—hallucinating answers even blindfolded. Trained on 2D internet media, frontier models failed to pick out the biggest block or recreate a 3–4 block Lego stack, confirming their spatial perception trails a 3-year-old.

- Connecting top VLMs to a real robot to copy a 3–4 block stack failed completely—exposing language-prior hallucinations and 2D-to-3D spatial blindness. (C4)

> “就算是简单的3块积木4块积木摞出来的形状，其实两三岁的小孩他就可以参考” — 赵伟 (P72 · 01:05)
>
> Even a simple stack of three or four blocks that a two- or three-year-old can easily copy tripped up top models.

**结论边界 / Boundary：** The Lego test reflects an internal pre-release failure experiment without listing exact closed-model versions.

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q3 · 为什么能写诗解物理题的世界顶尖大模型，接到机器人上却连三块乐高积木都搭不好？

草稿 / Draft · `why-top-vlms-fail-lego` · `zh` · 叙事潜力 `high` · `空间感知` · `乐高实验` · `语言幻觉` · `三维理解` · P69–P90 · 01:05

**核心回应 / Core Answer：** 过往 VLM 严重偏向语言先验，甚至蒙住双眼照样靠语言幻觉胡说；基于互联网二维图文训练的模型缺乏三维空间关系、尺寸比较与操作顺序规划，实测中连“挑出最大一块积木”都屡屡出错，空间感知确实不及两三岁小孩。

- 团队亲测顶级多模态模型接机器人搭 3–4 块积木惨败，甚至挑不出最大积木，暴露语言偏好幻觉与二维训练数据的三维空间盲区。 (C4)

> “就算是简单的3块积木4块积木摞出来的形状，其实两三岁的小孩他就可以参考” — 赵伟 (P72 · 01:05)

**结论边界 / Boundary：** 该实验为团队研发 Pelican-VL 初期的内部实测复盘，未披露具体参测闭源模型版本号。

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q4 · How does DPPO ('exam prep') stop catastrophic forgetting—and why reject brute-force 'elephant' scaling?

草稿 / Draft · `dppo-gaokao-training-and-anti-elephant` · `en` · 叙事潜力 `high` · `DPPO` · `Catastrophic Forgetting` · `Compute ROI` · `Open-Source 72B` · P91–P138 · 01:05

**核心回应 / Core Answer：** DPPO mimics exam prep: RL lets the model practice and surface weak spots, then SFT acts like a master tutor on the hardest problems—preventing forgetting. Facing crushing GPU bills and Sequoia's $600B ROI question, they rejected brute-force 'elephant' data stuffing and open-sourced both 72B and 7B models.

- DPPO alternates RL self-exploration with targeted SFT tutoring—like exam error-drilling—avoiding catastrophic forgetting. (C5)
- Rejecting inefficient 'elephant' data gorging amid soaring GPU bills, they engineered high-efficiency training and open-sourced 72B, 7B, and planned 3B models. (C6)

> “可能现在更多的是像一个大象对吧？” — 鞠少竹 (P106 · 01:05)
>
> Today's training is too much like an elephant eating dozens of kilos of food a day just to gain a tiny bit of intelligence.

**结论边界 / Boundary：** References to Sequoia's $200B/$600B AI revenue gap cite well-known public essays on compute ROI.

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q4 · DPPO“高考刷错题”训练法怎么防止模型学新忘旧？为什么团队拒绝做“日吃几十公斤的大象”？

草稿 / Draft · `dppo-gaokao-training-and-anti-elephant` · `zh` · 叙事潜力 `high` · `DPPO算法` · `灾难性遗忘` · `算力ROI` · `开源72B` · P91–P138 · 01:05

**核心回应 / Core Answer：** DPPO 模仿高考备考：先靠强化学习（RL）自主刷题暴露错题，再请有监督微调（SFT）当名师一对一攻克难题，既提效又不遗忘旧能力；面对红杉追问的 6,000 亿美元算力 ROI 与惊人卡账单，团队拒绝大象式蛮力堆数据，同步开源 72B 云脑与 7B 端侧模型。

- 源自认知心理学的 DPPO 交替运用 RL 自我探索与 SFT 精准纠错，避免小模型猛怼数据引发“学新忘旧”的灾难性遗忘。 (C5)
- 算力账单惊人，团队拒绝“每天吃几十公斤食物的大象式低效吸收”，精雕配方并开源 72B（强泛化）与 7B（工业与科研）双版本，后续计划推 3B。 (C6)

> “可能现在更多的是像一个大象对吧？” — 鞠少竹 (P106 · 01:05)

**结论边界 / Boundary：** “红杉 2,000 亿/6,000 亿美元问题”系嘉宾引述红杉资本公开文章说明算力 ROI 压力。

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q5 · What did the 'sushi completion test' (which tripped up GPT-5) reveal about Pelican-VL?

草稿 / Draft · `sushi-test-physics-and-trajectory` · `en` · 叙事潜力 `high` · `Sushi Test` · `Cosmos Benchmark` · `Physics Reasoning` · `Trajectory` · P139–P195 · 01:05

**核心回应 / Core Answer：** On Nvidia's Cosmos embodied benchmark, when a robot arm had already lifted sushi from a pot, even GPT-5 failed to recognize completion while Pelican-VL correctly answered 'Done'—alongside strong gains in multi-scene function calling, physics reasoning, and 3D trajectory prediction.

- Built on Qwen2.5-VL-72B via DPPO, Pelican-VL was the only tested model (beating GPT-5) to judge the sushi pickup 'Done.' (C7)
- Demonstrates cross-scene long-horizon function calling, physics commonsense reasoning, and accurate pick-and-place trajectory prediction. (C8)

> “那么只有我们的模型判断出来，就是说这个任务他已经完全的完成了” — Selina (P146 · 01:05)
>
> Only our model correctly judged that the task was already completely finished.

**结论边界 / Boundary：** The GPT-5 comparison reflects a specific Cosmos demo case; the team acknowledges many unseen physical edge cases remain.

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q5 · 连 GPT-5 都判错的“夹寿司测试”说明什么？Pelican-VL 在长程规划与物理推理上强在哪？

草稿 / Draft · `sushi-test-physics-and-trajectory` · `zh` · 叙事潜力 `high` · `夹寿司测试` · `Cosmos基准` · `物理推理` · `轨迹预测` · P139–P195 · 01:05

**核心回应 / Core Answer：** 在英伟达 Cosmos 具身基准测试中，机械手早已把锅里寿司夹出，连 GPT-5 都未判断出任务已完成，唯独 Pelican-VL 准确判出“Done”；此外它在多场景长程函数调用、中学级物理常识推理与三维轨迹定点预测上全面领先。

- 基于 Qwen2.5-VL-72B 经 DPPO 打造，在 Cosmos 评测中唯一正确判断“夹寿司任务已完成”避免重复错抓。 (C7)
- 支持家庭/商超/实验室长程任务拆解与函数调用、物理常识推理（避让小鸭子、水洒判断）以及精准面包抓取放置轨迹预测。 (C8)

> “那么只有我们的模型判断出来，就是说这个任务他已经完全的完成了” — Selina (P146 · 01:05)

**结论边界 / Boundary：** 与 GPT-5 对比系直播演示特定 Cosmos 测试样例，团队也坦承物理世界广阔、仍有大量未覆盖长尾难题。

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q6 · Why are soft objects so hard to grasp—and how do Affordance and tactile force-memory beat teleop VLAs?

草稿 / Draft · `affordance-and-tactile-force-control` · `en` · 叙事潜力 `high` · `Affordance` · `Force Control` · `Teleop Limits` · `Self-Collection` · P196–P235 · 01:05–53:15

**核心回应 / Core Answer：** Soft and complex items require 'Affordance'—knowing how shape and fullness dictate grip (cradling a full trash bag vs. pinching an empty one). Unlike force-blind, overfitting teleop VLAs, Pelican estimates grip force, refines it via tactile sensors into memory, and collects data 24/7 to teach VLAs.

- Applies Gibson's 1977 'Affordance' concept with multi-view 2D-to-3D triangulation and open-vocabulary targeting. (C9)
- Replaces force-blind teleop overfitting with visual force estimation, live tactile correction saved to memory, and 24/7 self-collection feeding edge VLAs. (C10)

> “这边我们首先需要引入一个非常核心的自身智能的概念叫可控性” — 悠悠 (P196 · 01:05)
>
> Here we introduce a core concept in embodied intelligence: Affordance.

**结论边界 / Boundary：** 24/7 autonomous data collection feeding downstream VLAs is described as an active ongoing collaboration inside the center.

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q6 · 为什么抓软物体比抓硬物体难？“可供性”与“触觉记忆力控”如何破解 VLA 遥操短板？

草稿 / Draft · `affordance-and-tactile-force-control` · `zh` · 叙事潜力 `high` · `可供性Affordance` · `触觉力控` · `遥操局限` · `自主采数` · P196–P235 · 01:05–53:15

**核心回应 / Core Answer：** 关键在于“可供性（Affordance）”——按外形材质决定抓法（如装满水果的垃圾袋要托举而非两指拎）；遥操 VLA 毫无力感易暴力捏碎且换色就忘，而 Pelican 用大脑预估力度 + 手指触觉实时修正并写入 Memory，还能 24 小时自主采数反哺 VLA。

- 引入 1977 年“可供性（Affordance）”概念与多视角 2D-to-3D 三角化，教会机器人按物体状态和开放词汇精准找抓取与放置点。 (C9)
- 克服遥操 VLA 暴力抓握与过拟合：大脑预估力度 + 触觉实时修正 + 存入 Memory 复用，并靠自主探索 24 小时采数反哺端侧小 VLA。 (C10)

> “这边我们首先需要引入一个非常核心的自身智能的概念叫可控性” — 悠悠 (P196 · 01:05)

**结论边界 / Boundary：** 24 小时自主采数反哺 VLA 系团队正在协同推进的下一步演进方向。

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q7 · How did a modest 1.8M-sample dataset produce a top open-source brain—and why do interns and women engineers lead?

草稿 / Draft · `1-8m-curated-data-and-intern-power` · `en` · 叙事潜力 `medium` · `Curated Dataset` · `Long Video` · `Intern Talent` · `Women in AI` · P236–P274 · 53:15

**核心回应 / Core Answer：** Though 1.8M samples is relatively lean, high long-video density and painstaking human-plus-model curation drove outsized gains. Peking University master's intern Youyou and three female engineers led core coding and data cleaning—challenging tech gender stereotypes.

- Just 1.8M video-rich, rigorously curated samples trained a leading 72B brain, powered by a Peking University intern and female engineers leading code and data curation. (C11)

> “算是中等偏低，相对来说我们应该和之前的支撑模型有两点区别” — 赵伟 (P238 · 53:15)
>
> At 1.8 million samples, our dataset is actually on the smaller side for the industry—the key difference is video density and curation.

**结论边界 / Boundary：** The transcript concludes at P274 just before the live demo segment with the Tiangong robot.

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

## Q7 · 180 万条数据量不算大，团队靠什么训出领先开源大脑？为何“实习生与女性工程师”成核心战力？

草稿 / Draft · `1-8m-curated-data-and-intern-power` · `zh` · 叙事潜力 `medium` · `180万精洗数据` · `长视频理解` · `实习生生产力` · `女性工程师` · P236–P274 · 53:15

**核心回应 / Core Answer：** 180 万条数据在业内属中等偏低，但胜在高占比长视频加上人机结合的极致清洗；北大研二实习生悠悠（竞赛出身、“最强代码手”）与三位优秀女性工程师扛起核心研发与数据精洗，打破科技前沿性别偏见并呼应行业“实习生第一生产力”趋势。

- 仅 180 万条高占比长视频与多维精洗数据炼出开源 72B 具身大脑；北大研二实习生与女性科技工作者扛起核心代码与数据清洗重任。 (C11)

> “算是中等偏低，相对来说我们应该和之前的支撑模型有两点区别” — 赵伟 (P238 · 53:15)

**结论边界 / Boundary：** 直播尾段提及现场彩蛋“天宫机器人互动”前的过渡内容，转写止于 P274。

Source: 《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

---
*Generated with Follow Podcast · https://github.com/thuandylqw1993/follow-podcast (inspired by Follow Builders)*
