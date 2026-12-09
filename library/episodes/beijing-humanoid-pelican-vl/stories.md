# Writes Poetry, Fails 3 Lego Blocks: How DPPO 'Exam Prep' Built an Embodied Brain

草稿 / Draft · `pelican-lego-failure-to-dppo` · `en` · r1

Why do frontier VLMs fail basic Lego stacking on a real robot—and how did the Beijing Humanoid team solve it without brute-force compute?

北京人形机器人创新中心揭秘 Pelican-VL：乐高惨败、DPPO 刷错题、可供性力控与 180 万精洗数据 · #1

关联问题单元 / Source questions: `locomotion-to-embodied-brain`, `vlm-brain-vs-vla-cerebellum`, `why-top-vlms-fail-lego`, `dppo-gaokao-training-and-anti-elephant`

## 列表故事线 / Preview

**Start** Humanoids can run marathons and flip, yet imitation learning turns blind when anything changes.

**Obstacle** Worse, frontier VLMs that ace physics couldn't copy a 3-block Lego stack—or pick the largest block.

**Conflict** Brute-force data stuffing triggers catastrophic forgetting and terrifying GPU bills.

**Turn** Inspired by exam prep, DPPO alternates RL error-drilling with targeted SFT master tutoring.

**Development** Just 1.8M curated samples yielded open-source 72B and 7B Pelican-VL embodied brains.

## 详情 / Story

**Start** After Tiangong won the robot marathon, the team saw ACT imitation learning grind blindly through interference while hyped end-to-end VLAs failed tasks like making breakfast.

**Obstacle** Trained on 2D web data, top models hallucinated from language priors even blindfolded, trailing a toddler in 3D spatial reasoning.

**Conflict** Stuffing data like an 'elephant eating dozens of kilos a day' crushes ROI and wipes out prior knowledge in smaller models.

**Turn** Building a strong VLM brain first, RL exposes the hardest failures and SFT teaches only those gaps—advancing stepwise without forgetting.

**Development** Efficiency beat brute scale: 72B handles open home/commercial generalization while 7B serves fixed industry and labs.

## Source

《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

商业漫谈 · 施洁 · 鞠少竹（Guest (北京人形机器人创新中心具身大模型研发负责人)）、赵伟（Guest (具身大模型与强化学习研究员)）、Selina（Guest (多模态算法工程师)）、悠悠（Guest (北大实习生 / 强化学习研发)）、施洁（Host (《商业漫谈》主持人)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P274

合并同场直播前后两段转写文稿并去除重叠部分（含少量术语 ASR 谐音，核验卡中已注明校正）。

- P21 · 01:05 · 鞠少竹（推断） · C1

- P35 · 01:05 · 赵伟（推断） · C2

- P72 · 01:05 · 赵伟（推断） · C4

- P91 · 01:05 · 赵伟（推断） · C5

- P106 · 01:05 · 鞠少竹（推断） · C6

- P57 · 01:05 · 鞠少竹（推断） · C3

- P238 · 53:15 · 赵伟（推断） · C11

# 能写诗解物理题，却搭不好三块乐高：北京人形团队如何用“高考刷错题法（DPPO）”造具身大脑？

草稿 / Draft · `pelican-lego-failure-to-dppo` · `zh` · r1

世界顶尖大模型为什么一接上机器人就“失明胡说”？北京人形团队怎么在不靠蛮力堆卡的前提下破局？

北京人形机器人创新中心揭秘 Pelican-VL：乐高惨败、DPPO 刷错题、可供性力控与 180 万精洗数据 · #1

关联问题单元 / Source questions: `locomotion-to-embodied-brain`, `vlm-brain-vs-vla-cerebellum`, `why-top-vlms-fail-lego`, `dppo-gaokao-training-and-anti-elephant`

## 列表故事线 / Preview

**起点** 人形机器人虽能跑马拉松，进家务场景模仿学习却秒变无情执行机器。

**阻力** 更扎心的实测：顶尖大模型搭 3 块乐高积木，连最大一块都挑不出。

**冲突** 直接猛怼数据，小模型会“学新忘旧”，算力账单更令人夜不能寐。

**转折** 团队提出 DPPO：像高考先自主刷错题（RL），再名师一对一（SFT）。

**发展** 仅用 180 万精洗数据炼出开源 72B 具身大脑 Pelican-VL 及 7B 端侧版。

## 详情 / Story

