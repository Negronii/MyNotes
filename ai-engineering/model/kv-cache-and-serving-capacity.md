# KV 缓存怎样决定一台服务能接多少请求？

参数训练好之后，每次调用的代价落在推理上。[逐词元计算一章](next-token-computation.md)以标准因果全注意力为例。生成时，每层独立缓存各位置的 key (键，K) 和 value (值，V)，新位置的 query (查询，Q) 每步都读本层的历史。下文的预填充和增量解码示例沿用这个基线。本章把它放到一台 GPU 服务上，计算每条请求占多少显存、缓存池能同时放下几条请求，再分析显存够了为什么回答还是慢。

本章用一个假设的服务配置贯穿始终。模型有 32 层，每层存 8 个 K/V 头，头宽 128，缓存用 BF16（每个数 2 字节）。每条请求最多缓存 8,192 个词元。一张 GPU 放下权重和工作区后，还剩 24 GiB 可分给 KV 缓存池。高峰时有 32 条请求同时到达。这些数字是教学选择。

## 一条请求为什么先慢一次，再慢很多次？

一条请求进入服务后，先被分词，排队等调度器把它安排到 GPU 上。没有可复用缓存的请求接着做 prefill (预填充)：所有提示词元一起逐层计算，每层把每个位置的 K/V 存进 KV cache (键值缓存)，最后一个位置的输出给出第一个输出词元的概率分布。

之后进入 decode (增量解码)。每一步只把上一步选出的词元作为一个新位置送入模型：算出它的 query、key、value，把新 K/V 追加进各层缓存，再让新 query 读全部历史 K/V。因果掩码保证旧位置从不读取后来的位置，所以旧位置的 K/V 算一次就能一直沿用。

两个阶段的瓶颈不同。原因在于每读一次权重能做多少计算：

- **Prefill** 一次送入 `T` 个位置。每个权重矩阵从显存读出一次，要和 `T` 行输入相乘；注意力还要算 `T` 个 query 与因果掩码允许的 key 之间的所有分数。计算量大，读写相对少，通常受算力限制。
- **Decode** 每条序列每步只有 1 个新位置。各层权重仍要整份读一遍，却只乘 `B` 行（`B` 是同一步里批处理的序列数）。`B` 小时，GPU 大部分时间在等数据从显存搬过来，这就是受显存带宽限制。把更多序列放进同一批，读一次权重就能服务更多行；但每条序列的历史 K/V 各不相同，不能共享读取，长上下文和大批量下读 KV 本身又成为主要流量。

| 阶段 | 一条请求的注意力形状 | 主要成本 |
| --- | --- | --- |
| Prefill `T` 个提示词元 | 每个 query 头并行处理 `T` 个 query，与因果掩码允许的 key 算分数 | 投影和 FFN 的大矩阵乘法；配对数随 `T²` 增长 |
| 带缓存的一步 decode | 每个 query 头只有 1 个新 query，与 `C` 个已缓存 key 和当前位置 key 共 `C+1` 个 key 算分数 | 读全部权重和本序列的历史 K/V；`C` 越长读得越多 |

`C` 是这一步之前已缓存的词元数。KV 缓存省掉的是旧位置的重复前向；对普通 dense attention (稠密注意力)，新 query 仍要读全部历史，所以每步 decode 的读取量随历史长度线性增长。实际瓶颈还取决于模型、并发、长度、精度和硬件，要测。

用户看到的两个时延分别对应这两个阶段：TTFT (time to first token，首词元时延)主要由排队和 prefill 决定；ITL (inter-token latency，词元间隔)由每步 decode 决定。下图用 7 个提示词元的请求把这两段排在一条时间线上：

![一条请求的时间线：排队和 prefill 之后 y₁ 返回，TTFT 结束；之后每步 decode 把上一步的输出作为新位置写入缓存并给出下一个词元，相邻输出之间是 ITL](resources/kv-serving-request-timeline.svg)

Prefill 从位置 7 的 logits 选出 `y₁`，它可以立即返回，但缓存仍只到位置 7；下一次 decode 才把 `y₁` 当作位置 8 的输入，写入它的 K/V 并给出 `y₂` 的分布。所以已生成的词元数总比已缓存的输出位置多 1。

