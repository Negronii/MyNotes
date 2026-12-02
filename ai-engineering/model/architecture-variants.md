# MoE、mHC 和 MTP 分别改了 Transformer 的哪一块？

以[逐词元计算的标准块](next-token-computation.md#一层的两次更新与%20L%20层堆叠)为起点，本章主要看 DeepSeek-V3 和 V4 怎样改前馈层、残差连接和训练目标。残差一节也用 DeepCrossAttention 对照另一种读法。

| 改动 | 改了哪一块 | 本章所用配置 | 推理时是否必须运行 |
| --- | --- | --- | --- |
| MoE | FFN 子层：每个词元只运行部分专家 | DeepSeek-V3 | 是 |
| mHC | 残差流：每个位置从一条扩成四条 | DeepSeek-V4 | 是 |
| MTP | 训练目标：多预测一个更远的词元 | DeepSeek-V3，深度 `D=1` | 否，可移除或用作推测解码的草稿来源 |

记号沿用主线一的行向量约定：一行是一个位置的表示，权重右乘。

## MoE：每个词元只运行一部分 FFN

稠密 FFN 为每个词元计算全部中间通道。把玩具模型的 SwiGLU 从 16 个通道加到 32 个，三个投影的权重从 384 增到 768 个，每词元的投影乘加量也翻倍。Mixture-of-Experts (混合专家，MoE) 允许模型存多组 FFN 权重，每个词元只计算其中几组。

> [!info] 本节配置：DeepSeek-V3
> 前 3 层仍用稠密 FFN，其余各层是 MoE 层：1 个 shared expert (共享专家) 加 256 个 routed expert (路由专家)，每个词元选 8 个路由专家。V3 的 attention 实际用 MLA，本节只看 FFN 子层。

### 共享专家与路由专家

普通 MoE 由 router (路由器) 从多个专家 FFN 中选几个。同一个专家可能同时学到通用变换和特定输入才需要的变换，不同专家也可能重复学习通用部分。DeepSeekMoE 用更多、较窄的专家丰富组合，另设始终运行的共享专家来学习共用变换。

只按词元与专家的匹配分数（亲和度）选择，同一批词元可能集中到少数专家，拖慢承载它们的设备。可以加辅助损失约束负载，但系数越大，越容易为了均匀分派而舍弃高亲和度专家。V3 主要用选择分数上的偏置来平衡整批负载。

接上标准块的记号：令 attention 残差之后的状态为 `y_t`，FFN 前归一化后的输入为 `u_t = Norm(y_t)`，形状 `1 × d`。每个路由专家 `i` 有一个学到的专家向量 `e_i`（也是 `1 × d`）。V3 的路由按三步走：

1. **算亲和度**：$s_i=\operatorname{sigmoid}(u_te_i^\top)$。
2. **选人**：把负载偏置 `b_i` 加到亲和度上，按 `s_i + b_i` 取 top-k。
3. **定权重**：只在被选中的专家里，用**原始的** `s_i` 归一化出混合权重 `g_i`。

只有一个共享专家时，这层的更新为

$$
h'_t=y_t+\operatorname{FFN}_{shared}(u_t)+\sum_{i\in\text{selected}}g_i\operatorname{FFN}_i(u_t).
$$

共享专家对每个词元都运行，路由专家只运行被选中的那几个。为突出核心计算，这里和下面的手算都取 `route_scale = 1`，并省略实际路由中的专家分组和设备/节点限制。

### 偏置只参与选择，混合用原分数

> [!example] 3 个专家、每词元选 2 个
> 原始亲和度 `s = (0.80, 0.70, 0.60)`，偏置 `b = (0, 0, 0.25)`。这些数值是人为设定的。
>
> - 不加偏置，top-2 是专家 1 和专家 2。
> - 加偏置后按 `s + b = (0.80, 0.70, 0.85)` 排序，选中专家 3 和专家 1。
> - 混合权重用原始亲和度：分母 `0.80 + 0.60 = 1.40`，专家 1 得 `0.80/1.40 ≈ 0.571`，专家 3 得 `0.60/1.40 ≈ 0.429`。
>
> 若两位专家对 `u_t` 的输出分别为 `(1, 0)` 和 `(0, 2)`，路由部分就是 `0.571·(1, 0) + 0.429·(0, 2) ≈ (0.571, 0.857)`。完整输出还要加上共享专家的输出和残差 `y_t`。偏置让专家 3 进了 top-2，但偏置值本身不进入混合权重。
>
> ![偏置后的分数选中 E3 和 E1，原始亲和度归一化成 0.571 和 0.429，再加共享专家与残差](resources/how-llms-moe-routing.svg)

所以计算里有两种性质不同的决定：离散的“选谁”和连续的“混多少”。

### top-k 不可导：梯度能传到哪里

专家向量 `e_i` 是可学习参数。主任务损失可以沿被选专家的输出、归一化后的权重 `g_i` 和 sigmoid 亲和度传回 `e_i`。但 top-k 返回的是离散的下标，普通反向传播算不出“换选另一个专家会怎样”。某个词元没有运行的专家，也就拿不到来自这个词元 FFN 输出的主任务梯度。

V3 另加了一个 sequence-wise balance loss (序列级平衡损失)，约束单条序列上的极端负载。这项辅助损失用到所有专家的亲和度，所以未被选中的专家亲和度仍能收到训练信号。以上是由论文公式和可学习的 Gate 参数推出的梯度解释，论文没有公开训练代码的完整自动微分路径。

### 负载偏置怎样在批次之间调整

上例的偏置 `b` 来自 batch-level load balancing (批次级负载平衡)。每个训练批次统计各专家被选中的次数：过载专家的偏置减 `γ`，负载低于平均的专家偏置加 `γ`。

举一个与上例无关的批次：6 个词元，每个只选 1 个专家，实际负载 `[4, 1, 1]`，均匀目标 `[2, 2, 2]`。取教学值 `γ = 0.01`，这一步把偏置从 `(0, 0, 0)` 调成 `(−0.01, +0.01, +0.01)`。

V3 在前 14.3T 训练词元用 `γ = 0.001`，最后 500B 设为 `0`。aux-loss-free (无辅助损失) 指批次级平衡由偏置负责，序列级平衡项的系数仍是 `α = 0.0001`。偏置方案要维护负载计数和更新步长。报告的 1B、3B 对照达到相近的批次均衡程度时，批次级辅助损失与偏置方案的验证损失相同，分别为 2.253 和 2.080。

这些偏置是训练批次之间的路由校正，不是输出混合权重。部署时偏置是固定的，不会按每个请求的瞬时 GPU 队列随机改派专家。

### 路由不是语义分类器

输入、权重和偏置固定时，top-k 路由是确定的。训练后不同领域的词元可能在统计上偏向某些专家，但不保证某个专家只对应“数学”或“代码”。

在相同的 FFN 总参数预算下，MoE 只计算激活的专家，部署仍需容纳全部专家权重。实际收益取决于稀疏计算省下的时间能否抵消专家分布、路由通信和热门专家造成的负载不均。稠密模型已经满足质量和时延要求，或批量太小、互连太慢时，单套 FFN 更容易部署。服务容量要按全部专家权重、路由通信和 KV 状态一起估算，见[KV 缓存怎样决定一台服务能接多少请求](kv-cache-and-serving-capacity.md)。

> [!info] 实例：DeepSeek-V4 的路由与 V3 不同（V4 技术报告 v1）
> V4 把 V3 前三层的稠密 FFN 换成 MoE。这三层用 hash routing (哈希路由) 按词元 ID 查出专家，省掉动态 top-k。同一个 ID 选中的专家固定，混合权重仍由当前表示计算。V4 按 $\sqrt{\operatorname{Softplus}(\cdot)}$ 计算亲和度。V4-Pro 有 384 个路由专家，V4-Flash 有 256 个，两者每词元都选 6 个。报告给出整套配置，单独改路由的收益仍需对照。

## mHC：把一条残差流扩成四条

单条残差流只能从一份累加的表示读信息。Hyper-Connections (超连接，HC) 改用多条流，允许子层选择怎样混合。混合矩阵逐层相乘时，信号可能被反复放大。mHC 论文的 27B 参数模型对照中，HC 的训练损失一度突升，复合旁路的增益峰值约为 3,000。这个增益是按多层旁路矩阵乘积的行和、列和计算的指标。

> [!info] 本节配置：DeepSeek-V4
> 每个位置的残差状态是 4 条宽度为 `d` 的流，形状 `4 × d`；批次和序列合起来是 `[B, T, 4, d]`。数值细节以 V4-Pro 的官方配置和推理代码为准。

### 读取、混合、写回

Manifold-Constrained Hyper-Connections (流形约束超连接，mHC) 保留 HC 的多流读写，同时约束混合矩阵，控制旧状态经过旁路时的放大倍数。子层本身仍在宽度 `d` 上运行一次。每次残差更新分三步。

1. **读取**：从多条流里读出一份普通的子层输入；
2. **计算**：子层（attention 或 FFN）照常算一次；
3. **写回**：把同一个子层输出按权重写进各条流，同时把旧的各流混合一次。

用 `l` 给单次残差更新编号，一层的 attention 和 FFN 各占一步。三个矩阵分工如下：$A_l$ 读取，$B_l$ 混合旧流，$C_l$ 写回。状态矩阵的行是流，列是特征。

> [!example] 两条流、宽度 2 的一次更新
> 为了单独演示这一步，这里直接给定 $A_l$、$B_l$、$C_l$ 的数值；真实 V4 由当前状态动态生成它们（见下一小节）。
>
> 先用 $A_l$ 读出当前位置的子层输入：
>
> $$
> X_l=\begin{bmatrix}1&2\\3&0\end{bmatrix},\qquad
> A_l=\begin{bmatrix}0.5&0.5\end{bmatrix},\qquad
> A_lX_l=\begin{bmatrix}2&1\end{bmatrix}.
> $$
>
> 假设对整段输入运行子层后，当前位置那一行输出是 $u_{l,t}=[0.1,-0.2]$。旁路混合和写回权重取
>
> $$
> B_l=\begin{bmatrix}0.75&0.25\\0.25&0.75\end{bmatrix},\qquad
> B_lX_l=\begin{bmatrix}1.5&1.5\\2.5&0.5\end{bmatrix},\qquad
> C_l=\begin{bmatrix}1\\0.5\end{bmatrix}.
> $$
>
> 子层只算一次。$C_l$ 把同一个输出按 `1` 倍和 `0.5` 倍分别写进两条流，再与旁路相加：
>
> $$
> C_lu_{l,t}=\begin{bmatrix}0.1&-0.2\\0.05&-0.1\end{bmatrix},\qquad
> X_{l+1}=B_lX_l+C_lu_{l,t}=\begin{bmatrix}1.6&1.3\\2.55&0.4\end{bmatrix}.
> $$
>
> 这里为了好读选了平均式的 $A_l$，但 $A_l$ 本身没有双随机约束。
>
> ![X 分别进入 A 与 B 矩阵乘法，子层输出 u 与 C 矩阵乘法；两个结果进入加号](resources/how-llms-mhc.svg)

### V4 中的形状与动态映射

对位置 `t`，令 $X_{l,t}\in\mathbb{R}^{4\times d}$。$A_{l,t}\in\mathbb{R}^{1\times4}$ 读出宽度 `d` 的输入，$F_l$ 是带前置归一化的子层，$C_{l,t}\in\mathbb{R}^{4\times1}$ 把输出分配回 4 条流，$B_{l,t}\in\mathbb{R}^{4\times4}$ 混合已有的流：

$$
\tilde{x}_{l,t}=A_{l,t}X_{l,t},\qquad
U_l=F_l(\tilde{x}_{l,1:T}),\qquad
u_{l,t}=U_l[t,:],\qquad
X_{l+1,t}=B_{l,t}X_{l,t}+C_{l,t}u_{l,t}.
$$

attention 要跨位置汇集，所以必须保留整段位置轴：先对每个位置按 $A_{l,t}$ 读出一行，把这些行组成序列运行 attention，取回位置 `t` 的输出行后才写回该位置的残差流。FFN 则逐位置计算。$u_{l,t}$ 是子层输出的当前位置一行，不是另一条残差流。attention 和 FFN 本身仍在宽度 `d` 的单行输入上计算。

三个映射都随当前状态变化。V4-Pro 的官方推理代码先把一个位置的 4 条流展平，按 RMS 尺度归一化，再用输入相关的线性映射加上可学习的静态偏置与缩放，生成 $A_{l,t}$、$B_{l,t}$、$C_{l,t}$。$A_{l,t}$ 和 $C_{l,t}$ 分别经 sigmoid 和 `2·sigmoid` 限制为非负、有界的权重。

> [!info]- 实例：V4.1-Flash 的 Single-Pass mHC
> V4 先遍历 $X_l$ 得到读出权重 $A_l$，再读一遍 $X_l$ 才能按这个权重混合。V4.1-Flash 用上一步生成的 $A_{l-1}$ 读出，$B_l$、$C_l$ 仍由当前状态生成，本步的 $A_l$ 留给下一步。这样一次遍历就能混合并生成新权重，代价是读出权重晚一步使用。按报告对同一融合内核的访存计数，取四条流时由每位置读写 $14d$ 个激活值降到 $10d$ 个。已有 V4 权重需要沿用原来的读出顺序。

### 为什么要求混合矩阵双随机

mHC 的核心约束落在 $B_{l,t}$ 上：让它属于 doubly stochastic (双随机) 矩阵，即元素非负、每行和每列之和都为 `1`。

- **行和为 1**：每条输出流是输入流的加权平均。
- **列和为 1**：每条输入流分给各输出流的权重合计恰为 `1`，不会被多条输出流重复放大。

只要求行和不够。例如 $\begin{bmatrix}1&0\\1&0\end{bmatrix}[1,0]^\top=[1,1]^\top$：每行和都是 `1`，却把一个输入复制到两条输出流，长度从 `1` 增到 `√2`。

> [!example] 四条流的两种双随机混合
> 单位矩阵 $I_4$ 让每条流保持不变；16 个元素全是 `0.25` 的矩阵把每条流变成四条流的平均。只看一个特征坐标，流值 `(1, 0, 0, 0)` 在后者下变成 `(0.25, 0.25, 0.25, 0.25)`，长度从 `1` 降到 `√(4 × 0.25²) = 0.5`。两个矩阵都满足非负、行和为 `1`、列和为 `1`。

理想双随机矩阵的 spectral norm (谱范数，即最大的长度放大倍数) 不超过 `1`。所以固定 $B_l$ 时，前向的 $B_lX_l$ 不会增大 Frobenius norm (弗罗贝尼乌斯范数，矩阵元素平方和再开方)。把 $B_l$ 视为常数，这条线性旁路在反向传回的梯度 $B_l^\top G$ 长度也不增加。

这个界的范围要说清：$B_l$ 本身随状态变化，完整导数还包含 $B_l(X_l)$ 的变化；再加上 $C_{l,t}u_{l,t}$ 分支（attention 的输出还依赖整段输入），不能把它扩大成整层输入到输出的梯度保证，也不能当作整层或全模型稳定的证明。

V4 对 $B_l$ 的原始分数取指数，再用 20 步 Sinkhorn–Knopp 迭代交替归一化行和列。官方 kernel 加了 `eps`，有限步的结果是近似双随机。映射和归一化都要算，多流也要多搬激活。一条流已满足任务质量时，标准旁路更省。

### 末端怎样收回单流

直接拼接四条流会把 LM head 的输入宽度和投影参数量都增到四倍。固定平均能保留宽度 `d`。V4-Pro 用 HyperHead 从当前状态算出非负权重，可以按位置调整各流贡献。合成的一行再按[标准块的方式](next-token-computation.md#LM%20head%20为整个词表打分)归一化并投影到词表。

### 残差连接怎样为 Q、K、V 选取早期特征？

假设早期两块的更新分别适合做 Q 和 K。普通残差只留下累加状态，两个投影仍从同一份输入出发。DeepCrossAttention (DCA，ICML 2025，论文 v2) 保留早期块各自的更新量，让 Q、K、V 各自为这些来源加权，代价是多存、多读激活。

固定词元位置 $p$。第 $\ell$ 块可用的来源包括该位置的 embedding (嵌入) $r_{0,p}$，以及之前各块的更新量 $r_{1,p},\ldots,r_{\ell-1,p}$。这些都是宽度为 `d` 的行向量。块内的三个读出模块各有一套参数，都是论文中的 Generalized Residual Network (广义残差网络，GRN) 第三种形式 GRN-v3。以 $a\in\{Q,K,V\}$ 标记其中一路，它的投影输入为

$$
\tilde x_{a,p}=\sum_{i=0}^{\ell-1}\bigl(b_{a,i}+\operatorname{ReLU}(r_{i,p}w_a)\,\mathbf 1\bigr)\odot r_{i,p}.
$$

每个来源 $i$ 有一行静态权重 $b_{a,i}$，每个特征一项。本路共用参数列 $w_a$，与每个来源向量做点积，再用 ReLU (修正线性单元) 把负数截为 0，得到随词元表示变化的标量。乘上全为 1 的行向量 $\mathbf 1$，就能把这个标量加到该来源的每个特征权重上。最后把各来源按新权重逐元素缩放，再相加。

三路读出各自归一化、投影成 Q、K、V 后，因果注意力才沿词元位置做 softmax。每块的输出也分开保留。按论文图 4，FFN 读取 Q 路的读出与注意力更新之和（再归一化），块结束时只把注意力和 FFN 两份更新相加，作为下一块可单独读取的新来源。

> [!example] 两个位置先各自混合深度，再沿位置做注意力
> 取 `ababca` 的前两个位置 `abab`、`c`。为便于手算，取单头、宽度 1，投影取恒等，省略归一化和位置变换。两个位置的「嵌入、上一块的更新量」分别设为 `(1, 0)`、`(1, 1)`。
>
> - Q 路取两来源的静态权重为 $(1,0)$，取 $w_Q=0$，只读嵌入，所以 $q_1=q_2=1$。
> - K 路的静态权重为 $(-1,0)$，取 $w_K=1$。两个位置的嵌入权重都是 $-1+\operatorname{ReLU}(1)=0$。上一块的更新量取 $0$ 时贡献 $0$，取 $1$ 时贡献 $1$，得 $k_1=0,k_2=1$。
> - V 路的静态权重为 $(1,1)$，取 $w_V=0$，两来源直接相加，得 $v_1=1,v_2=2$。
>
> 位置 2 对两个 key 打分得 `[0, 1]`，softmax 约为 `[0.269, 0.731]`，加权输出约为 `1.731`。

![DCA 在同一位置从嵌入和上一块的更新量分别构造 Q、K、V。位置 2 的 Q 对位置 1、2 的 K 打分并混合 V，得到约 1.731。](resources/dca-depth-and-position.svg)

处理完这两个位置后，本块为后续词元缓存两对自己算出的 K/V，共四个标量。用于深度读出的早期块更新量只需留到本次前向的最后一次读取，完整保留会增加暂存和读取成本。论文的 `2-DCA` 最多保留四条向量。嵌入和最近两个块的更新量单独留存，更早的块合成一条求和向量。层间共用一份历史 K/V 的情况见[数有几份独立存储的 K/V](kv-cache-and-serving-capacity.md#数有几份独立存储的%20K/V)。

DCA 论文在 One Billion Word Benchmark（LM1B）上对照 24 层模型，序列长 128，批量 2,048，使用 64 个 TPU。基线每秒训练 8.14 批，`2-DCA` 只有 5.39 批，但后者用基线 0.33 倍的时间达到了同一 perplexity (困惑度，PPL) 阈值 15.14。按表中均值折算，达标步数约为基线的 22%，最终 PPL 为 14.41。PPL 衡量模型对验证文本的预测质量，越低越好。若目标是降低每步成本，单流的每秒批数更高。

Attention Residuals (注意力残差，AttnRes) 用学到的查询向量给早期各层打分，再沿深度做 softmax。若逐层读出，就得保留原本可在反向时重算的激活，流水线并行时还要跨阶段传输。Block AttnRes 按组保留层输出的和与当前组的累计值，省下存储和传输，代价是失去组内逐层选择。Inkling 2 Small 将 48 层分成 8 组，全局注意力层分别为 Q、K、V 做三次读出。前代 Inkling Small 用标准残差，两代的宽度、注意力和专家配置也有差别，整体表现无法归因到这三次读出。

## MTP：训练时多预测一个更远的词元

> [!info] 本节配置：DeepSeek-V3，MTP 深度 `D=1`
> V4 技术报告说明其 MTP 策略和配置沿用 V3；本节按 V3 的训练公式讲解。

### V3 的 D=1 模块

在[训练章的样本](how-training-updates-parameters.md#一段文本怎样同时提供多道预测题？) `[abab, c, a, c]` 中，下一词元训练在位置 1 只监督 `c`，到位置 2 才监督后面的 `a`。multi-token prediction (多词元预测，MTP) 保留原目标，也让位置 1 的表示参与预测更远的 `a`。

V3 的做法是串接一个附加模块。对位置 `i`：

1. 主模型用最终表示 `h_i` 预测真实的 `t_{i+1}`，这是原来的目标。
2. MTP 模块把 `RMSNorm(h_i)` 和**训练样本中真实的** `RMSNorm(Emb(t_{i+1}))` 拼接成宽度 `2d` 的向量。
3. 用投影 $M_1\in\mathbb{R}^{2d\times d}$ 压回宽度 `d`，送进一个附加 Transformer 块，再经与主模型共享的 output head 预测 `t_{i+2}`。词元 embedding 也与主模型共享。

它训练的是“已知正确的下一个词元后，再预测下一个”，不是让几个互不相干的输出头对同一个前缀同时猜后面几个词。

> [!example] 同一训练串怎样多监督一次
> 沿用上文的四个词元，位置从 1 编号。
>
> - 主模型在位置 1 用 `h₁` 预测位置 2 的 `c`。
> - MTP 把 `RMSNorm(h₁)` 和 `RMSNorm(Emb(c))` 拼接、投影，经附加块预测位置 3 的 `a`。
> - 同理，位置 2 把 `RMSNorm(h₂)` 与 `RMSNorm(Emb(a))` 拼接，经同一个 MTP 模块预测位置 4 的 `c`。
>
> 标签仍取自真实语料。各位置可以并行计算，多个深度的模块则按顺序串接。
>
> ![位置 1 的 h1 与真实 c 词元 embedding 拼接后经附加块预测 a，位置 2 同理预测 c](resources/how-llms-mtp.svg)

### 损失怎样加进总目标

每个深度 `k` 各算一份交叉熵 $\mathcal{L}^{k}_{MTP}$。按深度平均、乘以权重 `λ` 后，加到主损失上一次：

$$
\mathcal{L}_{MTP}=\frac{\lambda}{D}\sum_{k=1}^{D}\mathcal{L}^{k}_{MTP},\qquad
\mathcal{L}_{total}=\mathcal{L}_{next}+\mathcal{L}_{MTP}.
$$

V3 取 `D = 1`，`λ` 在前 10T 训练词元为 `0.3`，之后 4.8T 为 `0.1`。附加块和词表投影会增加训练计算与激活开销。V3 报告用 15.7B 参数的基线做消融，固定主干和 1.33T 训练词元，推理只运行主干。加 MTP 后，HumanEval 的单次生成通过率（pass@1）从 20.7% 升到 26.8%。这组对照固定的是数据预算，计算紧张时仍可用单目标，把预算留给主模型或更多数据。

### 推理时 MTP 模块可以不运行

MTP 是训练目标，不要求推理时保留附加模块。推理可以只运行主模型；也可以把训练好的 MTP 模块当作 speculative decoding (推测解码) 的草稿来源：它先猜后面的词元，再由主模型一次验证。草稿怎样被接受、拒绝后哪些缓存还有效，见[推测解码怎样加速又不改变输出分布](speculative-decoding.md)。

能否用 MTP 做推测解码取决于运行时。例如 vLLM 的 MTP 路径只适用于它支持的模型族及其原生 MTP 模块（核对日期 2026-11-11）。

## 三处改动各自影响什么？

- **MoE** 让每个词元只算少数专家，降低单词元的 FFN 计算；但全部专家的权重都要存，还多了路由通信和负载均衡问题。它影响服务容量的方式见[KV 缓存怎样决定一台服务能接多少请求](kv-cache-and-serving-capacity.md)。
- **mHC** 改变层与层之间传递的残差状态形状（每个位置 `4 × d`），attention 与 FFN 仍在读出的单行上计算；它的双随机约束只给固定旁路一个范数界，不保证整个模型稳定。
- **MTP** 只在训练时增加监督；推理时可以丢掉模块，也可以拿它做推测解码的草稿。

这些改动都没有改变主线一的基本循环：输入算出最后一个位置的 logits，选出一个词元，再接回下一轮。长上下文下 attention 状态本身怎样压缩，是另一类改动，见[DeepSeek 怎样压缩长上下文的注意力状态](deepseek-compressed-attention.md)。

还可以在选出一个词元之前重复运行同一组层，见[共享一组 Transformer 层循环时，什么要重算，什么能复用？](recurrent-depth-transformers.md)。

> [!info]- 来源
> 路由分数、专家输出、批次负载、`γ = 0.01` 与两流 mHC 矩阵都是教学设定，数值按正文公式复算。
>
> - **稠密 FFN、通用 MoE 与细粒度共享专家。** Dai et al., [DeepSeekMoE, arXiv v1, §§2–4](https://arxiv.org/html/2401.06066v1#S3)，图 2 比较通用 top-2、细分专家及共享专家。稠密投影的倍数由本仓标准块的三个 SwiGLU 矩阵推得。
> - **MoE 路由与 V3 配置（MoE 一节）。** [DeepSeek-V3 Technical Report, v2, §2.1.2](https://arxiv.org/html/2412.19437v2#S2.SS1.SSS2) 支持 sigmoid 亲和度、偏置只改 top-k 选择、原分数重新归一化和 sequence-wise balance loss；[§4.2 “Model Hyper-Parameters”](https://arxiv.org/html/2412.19437v2#S4.SS2.SSS0.Px1) 给出前 3 层稠密、1 个共享 / 256 个路由 / 每词元选 8 个；[§4.2 “Training Hyper-Parameters”](https://arxiv.org/html/2412.19437v2#S4.SS2.SSS0.Px2) 记录 `γ` 调度（前 14.3T 为 0.001、最后 500B 为 0）与 `α = 0.0001`；§§4.5.2–4.5.3 讨论平衡机制。[V3 官方 Gate 实现](https://github.com/deepseek-ai/DeepSeek-V3/blob/main/inference/model.py#L576-L599) 对照原分数与偏置后的选择；教学例令 `route_scale = 1` 并省略组/节点约束。
> - **V4 路由差异（实例 callout）。** 技术报告 §§2.1、4.2.1 给出亲和度、初始层哈希路由及专家数。V4-Pro 的 `Gate.forward` 先计算亲和度，再按词元 ID 或 top-k 选择，最后取出并归一化被选专家的原分数。[V4 技术报告 v1](https://arxiv.org/html/2606.19348v1#S2.SS1) · [V4-Pro 官方实现](https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/b5968e9190ef611bbf34a7229255be88a0e937c1/inference/model.py#L546-L583)。
> - **mHC 定义与 V4 实现（mHC 一节）。** [mHC, v2](https://arxiv.org/html/2512.24880v2) §3、图 2–3 记录 27B HC 对照的损失、增益峰值和访存开销，§§4.1–4.2 定义非负双随机残差映射、谱范数界与动态参数化。[DeepSeek-V4 Technical Report, v1, §§2.2、4.2.1](https://arxiv.org/html/2606.19348v1#S2.SS2) 指定 4 流 mHC 与 20 次 Sinkhorn–Knopp 迭代。官方 [V4-Pro config](https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/main/config.json) 的 `hc_mult=4`、`hc_sinkhorn_iters=20`、`hc_eps=1e-6` 与 [V4-Pro 推理层实现](https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/a1fd202632e91bc0efe4eedb63ce554649c53997/inference/model.py)（动态映射、sigmoid / `2·sigmoid`、HyperHead）、[Sinkhorn kernel](https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro/blob/5607980f3a4b8ea0371b9f11e1848ac41f14979e/inference/kernel.py) 一致（核对 2026-11-11）。固定 `B` 的线性界与动态全层梯度的区分是本章的推论。
> - **Single-Pass mHC 的系数延后一层与访存计数。** [DeepSeek-V4.1-Flash Technical Report, v1, §2.4.1](https://arxiv.org/html/2609.19969v1)，2026-09-17，式 (6) 与 Mega-mHC 实现分析。
> - **DCA 的三路 GRN、块输出与训练时间。** Heddes et al., *DeepCrossAttention: Supercharging Transformer Residual Connections*，ICML 2025，arXiv v2（2025-07-23）。§§3.1–3.2、图 3–4 给出读出、历史缩减和块内残差。§5 表 1 给出每秒批数、达标时间和最终 PPL。正文的达标步数比例由表 1 折算。[正式出版页](https://proceedings.mlr.press/v267/heddes25a.html) · [方法与图 4](https://arxiv.org/html/2502.06785v2#S3) · [表 1](https://arxiv.org/html/2502.06785v2#S5.T1) · [Google Research 导读，2026-11-23](https://research.google/blog/supercharging-transformer-residual-connections/)。
> - **AttnRes 与 Inkling 2 Small 的分组读出。** *Attention Residuals* v1（2026-03-16），§§3.1–3.2 给出深度 softmax 和分块汇总。Inkling 2 Small 的全局层三路读出见 Hugging Face 文章 “What's new in Inkling 2 Small”，核对日期 2026-12-01。[Attention Residuals](https://arxiv.org/pdf/2603.15031v1) · [Inkling 发布说明](https://huggingface.co/blog/thinkingmachines-inkling)。
> - **MTP 与推理时的去留（MTP 一节）。** [DeepSeek-V3 Technical Report, v2, §2.2](https://arxiv.org/html/2412.19437v2#S2.SS2) 支持真实偏移词元 embedding、按深度串接、共享 embedding / output head 与 MTP loss，末段 “MTP in Inference” 说明模块可移除或用作推测解码；[§4.2](https://arxiv.org/html/2412.19437v2#S4.SS2.SSS0.Px1) 记录 `D = 1` 与 `λ` 调度，§4.5.1 给出消融。V4 report v1 §2.1 说明 MTP 策略沿用 V3。[vLLM MTP guide（核对 2026-11-11）](https://docs.vllm.ai/en/latest/features/speculative_decoding/mtp/) 限定该路径适用的模型族。
>
> 相关论文见 [AI 好文集](../../review/ai-literature-index.md)。