**起点** 天宫机器人拿下马拉松冠军后，研发团队却发现早期 ACT 模仿学习只管埋头执行，有人捣乱也不懂思考；市场热炒的端到端 VLA 因缺三维具身数据，连“做早餐”都完不成。

**阻力** 这些能写诗、解高中物理题的大模型一接上机器人就开始靠语言先验胡说，甚至蒙住双眼照样编答案——二维互联网喂出来的模型，空间理解真不如两三岁小孩。

**冲突** 行业流行像“每天吃几十公斤食物的大象”那样蛮力堆数据，既面临红杉追问的 6,000 亿美元算力 ROI 压力，还会让小参数模型发生灾难性遗忘。

**转折** 先做好 VLM 大脑再接 Action Head，并让模型通过强化学习反复刷题暴露 20 道最不会的盲区，再由 SFT 精准点拨，逐级进阶且保留全部既有视觉能力。

**发展** 不拼大象食量而拼配方吸收率：72B 云脑扛家庭商业泛化，7B 服务固定工业与科研院所，让机器人的大脑第一次真正读懂三维空间与长程家务。

## Source

《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

商业漫谈 · 施洁 · 鞠少竹（Guest (北京人形机器人创新中心具身大模型研发负责人)）、赵伟（Guest (具身大模型与强化学习研究员)）、Selina（Guest (多模态算法工程师)）、悠悠（Guest (北大实习生 / 强化学习研发)）、施洁（Host (《商业漫谈》主持人)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P274

合并同场直播前后两段转写文稿并去除重叠部分（含少量术语 ASR 谐音，核验卡中已注明校正）。

- P21 · 01:05 · 鞠少竹（推断） · C1

- P35 · 01:05 · 赵伟（推断） · C2

- P72 · 01:05 · 赵伟（推断） · C4

- P91 · 01:05 · 赵伟（推断） · C5

- P106 · 01:05 · 鞠少竹（推断） · C6

- P57 · 01:05 · 鞠少竹（推断） · C3

- P238 · 53:15 · 赵伟（推断） · C11

# The 'Sushi Test' Even GPT-5 Failed: How Affordance & Tactile Force Memory Tame Robot Grips

草稿 / Draft · `pelican-sushi-test-and-affordance` · `en` · r1

Why is judging 'is the sushi already picked up?' or gently lifting a full bag harder for AI than writing code?

北京人形机器人创新中心揭秘 Pelican-VL：乐高惨败、DPPO 刷错题、可供性力控与 180 万精洗数据 · #2

关联问题单元 / Source questions: `sushi-test-physics-and-trajectory`, `affordance-and-tactile-force-control`

## 列表故事线 / Preview

**Start** In Nvidia's Cosmos test, an arm had already lifted sushi out—yet even GPT-5 missed it was done.

**Obstacle** Grasping soft items is even harder: teleop VLAs have zero force feel and crush everything.

**Conflict** The missing link is physics commonsense and 'Affordance'—knowing how shape dictates grip.

**Turn** Pelican closes the loop: multi-view Affordance, visual force estimation, and tactile memory.

**Development** Better yet, a general VLM brain turns robots into 24/7 self-collectors that teach edge VLAs.

## 详情 / Story

**Start** Only Pelican-VL correctly called 'Done,' preventing a robot from re-grabbing and ruining completed work.

**Obstacle** Human teleoperators grip blindly to the stop, and VLAs overfit trajectories—forgetting the moment an object changes color or shape.

**Conflict** Pinching an empty trash bag vs. cradling a full one, or holding a teapot by its handle, requires grounding 3D Affordance and physical laws.

**Turn** It locates grasp points via multi-view 3D triangulation, predicts force by material, refines grip via live tactile feedback, and stores the lesson in memory.

**Development** Rather than endless human teleoperation per object, autonomous VLM exploration harvests diverse data to make compact edge VLAs genuinely gentle and general.

## Source

《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

商业漫谈 · 施洁 · 鞠少竹（Guest (北京人形机器人创新中心具身大模型研发负责人)）、赵伟（Guest (具身大模型与强化学习研究员)）、Selina（Guest (多模态算法工程师)）、悠悠（Guest (北大实习生 / 强化学习研发)）、施洁（Host (《商业漫谈》主持人)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P274

合并同场直播前后两段转写文稿并去除重叠部分（含少量术语 ASR 谐音，核验卡中已注明校正）。

- P146 · 01:05 · Selina（推断） · C7

- P210 · 01:05 · 悠悠（推断） · C10

