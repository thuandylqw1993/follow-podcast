# AI Can See But Forgets Like a Goldfish: Why Memories.ai's LVMM Could Be the Next ImageNet

草稿 / Draft · `salad-lvmm-visual-memory-gap` · `en` · r1

If frontier models can already chat about images, why do smart glasses and robots still stumble in real spaces?

《沙拉看世界》Ep06：从像素到世界——Physical AI、空间智能、LVMM 视觉记忆与人类思考主权 · #1

关联问题单元 / Source questions: `world-models-vlm-vs-vla`, `lvmm-memories-ai-visual-memory`

## 列表故事线 / Preview

**Start** Two ex-Meta Ray-Ban AI engineers spotted a fatal blind spot: AI sees, but never remembers.

**Obstacle** Finite context windows and static RAG snapshots fail in real-world industrial latency and cost.

**Conflict** Without continuous visual memory, robots treat apples as numbers and cannot plan across time.

**Turn** Memories.ai's LVMM 2.0 builds episodic memory on-device with Qualcomm and links into Nvidia.

**Development** Its real moat is a real-world data flywheel—potentially Physical AI's next ImageNet moment.

## 详情 / Story

**Start** While building vision for Meta's Ray-Ban smart glasses, Shawn Shen and Ben Zhou saw every frame vanish five minutes later—leaving isolated snapshots with zero continuity.

**Obstacle** GPT-4o forgets after a clip, Gemini's long context is too slow and pricey for edge ops, and vector RAG only fetches static snapshots—while scarce 3D data forces robotics into 'VLM + action head.'

**Conflict** Just as a human losing memory every five minutes couldn't navigate an unfamiliar building, embodied agents need visual memory bridging perception and spatial planning.

**Turn** Instead of storing raw frames, LVMM 2.0 compresses video into sub-second semantic anchors—running locally via Qualcomm for privacy/speed and integrating with Nvidia Cosmos-Reason 2 and Metropolis.

**Development** Echoing Fei-Fei Li's bet on data over algorithms, every AR glass and robot running LVMM harvests irreplaceable real-world visual memory data no lab can replicate.

## Source

《沙拉看世界》Ep06：AI 能像我们一样看见和理解这个世界吗？Physical AI、空间智能与 LVMM 视觉记忆 (沙拉看世界 Salad)

沙拉看世界 Salad · Andy（Host (《沙拉看世界》主播)）、Sunyi（Host (《沙拉看世界》主播)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P135

按实有段落定位 / transcript paragraphs only

- P30 · Andy（推断） · C5

- P44 · Sunyi（推断） · C4

- P74 · Sunyi（推断） · C7

- P56 · Andy（推断） · C6

- P35 · Andy（推断） · C3

# AI 能看却“像金鱼看完就忘”：Memories.ai 的 LVMM 视觉记忆为何可能是下一个 ImageNet 时刻？

草稿 / Draft · `salad-lvmm-visual-memory-gap` · `zh` · r1

为什么通用大模型已经能看图聊天，可穿戴眼镜和机器人却依然在真实世界寸步难行？

《沙拉看世界》Ep06：从像素到世界——Physical AI、空间智能、LVMM 视觉记忆与人类思考主权 · #1

关联问题单元 / Source questions: `world-models-vlm-vs-vla`, `lvmm-memories-ai-visual-memory`

## 列表故事线 / Preview

**起点** 前 Meta 智能眼镜视觉工程师撞见盲区：AI 能看却不记得。

**阻力** 长上下文和 RAG 只是静态快照，工业成本和延迟全扛不住。

**冲突** 没有连续视觉记忆，机器人永远无法理解时间线和做全局规划。

**转折** LVMM 2.0 建起“情节记忆”，联手高通跑端侧并接入英伟达闭环。

**发展** 真正护城河是真实设备数据飞轮，堪称物理 AI 的下个 ImageNet。

## 详情 / Story

**起点** Shawn Shen 与 Ben Zhou 在 Meta 打造 Ray-Ban 智能眼镜视觉系统时发现，戴着眼镜出门看见猫、朋友和路牌，五分钟后对 AI 来说全消失了——每一帧都是孤立快照，没有连续性与上下文。

**阻力** GPT-4o 看完视频就忘，Gemini 长上下文在工业部署里太贵太慢，而“RAG + 向量检索”本质是静态快照检索，根本不是连续经历；与此同时，纯 VLA 也因缺乏三维动作数据只能退回“先做好 VLM 再加 Action Head”。

