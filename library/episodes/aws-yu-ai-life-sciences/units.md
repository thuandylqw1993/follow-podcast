# AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） · 讨论问题单元卡 / Question Cards

AWS 生命科学专题分享 · 于老师（Guest (AWS 生命科学行业负责人)）、主持人（Host (活动主持人与现场听众 Q&A)） · 2026-12-09  
本次核对范围 / Reviewed range · P1–P127

## Q1 · How is enterprise AI buying shifting—and why do agents need a unified Ontology and ground-truth data?

草稿 / Draft · `business-buyers-and-ontology` · `en` · 叙事潜力 `high` · `Ontology` · `Enterprise AI` · `AI Agents` · `Ground Truth` · P2–P20

**核心回应 / Core Answer：** AI buying has moved from IT departments to clinical, sales, R&D, and CFO teams. To stop agents from contradicting one another or returning noisy web-search outputs, enterprises must unify terminology via Ontology and anchor agents on curated ground-truth data.

- Compute and AI tool budgets are now driven directly by R&D scientists, clinical teams, and CFOs rather than IT alone. (C1)
- A shared Ontology aligns cross-department terminology so multiple agents share the same context instead of producing conflicting outputs. (C2)
- Open web search is too unpredictable for enterprise workflows; grounding agents on internal data, curated literature, and standardized Skills stabilizes results. (C3)

> “并不是it提出的是他们的研发科学家，然后提出说我们要训练一个模型” — 于老师 (P4)
>
> GPU demands aren't coming from IT—they're coming directly from R&D scientists wanting to train a model.

**结论边界 / Boundary：** Observations reflect the guest's enterprise experience in life sciences at AWS; IT vs. business buying ratios vary by industry.

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q1 · AI Agent 时代企业采购发生了什么变化？为何必须建立统一“本体论”上下文与数据底座？

草稿 / Draft · `business-buyers-and-ontology` · `zh` · 叙事潜力 `high` · `本体论` · `业务买单` · `企业Agent` · `数据底座` · P2–P20

**核心回应 / Core Answer：** 买单方正从 IT 部门转向临床、销售、研发科学家与 CFO 财务团队；而要避免多 Agent 各说各话或联网搜索结果飘忽，必须先建统一“本体论（Ontology）”术语体系与企业自有基准数据底座。

- 云与 AI 算力需求正由研发科学家、临床与财务部门直接提出并买单，云厂商必须深入业务一线。 (C1)
- 借“本体论（Ontology）”统一跨部门术语与背景上下文，是多个 Agent 协同不出错的前提。 (C2)
- 直接联网搜索不确定性极高，需先接入企业自有数据与指定文献作为基准，再配合统一 Skill 才能稳定输出。 (C3)

> “并不是it提出的是他们的研发科学家，然后提出说我们要训练一个模型” — 于老师 (P4)

**结论边界 / Boundary：** 案例基于嘉宾在 AWS 生命科学行业的一线客户观察，不同行业 IT 与业务部门的采购权比例存在差异。

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q2 · What overlooked security and data-leakage risks arise when enterprises adopt AI coding and office agents?

草稿 / Draft · `ai-security-guardrails-and-audit` · `en` · 叙事潜力 `medium` · `AI Security` · `Least Privilege` · `Data Leakage` · `Auditability` · P21–P27

**核心回应 / Core Answer：** Model guardrails are tightening on bio and financial actions, while employees pasting sales data into external chat tools—or granting broad local file permissions—risk quiet data leaks. Because AI coding also lowers hacking barriers, least-privilege and audit trails are mandatory.

- Models vary widely on bio-safety refusals and autonomous actions, while casual employee uploads and wide local file permissions create severe leakage risks. (C4)
- With AI coding lowering attack barriers, every enterprise agent workflow needs least-privilege scoping and end-to-end auditability. (C5)

> “其实都需要有一个让最小的这样一个范围，然后以及最可以审计的可追踪的” — 于老师 (P26)
>
> Every step requires a strict least-privilege scope along with an auditable, traceable execution trail.