## 一条请求的 KV 占多少显存？

[逐词元计算一章](next-token-computation.md)的玩具模型有 2 个头、每头 4 维，缓存 3 个位置时每层存 `2×3×2×4=48` 个数：K 和 V 两份 × 3 个位置 × 2 个头 × 每头 4 维。把这个乘积推广到真实模型，再乘层数和每个数的字节数，就是一条序列的 KV 载荷。假设每层都缓存同样形状的 K/V、所有元素字节数相同：

$$
\text{bytes}=2\cdot L\cdot T\cdot H_{kv}\cdot d_h\cdot b
$$

| 记号 | 含义 | 本章取值 |
| --- | --- | --- |
| `2` | K 和 V 各一份 | 2 |
| `L` | 层数 | 32 |
| `T` | 缓存的词元数 | 8,192 |
| `H_kv` | 实际存储的 K/V 头数 | 8 |
| `d_h` | 每头宽度 | 128 |
| `b` | 每个元素的字节数 | 2（BF16） |

逐步代入：

- 每词元每层：`2×8×128×2 = 4,096 bytes = 4 KiB`。
- 每词元 32 层：`4 KiB×32 = 128 KiB`（131,072 bytes）。
- 一条 8,192 词元的序列：`128 KiB×8,192 = 1 GiB`。
- 32 条同长度、没有共享前缀的序列：`32 GiB`。

![一位置 K 和 V 各含 8 个头、每头 128 维；32 层、8192 个位置形成每请求 1 GiB KV 载荷，32 个无共享请求形成 32 GiB。](resources/llm-serving-kv-payload.svg)