**冲突** 就像人每隔 5 分钟清空记忆就无法在陌生空间导航一样，没有记忆层的视觉 AI 只是把苹果和水杯当成一串数字，根本记不住“之前看到了什么、东西放在哪”。

**转折** LVMM 2.0 不靠死存视频帧，而是编码压缩成语义锚点实现亚秒级自然语言回溯；2025 年底更联手高通跑在设备端解决隐私与延迟，同时接入英伟达 Cosmos-Reason 2 与 Metropolis 闭环感知、记忆、推理与行动。

**发展** 正如李飞飞当年在人人拼算法时押注 ImageNet 数据，当越来越多 AR 眼镜和机器人跑着 LVMM 在真实世界积累连续视觉记忆，这套实验室造不出来的数据飞轮，正成为大厂雷达盲区里的基础设施。

## Source

《沙拉看世界》Ep06：AI 能像我们一样看见和理解这个世界吗？Physical AI、空间智能与 LVMM 视觉记忆 (沙拉看世界 Salad)

沙拉看世界 Salad · Andy（Host (《沙拉看世界》主播)）、Sunyi（Host (《沙拉看世界》主播)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P135

按实有段落定位 / transcript paragraphs only

- P30 · Andy（推断） · C5

- P44 · Sunyi（推断） · C4

- P74 · Sunyi（推断） · C7

- P56 · Andy（推断） · C6

- P35 · Andy（推断） · C3

# Out of Text Data: Why Nvidia & AMD Bet Big on Physical AI—and 4 Real Business Paths

草稿 / Draft · `salad-nvidia-amd-physical-ai-bet` · `en` · r1

Why did Nvidia, AMD, and Siemens all converge on Physical AI at CES 2026—and where can startups actually make money?

《沙拉看世界》Ep06：从像素到世界——Physical AI、空间智能、LVMM 视觉记忆与人类思考主权 · #2

关联问题单元 / Source questions: `ces-2026-physical-ai-vs-embodied`, `nvidia-amd-all-in-physical-ai`, `four-business-paths-and-china-window`, `bitter-lesson-and-waymo-20-years`

## 列表故事线 / Preview

**Start** At CES 2026, Jensen Huang called future factories 'giant robots' as Lisa Su eyed 10,000x compute.

**Obstacle** Internet text is nearly exhausted, whereas physical interaction data is infinite and unlocks trillions.

**Conflict** Yet robots aren't chatbots: lacking 3D action data, even 2D Waymo took 20 years.

**Turn** While chip giants hedge stacks, startups win via four specialized, practical business models.

**Development** In this 'iPhone 1' window, China's fast robotics hardware boom urgently needs vision and memory.

## 详情 / Story

**Start** Nvidia's Siemens push, AMD's Yottaflop ambition, and Fei-Fei Li's spatial-intelligence thesis all aim to move AI from writing text to doing physical work.

**Obstacle** Text-era GPU demand faces limits; sensors, robot trajectories, and high-risk heavy industries (oil, mining, power) unlock a multi-trillion labor-replacement market.

**Conflict** Under the Bitter Lesson, missing 3D action data and physical safety constraints make robotics far closer to Waymo's 20-year grind than to pure software LLMs.

**Turn** Nvidia locks the full stack and hedges in World Labs while AMD bets on MI300X; startups win in 3D tools (10x game savings), ARM-like wearable layers, upgrading $60B cameras, and sim training data.

**Development** With Unitree, Agibot, and Galbot scaling hardware rapidly inside dense manufacturing and local moats, partners solving visual perception and memory hold a prime strategic opening.

## Source

《沙拉看世界》Ep06：AI 能像我们一样看见和理解这个世界吗？Physical AI、空间智能与 LVMM 视觉记忆 (沙拉看世界 Salad)

沙拉看世界 Salad · Andy（Host (《沙拉看世界》主播)）、Sunyi（Host (《沙拉看世界》主播)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P135

按实有段落定位 / transcript paragraphs only

- P6 · Andy（推断） · C1

- P18 · Andy（推断） · C2

- P83 · Andy（推断） · C8

- P115 · Sunyi（推断） · C11

- P116 · Sunyi（推断） · C12

- P93 · Andy（推断） · C9

- P108 · Andy（推断） · C10

