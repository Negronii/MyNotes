# Kimi Delta Attention 怎样用一张固定矩阵读写历史？

[全注意力的逐位置缓存](kv-cache-and-serving-capacity.md#一条请求的%20KV%20占多少显存？)随历史长度增长。可见词元从 4,096 增到 8,192 时，同一层保存的 K/V 与每步读取的条目都翻倍。如果希望用固定空间存历史，新的词元就要写进已有状态。Kimi Linear 的 Kimi Delta Attention (KDA) 是这样一种 linear attention (线性注意力)。它仍为当前词元算 Q、K 和 V，每个 attention head (注意力头) 用一张形状固定、内容不断更新的矩阵把历史交给下一个位置。

先跟一个头走完读写，再看 [Kimi Linear 怎样把这类层与逐位置缓存混用](#每步成本固定，整个模型的内存也固定吗？)。公式按 Kimi 论文用列向量。

## 怎样把按位置读取换成一张矩阵？

回想全注意力。新位置的 query $q_t$ 要对每个可见的 key $k_s$ 打分，再按权重混合 value $v_s$。位置 $s$ 从 1 到 $t$，Q/K 的宽度是 $d_k$，V 的宽度是 $d_v$。令 $p_{t,s}$ 表示把所有合法分数一起做 softmax 后取出的第 $s$ 个权重：

$$
o_t=\sum_{s=1}^{t}p_{t,s}v_s,\qquad
p_{t,s}=\frac{\exp(q_t^\top k_s/\sqrt{d_k})}
{\sum_{u=1}^{t}\exp(q_t^\top k_u/\sqrt{d_k})}.
$$

每来一个 $q_t$ 都要为各位置重新取指数并归一化，难以先把整个历史合成一张矩阵再来算这步。从一个简化版开始：直接用点积 $q_t^\top k_s$ 当权重。这样可以把共同的 $q_t$ 从和式里提出来。

$$
\sum_{s\le t}(q_t^\top k_s)\,v_s=\Bigl(\sum_{s\le t}k_s v_s^\top\Bigr)^{\!\top} q_t .
$$

> [!info] 外积和换序的小例子
> 外积 $k v^\top$ 是一个 $d_k\times d_v$ 矩阵，第 $(i,j)$ 项为 $k_iv_j$。等式成立是因为 $(k_sv_s^\top)^\top q=v_s(k_s^\top q)$，标量 $k_s^\top q$ 可以挪到向量前面。
>
> 取两个历史位置 $k_1=[1,0]^\top,v_1=[3,1]^\top$ 和 $k_2=[0,1]^\top,v_2=[0,2]^\top$，查询 $q=[1,1]^\top$。逐位置算：$1\cdot[3,1]+1\cdot[0,2]=[3,3]$。先累加矩阵：$M=k_1v_1^\top+k_2v_2^\top=\begin{bmatrix}3&1\\0&2\end{bmatrix}$，$M^\top q=[3,3]^\top$。结果相同，但第二种只需保存一张 $2\times2$ 矩阵。

括号里的矩阵可以在 query 到来前就存好，新词元只需把外积加进去。反复累加的缺点是，同一条关联会被写重。假如从空状态连续写两次上例的 $k_1,v_1$，再用 $q=k_1$ 读，就会读到 $[6,2]^\top$，比目标 $[3,1]^\top$ 大了一倍。DeltaNet 先按当前 key 读出旧关联，只把目标与读出值之差写回。Gated DeltaNet 再给每个头加一个遗忘门，整张矩阵一起衰减。若某些通道要留、另一些通道要更新，KDA 可以为每个 key 通道各算一个保留比例。

于是每层每个头只维护一张状态矩阵 $S_t\in\mathbb{R}^{d_k\times d_v}$。行对应 key 的特征坐标，列对应 value 的特征坐标；一个 key 向量乘这张矩阵，得到状态当前为这个 key 给出的 value。矩阵的形状由模型配置决定，与已处理多少词元无关。

## KDA 怎样读、写和遗忘？

每个新词元从当前层 hidden state (隐藏状态) $h_t$ 得到自己的 $q_t,k_t\in\mathbb{R}^{d_k}$ 和 $v_t\in\mathbb{R}^{d_v}$。还要给旧状态的每一行算一个保留比例 $\alpha_t$，并给当前头算一个写入强度 $\beta_t$，取值都在 0 到 1 之间。

$S_{t-1}$ 是处理当前词元前收到的矩阵。先让旧关联按行衰减，再用当前 key 问「此时已经能读回多少目标 value」。把差值写回后，才让当前 query 从更新过的矩阵读取本头输出。

$$
\begin{aligned}
\widetilde S_t &= \operatorname{diag}(\alpha_t)\,S_{t-1} &&\text{遗忘：逐行衰减旧状态}\\
\widehat v_t &= \widetilde S_t^\top k_t &&\text{检查：状态对当前 key 预测出的 value}\\
e_t &= v_t-\widehat v_t &&\text{误差：预测差多少}\\
S_t &= \widetilde S_t+\beta_t\,k_t e_t^\top &&\text{写入：沿当前 key 方向修正}\\
o_t &= S_t^\top q_t &&\text{读取：query 从新状态读出}
\end{aligned}
$$

$\operatorname{diag}(\alpha_t)$ 把门值放在对角线上，左乘矩阵时第 $i$ 行就乘自己的保留比例。外积 $k_te_t^\top$ 则把第 $i$ 行的修正写成 $k_{t,i}$ 倍的误差向量，再由 $\beta_t$ 控制写多少。若旧状态经衰减后已能为 $k_t$ 读出 $v_t$，差值是零，这一步就无需再写。这个做法叫 delta rule (增量规则)。

$S_t$ 交给本层的下一位置，$o_t$ 则在当前位置继续经过 RMSNorm、输出门和输出投影，加回残差流。下一词元分数仍由最后的[词表头](next-token-computation.md#LM%20head%20为整个词表打分)产生。

> [!info]- 实例：Kimi Linear 的 Q、K、V 从哪里来？
> 官方 Transformers 实现先分别投影，再让每路经过带 SiLU 的 short convolution (短卷积)。递归内核对 Q、K 做 L2 归一化，即除以向量长度。参考内核默认再给 Q 乘 $d_k^{-1/2}$，正文将这一步并入 $q_t$。

## 二维例子：一次写入怎样改变状态？

下面用两维 key 和两维 value 手算一次更新。数值是教学选择，不是模型参数或真实词元表示。

$$
S_0=\begin{bmatrix}2&0\\4&6\end{bmatrix},\quad
k=\begin{bmatrix}1\\0\end{bmatrix},\quad
v=\begin{bmatrix}3\\1\end{bmatrix},\quad
\alpha=\begin{bmatrix}0.5\\1\end{bmatrix},\quad
\beta=0.5.
$$

本次 query 也取 $q=[1,0]^\top$，所以用 key 检查和用 query 读取时都取矩阵第一行。旧状态第一行先由 $[2,0]$ 衰减为 $[1,0]$。读到的 $\widehat v=[1,0]^\top$ 离目标差 $[2,1]^\top$，按半份误差写回就是在第一行加 $[1,0.5]$。第二行保留 $[4,6]$。下图把这一步及不同写入规则的结果画在同一个 value 平面。

![KDA 二维例子：S0 按 α 逐行缩放为 S̃，用 k 读回 v̂=(1,0)，误差 e=(2,1)，β=0.5 的外积写入与 S̃ 相加得 S1，q 读出 o=(2,0.5)；下方对比 β=1 和纯累加](resources/kda-delta-update-2d.svg)

半份写入后重读得到 $[2,0.5]^\top$，正好从预测向目标 $[3,1]^\top$ 走了一半。$\beta=1$ 时写入整份误差，在这个单位 key 上恰好读回 $v$。若仍用最初的外积累加 $\widetilde S+kv^\top$，就会读到 $[4,1]^\top$，超过目标的第一个坐标。

第一行是“第一个 key 坐标对应的 value 关联”，不是第一个历史词元。状态里没有词元位置索引可以回查。

## 为什么这次写入像一步梯度下降？

上例的写入看起来像在对预测关联做一次纠偏。固定当前这对 key 与 value，把衰减后的状态当成待更新的变量，再为它定义局部重建误差。这里求梯度是为了看清这一项写入的方向，真正前向直接用外积更新状态。

$$
\ell(\widetilde S_t)=\frac12\bigl\|\widetilde S_t^\top k_t-v_t\bigr\|_2^2 .
$$

> [!info] 对矩阵求一次梯度
> 令残差 $r=\widetilde S_t^\top k_t-v_t\in\mathbb{R}^{d_v}$，它的第 $j$ 个分量是 $r_j=\sum_i \widetilde S_{ij}k_i-v_j$，损失 $\ell=\frac12\sum_j r_j^2$。矩阵元素 $\widetilde S_{ij}$ 只出现在 $r_j$ 里，且系数是 $k_i$，所以
>
> $$
> \frac{\partial \ell}{\partial \widetilde S_{ij}}=r_j\,k_i .
> $$
>
> 把所有 $(i,j)$ 排成矩阵，第 $(i,j)$ 项为 $k_ir_j$，正是外积 $k_tr^\top$。

因为 $r=-e_t$，梯度是

$$
\nabla_{\widetilde S_t}\ell=k_t\bigl(\widetilde S_t^\top k_t-v_t\bigr)^\top=-k_te_t^\top ,
$$

于是 $S_t=\widetilde S_t-\beta_t\nabla_{\widetilde S_t}\ell$：KDA 的写入就是以 $\beta_t$ 为步长、在局部误差上走一步梯度下降。用二维例子核对：$r=[1,0]^\top-[3,1]^\top=[-2,-1]^\top$，梯度 $kr^\top=\begin{bmatrix}-2&-1\\0&0\end{bmatrix}$，$\widetilde S-0.5\times$梯度$=\begin{bmatrix}2&0.5\\4&6\end{bmatrix}=S_1$。因为 $k$ 只有第一个坐标非零，梯度也只落在第一行。

这个类比只说明推理状态沿当前样本的误差方向做了一步在线修正。每步前向改变的是激活状态 $S_t$；训练好的投影矩阵不变，也没有对模型权重做反向传播。训练怎样更新权重是另一回事，见[训练怎样让这些参数变得更会预测？](how-training-updates-parameters.md)。

## 衰减和误差写入怎样组成可并行的 DPLR 结构？

逐词元 decode (增量解码) 天然按顺序把 $S_{t-1}$ 更新成 $S_t$。但 prefill (预填充) 有成千上万个位置，若每个都串行等上一个状态，GPU 的并行度会被浪费。能否把同一递归改写成矩阵运算，取决于状态转移的结构。

令 $D_t=\operatorname{diag}(\alpha_t)$，把误差 $e_t=v_t-(D_tS_{t-1})^\top k_t$ 代入写入式。因为 $D_t$ 是对角矩阵，$D_t^\top=D_t$：

$$
\begin{aligned}
S_t &= D_tS_{t-1}+\beta_t k_t\bigl(v_t-S_{t-1}^\top D_tk_t\bigr)^\top\\
&=\bigl[D_t-\beta_t k_t(D_tk_t)^\top\bigr]S_{t-1}+\beta_t k_tv_t^\top .
\end{aligned}
$$

方括号里的矩阵是对角衰减 $D_t$ 加一个秩一项 $-\beta_tk_t(D_tk_t)^\top$。这个外积的每一列都与 $k_t$ 成比例，最多只有一个独立方向，因此称为秩一。写入项 $\beta_tk_tv_t^\top$ 也是这样的外积。逐通道衰减与误差写入就形成了 diagonal-plus-low-rank (对角加低秩，DPLR) 结构。

把方括号记为 $A_t$，把最后的写入项记为 $B_t$。两个位置的状态更新可以提前合成一次：

$$
S_{t+1}=A_{t+1}A_tS_{t-1}+A_{t+1}B_t+B_{t+1}.
$$

同层的 $A_t$、$B_t$ 由各位置的输入投影决定。已知整段输入时，可以先组合这些转移，再作用到块起点的状态。对块内每个位置取截至它自己的那一段组合，就能一起得到多个位置的结果。论文的分块算法用对角项和秩一项来组织矩阵计算，省去逐一构造完整转移矩阵。

Kimi 的 chunkwise (分块)KDA 利用这一结构，把一段位置切成若干 chunk，在块内把连续的状态转移组合成满足因果约束的矩阵运算，并行求出块内各位置的输出和块末状态：

$$
\begin{aligned}
(S_{\text{before}},Q,K,V,\alpha,\beta)_{\text{本块}}
&\xrightarrow{\text{chunkwise 因果计算}}
(O_{\text{chunk}},S_{\text{after}}),\\
O_{\text{chunk}}
&\xrightarrow{\text{第 }\ell\text{ 层后续计算}}
H_{\text{chunk}}^{(\ell+1)},\\
S_{\text{after}}
&\xrightarrow{\text{下一 chunk}}
S_{\text{next-before}} .
\end{aligned}
$$

块内每个位置只用入块状态和同块中截至它的位置，仍满足因果约束。$O_{\text{chunk}}$ 是各位置的输出，经过归一化、门控、投影、残差和本层前馈后送往下一层。$S_{\text{after}}$ 留在同一层，供下一个块接着读写。分块代价是要暂存 Q、K、V 和中间乘积。只有一个新位置时可以直接递推。Kimi Linear 的 Transformers 实现默认本次 query 长度不超过 64 时用融合递归内核，更长时用分块内核。

## 这张矩阵能记住什么、会丢什么？

状态矩阵叠加了多次更新留下的 key–value 关联，后续 query 读到的是这些关联的线性组合。由此可以推出它的三种损失：

- **干扰。** 一次写入 $ke^\top$ 会让另一个 key $k'$ 的读出变化 $(ke^\top)^\top k'=e(k^\top k')$，还要乘写入门值。两个方向的点积越大，关联越容易被一起改动。二维例子里，再写 $[1,0]^\top$ 和另一份 value 就会继续改第一行。
- **衰减**：小于 1 的保留门持续缩小对应行，旧关联逐渐淡出。
- **容量。** $d_k\times d_v$ 个数要承载全部历史。独立的写入方向能减少互相影响，$d_k$ 维空间里最多有 $d_k$ 个两两正交的 key。不同位置的关联可以共享方向，代价是它们的值难以逐个取回。

误差 $e_t$ 只衡量当前这对 key、value 在当前状态下的预测差距；公式里没有一项能汇总“总共记住了多少”。

和其他历史表示比，取回的单位不同：全注意力按位置保留 K/V，query 可以对每个可见位置单独打分；压缩摘要和分段记忆把位置合并成条目或段，读取单位是被选中的条目；KDA 只有一张矩阵，query 读出的是组合后的关联，没有“回到第 $s$ 个词元”这种操作。它们各自能保留什么，取决于模型学到的表示和读取路径，最后一节并排对照。

## 每步成本固定，整个模型的内存也固定吗？

单头状态矩阵含 $d_kd_v$ 个数。每个词元的逐通道衰减、key 读出和外积写入都只和这张矩阵运算，所以递归路径的状态大小和单步计算量不随历史长度 $T$ 增长。全注意力每头要保留 $T(d_k+d_v)$ 个历史坐标，decode 时还要对所有可见位置打分。

以教学取值 $d_k=d_v=128$ 为例，KDA 一个头的矩阵是 16,384 个数，全注意力一个头存 $256T$ 个数。$T=64$ 时存储的数值个数相同，$T=8{,}192$ 时全注意力要存 128 倍。短于 64 个位置时，逐位置存储用的数值更少，并保留对任一位置直接打分的能力。这里假定等宽，只数单头，真实服务容量还取决于层数、头数、精度、缓存实现和并发，见[KV 缓存怎样决定一台服务能接多少请求？](kv-cache-and-serving-capacity.md)。

但“单个 KDA 矩阵固定”不等于整个模型的内存固定：

- Kimi Linear 约每 3 层 KDA 配 1 层 multi-head latent attention (多头潜注意力，MLA)。官方 Transformers 实现把展开后的 key 和 value 逐位置写入 `past_key_values`。另有[直接缓存潜变量的 MLA 实现](deepseek-compressed-attention.md#DeepSeek-V3%20的%20MLA%20怎样让每个位置只存一份潜变量？)。
- KDA 层除了递归矩阵，还缓存短卷积的状态。
- prefill 的分块计算需要临时工作区。

所以混合模型的缓存仍随长度增长，只是增长的那部分只来自少数全局层。

## 门控和 NoPE 怎样理解？

每个头的保留门有 $d_k$ 个值，分别控制 key 的各个坐标。例如四个头各需四个门值，从宽度 8 直接投影到 16 个值要 128 个权重。若先缩到宽度 4，再展开到 16，只要 $8\times4+4\times16=96$ 个权重。Kimi Linear 用这种 low-rank projection (低秩投影)，让各通道共用一份窄表示。每头的写入门只有一个值，仍直接投影。单个头的路径如下。

$$
g_t^\alpha=W_\alpha^\uparrow W_\alpha^\downarrow h_t,\qquad
\alpha_t=f_\alpha(g_t^\alpha),\qquad
\beta_t^h=\sigma\!\left((W_\beta^h)^\top h_t\right).
$$

$W_\alpha^\downarrow$ 先把当前层输入 $h_t$ 投影到较窄的中间表示，$W_\alpha^\uparrow$ 再映射到每个 key 通道的门控输入。$f_\alpha$ 是该版本的衰减变换，输出逐通道的 $\alpha_t$；参考代码还把对数步长参数和偏置送入这个变换。$W_\beta^h$ 为第 $h$ 个头产生门控 logit，经 sigmoid 成为该词元的标量 $\beta_t^h$。这些 $W$ 是训练得到的参数，每步的 $\alpha_t$、$\beta_t^h$ 是随输入变化的激活。

[带 RoPE 的 MLA](deepseek-compressed-attention.md#为什么位置%20key%20要单独缓存？) 要保留位置 key，扩展上下文时还可能要调旋转频率。Kimi Linear 在全局 MLA 层采用 NoPE (No Position Encoding，不显式加位置编码)。全局层仍能读远处位置，顺序线索则由递归更新的 KDA 和短卷积带入。论文表 5 中，同训 1.4T 词元的两组混合模型在 128K 评测上的平均分分别为 NoPE 54.5、RoPE 51.8。若全局层需要直接按相对距离调分，RoPE 仍能提供这条信号。

### 实例：各版本的门控与层组合

分块时，从块内早期位置写入的值传到较晚位置，要乘上两位置之间的保留比例。实现可以把区间连乘写成两个累计连乘的商，用倒数来缩放 key。多个接近零的系数连乘，倒数可能溢出，因此 Kimi Linear 在每个 16 词元的小块内部逐位置对计算衰减。Kimi K3 用下界为 $-5$ 的 log-decay (对数衰减)，使单步缩放系数大于 $e^{-5}\approx0.0067$。16 个系数连乘的倒数小于 $e^{80}$，在 bfloat16 (BF16) 的范围内，小块内部也能用密集矩阵乘。代价是单步遗忘幅度受限。直接逐步递归只做相乘，用不到这个倒数。

K3 的 Gated MLA（带门控的 MLA）仍给所有历史位置打分。K3.1 Pro 改用带门控的 [DeepSeek Sparse Attention (稀疏注意力，DSA)](deepseek-compressed-attention.md#DeepSeek-V3.2%20的%20DSA%20怎样按当前查询挑选位置？)，先通过索引筛出历史位置，再送入主注意力。是否更快还取决于候选数和索引开销。

| 模型资料 | 门控与层组合 | 适用范围 |
| --- | --- | --- |
| Kimi Linear 论文 v2 | $\alpha$ 由低秩的 $W_\alpha^\downarrow$、$W_\alpha^\uparrow$ 路径生成；约 3 层 KDA 配 1 层 MLA | 论文中的 Kimi Linear 架构 |
| Kimi K3 技术报告 v2 | log-decay (对数衰减)下界 $g_{\min}=-5$；69 个 KDA 层与 24 个 Gated MLA 层 | K3 报告配置 |
| Kimi K3.1 Pro 模型卡与配置 | 69 个 KDA 层与 24 个 Gated DSA 层，Gated DSA 取代了 K3 的 Gated MLA；配置仍有 $\texttt{gate\_lower\_bound}=-5.0$ | 当前 Pro 发布快照，2026-11-25 核对 |

## 全注意力、KDA、压缩摘要和分段记忆各保存什么形状的历史？

前面几种层都在一次生成内维护历史。若还想在以后的一次交互里接回过去某段记录，就可以另存可检索的分段状态。下表把这几种表示放在一起，看需要一条旧线索时能按什么粒度读、要为历史预留多少空间。

| 设计 | 长历史状态 | 当前 query 的读取单位 | 是否随输入增长 |
| --- | --- | --- | --- |
| 全注意力 KV cache | 每个位置一条 K、V | 可见的历史词元位置 | 随位置数增长 |
| KDA | 每层每头一张固定形状的 $S_t$ | 从矩阵读出与 query 匹配的关联，没有位置 ID | 矩阵本身不增长 |
| DeepSeek-V4 预览版的 Compressed Sparse Attention (压缩稀疏注意力，CSA)与 Heavily Compressed Attention (重度压缩注意力，HCA) | 每 4 或 128 个位置一条压缩摘要，另保留局部窗口 | CSA 选摘要 ID 后读取，HCA 读全部已完成摘要 | 摘要条数随输入增长 |
| MemOnce | 每 512 个输入词元保存一段 64 个末层 hidden states，记忆池可卸载到主机内存或 SSD (固态硬盘) | 每次新交互检索一次选中的段；各全注意力层从同一批状态分别生成自己的 K/V | 完整记忆池随历史增长；GPU 活动集受窗口和检索条数限制 |

CSA/HCA 的公式和容量核算见[DeepSeek 怎样压缩长上下文的注意力状态？](deepseek-compressed-attention.md)。

若把逐层 K/V 卸载到主机，取回一段时仍要搬运多层状态。MemOnce 用每段末尾的一组末层隐藏状态作为记录，并从段末状态生成索引。新输入结合近期窗口生成检索向量，从索引中找出相关的远端段，按原顺序接回近期状态。各全注意力层再分别投影出 K/V。这样少存逐层记录，代价是检索、搬运和重新投影。若历史本来就能留在显存，直接读取 K/V 可省掉这些步骤。论文表 14 的 4B 模型、32K 上下文对照里，Qwen3.5 基线的 prefill 为 0.87 秒，MemOnce 为 1.38 秒。

> [!example] MemOnce 的 GPU 活动集有多大？
> 论文 v1 的 Qwen3.5-4B 适配配置中，每 512 个原始词元取末层 64 个 hidden states（压缩率 $r=8$）。长期检索 top-K 为 64 时选中 64 段、每段 64 个状态，共 4,096 个向量；GPU 活动集另保留 1,024 个近期压缩状态。按每个状态 2,560 个坐标、每个数 2 字节：
>
> $$
> (4{,}096+1{,}024)\times2{,}560\times2=26{,}214{,}400\ \text{字节}=25\ \text{MiB}.
> $$
>
> 论文附录表 14 记为 25 MB 的活动记忆缓存，并报告 1M 词元场景下 640 MB 的 CPU/SSD 卸载记忆池；附录 B.1 另报告 4 MB 的索引矩阵常驻 GPU。模型权重、逐层解码的 KV、索引矩阵和临时工作区仍要另算。论文的从头预训练最大到 1B 参数，长时交互编程和多步工具使用尚待验证。

这些设计把每次读历史的成本分摊到不同地方。下一章保持目标模型的读写规则，再问[怎样把多个候选放进一次前向](speculative-decoding.md)，减少逐个等待的次数。跨任务时，应用该保留哪些原始记录和可核验证据，另见[什么时候值得把历史加工成 Agent 记忆](../context/agent-memory-design-and-evaluation.md)。

> [!info]- 来源
> - **KDA 的状态更新、delta rule、DPLR、分块计算、门控参数化、混合层与 NoPE（“KDA 怎样读、写和遗忘？”“为什么这次写入像一步梯度下降？”“衰减和误差写入……”“门控和 NoPE……”）：** Kimi Team, *Kimi Linear: An Expressive, Efficient Attention Architecture*, arXiv v2（2025-11-01），§2.2 对照累加、DeltaNet 和 Gated DeltaNet，§3、§3.1 给出 KDA 更新与 chunkwise 算法，§4、§5.2 与表 5 对应门控、混合结构与 NoPE 对照，§6.2、附录 B–C 对应 DPLR 与分块，[原文](https://arxiv.org/html/2510.26692v2)。
> - **Q/K/V 短卷积、L2 归一化、递归与分块 kernel 的选择（`q_len ≤ 64`）、短卷积与递归状态缓存、MLA 层的 `past_key_values`（“KDA 怎样读、写和遗忘？”“衰减和误差写入……”“每步成本固定……”）：** Kimi Linear 官方 Transformers 文件 [modeling_kimi.py](https://huggingface.co/moonshotai/Kimi-Linear-48B-A3B-Instruct/blob/d64a5299ded33ab2609617e05f6bd2cf9b6eef35/modeling_kimi.py)，固定提交 d64a5299ded33ab2609617e05f6bd2cf9b6eef35，核对日期 2026-11-25。query 默认读出缩放 $d_k^{-1/2}$ 见 [FLA 的递归实现](https://github.com/fla-org/flash-linear-attention/blob/93734255a9e38a2ac1533132998d5b5ce9b160dc/fla/ops/kda/fused_recurrent.py#L465-L474)。
> - **Kimi K3 的衰减下界与层组合（“实例：各版本的门控与层组合”）：** Kimi Team, *Kimi K3: Open Frontier Intelligence*, arXiv v2（2026-08-07），§2.1.1 lower-bounded decay，§2.1.2 与 Figure 2 层组合，[原文](https://arxiv.org/html/2607.24653v2)。
> - **Kimi K3.1 Pro 的层组合与当前配置（同上）：** Moonshot AI, [Kimi K3.1 Pro model card](https://huggingface.co/moonshotai/Kimi-K3.1-Pro/blob/80aff651e9b2d2f5b9f70f92a0a7a77054418e16/README.md) 与 [config.json](https://huggingface.co/moonshotai/Kimi-K3.1-Pro/blob/80aff651e9b2d2f5b9f70f92a0a7a77054418e16/config.json)，Hub revision 80aff651e9b2d2f5b9f70f92a0a7a77054418e16，检查日期 2026-11-25。
> - **DeepSeek-V4 预览版的压缩率、可读摘要与局部窗口（最后一节对照表）：** DeepSeek Team, *DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence*, arXiv v1（2026-04-26），§2.3，[原文](https://arxiv.org/html/2606.19348v1)。层配置与容量核算在 DeepSeek 一章。
> - **MemOnce 的分段、检索、按需生成 KV、存储核算与研究范围（最后一节）：** Nie et al., *MemOnce: A Scalable Memory Architecture for Large Language Models*, arXiv v1（2026-11-20），§3.1、§3.2、§4.1–4.2，Appendix B.1 记忆占用与索引矩阵，Appendix E.3 top-K 检索预算，Appendix F.4 Table 14 的 1M 词元活动缓存与卸载池，Limitations 研究范围，[原文](https://arxiv.org/html/2611.27973v1)。