- P181 · 01:05 · 赵伟（推断） · C8

- P196 · 01:05 · 悠悠（推断） · C9

# 连 GPT-5 都判错的“夹寿司测试”：可供性与触觉记忆力控如何让机器人不再“暴力捏碎一切”？

草稿 / Draft · `pelican-sushi-test-and-affordance` · `zh` · r1

为什么让机器人判断“任务完成了没有”、温柔抓起一个装满水果的软袋子，比写代码难这么多？

北京人形机器人创新中心揭秘 Pelican-VL：乐高惨败、DPPO 刷错题、可供性力控与 180 万精洗数据 · #2

关联问题单元 / Source questions: `sushi-test-physics-and-trajectory`, `affordance-and-tactile-force-control`

## 列表故事线 / Preview

**起点** 英伟达 Cosmos 评测有道送分题：手已把寿司夹出锅，下一步该干嘛？

**阻力** 比判断完工更难的是抓软物体：遥操 VLA 毫无力感，见啥都捏到底。

**冲突** 本质缺口在物理常识与可供性：不懂杯倒水洒，机器人永远盲人摸象。

**转折** Pelican 闭环解法：多视角可供性定位 + 预估力度 + 触觉修正存记忆。

**发展** 更妙的是，VLM 大脑让机械臂变身“24 小时采数引擎”反哺端侧 VLA。

## 详情 / Story

**起点** 普通人一眼看出任务已经结束，可实测中包括 GPT-5 在内的多款顶级大模型全数判错，唯独 Pelican-VL 准确打出“Done”——若判错，机器人就会把刚夹出的寿司再次抓坏。

**阻力** 人类靠遥操手柄采集 VLA 数据时毫无触觉反馈，往往不管什么东西一律暴力捏死；且 VLA 极易过拟合轨迹，物体换个颜色或形状立刻失忆。

**冲突** 空垃圾袋两指拎、满袋水果要托举、茶壶要握柄不握嘴——1977 年提出的“可供性（Affordance）”加上重力加速度物理常识，正是机器人跨过“暴力工具”门槛的核心。

**转折** 模型先凭开放词汇与多视角三维三角化找准抓取点，再由大脑按材质预估力度，手指触觉发现硬度不对立刻修正并写入 Memory，下次遇见同款物体瞬间精准轻拿。

**发展** 不必再靠人工反复遥操硬怼每一件物品，具备泛化理解的 VLM 大脑可持续自主探索采集高质量交互数据，让端侧小巧实时的 VLA 真正学会有温度地干活。

## Source

《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

商业漫谈 · 施洁 · 鞠少竹（Guest (北京人形机器人创新中心具身大模型研发负责人)）、赵伟（Guest (具身大模型与强化学习研究员)）、Selina（Guest (多模态算法工程师)）、悠悠（Guest (北大实习生 / 强化学习研发)）、施洁（Host (《商业漫谈》主持人)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P274

合并同场直播前后两段转写文稿并去除重叠部分（含少量术语 ASR 谐音，核验卡中已注明校正）。

- P146 · 01:05 · Selina（推断） · C7

- P210 · 01:05 · 悠悠（推断） · C10

- P181 · 01:05 · 赵伟（推断） · C8

- P196 · 01:05 · 悠悠（推断） · C9

# Refusing the 'Elephant' Compute Trap: How 1.8M Curated Samples & Interns Built Pelican-VL

草稿 / Draft · `pelican-elephant-roi-and-interns` · `en` · r1

In an era of billion-dollar compute arms races, how did a lean team with a modest dataset and student interns ship a top open-source embodied brain?

北京人形机器人创新中心揭秘 Pelican-VL：乐高惨败、DPPO 刷错题、可供性力控与 180 万精洗数据 · #3

关联问题单元 / Source questions: `dppo-gaokao-training-and-anti-elephant`, `1-8m-curated-data-and-intern-power`

## 列表故事线 / Preview

**Start** Brute-force GPU stuffing dominates AI—leaving teams losing sleep over daily compute bills.

**Obstacle** Yet trimming data volume raises the stakes: noisy multimodal samples quickly ruin training.

**Conflict** They kept data lean at 1.8M samples—winning via high long-video density and ruthless curation.

**Turn** Leading the core RL code and curation were a Peking University master's intern and three women engineers.

**Development** Sharp recipes over brute appetite—and empowering young talent—win the next wave of AI engineering.

## 详情 / Story