# 文本数据快被吃光了：为什么英伟达和 AMD 同时“梭哈”Physical AI 与四条变现路径？

草稿 / Draft · `salad-nvidia-amd-physical-ai-bet` · `zh` · r1

为什么连芯片双雄和西门子都在 2026 CES 紧张起来？普通创业者在 Physical AI 里最务实的切口在哪？

《沙拉看世界》Ep06：从像素到世界——Physical AI、空间智能、LVMM 视觉记忆与人类思考主权 · #2

关联问题单元 / Source questions: `ces-2026-physical-ai-vs-embodied`, `nvidia-amd-all-in-physical-ai`, `four-business-paths-and-china-window`, `bitter-lesson-and-waymo-20-years`

## 列表故事线 / Preview

**起点** 2026 CES 上黄仁勋喊出“未来工厂是巨大机器人”，苏姿丰誓言把算力拉升一万倍。

**阻力** 背后是残酷现实：互联网文本快被大模型吃光，物理世界的交互数据却取之不尽。

**冲突** 但机器人绝非大模型翻版：缺三维动作数据，连二维自动驾驶 Waymo 都苦熬了 20 年。

**转折** 巨头各有算盘，创业者则有四条已验证或正落地的“专业化”路径。

**发展** 眼下正值“iPhone 1”窗口期，中国密集制造业与硬件潮反成硅谷难触达的独特战场。

## 详情 / Story

**起点** 从英伟达深度整合西门子、AMD 喊出 Yottaflop 时代，到李飞飞断言空间智能是下一前沿，科技与重工业巨头正齐齐转向把 AI 从“写诗文青”变成“下地壮劳力”。

**阻力** 文本时代的算力红利眼看触顶，唯有传感器读数、机械臂轨迹与三维环境能提供无限训练素材，并切入石油炼化、矿井、高压电等数万亿美元蓝领与高危替代市场。

**冲突** 对照《苦涩的教训》，机器人像“方钉塞圆孔”一样缺三维动作数据，且涉及物理本体与安全，比在二维平面避障的 Waymo 难上数倍，注定是漫长硬仗。

**转折** 英伟达借 Cosmos/Isaac Sim/Jetson 通吃全链还顺手投 World Labs 买期权，AMD 投 World Labs 用 MI300X 突围；创业团队则聚焦千亿 3D 工具（游戏降本 10 倍）、可穿戴 ARM 嵌入层、激活 600 亿存量监控与仿真数据卖水。

**发展** 随着 World Labs API 发布，宇树、智元、银河通用等国内硬件厂商飞速迭代却普遍缺视觉感知与记忆层，谁先补齐这块拼图并扎根本土场景，谁就能抢占 Physical AI 中国先机。

## Source

《沙拉看世界》Ep06：AI 能像我们一样看见和理解这个世界吗？Physical AI、空间智能与 LVMM 视觉记忆 (沙拉看世界 Salad)

沙拉看世界 Salad · Andy（Host (《沙拉看世界》主播)）、Sunyi（Host (《沙拉看世界》主播)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P135

按实有段落定位 / transcript paragraphs only

- P6 · Andy（推断） · C1

- P18 · Andy（推断） · C2

- P83 · Andy（推断） · C8

- P115 · Sunyi（推断） · C11

- P116 · Sunyi（推断） · C12

- P93 · Andy（推断） · C9

- P108 · Andy（推断） · C10

# When AI Has a Worldview & Memory: Why Chasing Efficiency Hurts Deep Thought & Creativity

草稿 / Draft · `salad-thought-partner-vs-efficiency` · `en` · r1

As hyper-efficient AI tools accelerate work to breathless speeds, how do humans protect judgment, emotional depth, and true originality?

《沙拉看世界》Ep06：从像素到世界——Physical AI、空间智能、LVMM 视觉记忆与人类思考主权 · #3

关联问题单元 / Source questions: `bitter-lesson-and-waymo-20-years`, `thought-partner-and-efficiency-enemy`

## 列表故事线 / Preview

**Start** After tracing AI from pixels to embodied robots, the hosts ask: what remains uniquely human?

**Obstacle** Outsourcing judgment to hyper-efficient tools risks letting AI dictate our pace of life.

**Conflict** Relentless efficiency threatens deep reflection, emotional healing, and true originality.

**Turn** Keep the skill to draft solo so AI stays a 'thought partner,' never a 'commander.'