32 条全长请求的 BF16 载荷超过了 24 GiB 的缓存池。[Grouped-query attention (分组查询注意力，GQA)](next-token-computation.md#多个%20Q%20头共享%20K/V%20时省下什么？) 在模型结构上减少 `H_kv`。也可以量化 KV，把每个数的字节数 `b` 从 2 降到 1。这会把每条请求的数据载荷从 1 GiB 降到 0.5 GiB，32 条合计 16 GiB。实际用量还要加量化的缩放参数，速度和任务质量也要单独验证。BF16 已满足容量目标时，可以省去量化。

直接乘 `L` 的前提是每层各存一份全长、同形状的逐头 K/V。滑动窗口层只保留最近若干位置。DeepSeek 的 MLA 把每个位置压成一条低维 latent，V4 预览版还按层混用压缩和窗口。Kimi Delta Attention 用一张固定大小的矩阵代替随长度增长的缓存。这些结构要按各份状态的实际形状核算，见 [DeepSeek 怎样压缩长上下文的注意力状态](deepseek-compressed-attention.md) 和 [Kimi Delta Attention 怎样用一张固定矩阵读写历史](kimi-delta-attention-state.md)。

### 数有几份独立存储的 K/V

GQA 共享的是单层内的 K/V 头，32 层仍各存一份历史。Cross-Layer Attention (跨层注意力，CLA) 让相邻层成组，由第一层生成 K/V。组内各层仍分别生成 Q、执行注意力，但后续层只能读组内同一份 K/V。各份缓存的形状、长度、精度相同时，用实际存储的组数代替公式里的 `L`。

> [!example] 32 层，两层一组
> 沿用 8,192 个位置、8 个 K/V 头、头宽 128 和 BF16。一份缓存每位置占 4 KiB，整段占 32 MiB。逐层独立存 32 份，共 **1 GiB**。若按 CLA2 每两层只存一份，则有 16 份，共 **0.5 GiB**。即使只存一份，两层各自执行注意力时仍可能分别从显存读取。

[DeepCrossAttention (DCA) 的三路残差读出](architecture-variants.md#残差连接怎样为%20Q、K、V%20选取早期特征？)改变各层生成 K/V 用的输入，在全量注意力下仍按层独立存储。

![DCA 相邻两层各存 K/V，CLA2 两层共读一份。相同 K/V 形状、精度与长度下，32 层的载荷分别是 1 GiB 和 0.5 GiB。](resources/kv-cache-layer-sharing.svg)

CLA 论文的调参对照中，头宽同为 128 的 multi-query attention (多查询注意力，MQA) 模型改成两层一组后，载荷减半。验证困惑度越低越好，约 1B 参数时从 12.39 升到 12.43，约 3B 时从 9.52 降到 9.34。上面 GQA 算例只推算了载荷。若已有模型的缓存放得下，可以保留逐层独立的 K/V。

两层一组仍会为长输入保存多份历史，还得把各位置逐层算到下一组的 K/V 生产层。You Only Cache Once（YOCO）从前半段（self-decoder）的输出生成一份全局 K/V，供后半段（cross-decoder）的所有层读取。提示预填充时，后半段可以只为最后一个位置做预测计算。前半段自己的滑动窗口或递归状态仍要另算，模型也必须按这条路径构建和训练。

[DeepSeek-V4 预览版的压缩稀疏注意力（CSA）](deepseek-compressed-attention.md#每一层读什么？) 压缩后仍由各层独立保存摘要和索引，并各自筛选候选。DeepSeek-V4.1-Flash 的 Compressed Sparse Attention 2 (第二版压缩稀疏注意力，CSA2) 让组内多层共享全局主 KV 和索引用的 key。共享层可用自己的查询重选候选，也可沿用上游的选择来省一次筛选。每层仍算自己的 Q 和窗口 KV。报告给出的 **890 字节/词元**约为等长输入下 V4-Flash 全局 KV 载荷的四分之一，只计常驻显存的全局状态。这个数字包含跨层共享、压缩和 FP4 (4 位浮点) 等多项改动。

若同一层还会运行多轮，要看每轮留下哪些历史条目，见[循环层组的 KV 布局](recurrent-depth-transformers.md#每轮产生哪些%20KV，要留到什么时候？)。

## 24 GiB 的缓存池能同时放下几条请求？

回到逐层独立缓存的配置。每条全长序列要 1 GiB，所以 24 GiB 的池最多同时容纳 `floor(24/1) = 24` 条全长序列。高峰时的 32 条请求不能同时增长到 8,192 个位置。

24 是上限，实际只会更少。公式算的是 KV 数据载荷，它只是下界：

- 分页存储时，每条序列最后一个块通常没填满（见下文 [PagedAttention](#FlashAttention%20和%20PagedAttention%20各管什么？)）。
- 块表、量化缩放参数、对齐填充都占空间。
- 张量并行会把 K/V 头分到多卡，也可能在某些卡上复制；单卡预算要按实际分片核对。
- 调度器还要留余量，否则正在增长的序列中途会因为没有新块而被抢占，被抢占的序列要么换出到 CPU，要么之后重算。

反过来，请求并不都同时处在全长。调度器按当前长度接纳序列，能多放一些，代价是后来缓存不够时要抢占。所以真正的容量是在真实长度分布和到达速率下，满足时延目标的同时在跑的请求数。显存放得下只是必要条件：即使池子够 32 条，大批量 decode 也可能让 ITL 或 p95 时延超标。

## 权重本身放不下时怎么办？

单卡部署直接在同一块设备上放权重、缓存和工作区，无需卡间传输。如果权重本身就超出可用显存，请求还没开始便无法加载模型。此时应先缩小权重，或让多张卡一起容纳它：

- **权重量化**：用更低精度存权重。先确认量化后的质量仍过任务门槛，再看目标硬件上是否真有高效内核。
- **tensor parallelism (张量并行)**：把同一层的矩阵或注意力头分给多张卡，每层都要在卡间交换或汇总结果，依赖互连带宽。
- **pipeline parallelism (流水线并行)**：把不同的层放到不同卡上，阶段之间传激活；流水线没填满时会有空转。

模型装下后，再按每张卡上剩下的权重、KV 和临时缓冲预算接纳序列，并检查 K/V 头在卡间怎样分布。

## FlashAttention 和 PagedAttention 各管什么？

这两个名字常被一起提起，管的却是不同时间尺度的显存。

直接实现会把完整的注意力分数矩阵写进 HBM (high-bandwidth memory，高带宽显存)，再读回来做 softmax。以 8,192 个词元为例，若按 BF16 分配完整方阵，即使只算一个头也要 128 MiB。**FlashAttention 管这一次注意力运算的临时数据。** 它把 Q/K/V 分块搬进片上存储，在线合并各块的 softmax 统计量，省去完整分数矩阵的显存读写。它仍然计算所有有效的 query-key 对，分块实现还得协调块大小与片上空间，舍入结果可能与直接实现略有差异。输入很小或要直接查看分数矩阵时，也可以用普通实现。

FlashAttention-4 延续分块和在线 softmax，优化的是 Blackwell 上的内核调度。例如矩阵乘已经很快，指数运算相对跟不上时，它用一部分普通浮点运算近似指数，让不同硬件单元一起分担 softmax。是否比已有内核快要看 GPU、张量形状和引擎版本。

如果按最大长度给每条请求预留连续 KV，本章的一条请求一开始就要占 1 GiB，即使它只填完 4,096 个位置，后半部分也腾不出来接别的请求。**PagedAttention (分页注意力)管跨多个 decode 步一直存在的 KV 状态。** 它保留词元顺序，但把 KV 填进逐步分配的逻辑块，再用块表映射到可以互不相邻的物理块。注意力内核按块表读历史 K/V。

> [!example] 块大小为 4 时的分页
> 原论文的例子里每块放 4 个词元。7 个提示词元占逻辑块 0 和 1，分别映射到物理块 7 和物理块 1；逻辑块 1 还空一格。下一次 decode 处理位置 8 时填满这一格；处理位置 9 时才申请新的物理块。

![块大小为 4 的分页示例：逻辑块 0 映射到物理块 7，逻辑块 1 映射到物理块 1，第二块还空一格。](resources/llm-serving-paged-kv-blocks.svg)

分页让同样的池能按实际长度驻留请求、组成更大的批，代价是块尾空位和访问块表。长度固定、并发低且不需要共享前缀时，连续存放可以省掉间接访问。原论文的吞吐和时延结论对应 2023 年的工作负载和对照系统。现代引擎的实际计算后端按模型、GPU 和版本另选，vLLM 已把最初的 CUDA 分页内核文档标为历史说明。

请求因 EOS、长度上限或取消而结束时，调度器撤销它对各块的引用。只有不再被任何请求引用的物理块才能回收。多条请求共享同一段前缀时可以引用同一批物理块；若两个分支要往同一个共享块写不同内容，用 copy-on-write (写时复制)隔开。跨请求怎样找到并复用这些共享块，是[前缀复用](prefix-reuse-and-prompt-caching.md)一章的内容。

## 哪一段没达标，该调哪一个杠杆？

先拆开测量时延落在哪一段。静态批处理要等整批结束才能补入新请求，先结束的请求会留下空位。continuous batching (连续批处理) 在两次迭代之间换入请求，但一次插入太长的 prefill 仍可能拖慢已有请求的 decode。请求长度相近且批次已装满时，固定批次也能维持利用率。

| 观察到的限制 | 优先尝试 | 一起检查什么 |
| --- | --- | --- |
| 请求已到，GPU 还没开始算 | 分开测排队、输入组装、分词和传输 | 分词确实在关键路径上时才换 tokenizer 后端或加 CPU；词元序列和特殊词元规则必须不变 |
| 冷请求的长提示首词元慢 | 选适配当前 GPU 和模型的内核；删掉无用输入；比较长 prefill 的分块预算 | 同时记录 TTFT 和排队时间 |
| 长 prefill 让正在 decode 的请求卡顿 | chunked prefill (分块预填充)：把长 prefill 切成小块，与 decode 混合调度 | 词元预算同时影响 TTFT 和 ITL；分块后长提示本身可能等更久 |
| 重复的长提示首词元慢 | 把稳定模板和文档放在共同前缀，启用引擎前缀缓存 | 实际复用的词元数；缓存要匹配词元序列、模型和适配器，见[前缀复用](prefix-reuse-and-prompt-caching.md) |
| 活跃序列经常碰到显存上限 | 限制最大活跃长度和并发；比较支持的 KV 精度、换模型或加设备 | 实际 KV 占用、抢占和重算次数 |
| 显存不够但能容忍更慢的长请求 | CPU offload (卸载)：把部分 KV 换出到主存 | 换入换出的传输让长请求尾时延变差 |
| 短请求吞吐低，GPU 利用不足 | 连续批处理 | 排队时间和 p95 首词元时延；批越大，单条请求可能等得越久 |
| Decode 词元间隔长 | 按输出长度和活跃数分桶测显存带宽，再比较量化或[推测解码](speculative-decoding.md) | 推测解码要测每轮平均接受的候选数、每轮目标计算、草稿成本、峰值暂存 KV 和拒绝比例 |

上半图沿用 Orca 的迭代级调度，`R1` 结束后，下一个迭代就能补入 `R3`。下半图接着比较两种入批办法。若 `R3` 的 24 个提示词元一次入批，已有请求要等这个长步结束。分块预填充把它拆成三次，每步处理 8 个。

![上：静态批处理等整批结束才补入 R3，连续批处理在 R1 结束后的下一步就补入；下：不分块时 24 个提示词元占一个长步，拉长 R1、R2 的词元间隔，按每步 8 个词元分块后 decode 每个短步都出词元，R3 的首词元更晚](resources/kv-serving-batching-chunked-prefill.svg)

图中的分块让 `R1`、`R2` 更早交出下一个词元，`R3` 则要等三步做完才出首词元。若没有正在生成的请求需要避让，可以一次处理完提示。

> [!info] 实例：vLLM 的 chunked prefill（核对于 2026-11-12）
> vLLM V1 把大型 prefill 切成小块，与 decode 混合调度，并优先安排排队中的 decode。每步的词元预算决定 TTFT 与 ITL 之间的取舍，应按自己的流量测试。

## 分块之后 prefill 仍拖慢 decode，怎么办？

分块限制了单步的 prefill 工作量，两类计算仍共用 GPU 容量。如果词元间隔或首词元时延仍超标，可以评估 prefill/decode disaggregation (预填充与解码分池)。两阶段交给不同执行池，各自调容量。代价是要交接提示的 KV。在本章配置下，每 8,192 个已缓存位置就是 1 GiB，实际传输量还取决于分片和前缀复用。共池已能达标时，可以省去这笔交接。

DistServe 论文在特定工作负载、互连和 TTFT/TPOT (time per output token，每输出词元时延)目标下，优化的是 goodput：满足时延目标的请求处理速率。它的结果不能直接当作当前引擎的性能保证。vLLM 当前的分离式 prefill 仍标为实验功能，文档写明现有实现本身不提升吞吐（核对于 2026-11-25）。

## 怎样用负载测试确认容量？

纸面载荷只给出下界。容量要靠固定流量回放来确认：

1. **固定配置。** 记录模型版本、精度、GPU、引擎版本、输入和输出长度分布、并发与到达速率、前缀缓存的冷暖比例。
2. **测每条请求。** 记录 TTFT、ITL、端到端时延，再按请求算 p50 和 p95；各阶段分别算出的分位数不能相加，原因见[指标分母与分位数](../evaluation-and-release/production-traces-and-metric-denominators.md)。
3. **测服务整体。** 记录吞吐、峰值 KV 占用、抢占与重算次数，以及满足时延目标的请求数。处理了更多请求却超出交互时延目标的批次，不算解决了交互负载。

引擎自带的基准命令（如 vLLM 的 benchmark CLI）可以作为回放起点；应用侧还要加上排队、数据访问和校验等引擎之外的阶段。

## 测得的容量交给部署评估，重复前缀留给下一章

本章交出的是一组在相同引擎、精度和负载下测得的数：每条请求的 KV 占用、峰值并发、首词元时延和达标请求率。它们进入[模型选择与每成功任务成本](../evaluation-and-release/model-selection-and-unit-cost.md)的部署评估。还剩一个问题：许多请求开头完全相同，每条都从头做一次 prefill 是浪费。[重复的前缀怎样在引擎里复用，又怎样体现在 API 账单上](prefix-reuse-and-prompt-caching.md)接着回答。

> [!info]- 来源
> 本章容量数值是按列明的维度与精度复算的载荷估算，不是硬件实测。
>
> - **因果缓存、prefill 与 decode 的分工与瓶颈（“一条请求为什么先慢一次，再慢很多次？”）。** Hugging Face，[Transformers 缓存说明](https://huggingface.co/docs/transformers/main/en/cache_explanation)；Agrawal et al.，[Sarathi-Serve](https://arxiv.org/abs/2403.02310)，§§2–4。
> - **滑动窗口的可见范围与滚动缓存（“一条请求的 KV 占多少显存？”末段的对照）。** Jiang et al.，[Mistral 7B](https://arxiv.org/html/2310.06825#S2)，arXiv v1，§2，Figures 1–3。
> - **GQA 与 KV 量化（“一条请求的 KV 占多少显存？”）。** Ainslie et al.，[GQA](https://aclanthology.org/2023.emnlp-main.298/)，EMNLP 2023，§2；Liu et al.，[KIVI](https://arxiv.org/abs/2402.02750)，§3；vLLM，[KV cache 配置](https://docs.vllm.ai/en/latest/api/vllm/config/cache/)，核对于 2026-11-12。
> - **独立存储组数与跨层共享。** *Reducing Transformer Key-Value Cache Size with Cross-Layer Attention* v1（2024-05-21），§§2.2–2.3、图 1–2 对应生产层、共享组与读取量，表 3、5 给出约 1B、3B 模型调参后的缓存载荷与验证困惑度。*You Only Cache Once* v2（2024-05-09），§§2.1–2.3、图 2 与表 1 对应共享全局 KV、self-decoder 状态和只在末位置执行后半段的推理路径。[CLA 论文](https://arxiv.org/html/2405.12981v1#S2) · [YOCO 论文](https://arxiv.org/html/2405.05254v2#S2)。
> - **CSA2 的独立窗口、跨层缓存和索引复用。** *DeepSeek-V4.1-Flash Technical Report* v1（2026-09-17），摘要给出 890 字节/词元的全局载荷，§§2.2–2.4、图 4 对应跨层共享、索引模式和 FP4。[V4.1-Flash 报告](https://arxiv.org/html/2609.19969v1)。
> - **权重切分（“权重本身放不下时怎么办”）。** vLLM，[Parallelism and Scaling](https://docs.vllm.ai/en/latest/serving/parallelism_scaling/)，核对于 2026-11-12。
> - **FlashAttention 内核。** Dao et al.，[FlashAttention](https://arxiv.org/abs/2205.14135) §3 分析分块前后的显存访问。[FlashAttention-4, v1, §§2–3](https://arxiv.org/html/2603.05451v1) 说明 Blackwell 的流水线与 softmax 指数计算瓶颈。
> - **分页缓存、引用回收与写时复制。** Kwon et al.，[PagedAttention](https://arxiv.org/html/2309.06180v1)，arXiv v1，§§4.2–4.5、§§6–7（逻辑块、物理块、共享与性能边界；块大小 4 的例子）；vLLM，[Automatic Prefix Caching 设计的 Free/Eviction 段](https://docs.vllm.ai/en/latest/design/prefix_caching/#free)；vLLM，[原 PagedAttention 内核说明](https://docs.vllm.ai/en/latest/design/paged_attention/)，已标为历史文档。核对于 2026-11-12。
> - **连续批处理的迭代级调度。** Yu et al.，[Orca](https://www.usenix.org/conference/osdi22/presentation/yu)，OSDI 2022；不表示当前引擎使用同一实现或获得相同性能。
> - **Chunked prefill。** vLLM，[Optimization: Chunked Prefill](https://docs.vllm.ai/en/latest/configuration/optimization/#chunked-prefill)，核对于 2026-11-12。
> - **Prefill/decode 分池。** Zhong et al.，[DistServe](https://arxiv.org/html/2401.09670v3)，arXiv v3，优化论文设定下的 goodput；vLLM，[Disaggregated Prefilling](https://docs.vllm.ai/en/latest/features/disagg_prefill/)，标为 experimental，说明当前实现不提升吞吐，核对于 2026-11-25。
> - **负载回放。** vLLM，[Benchmark CLI](https://docs.vllm.ai/en/latest/benchmarking/cli/)，核对于 2026-11-12。