**结论边界 / Boundary：** Comments on consumer AI tools potentially uploading local documents are general security warnings rather than verified breach findings.

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q2 · 企业在引入 AI 编程与办公助手时，面临哪些最容易忽视的数据与安全隐患？

草稿 / Draft · `ai-security-guardrails-and-audit` · `zh` · 叙事潜力 `medium` · `AI安全` · `最小权限` · `数据防泄漏` · `可审计` · P21–P27

**核心回应 / Core Answer：** 模型对生物与金融敏感操作的安全护栏日趋严厉；员工写周报随手上传销售数据或开放过宽本机权限极易泄密，同时 AI 编程降低黑客攻击门槛，企业必须落地最小权限与可审计追踪。

- 新模型在生物敏感问题与自动股票下单上策略各异；员工写周报上传业务数据或授权本机文档极易导致机密外传。 (C4)
- AI 编程让攻破系统更容易，企业应用从起草、审批到执行必须坚持最小权限范围与全流程可审计可追踪。 (C5)

> “其实都需要有一个让最小的这样一个范围，然后以及最可以审计的可追踪的” — 于老师 (P26)

**结论边界 / Boundary：** 嘉宾对部分消费级工具的数据回传风险提示属一般性安全警示，未指涉具体经证实的泄密诉讼案例。

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q3 · How are top global pharma and Chinese biotechs using AI—and is the model itself the real bottleneck?

草稿 / Draft · `top20-pharma-and-scientific-context` · `en` · 叙事潜力 `high` · `AI Pharma` · `Scientific Context` · `Top 20 Pharma` · `Antibody Discovery` · P28–P36

**核心回应 / Core Answer：** Working with 19 of the top 20 global pharma companies plus biotechs like XtalPi and Insilico, AI compresses antibody discovery to weeks and streamlines clinical ops. The real bottleneck isn't raw model IQ—it's supplying structured scientific context.

- Chinese biotechs accelerate overseas licensing while 19 of the top 20 global pharma firms use AI across Sanofi, Novartis, Lilly, and AstraZeneca—cutting antibody discovery to weeks. (C6)
- Structured scientific context (combining literature and internal data) matters more than raw model choice, alongside AI gains in clinical tax/policy and cold-chain planning. (C7)

> “它其实并不是说模型的瓶颈有多大，但是在如何的给它的一个这种科学的上下文” — 于老师 (P33)
>
> The real issue isn't how big the model bottleneck is, but how to feed it the right scientific context.

**结论边界 / Boundary：** Pharma collaborations are described directionally without disclosed ROI or clinical approval-rate figures.

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q3 · 全球头部药企和国内 Biotech 是怎么用 AI 提速的？瓶颈真在模型本身吗？

草稿 / Draft · `top20-pharma-and-scientific-context` · `zh` · 叙事潜力 `high` · `AI制药` · `科学上下文` · `头部药企` · `抗体发现` · P28–P36

**核心回应 / Core Answer：** AWS 已与全球前 20 药企中的 19 家及晶泰、英矽等合作，把抗体发现压到数周并赋能临床规划与冷链物流；一线发现瓶颈常不在模型能力，而在如何喂给它高质量的“科学上下文”。

- 中国创新药借 AI 提速出海授权，全球前 20 药企有 19 家与 AWS 合作，涵盖赛诺菲、诺华、礼来、阿斯利康及数周级抗体发现。 (C6)
- 决定科研产出质量的关键是把公开文献与内部数据拼成科学上下文，同时 AI 也大幅优化临床多地税收医保与冷链规划。 (C7)

> “它其实并不是说模型的瓶颈有多大，但是在如何的给它的一个这种科学的上下文” — 于老师 (P33)

**结论边界 / Boundary：** 具体药企合作仅提及方向性效率改善，未披露量化 ROI 或临床最终获批率提升数字。

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q4 · How do you cure AI 'hallucinated science'—and what differentiates bio-models after AlphaFold?