**Development** Protecting slow thought, felt emotion, and unpredictability is humanity's lasting edge.

## 详情 / Story

**Start** Physical AI is like an early steam engine just starting to spin—yet studying robotics only deepens awe for our 20-watt human brain.

**Obstacle** When AI drafts books in minutes and soothes every feeling instantly, over-reliance quietly turns users from drivers into passengers.

**Conflict** Therapists warn instant AI soothing short-circuits necessary emotional immersion, while AI's reliance on past data clashes with true creativity—which requires unpredictable leaps.

**Turn** Think before prompting and maintain the craft to produce a decent version yourself—acting like a professor grading papers to filter AI's output with real conviction.

**Development** AI replicates past patterns in seconds, but spending years writing something wholly unexpected remains the irreplaceable human spark.

## Source

《沙拉看世界》Ep06：AI 能像我们一样看见和理解这个世界吗？Physical AI、空间智能与 LVMM 视觉记忆 (沙拉看世界 Salad)

沙拉看世界 Salad · Andy（Host (《沙拉看世界》主播)）、Sunyi（Host (《沙拉看世界》主播)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P135

按实有段落定位 / transcript paragraphs only

- P116 · Sunyi（推断） · C12

- P126 · Sunyi（推断） · C13

- P127 · Sunyi（推断） · C14

# 当 AI 拥有世界观与超强记忆：为什么“效率越高”反而是深度思考与创新的敌人？

草稿 / Draft · `salad-thought-partner-vs-efficiency` · `zh` · r1

在连 OpenClaw 都让人感到生活节奏失控的效率狂潮里，人该如何守住思考主权与真正创造力？

《沙拉看世界》Ep06：从像素到世界——Physical AI、空间智能、LVMM 视觉记忆与人类思考主权 · #3

关联问题单元 / Source questions: `bitter-lesson-and-waymo-20-years`, `thought-partner-and-efficiency-enemy`

## 列表故事线 / Preview

**起点** 聊完从像素到机器人，节目最后追问：AI 都有记忆了，人还剩什么？

**阻力** 把思考全盘外包给高效工具，反而会让人失去生活和工作节奏掌控。

**冲突** 更隐蔽的危机是：极致效率正在杀伤深度思考、情绪沉浸与真正创新。

**转折** 保住独立打草稿的能力，让 AI 做思考伙伴而非指挥官。

**发展** 守住慢思考、真实情绪与“不可预测性”，才是人类不可替代的锋芒。

## 详情 / Story

**起点** Physical AI 如同 19 世纪刚开始转动的蒸汽机，从看图、记事到走进现实，AI 越来越全能；但越研究机器人，连李飞飞都越敬畏功耗仅 20 瓦却无比精妙的人脑。

**阻力** AI 几分钟就能写完一本书、秒回所有情绪倾诉，让人忍不住事事交给它拍板；但过度依赖后，人反而容易失去对工作与生活节奏的掌控，沦为被 AI 操纵的执行者。

**冲突** 第一，效率有时是深度思考的敌人；第二，心理咨询师反对 AI 随时秒回安抚，因为情绪需要沉浸感受而非被瞬间消解；第三，AI 只能从过往数据点外推，而真正创新需要打破惯例的“不可预测性”。

**转折** 在向 AI 提问前先自己思考，确保哪怕慢一点你也能独立做出一个及格版本——只有这样，你才能像批阅论文的老师一样辨别方向、筛选真伪，让 AI 做思考伙伴而非指挥官。

**发展** AI 可以几分钟复刻过往套路，但作家花数年甚至一生去写“屋里的花、远方的海、天空之外的世界”的那份不可预测，恰恰是机器永远算不出来的人类独特性。

## Source

《沙拉看世界》Ep06：AI 能像我们一样看见和理解这个世界吗？Physical AI、空间智能与 LVMM 视觉记忆 (沙拉看世界 Salad)

沙拉看世界 Salad · Andy（Host (《沙拉看世界》主播)）、Sunyi（Host (《沙拉看世界》主播)） · 2026-12-10

本次核对范围 / Reviewed range · P1–P135

按实有段落定位 / transcript paragraphs only

- P116 · Sunyi（推断） · C12

- P126 · Sunyi（推断） · C13

- P127 · Sunyi（推断） · C14

---
*Generated with Follow Podcast · https://github.com/thuandylqw1993/follow-podcast (inspired by Follow Builders)*
