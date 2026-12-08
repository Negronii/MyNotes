# KV 缓存怎样决定一台服务能接多少请求？

训练好的权重只需在服务上加载一次。在[逐词元计算](next-token-computation.md#为什么只缓存%20K%20和%20V？)里，每条请求还会在每层留下自己的 key (键，K) 和 value (值，V)。高峰时 32 条请求同时到达。一台 GPU 能让它们都生成到各自的长度上限吗？先跟着这份缓存从请求入队开始长起来，再算能装下几条，以及装下后能不能达到时延目标。

把前面的三位置手算放大到一个假设服务。模型有 32 层，每层存 8 个 K/V 头，头宽 128，缓存用 bfloat16（BF16，每个数 2 字节）。每条请求累计最多缓存 8,192 个位置，包含提示与已经算过的生成位置。GPU 放下权重和工作区后，还剩 24 GiB 可分给缓存池。

## 一条请求为什么先慢一次，再慢很多次？

一条请求进入服务后，先被分词，排队等调度器把它安排到 GPU 上。没有可复用缓存的请求接着做 prefill (预填充)：所有提示词元一起逐层计算，每层把每个位置的 K/V 存进 KV cache (键值缓存)，最后一个位置的输出给出第一个输出词元的概率分布。

之后进入 decode (增量解码)。每一步把刚选出的词元送入模型，算出这行的 query (查询，Q)、K 和 V，再把新 K/V 追加进各层缓存。新 query 读本层所有可见位置的 K/V。缓存之所以能沿用，是因为因果掩码让旧位置的计算只依赖当时已到的词元。

两阶段每次读入权重后，能一起算的行数不同，这决定了算力和显存搬运各占多大比重。

- **Prefill** 一次送入 `T` 个位置。读入的权重可用于许多行的矩阵乘法。注意力还要算 `T` 个 query 与可见 key 之间的全部分数。长提示通常更受算力限制。
- **Decode** 每条序列每步只有 1 个新位置。各层权重仍要整份读一遍，却只乘 `B` 行（`B` 是同一步里批处理的序列数）。`B` 小时，GPU 大部分时间在等数据从显存搬过来，这就是受显存带宽限制。把更多序列放进同一批，读一次权重就能服务更多行；但每条序列的历史 K/V 各不相同，不能共享读取，长上下文和大批量下读 KV 本身又成为主要流量。

| 阶段 | 一条请求的注意力形状 | 主要成本 |
| --- | --- | --- |
| Prefill `T` 个提示词元 | 每个 query 头并行处理 `T` 个 query，与因果掩码允许的 key 算分数 | 投影和 FFN 的大矩阵乘法；配对数随 `T²` 增长 |
| 带缓存的一步 decode | 每个 query 头只有 1 个新 query，与 `C` 个已缓存 key 和当前位置 key 共 `C+1` 个 key 算分数 | 读全部权重和本序列的历史 K/V；`C` 越长读得越多 |

`C` 是这一步之前已缓存的词元数。KV 缓存省掉的是旧位置的重复前向；对普通 dense attention (稠密注意力)，新 query 仍要读全部历史，所以每步 decode 的读取量随历史长度线性增长。实际瓶颈还取决于模型、并发、长度、精度和硬件，要测。

用户从发起请求到收到第一枚词元的时间叫 time to first token (首词元时延，TTFT)，排队和 prefill 都在这段里。收到首词元后，相邻两枚输出之间的时间叫 inter-token latency (词元间隔，ITL)。下图选一条只有 7 个提示词元的短请求，让两个阶段的分界和缓存长度都能看清，后面的分页例子仍从这条请求开始。

![一条请求的时间线：排队和 prefill 之后 y₁ 返回，TTFT 结束；之后每步 decode 把上一步的输出作为新位置写入缓存并给出下一个词元，相邻输出之间是 ITL](resources/kv-serving-request-timeline.svg)

Prefill 从位置 7 的 logits 选出 `y₁`。在刚选出 `y₁` 的这个时刻，缓存只有位置 1–7。下一步 decode 才把 `y₁` 当作位置 8 的输入，写入这一位置的 K/V，再选出 `y₂`。看显存时数的是已写入的位置，看用户时延时数的是已返回的输出。

## 一条请求的 KV 占多少显存？

[逐词元计算](next-token-computation.md#多个%20Q%20头共享%20K/V%20时省下什么？)的玩具模型每层存 `2 × 3 × 2 × 4 = 48` 个数，四个因子分别是 K 和 V 两份、位置数、K/V 头数、每头宽度。两个 Q 头共用一个 K/V 头时，只把第三个因子改成 1，每层就存 24 个数。把位置、头数和头宽换成服务配置，再乘层数与每数的字节数，就得到一条请求的 KV 数据载荷。先假定每层独立存储同样形状与精度的 K/V。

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

## 24 GiB 的缓存池能同时放下几条请求？

回到逐层独立缓存的配置。每条全长序列要 1 GiB，所以 24 GiB 的池最多同时容纳 `floor(24/1) = 24` 条全长序列。高峰时的 32 条请求不能同时增长到 8,192 个位置。

24 是这个长度下、以纯数据载荷计算的上限。实际接纳请求时，还需要给下列开销留空间：

- 分页存储时，每条序列最后一个块通常没填满（见下文 [PagedAttention](#FlashAttention%20和%20PagedAttention%20各管什么？)）。
- 块表、量化缩放参数、对齐填充都占空间。
- 张量并行会把 K/V 头分到多卡，也可能在某些卡上复制；单卡预算要按实际分片核对。
- 调度器还要留余量，否则正在增长的序列中途会因为没有新块而被抢占，被抢占的序列要么换出到 CPU，要么之后重算。

同样 32 条请求，如果都只缓存了 4,096 个位置，数据载荷暂时合计 16 GiB。按当前长度接纳可以先让它们跑起来，但它们继续生成时，调度器得限制并发或暂停一部分请求，让出块再继续。显存放得下也只是容量目标的一部分。批量扩大后，词元间隔或 p95 时延（有 95% 的观测值不超过它）仍可能超标。

### 哪些做法能缩小 KV 载荷？

想让 32 条全长请求都装下，可以先看公式里的哪些因子可改。新模型可用 [grouped-query attention (分组查询注意力，GQA)](next-token-computation.md#多个%20Q%20头共享%20K/V%20时省下什么？) 减少 `H_kv`。已有模型若支持 KV 量化，可把每个数的字节数 `b` 从 2 降到 1。每条全长请求的数据载荷随之降到 0.5 GiB，32 条共 16 GiB。实际用量仍要加量化的缩放参数，速度和任务质量也要单独验证。BF16 已满足容量目标时，可以省去量化。

滑动窗口用更短的历史来缩小某些层的 `T`。[DeepSeek](deepseek-compressed-attention.md)还会压窄每个位置的记录，或把相邻位置合成摘要。[Kimi Delta Attention](kimi-delta-attention-state.md)的部分层则改存一张固定大小的矩阵。遇到这些结构，按每类层的实际状态形状相加。

### 数有几份独立存储的 K/V

GQA 共享的是单层内的 K/V 头，32 层仍各存一份历史。Cross-Layer Attention (跨层注意力，CLA) 让相邻层成组，由第一层生成 K/V。组内各层仍分别生成 Q、执行注意力，但后续层只能读组内同一份 K/V。各份缓存的形状、长度、精度相同时，用实际存储的组数代替公式里的 `L`。

> [!example] 32 层，两层一组
> 沿用 8,192 个位置、8 个 K/V 头、头宽 128 和 BF16。一份缓存每位置占 4 KiB，整段占 32 MiB。逐层独立存 32 份，共 **1 GiB**。若按 CLA2 每两层只存一份，则有 16 份，共 **0.5 GiB**。即使只存一份，两层各自执行注意力时仍可能分别从显存读取。

[DeepCrossAttention (DCA) 的三路残差读出](architecture-variants.md#残差连接怎样为%20Q、K、V%20选取早期特征？)改变各层生成 K/V 用的输入，在全量注意力下仍按层独立存储。

![DCA 相邻两层各存 K/V，CLA2 两层共读一份。相同 K/V 形状、精度与长度下，32 层的载荷分别是 1 GiB 和 0.5 GiB。](resources/kv-cache-layer-sharing.svg)

上例减半的是独立缓存份数，层内头数仍取 8。CLA 论文另以头宽 128 的 multi-query attention (多查询注意力，MQA) 做调参对照。两层一组后载荷也减半，约 1B 参数模型的验证困惑度从 12.39 升到 12.43，约 3B 的则从 9.52 降到 9.34。困惑度越低代表对这份验证文本的预测越好。质量要在所用模型上验证，已有模型的缓存放得下时，可以保留逐层独立的 K/V。

两层一组仍会为长输入保存多份历史，提示也得逐层算到下一组生成 K/V 的位置。You Only Cache Once（YOCO）从前半段（self-decoder）的输出生成一份全局 K/V，供后半段（cross-decoder）的所有层读取。前半段准备好整段提示的全局 K/V 后，后半段可以只为最后一个位置算 query 并预测首枚词元。前半段的滑动窗口或递归状态仍要另算，模型也要按这种分工构建和训练。

[DeepSeek-V4 预览版的压缩稀疏注意力（CSA）](deepseek-compressed-attention.md#每一层读什么？) 压缩后仍由各层独立保存摘要和索引，并各自筛选候选。DeepSeek-V4.1-Flash 的 Compressed Sparse Attention 2 (第二版压缩稀疏注意力，CSA2) 让组内多层共享全局主 KV 和索引用的 key。共享层可用自己的查询重选候选，也可沿用上游的选择来省一次筛选。每层仍算自己的 Q 和窗口 KV。报告给出的 **890 字节/词元**约为等长输入下 V4-Flash 全局 KV 载荷的四分之一，只计常驻显存的全局状态。这个数字包含跨层共享、压缩和 FP4 (4 位浮点) 等多项改动。

若同一层还会运行多轮，要看每轮留下哪些历史条目，见[循环层组的 KV 布局](recurrent-depth-transformers.md#每轮产生哪些%20KV，要留到什么时候？)。

## 权重本身放不下时怎么办？

单卡部署直接在同一块设备上放权重、缓存和工作区，无需卡间传输。如果权重本身就超出可用显存，请求还没开始便无法加载模型。此时应先缩小权重，或让多张卡一起容纳它：

- **权重量化**：用更低精度存权重。先确认量化后的质量仍过任务门槛，再看目标硬件上是否真有高效内核。
- **tensor parallelism (张量并行)**：把同一层的矩阵或注意力头分给多张卡，每层都要在卡间交换或汇总结果，依赖互连带宽。
- **pipeline parallelism (流水线并行)**：把不同的层放到不同卡上，阶段之间传激活；流水线没填满时会有空转。

模型装下后，逐卡扣除分摊的权重和临时缓冲，用余下的显存计算能接纳的 KV。分片或复制会改变每张卡实际存下的 K/V 头数。

## FlashAttention 和 PagedAttention 各管什么？

这两个名字常被一起提起，管的却是不同时间尺度的显存。

直接实现会把完整的注意力分数矩阵写进 high-bandwidth memory (高带宽显存，HBM)，再读回来做 softmax。以 8,192 个词元为例，只算一个头的 BF16 方阵也要 `8,192 × 8,192 × 2 字节 = 128 MiB`。**FlashAttention 管这一次注意力运算的临时数据。** 它把 Q/K/V 分块搬进片上存储，在线合并各块的 softmax 统计量，省去完整分数矩阵的显存读写。它仍计算所有有效的 query-key 对，分块要兼顾片上空间，舍入结果可能与直接实现略有差异。输入很小或要直接查看分数矩阵时，也可以用普通实现。

FlashAttention-4 延续分块和在线 softmax，优化的是 Blackwell 上的内核调度。例如矩阵乘已经很快，指数运算相对跟不上时，它用一部分普通浮点运算近似指数，让不同硬件单元一起分担 softmax。是否比已有内核快要看 GPU、张量形状和引擎版本。

如果按最大长度给每条请求预留连续 KV，本章的一条请求一开始就要占 1 GiB，即使它只填完 4,096 个位置，后半部分也腾不出来接别的请求。**PagedAttention (分页注意力)管跨多个 decode 步一直存在的 KV 状态。** 它保留词元顺序，但把 KV 填进逐步分配的逻辑块，再用块表映射到可以互不相邻的物理块。注意力内核按块表读历史 K/V。

> [!example] 块大小为 4 时的分页
> 用时间线里那条 7 个提示词元的短请求，取原论文的每块 4 个位置。按序列顺序编号的逻辑块 0 和 1，分别存到显存池里的物理块 7 和 1。逻辑块 1 还空一格。下一步 decode 把 `y₁` 的 K/V 写进位置 8，填满这一格。处理位置 9 时才申请新的物理块。

![块大小为 4 的分页示例：逻辑块 0 映射到物理块 7，逻辑块 1 映射到物理块 1，第二块还空一格。](resources/llm-serving-paged-kv-blocks.svg)

分页让同样的池能按实际长度驻留请求、组成更大的批，代价是块尾空位和访问块表。长度固定、并发低且不需要共享前缀时，连续存放可以省掉间接访问。原论文的吞吐和时延结论对应 2023 年的工作负载和对照系统。现代引擎的实际计算后端按模型、GPU 和版本另选，vLLM 已把最初的 CUDA 分页内核文档标为历史说明。

请求结束时，调度器撤销它对各块的引用。没有活跃引用的物理块才能回收。多条请求共享前缀时可以引用同一批物理块。若一个分支要改写共享块，先用 copy-on-write (写时复制) 取得私有副本。跨请求怎样查找这些块、空闲后能保留多久，见[前缀复用](prefix-reuse-and-prompt-caching.md)。

## 哪一段没达标，该调哪一个杠杆？

先看瓶颈落在排队、prefill 还是 decode。静态批处理要等整批结束才能补入新请求，先结束的请求会留下空位。continuous batching (连续批处理) 允许在两次 GPU 迭代之间换入请求。每次迭代可以推进批内各请求的若干词元。新加入的长 prefill 如果一次占用太多计算，正在生成的请求仍得等这一迭代结束。chunked prefill (分块预填充) 把它切成小块，让生成中的请求更早获得下一枚词元。

图里两组分别看「何时补位」和「每次补进多少 prefill」。上半图沿用 Orca 的迭代级调度，`R1` 结束后，下一个迭代就能补入 `R3`。下半图从 `R1`、`R2` 正在生成时开始，比较把 `R3` 的 24 个提示词元一次送入，和拆成 `8 + 8 + 8` 分三步送入。

![上：静态批处理等整批结束才补入 R3，连续批处理在 R1 结束后的下一步就补入；下：不分块时 24 个提示词元占一个长步，拉长 R1、R2 的词元间隔，按每步 8 个词元分块后 decode 每个短步都出词元，R3 的首词元更晚](resources/kv-serving-batching-chunked-prefill.svg)

图中的分块让 `R1`、`R2` 更早交出下一个词元，`R3` 则要等三步做完才出首词元。若没有正在生成的请求需要避让，可以一次处理完提示。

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

> [!info] 实例：vLLM 的 chunked prefill（核对于 2026-11-12）
> vLLM V1 把大型 prefill 切成小块，与 decode 混合调度，并优先安排排队中的 decode。每步的词元预算决定 TTFT 与 ITL 之间的取舍，应按自己的流量测试。

## 分块之后 prefill 仍拖慢 decode，怎么办？

分块限制了单步的 prefill 工作量，两类计算仍共用 GPU 容量。如果共池争用仍让词元间隔或首词元时延超标，可以评估 prefill/decode disaggregation (预填充与解码分池)。两阶段交给不同执行池，各自调容量。解码池要接到 prefill 留下的提示 KV，才能从首枚输出继续生成。在本章配置下，每 8,192 个已缓存位置就是 1 GiB，实际传输量还取决于分片和前缀复用。共池已经达标时，可以省去这笔交接。

DistServe 论文在特定工作负载、互连和 TTFT/TPOT (time per output token，每输出词元时延)目标下，优化的是 goodput：满足时延目标的请求处理速率。它的结果不能直接当作当前引擎的性能保证。vLLM 当前的分离式 prefill 仍标为实验功能，文档写明现有实现本身不提升吞吐（核对于 2026-11-25）。

## 活跃 KV 放到 SSD 后，怎样赶上解码？

分池让两类计算各用一池，解码池仍要容纳历史。回到本章的 24 GiB 缓存池，32 条全长请求要 32 GiB。分页可以减少碎片，每条全长序列仍需 1 GiB。显存放得下时，历史可留在 HBM 直接读。放不下时可以暂停一部分请求，或把历史换到容量更大的主存。历史继续增长，主存也可能装不下，这时可以考虑 SSD (固态硬盘)。

能否用上 SSD，要从整段历史算到一层的读盘期限。

1. **完整历史要能找回。** [稀疏注意力](deepseek-compressed-attention.md#DeepSeek-V3.2%20的%20DSA%20怎样按当前查询挑选位置？)本层没选中的词元，下一步仍可能选中。SSD 提供的是完整历史的后备容量。[前缀缓存](prefix-reuse-and-prompt-caching.md)在新请求中复用已有前向结果。这里要处理的是生成中的请求每一步都可能发起的 KV 读取。
2. **显存留活跃工作集。** 本层选中的 KV 是这一步的工作集，显存也可保留反复读到的热点。HiSparse 把完整主 KV 留在主存，把索引和一小批常用 KV 留在 HBM。每层选完位置后，命中直接读，缺的批量取回。普通全注意力每层都会读完整历史，搬到 SSD 后，每步传输量也随历史增长。
3. **等齐本层缺的页才能开算。** 假设这一层要从 SSD 补三页，前两页按时到，第 3 页晚到，本层仍要等它。即使命中率高，也得看最慢的未命中页能否赶上。读盘、排队和跨节点传输都占用读取时间。

到了目标层才开始选块，随后发出的读就落在计算的关键路径上。Janus 在追加 prefill 中用较早层的状态预测要读的块。目标层按原逻辑确定最终集合，再补读漏掉的块。这些补读仍会让目标层等 I/O。

### 实例：MiniMax-M4 的「提前两层」提前了什么？

MFlashKV 用适配过的 [MSA2](deepseek-compressed-attention.md#MiniMax%20MSA%20和%20MSA2%20分别选什么、存什么？)，提前算出最终的块 ID，省掉到目标层重选和为预测漏块补读。对同一个词元，第 8 层 attention 更新后的残差流直接交给第 10 层索引器。索引器用第 10 层的参数生成索引 Q 和 key，再用这个 Q 扫描 HBM 里的第 10 层历史索引。到第 10 层，主注意力从本层输入生成自己的 Q，用它给这批已选 KV 打分。

第 8 层的 [mixture of experts (混合专家，MoE)](architecture-variants.md#MoE：每个词元只运行一部分%20FFN) 给选块和缓存规划留出时间，第 9 层给批量读取缺页留出时间。M4 每词元每层存一条 256 维的 FP8 (8 位浮点) 主 KV，占 256 字节。一个 16 词元块占 `16 × 256 = 4,096` 字节，一个未命中块对应一页 4 KiB。下图从第 8 层 attention 结束后开始。

~~~mermaid
%%{init: {"theme": "neutral", "sequence": {"actorMargin": 55, "messageMargin": 24, "mirrorActors": false}}}%%
sequenceDiagram
    participant G as 层计算
    participant I as 第 10 层索引与规划
    participant S as SSD 读盘
    G->>I: 第 8 层 attention 后的残差
    rect rgb(240, 245, 250)
        Note over G,I: 第 8 层 MoE 与选块并行
        Note over I: 选最终块 ID<br/>命中沿用 HBM，缺页预留槽位
    end
    rect rgb(240, 245, 250)
        Note over G,S: 第 9 层计算与读盘并行
        I->>S: 有缺页时，批量提交 4 KiB 读请求
        Note over S: 后台读取
    end
    S-->>G: 有缺页时确认页已到 HBM，迟到才等待
    Note over G: 第 10 层用自己的 Q 读入选 KV
~~~

选块、规划和取回如果超出这段时间，第 10 层还是得等。前两层直接用本层输入选块，主 KV 留在 HBM。

较早层的表示会改变选块。论文直接改索引器输入而不训练时，RULER-32K 多键检索准确率由 81.8% 降到 70.2%。作者在训练中切换到提前选块并续训，所测的 32K 项恢复到了切换前的水平。续训曲线缺少保持原有选块方式继续训练的同期对照。

### 回放何时测出了容量收益？

MFlashKV 论文以同一个适配后的 MiniMax-M4 回放了 429 条 DeepSWE 会话及其副本，请求提示平均 114.4K 词元。每条会话在上一轮完成后，按记录的思考间隔发下一轮。服务输出记录中的词元，各方案用相同的规则模拟推测解码的候选接受。TPOT 先按请求计算，再跨请求取分位数。论文未列出单请求 TPOT 的计算式。

- **768 个并发会话，运行中请求的 KV 放得进 HBM。** SSD 和全 HBM 的 TPOT 中位数均为 14.2 ms，P99 分别为 20.6 ms 和 20.2 ms。SSD 路径仍有 1.7% 的解码时间在等 KV 读取。
- **1,152 个会话，运行中请求的 KV 超出 HBM 容量。** 全 HBM 淘汰旧会话的历史，下一轮再做 prefill 重算，吞吐降到 2,100 输出词元/秒。SSD 方案达到 47,600 输出词元/秒。
- **按 TPOT 中位数不超过 25 ms 筛选负载。** 各方案在达标测试点的最高吞吐为 SSD 53,800、同样采用提前选块的主存版 42,900、全 HBM 38,800 输出词元/秒。主存版的后备容量按解码节点独立分配，SSD 池跨节点共享。SSD 的最高值测于 1,920 个会话，此时 TPOT 的 P99 为 32.8 ms。

在这组回放中，SSD 的容量让更多会话能保留历史并继续推进，收益还取决于缺页能否按时进入 HBM。线上真实采样的接受率与请求尾时延仍需另测。

## 怎样用负载测试确认容量？

纸面载荷只给出显存开销的下界。容量要靠固定流量回放来确认：

1. **固定配置。** 记录模型版本、精度、GPU、引擎版本、输入和输出长度分布、并发与到达速率、前缀缓存的冷暖比例。
2. **测每条请求。** 记录 TTFT、端到端时延和相邻输出间隔。报 ITL 时注明采样单位，每个间隔可以单独入样。有逐词元时间戳时，可以对每条至少输出两个词元的请求用 `(末词元时间 − 首词元时间) / (输出词元数 − 1)` 求 TPOT，再跨请求取 p50、p95 等分位数。各阶段分位数不能相加，原因见[指标分母与分位数](../evaluation-and-release/production-traces-and-metric-denominators.md)。
3. **测服务整体。** 记录吞吐、峰值 KV 占用、抢占与重算次数，以及满足时延目标的请求数。处理了更多请求却超出交互时延目标的批次，不算解决了交互负载。

引擎自带的基准命令（如 vLLM 的 benchmark CLI）可以作为回放起点；应用侧还要加上排队、数据访问和校验等引擎之外的阶段。

## 测得的容量怎样交给部署评估？

24 条是本章配置的全长载荷上限。实际部署应把同一负载下测得的峰值 KV 占用、并发、首词元时延和达标请求率交给[模型选择与每成功任务成本](../evaluation-and-release/model-selection-and-unit-cost.md)的部署评估。顺读的第一个支线接过「每层一位置要存多宽、读多少」这笔账，看 [DeepSeek 怎样缩减长提示的历史状态](deepseek-compressed-attention.md)。读完几种状态与生成优化后，再看[相同的请求前缀怎样省掉重复 prefill](prefix-reuse-and-prompt-caching.md)。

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
> - **活跃 KV 的主存换入与 SSD 预测预取（“活跃 KV 放到 SSD 后，怎样赶上解码？”）。** HiSparse §3.2–3.4 对应从主存取回选中但未命中的 KV。Janus §4.2 对应追加 prefill 的预测与补读。[HiSparse v1（2026-08-07）](https://arxiv.org/html/2608.07009v1#S3) · [Janus v1（2026-09-29）](https://arxiv.org/html/2609.36938v1#S4.SS2)。
> - **MFlashKV 的提前选块、4 KiB 对齐和 DeepSWE 回放。** MFlashKV §4.1–4.2、§5.1–5.4、图 8–9 说明时间窗口与页布局，§7.2 说明提交和完成，§8.1–8.2、图 13 和表 3 给出回放条件和性能。MSA2 §3.3 表 5、图 6 给出改索引输入的对照和续训轨迹。M4 技报 §3.3.2 图 11 对应 M4 的读盘时序。[MFlashKV 论文（2026-12-06 仓库快照）](https://github.com/MiniMax-AI/MFlashKV/blob/d9abc9d4d152347b2ddcc4bfca6352596f69c326/docs/MFlashKV-MiniMax.pdf) · [MSA2 v1（2026-12-04）](https://arxiv.org/html/2612.07395v1#S3.SS3) · [M4 技报（2026-12-03 修订）](https://github.com/MiniMax-AI/MiniMax-M4/blob/8ec83a291b93a335f62850d78fb46895af75c4b7/docs/MiniMax_M4_Technical_Report.pdf)。
> - **负载回放。** vLLM，[Benchmark CLI](https://docs.vllm.ai/en/latest/benchmarking/cli/)，核对于 2026-11-12。