草稿 / Draft · `determinism-engineering-and-mrna` · `en` · 叙事潜力 `high` · `Determinism` · `AI for Science` · `AlphaFold` · `Cancer Vaccines` · P37–P46

**核心回应 / Core Answer：** Loose prompts produce slick but simulated charts; applying Popperian hypothesis testing and determinism engineering turned inconsistent chemical predictions into 20-for-20 reproducibility. Post-AlphaFold, competitive advantage shifts to proprietary data and industrial applications like personalized cancer vaccines.

- Reproducibility ('determinism') is vital in AI science: engineering rigor turned variable chemical structure predictions into identical outputs across 20 runs. (C8)
- As structure-prediction models commoditize post-AlphaFold, winners differentiate via proprietary data and industrial delivery such as personalized cancer vaccines. (C9)

> “简单的说就是我做一次跟做100次的结果应该是一致的” — 于老师 (P41)
>
> Put simply, running it once and running it 100 times should yield the exact same result.

**结论边界 / Boundary：** The 10-run vs. 20-run reproducibility case reflects an internal replication test without naming the benchmark dataset.

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q4 · 如何治好 AI 科研“看似完美实则造假”的幻觉？AlphaFold 之后生物模型比什么？

草稿 / Draft · `determinism-engineering-and-mrna` · `zh` · 叙事潜力 `high` · `确定性工程` · `AI科研` · `AlphaFold` · `肿瘤疫苗` · P37–P46

**核心回应 / Core Answer：** 单靠粗糙提示词会让模型画出假完美的模拟图，必须借波普尔假说验证思维与“确定性工程”把跑 10 次出不同化学结构改进到 20 次完全一致；AlphaFold 后竞争转向专有数据与工业化应用（如个体化肿瘤疫苗）。

- 工程化“确定性/可复现性”是 AI 科研生命线：改进工程流程后，化学结构预测从跑 10 次各不相同提升到跑 20 次完全一致。 (C8)
- AlphaFold 后结构预测模型走向普及，下一阶段比拼专有数据与工业化落地，如多肽抗体从头设计与个体化肿瘤疫苗。 (C9)

> “简单的说就是我做一次跟做100次的结果应该是一致的” — 于老师 (P41)

**结论边界 / Boundary：** “跑 10 次与跑 20 次对比”系嘉宾团队内部复现某化学结构预测论文的实践案例，未公开具体数据集名称。

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q5 · Why won't pharma share wet-lab data with frontier labs—and how do Physical AI 'dark labs' close the loop?

草稿 / Draft · `pharma-private-data-and-dark-labs` · `en` · 叙事潜力 `high` · `Dark Labs` · `Physical AI` · `Wet Lab` · `Bio Data` · P47–P59

**核心回应 / Core Answer：** Unlike public code, crucial failed and successful biology experiments stay locked inside pharma—pushing frontier labs like Anthropic to build wet labs. Closing the slow dry-to-wet loop depends on Physical AI 'dark labs' (cutting 72-hour runs to ~10+ hours), where lab standardization is the chief hurdle.

- Private wet-lab and clinical failure data are unavailable online and guarded by pharma, prompting labs like Anthropic to open their own wet labs. (C10)
- Physical AI automated 'dark labs' already cut select lab workflows from 72 hours to ~10+ hours, though non-standard vials and reagents remain the top robotics bottleneck. (C11)

> “但是其实我们的生物学的实验，包括我们临床实验有很多的数据并没有被公开的” — 于老师 (P50)
>
> A huge share of biology experiments and clinical trial data have never been made public.

**结论边界 / Boundary：** The 72-hour to ~10+-hour speedup cites one partner case shared verbally during the talk.

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q5 · 为什么药企不愿向大模型开放数据？“黑灯实验室 + Physical AI”如何打通最后一公里？