**Start** As Sequoia's AI ROI question escalated from $200B to $600B, brute 'elephant' training became unsustainable for lean labs.

**Obstacle** Raw mixes of video, bounding boxes, and Q&A easily distort distributions unless vetted rigorously.

**Conflict** Long video captures spatiotemporal structure like human stereo vision, refined through combined human and model value-filtering.

**Turn** Competition-trained intern Youyou ('chief laborer' and strongest coder) and female engineers like Selina drove the open-source breakthrough.

**Development** Just as a low-energy human brain outperforms a massive elephant, DPPO efficiency and curated video let lean teams lead the open-source frontier.

## Source

《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

商业漫谈 · 施洁 · 鞠少竹（Guest (北京人形机器人创新中心具身大模型研发负责人)）、赵伟（Guest (具身大模型与强化学习研究员)）、Selina（Guest (多模态算法工程师)）、悠悠（Guest (北大实习生 / 强化学习研发)）、施洁（Host (《商业漫谈》主持人)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P274

合并同场直播前后两段转写文稿并去除重叠部分（含少量术语 ASR 谐音，核验卡中已注明校正）。

- P106 · 01:05 · 鞠少竹（推断） · C6

- P238 · 53:15 · 赵伟（推断） · C11

# 拒绝做“日吃几十公斤的大象”：180 万精洗数据与北大研二实习生如何炼出开源最大具身大脑？

草稿 / Draft · `pelican-elephant-roi-and-interns` · `zh` · r1

在巨头狂砸千亿算力的军备竞赛里，一家研发团队凭什么用偏小的数据量与年轻面孔做出开源第一？

北京人形机器人创新中心揭秘 Pelican-VL：乐高惨败、DPPO 刷错题、可供性力控与 180 万精洗数据 · #3

关联问题单元 / Source questions: `dppo-gaokao-training-and-anti-elephant`, `1-8m-curated-data-and-intern-power`

## 列表故事线 / Preview

**起点** 眼下具身赛道流行“怼数据怼卡”，团队自己盯卡账单都晚上不敢睡。

**阻力** 一旦压缩数据量，杂乱脏数据立刻毁掉模型——百万级清洗极易出错。

**冲突** 团队反其道把总量控在 180 万，死磕两件事：高长视频密度与精洗。

**转折** 揭秘核心代码的，竟是北大研二实习生“最强代码手”与三位女工程师。

**发展** 用精雕配方取代蛮力、让年轻人挑大梁，正是下一代 AI 突围写照。

## 详情 / Story

**起点** 从红杉追问 2,000 亿到 6,000 亿美元算力回报，高昂算力与能源消耗已成每个厂商的沉重枷锁，创业与研究团队根本烧不起大象式蛮力。

**阻力** 刚拿到的视频、图像、边界框与问答数据混杂不堪，若无严苛筛选逻辑，盲目灌进去只会拉偏分布、甚至毁掉基础模型原有能力。

**冲突** 相比静态单图，大量长视频天然蕴含类似人类双眼的时序与空间相对位置；团队结合人眼审核与模型预估正向收益，逐条精洗每一份训练样本。

**转折** 被戏称“首席小工”的浙大数学本科、北大研二实习生悠悠扛起强化学习代码与清洗重担，与 Selina 等女性工程师一同撑起开源具身大脑的半边天。

**发展** 像人脑耗能极少却智商远超大象一样，靠 DPPO 高效配方与精洗长视频，小团队与实习生同样能在具身智能最前沿交出领跑世界的开源作品。

## Source

《商业漫谈》× 北京人形机器人创新中心：开源具身大脑 Pelican-VL、VLM vs VLA 与 DPPO 训练全解密 (商业漫谈 · 施洁)

商业漫谈 · 施洁 · 鞠少竹（Guest (北京人形机器人创新中心具身大模型研发负责人)）、赵伟（Guest (具身大模型与强化学习研究员)）、Selina（Guest (多模态算法工程师)）、悠悠（Guest (北大实习生 / 强化学习研发)）、施洁（Host (《商业漫谈》主持人)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P274

合并同场直播前后两段转写文稿并去除重叠部分（含少量术语 ASR 谐音，核验卡中已注明校正）。

- P106 · 01:05 · 鞠少竹（推断） · C6

- P238 · 53:15 · 赵伟（推断） · C11

---
*Generated with Follow Podcast · https://github.com/thuandylqw1993/follow-podcast (inspired by Follow Builders)*
