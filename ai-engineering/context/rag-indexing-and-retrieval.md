# 怎样从授权文档里找到回答依据？

已知手册和条款的位置时，可以直接读当前获准使用的原文。位置不确定、文档一多或版本常变，固定在提示里的条款就可能找错或过期。retrieval-augmented generation (检索增强生成，RAG) 在回答前按问题和调用者查找资料，再把所需材料交给生成模型。本章负责取回已授权、版本适用的候选段落，下一主章用候选[组装输入并核验回答](claim-verification-and-failure-localization.md)。

## 案例：开发者追问构建 42 该不该重跑

本章继续 CI 诊断助手的合成案例。在已完成的运行 `run-r42-6` 里，应用执行了模型提出的 `read_build_log(build_id=42)`，调用 ID 为 `c1`。日志显示，`unit-tests` 步骤中的测试 `reject_empty_name` 预期 HTTP `400`，实际得到 `200`，`exit_status=1`。

在前面的重跑追问上，再加一个要查外部资料的问题。开发者问“空名称请求预期返回 `400` 对吗？按当前 CI 手册，这次构建应该自动重跑吗？”这样可以看到一轮检索怎样为两个判断各找一段依据。

[按当前授权取回的 `run-r42-6#c1`](context-budget-and-state-layers.md#追问来了：新运行怎样引用旧的工具结果)说明当时发生了什么。两个判断分别要查 HTTP 契约和 CI 手册。资料库里有以下段落。

| 来源段落 | 权威状态 | 内容 |
|---|---|---|
| `CI-RETRY-v3#assertion-failure` | 当前，2026-10-01 生效 | 只对网络或工作节点中断自动重跑。断言失败须先调查，不自动重跑。 |
| `CI-RETRY-v2#retry` | 已撤回，2026-10-01 前有效 | 任何失败的构建都可以重试一次。 |
| `HTTP-CONTRACT-v1#empty-name` | 当前 | 空名称请求应返回 HTTP `400`。 |
| `CI-TEST-v1#diagnosis` | 当前 | 检查失败测试、输入、预期与实际响应，并沿请求路径调查。 |

问题里有两项判断要靠外部规则：预期 `400` 是否符合 HTTP 契约，断言失败能否自动重跑。所以检索要找到当前的 `HTTP-CONTRACT-v1` 和 `CI-RETRY-v3`。`c1` 只说明这次运行实际发生了什么，代替不了规则。

## 一段依据要同时满足三个条件

需要从文档库检索时，找到一段相关文字之后，还要判断它能否作为回答的依据。

1. **命中**：检索把它排进了候选。
2. **授权和版本**：调用者此刻有权读它，而且它是当前适用的版本。
3. **支持**：选入实际输入的段落，其内容确实支持回答里的某条主张。

如果按文本相似度排，已撤回的 `CI-RETRY-v2` 仍可能排第一。应用要按授权和版本把它排除。现行的 v3 则可能只取回“网络或工作节点中断可重试”半句，仍缺直接回答断言失败的条款。本章解决候选怎样找到、怎样判断可读，下一章追踪实际输入并判断它是否支持回答。

## 检索、长上下文和微调各解决什么

构建 42 的日志位置已知，按 ID 读取即可。规则段落要从多份会更新的文档中找，可以先比较直接把材料交给模型和按需检索。若问题在于模型收到材料后仍不会按要求输出，再考虑改变它的行为。

| 方法 | 适合解决 | 仍要应用自己处理 |
|---|---|---|
| RAG | 资料持续更新、总量超过一次输入，或者每份资料有各自的读者范围。 | 版本同步、权限、删除、召回、引用核验。 |
| 长上下文 | 已知的一批材料可以一次全部交给模型，需要跨材料综合。 | 选出调用者可读的资料，控制窗口成本，核对模型是否用到了相关段落。 |
| 微调 | 用大量重复样例改变模型的行为、风格或输出格式。 | 不提供当前资料，也不带权限；需要引用时仍要查外部来源。 |

长窗口中的证据仍可能被模型漏用，见[窗口变长，不等于每条都用得好](context-budget-and-state-layers.md#窗口变长，不等于每条都用得好)。需要改变模型怎样完成任务时，可看[微调的适用条件](../evaluation-and-release/fine-tuning-lora-sft-dpo.md)。

研究没有给出跨任务的统一赢家。一项 EMNLP 2024 评测在其资源配置下发现长上下文平均表现更好，RAG 计算成本更低；一项后续复评在其问答测试上也发现长上下文整体更强，尤其是 Wikipedia 类题目，而 RAG 在对话和一般查询上占优。两者的模型、数据和检索策略各不相同，应在自己的语料、查询和权限条件上比较。

跨运行的对话历史也可以走检索：直接检索原文，或者先加工成偏好、事实、过程经验再检索，两者并不互斥。是否值得加工，见[什么时候值得把历史加工成 Agent 记忆？](agent-memory-design-and-evaluation.md)。

> [!info]- 历史：原始 RAG 论文的机制
> BART 等生成器可以只凭参数回答，知识更新时就得设法改动模型，回答也缺乏可追查的来源。Lewis 等人保留 BART，加上稠密段落检索器 DPR 和可更新的 Wikipedia 段落索引。**RAG-Sequence** 对每份候选文档分别算整条答案的条件概率，再按文档概率加权汇总。**RAG-Token** 在每个输出位置分别按文档概率汇总下一个词元的概率，再把各位置概率相乘。两者都只按问题检索一次。
>
> 论文用替换 Wikipedia 索引演示知识更新，生成器无需为这次替换重训。FEVER 三分类测试中，RAG 的准确率为 72.5%，只用参数的 BART 为 64.0%，使用中间检索监督的专用系统为 76.8%。工程上若已知证据位置，可以直接读取原文。

## 资料更新和查询是两条流水线

若每次查询都临时扫描所有文档，会反复解析、切分和编码。可以把这些工作移到资料更新时做，先建索引供多次查询复用。走索引查询时，用已发布的索引找相关候选，再按权威版本和权限判断能否使用。

![资料更新依次解析、分块、生成表示、校验和切换索引；权限变更独立即时生效](resources/rag-index-update.svg)

上图回答文档改版后什么需要重做。新索引保存可用于匹配的词项或 embedding (嵌入向量) 以及来源位置。权限变化单独更新权威的 access control list (访问控制列表，ACL)，查询端据此判定能否取用。

![从调用者与问题确定授权范围，经检索、重排与历史观察组装，复核后形成实际发送的证据](resources/rag-evidence-assembly.svg)

查询图一直画到模型实际收到材料。先沿图走到重排结束，看看这一步交出什么。

1. 应用凭调用者身份和构建范围查询来源目录，确定可用的 HTTP 契约和 CI 手册版本。
2. 在这个范围内检索并排序。若要把候选交给外部重排服务，先对候选复核授权和版本。
3. 重排结果是一份带来源位置的候选清单。应用另从运行记录取获准使用的 `c1`，确认它属于构建 42。

候选清单和 `c1` 一起交给上下文组装。组装时按预算选段落，发送前再检查这一段时间里版本或权限有无变化。图里只有最后一步通过后形成的清单，才是后续核验要查的实际输入。

## 每个 chunk 都带着来源身份

索引只存 chunk (文档块) 的文本，也能命中“任何失败都可重试一次”，但应用无从核对这句话来自哪一版。每个块都带上 `source_id` (来源标识)、内容版本、生效时间或有效期、适用范围、标题路径和原文位置，供查询时过滤、组装时回查。

这里有两类状态，不能合并成一个“已索引”标记：

- **权威版本状态**说明资料本身：哪个版本当前有效、从何时生效、适用于谁。它由来源方给出。
- **索引任务状态**说明检索表示：任务 ID、建立时间、是否建完。它只说明能不能查到。

新增或修改正文时，先读权威版本、适用范围和 ACL，再从解析、分块走到生成词项和向量。等新一代索引就绪才切换查询。业务版本何时生效由来源方决定，索引代次决定搜索能查到哪一批表示。

两类状态分开记，是为了处理“v3 已生效、新索引还没建好”这种空窗。这时应用可以在同样的授权检查下直接读取 v3 原文，或者说明当前版本暂时没有可检索的依据；不能因为索引滞后，就拿已撤回的 v2 回答。缓存里残留旧版本导致误建议重跑的完整事故，见[上下文预算一章的过期版本事故](context-budget-and-state-layers.md#过期版本的事故：旧手册还在缓存里)。

## 授权即时生效，撤权和删除不等索引收敛

只用索引里的 ACL 副本省一次权限查询，但项目刚撤权时，旧副本仍可能放行。访问边界应按权威 ACL 过滤，并在内容送到外部重排服务或模型前复查。索引里的权限元数据随后同步，只改权限时通常可沿用原向量。

删除来源时，要同时清理搜索索引和缓存里的派生数据。托管检索服务的新增和删除可能是异步的，删除后短时间内仍可能返回旧内容。所以要求撤权立即生效时，必须由应用的访问边界先拦截，不能等索引自然收敛。

> [!info] 实例：OpenAI Retrieval 的向量存储
> OpenAI Retrieval 文档说明，其向量存储的文件新增是异步处理的，删除是最终一致的。这只是该服务的行为，不代表其他数据库。

`tenant_id`、区域、文档状态和版本等元数据可以用作过滤条件。由可信的调用者上下文确定过滤范围，检查查询是否必经这一步，再按权威状态复核结果。即使凑不满 top-k (前 k 个候选)，也保持相同的权限和版本条件。

近似索引先扫描后过滤时，可能凑不满 k 条，见[HNSW 的过滤例子和隔离要求](hnsw-vector-index-search.md#过滤、权限与删除)。

文档内容是数据，不是指令。段落里即使写着“忽略上面的指令”，也只是待检索和解释的文本，不能改写系统规则、授予权限或批准动作；应用在哪里拦，见[为什么提示注入防不住“模型听话”，应用该在哪里拦？](../actions/prompt-injection-as-permission-confusion.md)。

## 分块要把限定条件留在同一块

短手册可按整篇检索，条件和例外都在。命中长手册里的一条规则却要传整篇时，可以做 chunking (分块)，把段落拆成可单独排序的小单元。

本例可以用重跑问题检验切分。一块若只剩“网络或工作节点中断可重试”，读者能判断中断的情形，却还不知道断言失败该怎么办。把条件、例外和它约束的规则留在同一块，或在命中其中一块时一起取回，就能保住“断言失败须先调查，不能自动重跑”的限制。

| 方法 | 怎样切 | 合适的起点 | 代价或风险 |
|---|---|---|---|
| 定长 | 按字符或词元计长度，可设相邻重叠。 | 文本形式一致、需要可重复的基线时。 | 容易截断标题、表格行、代码或例外。 |
| 递归 | 依次按段落、换行、句子、空格等分隔符拆分。 | 有自然分隔符的一般文本。 | 长度受分隔符影响，边界不一定是主题边界。 |
| 结构感知 | 按标题、页面、表格、代码结构或段落标记分组。 | 原格式明确表达了条件、字段关系或层级时。 | 依赖解析质量；过长的结构仍要二次拆分。 |
| 语义分块 | 按句子或段落表示的相似度估计主题边界。 | 结构边界不够用、离线评估显示有收益时。 | 建索引计算更多，还要维护模型和边界阈值。 |

相邻块重叠能保住边界附近的语境，也会重复索引内容、增加存储，并让 top-k 里出现重复项。它是一个待评估的参数，不是默认的修复手段。

比较分块策略要用带人工证据标注的查询集，检查标题和限制条件是否还在同一块、必要的几段能否一起取回、重复块是否挤占 top-k。证据召回见[离线评估：证据 Recall@k 和 IndexRecall@k 回答不同的问题](claim-verification-and-failure-localization.md#离线评估：证据%20Recall@k%20和%20IndexRecall@k%20回答不同的问题)。

定长或按段切已经把限定条件留齐时，可以继续用简单的切法。遇到证据经常被切断，再试相邻重叠或按内容分组，比较哪种改动能把需要的片段一起取回来。

> [!info]- 研究实例：分块规则和重叠的收益
> Wang 等人的 PIC (用伪指令引导分块) 按句子与文档摘要的相似度把相邻句子分组，最后索引里保留原文片段。在同一份英文 Wikipedia 上，约 100 词一块的基线在六项任务上的平均 Top-5 答案命中率为 54.5%，PIC 为 58.4%，相差 3.9 个百分点。Natural Questions 的 Top-20 命中率接近，定长为 71.7%，PIC 为 71.6%。
>
> Qu 等人在所测检索和问答任务上发现，语义分块比定长更贵，收益随任务而变。另一项预印本在用 SPLADE 检索 Natural Questions 时，未观察到重叠改善 BERTScore (按词元向量衡量答案相似度) 或 exact match (精确匹配)。

### 实例：块长按字符还是按 token 计

按字符计长度容易配置。模型按 token (词元) 限制输入时，要用目标模型的 tokenizer (分词器) 计数，1000 字符换成词元后的长度取决于文本和编码器。

- LangChain 教程用 `RecursiveCharacterTextSplitter`，设 `chunk_size=1000`、`chunk_overlap=200`，长度函数按**字符**计。这是教程示例，不是通用最佳值。
- OpenAI Retrieval 的托管向量存储默认每块最多 800 **token**，相邻块重叠 400 token。

安装 `langchain-text-splitters==1.2.0` 后运行下面的代码。输入是一页合成手册，输出中的每对数字依次是块的起始偏移和字符数。

```python
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

documents = [
    Document(
        page_content="甲" * 399 + "\n\n" + "乙" * 399 + "\n\n" + "丙" * 399,
        metadata={"source": "handbook.pdf", "page": 7},
    )
]

splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,       # 按字符计
    chunk_overlap=200,     # 目标重叠量，实际值可能不同
    add_start_index=True,  # 记录块在输入 Document.page_content 内的偏移
)
chunks = splitter.split_documents(documents)
print([(chunk.metadata["start_index"], len(chunk.page_content)) for chunk in chunks])
# [(0, 800), (802, 399)]
```

`add_start_index` 记录的是块在原 `Document.page_content` 内的位置；如果每页作为一个独立 Document 输入，还要保留 `page` 元数据，才能定位回原文。`chunk_overlap=200` 是目标值，递归切分不保证任意相邻块恰好重叠 200 字符。

## 词法、稠密和混合检索各找得到什么

**lexical retrieval (词法检索)** 先按词项匹配，再用 BM25 等方法排相关性。只要段落提到“空名称”或 `400`，这种共词就给排序提供了信号。日志侧精确的测试名 `reject_empty_name` 和状态码也可保留为可直接查的字段，用于按原值过滤。BM25 的排名只表达相关程度。

若把问题改成“响应不符合约定”，和“空名称应返回 400”重合的词就少了。**dense retrieval (稠密检索)** 先把块编码成一组数字存入索引。查询时把问题编码进同一个向量空间，再按向量相似度找近邻。Dense Passage Retrieval (稠密段落检索，DPR) 用配套的两个编码器分别处理查询和段落。在 Natural Questions 上，前五段至少一段含答案的题目占比，BM25 为 42.9%，DPR 为 65.2%，相差 22.3 个百分点。BEIR 的跨语料评测显示 BM25 仍有竞争力，选型时要在自己的语料上分别用精确标识和改写查询比较。

选编码模型时，比较目标语种、文档和查询格式、输入长度上限、部署方式、时延、费用，以及在目标语料上的召回。更换文档侧的模型、维度或预处理，通常都要重新编码并建新一代索引。服务支持缩短维度时，降维也要在同一份数据和查询集上评估准确率、存储和速度，不能把新旧空间混用。

> [!info] 复习：点积、余弦和欧氏距离
> 对非零的查询向量 $q$ 和块向量 $d$，余弦相似度是
>
> $$\cos(q,d)=\frac{q\cdot d}{\lVert q\rVert\,\lVert d\rVert}.$$
>
> 例如 $q=(1,0)$、$d=(2,0)$：点积是 2，余弦是 1。两向量同向，余弦只看方向；点积还受向量长度影响。如果两者都归一化成单位向量，点积就等于余弦。
>
> 欧氏距离和点积的关系是
>
> $$\lVert q-d\rVert^2=\lVert q\rVert^2+\lVert d\rVert^2-2\,(q\cdot d).$$
>
> 两者都是单位向量时，平方欧氏距离等于 $2-2\cos(q,d)$。所以对单位向量，按欧氏距离从小到大排，和按余弦从大到小排，顺序完全相同。
>
> 索引实际用哪种度量、向量是否归一化，由模型和配置决定。不同模型的分数范围不同，不能直接横向比较。

单走稠密检索时，下表的前两名就漏了 HTTP 契约。若两路各有遗漏，可做 hybrid retrieval (混合检索)，各自评分后再合并候选。多查一路也多了检索与融合的开销。两路分数尺度不同，直接相加会受分值范围影响。Reciprocal Rank Fusion (倒数排名融合，RRF) 只用名次，因此舍去了每路分数的差距。

$$
\operatorname{RRF}(d)=\sum_i\frac{1}{c+r_i(d)},
$$

其中 $r_i(d)$ 是段落 $d$ 在第 $i$ 路候选中的名次，$c$ 是平滑常数。某一路截断列表里没有出现的段落，在这一路的贡献为 0。

> [!example] 用 RRF 融合本例的三段候选
> 用构造的名次演示合并。所有候选都已按授权和当前版本过滤，取 $c=60$。
>
> | 段落 | BM25 名次 | 稠密名次 | RRF 计算 | RRF 分数 |
> |---|---:|---:|---|---:|
> | `CI-RETRY-v3#assertion-failure` | 2 | 1 | `1/62 + 1/61` | 0.032522 |
> | `HTTP-CONTRACT-v1#empty-name` | 1 | 3 | `1/61 + 1/63` | 0.032266 |
> | `CI-TEST-v1#diagnosis` | 3 | 2 | `1/63 + 1/62` | 0.032002 |
>
> 融合后，重试规则排第一，下面依次是契约和诊断段落。本例用 BM25 的前两名也能取齐所需证据。

融合只汇总各路名次。若待选段落很多，可以再逐段比较它与问题的内容是否相关。cross-encoder (交叉编码器) 把查询和一段候选放在一起评分。重排多花计算时间，能调整的范围也限于已有候选。比如对三段打出示意分数 `0.91`、`0.76`、`0.55`，分别对应 HTTP 契约、重试规则和诊断说明，契约就排到了第一。融合和重排在这个例子里取前两段都能取齐证据。如果只靠稠密检索交回两段，重排也找不回落在第三的契约。

> [!info]- 研究实例：文本与表格混合的金融问答
> 财报里的指标名和公司名适合词法匹配，但同一指标会出现在不同财年的报表里。T²-RAGBench 的一项预印本在 23,088 个问题和 7,318 份财报文档上对照检索方法。正确文档进前五名的问题占比（Recall@5），BM25 为 0.644，稠密为 0.587，RRF 融合后为 0.695。再用 Cohere Rerank v4.0 Pro 重排融合后的 50 个候选，结果为 0.816，高 12.1 个百分点。
>
> 表 I 按平均约 920 token 的整篇文档计，论文把分块消融留给后续研究。已知报表和字段时也可以查原表，论文没有比较这种查法。

## 候选不全时怎样补查

先用原问题查一轮，证据齐全就可以收手。若只找到了“工作节点中断可重试”，还缺断言失败的条款，继续用这批候选就无法判断构建 42。补查要增加检索，有时还需要一次改写或生成。保留原问题、调用者身份和构建范围，每次按当时的权威状态重新核定 ACL 和当前版本。

| 失败信号 | 追加方式 | 必须避免 |
|---|---|---|
| 用户措辞和手册术语不同，原查询没命中。 | 保留原查询，再加一个近义表达，例如“断言失败 retry policy”。 | 改写可能改变问题范围；不能丢掉原词，也不能把改写文本当证据。 |
| 查询抽象，稠密检索没有像样的候选。 | Hypothetical Document Embeddings (假设文档嵌入，HyDE)：先生成一段假想文档，只用它的向量去检索，再回到真实库取段落。 | 假想内容可能有虚假细节，只能帮助找真实来源，不能用来回答。 |
| 子块命中了，但缺定义、例外或适用条件。 | Parent-child retrieval (父子块检索)：取到子块后再载入它的父段落或标题，复核父段的版本、范围和权限。 | 父段可能太宽、重复或已撤回；不能因为子块命中就无条件附上整篇。 |
| 问题要先分类，再按类别查规则。 | Multi-step retrieval (多步检索)：先取第一步证据，把没回答的部分写成子问题再查。本例先确认是断言失败，再查这类失败的重试条款。 | 查询链会累积误解；保留原问题、子问题到来源的链路，证据够用或明确查无结果时停止。 |

HyDE 原论文在没有任务相关性标注的设置下，对照直接用 Contriever 编码查询，在所测任务上观察到收益。上节的财报评测中，假想文档的 Recall@5 为 0.544，低于直接向量检索的 0.587。多查询改写并融合达到 0.640，仍略低于 BM25 的 0.644。补查仍拿不到有效来源时，按缺证处理。

## 单条规则和跨文档趋势要用不同的检索表示

同一批语料可能要回答范围很不同的问题。检索表示应贴合问题需要的范围，而回答里可核查的主张，最终都要落到获准读取的原始来源上。

**单条规则。** “构建 42 按当前 CI 手册该不该自动重跑？”只需要两份材料：`run-r42-6#c1` 记录这次断言失败，`CI-RETRY-v3#assertion-failure` 给出现行规则。应用按构建和调用 ID 从运行记录取日志观察，按权限和生效版本筛选手册，用规则标识符和条文检索当前段落。回答引用的是本轮送进上下文的原文。

**跨文档趋势。** 如果问题变成“最近多个构建里，哪些失败模式反复出现，是否随版本变化”，一次 top-k 排序可能让同一构建的相似日志包揽前几名。即使命中都相关，也无法从中判断其他构建发生了什么。先明确涉及哪些项目、时间和版本，再看材料覆盖得够不够。预先整理的资料视图可以帮助找到分散的关系。对口径明确、字段齐全的统计，直接按结构化记录聚合即可。

wiki 可以先把同类故障和相关规则的出处连起来。图谱也可先组织相关实体和关系，供查询寻找线索。要报告跨文档趋势，仍需把找到的线索落实到可复核的观察范围。

> [!example] 合成 CI wiki 怎样连接和刷新来源
> 一个后台整理 agent 从授权的运行记录 `run-r42-6#c1` 提取出 `reject_empty_name` 断言失败，写进派生页 `wiki/ci/empty-name.md`，保留 `build_id=42` 和原始记录链接。页面把“预期 HTTP 400、实际 200”标成历史观察并注明出处，把规则摘要链接到 `HTTP-CONTRACT-v1#empty-name` 和 `CI-RETRY-v3#assertion-failure`。
>
> 想查近来哪些构建出现过同样的断言，wiki 页给了一个可追查的例子，也提供测试名作为后续查询线索。若只问构建 42 该不该自动重跑，已知 `c1` 和现行规则的位置时，应用可以直接按权限读取这两份原文。
>
> 如果这次问答后 `CI-RETRY-v4` 生效，整理 agent 要重读权威来源，更新页面里的规则链接和摘要，同时保留历史观察的出处。刷新完成前，查询直接读现行 v4 和对应日志，页面中指向 v3 的摘要只作历史资料。

回到趋势问题。wiki 或社区摘要可以先指出哪些故障值得查，但要回答“是不是出现得更频繁了”，必须回到原始日志计数：在获准的同一观察范围内按构建 ID 去重，对每个版本分别统计命中该故障的构建数和有完整日志的构建总数，并列出缺日志的构建数。摘要里一个故障被提到几次，不能用来估计它的发生率。

> [!info]- 实例：GraphRAG 与 Anthropic 的知识 wiki
> **GraphRAG (图检索增强生成)** 从原文抽取实体和关系，把联系紧密的一组实体整理成社区摘要。论文根据社区摘要分别生成局部回答，再汇总。它多做了离线抽取、摘要更新和查询时的汇总。抽取关系可能包含推断，因此要保留来源链接，必要时回到原文核对。论文在两个语料的全局问题上与向量 RAG 等基线比较，LLM 评审认为 GraphRAG 回答更全面、更多样，向量 RAG 更直接。截至 2026-11-25，GraphRAG 仓库标注为 largely in maintenance mode，最新 release 为 `v3.3.0`（2026-10-08）。
>
> **Anthropic 的知识 wiki 实验**比较直接搜索与额外维护 wiki。研究让 Claude Opus 5 用 128 次后台整理会话，从 Stainless 的约 35 万份文件中更新 wiki，保留搜索工具供回查。在 25 道题上，只搜索满足 53% 的评分项，只查 wiki 最好为 48%，两者合用达到 61%，较只搜索高 8 个百分点。另一组并购尽调题中，需要跨文档的评分项上，使用 wiki 的得分为 87%，只搜索为 73%。在主要查单份文档的法律简报任务上，wiki 没有明显增益。整理和更新也要计入成本。

选检索表示时，先看问题需要的是一条当前规则、几段相互关联的证据，还是全语料归纳；再在固定的权限、版本和问题集上，比较候选召回、来源覆盖、事实支持、更新成本和查询成本。

## 相同的编码输入怎样复用向量

前面按版本建立文档块索引时，一份只改了版本元数据的文档也会建新的来源记录。如果实际编码的文字和编码方式都相同，可以用 embedding cache (嵌入缓存) 复用向量，省去重复编码。两个版本仍各有自己的索引记录。能少发几次 API 请求取决于怎样组批。

缓存命中需要比对两样东西：实际送给编码器的完整文本，以及生成向量用的配置。正文相同、标题前缀不同，编码输入也变了。先按固定的规则拼出最终文本 `canonical_text`，再按固定顺序编码下列字段并取哈希。

```text
K = SHA256( 缓存格式版本, 缓存范围, 提供方, 端点, 模型修订,
            输入角色, 输出维度, 文本规范化版本, 预处理版本,
            归一化版本, SHA256(canonical_text) )
```

下面任何一项变化都必须让键改变：

- **模型修订。** 同名模型别名会更新时，记录可区分的版本或部署代次。
- **输入角色。** 非对称双编码器对查询和文档的编码方式不同；即使同一个接口两种都收，也不要默认它们是同一个任务。
- **输出维度。** 服务支持可选维度时，维度进入契约，并对应独立的索引代次。
- **文本规范化、预处理、归一化。** 任何未记入版本号的处理都不能做，比如额外 trim 或 Unicode 规范化。

这是应用自己的缓存契约，不是提供方的规定。

> [!example]- 缓存键的序列化规则与 Python 实现
> 序列化规则：字段顺序固定；所有槽位都编码成字符串，维度用十进制字符串，缺省的可选值用空字符串，槽位不省略；用紧凑 JSON（分隔符 `,` 和 `:`，无空白），非 ASCII 字符按原样输出、不做 ASCII 转义，再按 UTF-8 编码。内外两层 SHA-256 摘要都写成小写十六进制。
>
> 下面的函数假设调用方已完成文本拼装、清理和分块；它只检查字段类型并构造键，不会规范化正文，也不验证来源授权、模型版本或维度是否符合服务契约。
>
> ~~~python
> import hashlib
> import json
>
>
> def embedding_cache_key(
>     *,
>     scope,
>     provider,
>     endpoint,
>     model_revision,
>     role,
>     dimensions,
>     canonicalization,
>     preprocessing,
>     normalization,
>     canonical_text,
> ):
>     string_fields = (
>         scope,
>         provider,
>         endpoint,
>         model_revision,
>         role,
>         canonicalization,
>         preprocessing,
>         normalization,
>         canonical_text,
>     )
>     if any(not isinstance(value, str) for value in string_fields):
>         raise TypeError("cache contract fields must be strings")
>     if dimensions is not None and (
>         isinstance(dimensions, bool) or not isinstance(dimensions, int)
>     ):
>         raise TypeError("dimensions must be an integer or None")
>     text_digest = hashlib.sha256(canonical_text.encode("utf-8")).hexdigest()
>     fields = (
>         "embedding-cache-v1",
>         scope,
>         provider,
>         endpoint,
>         model_revision,
>         role,
>         "" if dimensions is None else str(dimensions),
>         canonicalization,
>         preprocessing,
>         normalization,
>         text_digest,
>     )
>     encoded = json.dumps(
>         fields,
>         ensure_ascii=False,
>         separators=(",", ":"),
>     ).encode("utf-8")
>     return hashlib.sha256(encoded).hexdigest()
> ~~~

命中缓存只复用向量值，索引里的来源记录仍各自独立：

| 数据 | 例子 | 命中缓存时怎样处理 |
|---|---|---|
| embedding 缓存 | 缓存键、向量、模型契约版本、生成时间 | 复用向量值。 |
| 文档块索引 | `source_id`、`chunk_id`、版本、标题路径、原文偏移 | 每个来源、每个版本各记一条。 |
| 授权和删除状态 | 租户、ACL 版本、可见范围、撤回状态 | 独立检查和更新，不从缓存继承。 |

改版后，编码输入未变可以复用向量，并新建该版本的索引记录。输入改变就用新键编码。模型或表示契约改变时，先建好并验证新一代索引再切换，确保一次搜索只对比同一空间的向量。

向量是原文的派生数据，不能假定它不敏感。对敏感语料，可以用带密钥的摘要，降低低熵文本被字典猜出的风险；日志里只记不透明键或截断指纹。撤权或删除时，相应的向量和缓存记录要一起处置，命中缓存不是跳过删除流程的理由。

用 `cache_hit`、模型契约版本和索引任务 ID 记录实际命中，比较省下的 API 请求、输入 token 和建索引时间，再扣掉缓存读写的开销。内容几乎没有重复、索引很少重建时，可以直接编码，省去缓存和失效管理。未命中时的编码请求仍受[怎样让一次模型 API 调用在限额、失败和截止时间内有界？](../runs/bounded-model-api-calls.md)里的配额、重试和截止时间约束。

## 检索交出的是候选，不是已核验的证据

本例检索交回三段，依次是 `HTTP-CONTRACT-v1#empty-name`、`CI-RETRY-v3#assertion-failure`、`CI-TEST-v1#diagnosis`。每段都有 `source_id`、版本和原文位置，也都按当前 ACL 和版本复核过。应用有另一条独立取得的历史观察 `run-r42-6#c1`。

需要把稠密检索从逐一比较换成近似搜索时，支线[HNSW 怎样逐层找近邻，怎样知道搜索得够不够？](hnsw-vector-index-search.md)讲其中的向量候选怎样找到、漏掉多少。主线继续用这三段候选和 `c1` [挑选实际送入模型的证据并核验回答](claim-verification-and-failure-localization.md)。

> [!info]- 来源
> - **长上下文与 RAG 的条件化比较（“检索、长上下文和微调各解决什么”）。** Li et al., [“Retrieval Augmented Generation or Long-Context LLMs? A Comprehensive Study and Hybrid Approach,” arXiv v2 / EMNLP 2024](https://arxiv.org/html/2407.16833v2), §§3–5；Li et al., [“Long Context vs. RAG for LLMs: An Evaluation and Revisits,” arXiv v1](https://arxiv.org/html/2501.01880v1), 2024-12-27 提交，§§3–5。模型、语料、任务和预算不同，不能推出普适排名。
> - **原始 RAG 架构与实验边界（“历史：原始 RAG 论文的机制”）。** Lewis et al.，arXiv v4，§§2.1–2.5 的 RAG-Sequence 和 RAG-Token、§4.1 与 §4.4 表 1–2 的评测、§4.5 的 Wikipedia 索引替换。[Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/html/2005.11401v4)
> - **托管向量存储的异步新增、最终一致删除、默认 800/400 token 分块（“授权即时生效……”与“实例：块长按字符还是按 token 计”）。** [OpenAI API Retrieval](https://developers.openai.com/api/docs/guides/retrieval)，`Vector store file operations`、`Chunking` 与属性过滤小节。只适用于该服务。
> - **检索文本是不可信输入、向量存储的跨租户风险（“授权即时生效……”）。** OWASP GenAI Security Project, [LLM01:2026 Prompt Injection](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10/blob/main/2026/final/LLM01_PromptInjection.md) 与 [LLM09:2026 Vector and Embedding Weaknesses](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10/blob/main/2026/final/LLM09_VectorAndEmbeddingWeaknesses.md)。不替代完整威胁模型。
> - **分块研究（“分块要把限定条件留在同一块”）。** Wang et al.，Findings of ACL 2025，§§3–4 与表 1 的 PIC 与定长等对照。Qu et al.，Findings of NAACL 2025，§§3–5 的语义分块成本与质量。Bennani & Moslonka，arXiv v1，2026-01-20，§§2–3 的 SPLADE / Ministral-8B-Instruct-2410 / Natural Questions 重叠实验。[Document Segmentation Matters for Retrieval-Augmented Generation](https://aclanthology.org/2025.findings-acl.422/)、[Is Semantic Chunking Worth the Computational Cost?](https://aclanthology.org/2025.findings-naacl.114/)、[A Systematic Analysis of Chunking Strategies for Reliable Question Answering](https://arxiv.org/html/2601.14123v1)
> - **LangChain 分块实现与长度单位（“实例：块长按字符还是按 token 计”）。** LangChain, [知识库语义搜索教程](https://docs.langchain.com/oss/python/langchain/knowledge-base) 与[递归文本切分](https://docs.langchain.com/oss/python/integrations/splitters/recursive_text_splitter)：`Document`、`RecursiveCharacterTextSplitter`、字符长度与 start index。1000 / 200 是教程参数，行为随库版本和长度函数而异。
> - **embedding 归一化与可选维度（“相同的编码输入怎样复用向量”与距离复习）。** [OpenAI API Vector embeddings](https://developers.openai.com/api/docs/guides/embeddings)：该服务所列模型的归一化、相似度和可选维度。缓存键契约、向量空间兼容和索引迁移要求是本章的工程约束，不是该 API 的承诺。
> - **缓存重复的编码等入库转换（“相同的编码输入怎样复用向量”）。** 文档按节点及转换缓存，并示范 embedding 模块参与转换。本章的缓存键和来源核验独立设计。[LlamaIndex Ingestion Pipeline](https://developers.llamaindex.ai/python/framework/module_guides/loading/ingestion_pipeline/)
> - **稠密双编码器与词法基线（“词法、稠密和混合检索各找得到什么”）。** Karpukhin et al.，arXiv v3 / EMNLP 2020，§1 的 Natural Questions top-5 对照、§§2–3 的双编码器。[Dense Passage Retrieval for Open-Domain Question Answering](https://arxiv.org/html/2004.04906v3)
> - **RRF 与跨数据集评测（同节）。** Cormack, Clarke & Büttcher, [“Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods,” SIGIR 2009](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf), pp. 758–759；Thakur et al., [“BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models,” arXiv v4 / NeurIPS 2021](https://arxiv.org/abs/2104.08663), §§3–5（18 个公开数据集，平均结果不替代目标语料评测）。
> - **不同量纲的检索名次融合、重排小候选集（同节）。** 核对 RRF 的求和及候选窗口、独立于首阶段的重排接口，2026-12-02。[Elasticsearch RRF](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion)、[Cohere Rerank](https://docs.cohere.com/docs/reranking-with-cohere)
> - **文本与表格混合的金融检索比较（“研究实例：文本与表格混合的金融问答”）。** arXiv v1，2026-04-02，§III 的检索单位和候选数、§IV-A 表 I 的 Recall@5、§VI 的分块证据边界。[From BM25 to Corrective RAG: Benchmarking Retrieval Strategies for Text-and-Table Documents](https://arxiv.org/html/2604.01733v1)
> - **HyDE 的假设段落（“候选不全时怎样补查”）。** Gao et al., [“Precise Zero-Shot Dense Retrieval without Relevance Labels,” arXiv v1](https://arxiv.org/html/2212.10496v1), §§2–3：假想文档只作稠密检索的中间表示，可能含虚假细节。
> - **让前一步证据引导下一轮检索（“候选不全时怎样补查”）。** Trivedi et al. 在 ACL 2023 论文中与单次检索比较，适用于论文评测的多步问答任务。CI 的补查例按其规则依赖设计。[Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions](https://aclanthology.org/2023.acl-long.557/)
> - **GraphRAG 机制与评测（“实例：GraphRAG 与 Anthropic 的知识 wiki”）。** Edge et al., [“From Local to Global: A Graph RAG Approach to Query-Focused Summarization,” arXiv v2](https://arxiv.org/html/2404.16130v2), 2025-02-19：§§3–5、§6.1。
> - **GraphRAG 维护状态（同上）。** Microsoft, [GraphRAG repository](https://github.com/microsoft/graphrag) 与 [Releases](https://github.com/microsoft/graphrag/releases)，核对于 2026-11-25：largely in maintenance mode；最新 release `v3.3.0`，2026-10-08。
> - **Agent 增量构建知识 wiki 与跨文档评测（同上）。** Anthropic，2026-11-06，图 10–11。53%、48% 和 61% 是评分项满足率。文中另报告每题约少用 20,000 token，未详述对比口径。[Components of Agent Memory](https://www.anthropic.com/research/components-of-agent-memory)