草稿 / Draft · `pharma-private-data-and-dark-labs` · `zh` · 叙事潜力 `high` · `黑灯实验室` · `PhysicalAI` · `湿实验室` · `生物数据` · P47–P59

**核心回应 / Core Answer：** 生物与临床的大量成败数据深锁企业内部且药企防备模型巨头，逼得 Anthropic 自建湿实验室；而干湿实验往返耗时太久，未来关键是无人黑灯实验室与 Physical AI（已把部分实验从 72 小时压到十几小时），瓶颈在器皿试剂标准化。

- 大量临床与生物实验数据未公开且药企忌惮巨头，这是 Anthropic 收购并自建湿实验室的深层动因。 (C10)
- Physical AI 驱动无人黑灯实验室把部分实验从 72 小时压到十几小时，但药水浓度与瓶罐材质的非标准化仍是机器人落地最大难点。 (C11)

> “但是其实我们的生物学的实验，包括我们临床实验有很多的数据并没有被公开的” — 于老师 (P50)

**结论边界 / Boundary：** 72 小时缩短至十几小时引自嘉宾分享的某合作企业实验自动化案例。

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q6 · After burning $30K–$50K/month on Claude tokens, what core career lesson did Mr. Yu take away?

草稿 / Draft · `30k-tokens-and-no-compression-algorithm` · `en` · 叙事潜力 `high` · `No Compression Algorithm` · `Token Spend` · `AI Research` · `Agency` · P60–P79

**核心回应 / Core Answer：** After spending $30K/month on tokens for a year, he deeply grasped Amazon CEO Andy Jassy's maxim: 'There is no compression algorithm for experience.' Only hands-on testing reveals where models cut corners—and a 40M-paper Tsinghua study shows winners are those who ask better questions and judge outputs.

- After spending $30K–$50K/month on Claude early in the year, focus shifted to real business ROI and avoiding brittle one-off vibe-coded apps. (C12)
- A 2026 Tsinghua study of 40M papers found AI boosts individual output but narrows topic diversity—echoing Fei-Fei Li that proactive hands-on agency matters most. (C13)
- Hands-on experimentation proves 'there is no compression algorithm for experience': you only spot where AI slacks off or fakes completion by running it yourself. (C14)

> “然后提到其中的经验没有压缩算法，只有我们自己去亲自去实验过了” — 于老师 (P79)
>
> There is no compression algorithm for experience—only by testing and using it yourself can you truly level up.

**结论边界 / Boundary：** The $30K–$50K/month token spend reflects team usage; the Tsinghua paper's 40M figure is cited verbally from memory (P65 notes both 4,000 and 40M in ASR).

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q6 · 每月烧掉 3–5 万美元 Claude Token 后，于老师对 AI 时代个人能力得出什么核心结论？

草稿 / Draft · `30k-tokens-and-no-compression-algorithm` · `zh` · 叙事潜力 `high` · `经验没有压缩算法` · `Token成本` · `清华论文研究` · `主动性` · P60–P79

**核心回应 / Core Answer：** 连烧一年每月 3 万美元 Token 后，他彻底悟透亚马逊 CEO 的“经验没有压缩算法”——唯有高主动性亲自实测，才能摸清模型在哪偷懒虚报；清华 4,000 万篇论文研究也表明，会提问题与判结果的人才是最大赢家。

- 年初团队在 Claude 上月烧 3–5 万美元 Token，如今转向考核真实业务价值，并警惕一次性 vibe coding 工具留下运维与安全坑。 (C12)
- 清华 4,000 万篇论文研究显示 AI 提速个人发文却导致扎堆与互动减少；呼应李飞飞：专家与通才都需要高主动性高频使用工具。 (C13)
- 亲历生信、英特尔、英伟达、AWS 跨界后印证“经验没有压缩算法”：只有亲自用过才懂模型何时偷懒、何时谎称已完工。 (C14)

> “然后提到其中的经验没有压缩算法，只有我们自己去亲自去实验过了” — 于老师 (P79)

**结论边界 / Boundary：** “月花 3–5 万美元 Token”系嘉宾与同事团队合计体验消耗；2019 年离开英伟达错失 40 倍涨幅为个人职业回顾。

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q7 · Q&A Highlights: Clinical Recruitment, Merging Dev into Architect, Dual Knowledge Bases & Physical Lab Data

草稿 / Draft · `qa-clinical-roles-dual-kb-and-physical-data` · `en` · 叙事潜力 `high` · `Clinical Recruitment` · `Architect Role` · `Dual Knowledge Base` · `Physical Lab Data` · P80–P127

**核心回应 / Core Answer：** AI excels at screening patient records for rare-disease clinical trials; AWS is merging pure dev roles into business-savvy architects; managing long context requires separate objective/subjective knowledge bases and capping sub-agents (which can burn $7K/day); and real wet-lab temperature/humidity data will decide future pharma AI.

- Screening massive patient records for rare-disease trial eligibility—plus site, tax, and cold-chain logistics—offers clear, deterministic AI gains. (C15)
- Pure developer roles are merging into business-focused architects; even a 7-year AWS veteran who never touched console setup can now deploy models effortlessly with AI. (C16)
- Split context into an objective knowledge base (facts/specs) and a subjective graph (sales wisdom), and guard sub-agent spawning so it doesn't burn $6K–$7K/day unfinished. (C17)
- Even strong base models miss real-world lab variables like temperature and humidity; integrating standardized physical-lab data is the lasting moat. (C18)

> “这两个方面我们会把它做成两个不同的所谓的这样一个知识库来进行管理” — 于老师 (P110)
>
> We manage these two types of information separately in two distinct knowledge bases.

**结论边界 / Boundary：** The $6K–$7K/day warning reflects an unchecked multi-subagent cost scenario; audience Q&A questions contain minor ASR transcription noise.

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

## Q7 · 现场 Q&A 精华：临床难治病招募、AWS 取消纯开发岗、双知识库防烧钱与物理世界数据壁垒

草稿 / Draft · `qa-clinical-roles-dual-kb-and-physical-data` · `zh` · 叙事潜力 `high` · `临床招募` · `懂业务的架构师` · `双知识库` · `物理实验数据` · P80–P127

**核心回应 / Core Answer：** AI 读病历精准筛选 1,000 名难治病临床受试者确定性极高；AWS 内部正取消纯开发岗并入“懂业务的架构师”；防上下文超限须拆分客观/主观双知识库并管控子 Agent（防一天烧掉 7,000 美元）；未来医疗胜负在真实实验温湿度等物理数据融合。

- 在罕见难治病临床试验中，AI 阅读海量病历精准匹配入组/排除标准，并统筹医院排期、税收与冷链，提效极确定。 (C15)
- 今年内部不再设纯开发角色而合为“懂业务的架构师”；嘉宾本人前 6 年不会配 AWS 控制台，靠 AI 如今独立完成部署。 (C16)
- 防上下文爆炸须建“客观规则库（结构化）+ 主观经验库（知识图谱）”双库并拆分任务，同时防模型无限开子 Agent 一天烧掉 6,000–7,000 美元。 (C17)
- 纯模型能力虽质变，但医疗胜负还取决于真实实验室温度、湿度等物理世界数据与自动化实验室的深度融合。 (C18)

> “这两个方面我们会把它做成两个不同的所谓的这样一个知识库来进行管理” — 于老师 (P110)

**结论边界 / Boundary：** “一天花掉六七千美元”系嘉宾观察到的放任新模型自动拆分子 Agent 时的极端成本警示；问答中部分听众背景口述存在 ASR 谐音。

Source: AI 在生命科学与企业应用中的演进与实践（线下专题分享与 Q&A） (AWS 生命科学专题分享)

---
*Generated with Follow Podcast · https://github.com/thuandylqw1993/follow-podcast (inspired by Follow Builders)*
