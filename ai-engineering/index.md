# AI 工程

学会把一次模型调用做成可验证的 AI 应用。从算出一个词元的成本讲起，再看应用怎样给模型找证据、检查它提出的动作、找回中断的结果，并验证改动能否上线。

第一次读，从[一次 AI 回答经过了哪几步？](overview/how-an-ai-answer-is-produced.md)开始。持续集成（CI）助手只拿到构建编号。跟着它查日志、解释失败，就能看清哪些工作由模型完成，哪些需要应用负责。

## 五条主线

### 一、模型怎样算出下一个词元，代价落在哪？

模型把文本切成词元，逐层汇集前文、加工特征，再给下一个词元打分。训练用预测损失更新参数。逐词生成时，模型重复读取历史留下的 KV cache (键值缓存)。缓存有多少条、每条多大，加上读它所需的时间，共同限定显存与并发。相同前缀还可能复用预填充计算，命中与价格取决于服务的约定。

- [模型怎样把提示词算成下一个词元？](model/next-token-computation.md)
  - 支线：[MoE、mHC 和 MTP 分别改了 Transformer 的哪一块？](model/architecture-variants.md)
- [训练怎样让这些参数变得更会预测？](model/how-training-updates-parameters.md)
- [KV 缓存怎样决定一台服务能接多少请求？](model/kv-cache-and-serving-capacity.md)
  - 支线：[DeepSeek 怎样压缩长上下文的注意力状态？](model/deepseek-compressed-attention.md)
  - 支线：[共享一组 Transformer 层循环时，什么要重算，什么能复用？](model/recurrent-depth-transformers.md)
  - 支线：[Kimi Delta Attention 怎样用一张固定矩阵读写历史？](model/kimi-delta-attention-state.md)
  - 支线：[推测解码怎样加速又不改变输出分布？](model/speculative-decoding.md)
- [重复的前缀怎样在引擎里复用，又怎样体现在 API 账单上？](model/prefix-reuse-and-prompt-caching.md)

### 二、模型每次该看见什么，才能凭证据回答？

构建日志说明发生了什么，现行手册说明下一步该做什么。应用按本次权限和输入预算挑选证据，提示词约定模型能据此推断到哪里。回答交付前，逐条核对引用及其支持的结论，缺证据就说明缺什么。答错时依次查原始资料、检索候选、实际输入与回答。

- [模型这次能看见什么，提示词该怎样写成可验收的契约？](context/model-input-and-prompt-contract.md)
  - 支线：[简单提示失败后，怎样选择并评估提示技巧？](context/prompting-techniques-after-failure.md)
- [每次调用的上下文预算该怎样分配，哪些状态必须留在应用里？](context/context-budget-and-state-layers.md)
  - 支线：[Claude Code、Codex、Devin 和 Cursor 怎样恢复同一条任务事实？](context/coding-agent-task-recovery.md)
- [怎样从授权文档里找到回答依据？](context/rag-indexing-and-retrieval.md)
  - 支线：[HNSW 怎样逐层找近邻，怎样知道搜索得够不够？](context/hnsw-vector-index-search.md)
- [回答写好后，怎样逐条核对证据，答错时又怎样找到坏掉的一环？](context/claim-verification-and-failure-localization.md)
- [什么时候值得把历史加工成 Agent 记忆？](context/agent-memory-design-and-evaluation.md)

### 三、模型提出的动作，应用凭什么放行？

步骤能预先确定时，程序可以直接编排。需要模型决定下一步时，应用收到的是一个动作提议。以创建工单为例，应用检查本轮能用的工具、调用者权限、凭据的用途与范围、获批的草稿和执行环境。工具返回的文字作为资料使用，动作仍须由本轮任务和授权共同允许。

- [什么时候该让模型决定下一步？](actions/when-the-model-decides.md)
- [模型“调用工具”时实际发生了什么，工具契约该怎样设计？](actions/tool-calls-are-requests.md)
  - 支线：[MCP 2026-07-28 怎样把工具从发现接到有权限的执行？](actions/mcp-protocol.md)
- [模型提出 `create_issue` 后，应用要过哪几道关才能放行？](actions/authorization-gates-for-actions.md)
  - 支线：[模型选到 shell 或文件工具后，由谁决定能否执行？](actions/coding-agent-harness.md)
- [为什么提示注入防不住“模型听话”，应用该在哪里拦？](actions/prompt-injection-as-permission-confusion.md)
- [多阶段 AI 任务该按什么结构组织，怎样知道它在原地打转？](actions/multi-stage-orchestration.md)

### 四、动作执行到一半出事，怎样既不丢结果也不重复？

应用持久保存运行和可补投的唤醒。最终送达依赖发布器持续补投和消息代理恢复接收。接手时旧进程可能仍在工作，只有持有有效租约和当前执行代次的 worker 能提交状态。模型调用受限额和截止时间约束。退款发出后若超时，先按原操作查支付方。只有原参数、当前授权和对方的去重保证等条件都符合约定，才考虑同键重发。客户重连时按原运行读回状态。

- [一次 AI 运行断线或崩溃后，凭什么恢复？](runs/run-identity-and-authoritative-state.md)
- [怎样让一次模型 API 调用在限额、失败和截止时间内有界？](runs/bounded-model-api-calls.md)
- [AI 运行怎样持久受理、补投唤醒，并在接手时守住状态推进权？](runs/accepting-queuing-and-claiming-runs.md)
- [退款请求超时后，怎样查清结果而不重复退款？](runs/external-writes-and-reconciliation.md)
  - 支线：[LangGraph 能恢复什么，又不替应用记住什么？](runs/langgraph-recovery-boundaries.md)
  - 支线：[用户撤权或令牌失效后，进行中的写入怎样安全恢复？](runs/revocation-and-reauthorization.md)
- [用户断线、取消或要回答一个问题时，同一次运行怎样继续？](runs/disconnect-cancel-and-user-input.md)

### 五、改动怎样证明值得保留并上线？

先写清怎样判一份回答合格，再用同一批独立的验收任务比较候选和当前版本。线上按任务找回输入、动作与结果，用可核对的失败决定改哪一层。月报候选甲以每份成功报告为成本单位，选型结果只到合成预筛。CI 候选 B 按每个符合评估条件的诊断请求核验推理费用，已通过独立验收。放量章沿用 B，说明怎样核验容量和生产准入，以及小流量期间怎样决定放量和止损。回退后仍需核查或更正已经交付的结果。

- [“回答得好”怎样写成可检查的任务契约？](evaluation-and-release/task-contracts-and-quality-dimensions.md)
- [候选 B 比 A 好，是真改善还是抽样波动？](evaluation-and-release/holdout-acceptance-and-paired-statistics.md)
- [上线后，怎样从一条错误建议找回可修复的证据？](evaluation-and-release/production-traces-and-metric-denominators.md)
- [让助手以后不再误诊，该改提示词、工具、脚手架还是权重？](evaluation-and-release/choosing-what-to-change.md)
  - 支线：[什么时候该微调，LoRA、SFT 和 DPO 各改了什么？](evaluation-and-release/fine-tuning-lora-sft-dpo.md)
  - 支线：[训练损失怎样变成每个权重矩阵的更新？](evaluation-and-release/training-gradients-and-optimizers.md)
  - 支线：[可验证奖励怎样训练推理能力？](evaluation-and-release/reward-based-reasoning-training.md)
  - 支线：[研究里的自动改进方法，哪些证据能借到工程里？](evaluation-and-release/automated-improvement-research.md)
- [月报助手该选哪个模型，每份成功报告要花多少钱？](evaluation-and-release/model-selection-and-unit-cost.md)
- [候选版本从离线通过到全量，要经过哪些关，回滚又撤得回什么？](evaluation-and-release/deployment-rollout-and-rollback.md)

### 收尾

- [拿到一道 AI 系统设计题，怎样从风险推导出架构？](design-cases/ai-system-design-cases.md)：文档问答、退款和代码审查三道题，用五条主线的结论推导架构与发布证据。

## 论文与文章

- [AI 好文集](../review/ai-literature-index.md)——按主题查找值得读的来源，以及解释其贡献的章节。

## Reading order / 阅读顺序

### 序章

- [一次 AI 回答经过了哪几步？](overview/how-an-ai-answer-is-produced.md)

### 模型怎样算出下一个词元，代价落在哪？

- [模型怎样把提示词算成下一个词元？](model/next-token-computation.md)
- [MoE、mHC 和 MTP 分别改了 Transformer 的哪一块？](model/architecture-variants.md)
- [训练怎样让这些参数变得更会预测？](model/how-training-updates-parameters.md)
- [KV 缓存怎样决定一台服务能接多少请求？](model/kv-cache-and-serving-capacity.md)
- [DeepSeek 怎样压缩长上下文的注意力状态？](model/deepseek-compressed-attention.md)
- [共享一组 Transformer 层循环时，什么要重算，什么能复用？](model/recurrent-depth-transformers.md)
- [Kimi Delta Attention 怎样用一张固定矩阵读写历史？](model/kimi-delta-attention-state.md)
- [推测解码怎样加速又不改变输出分布？](model/speculative-decoding.md)
- [重复的前缀怎样在引擎里复用，又怎样体现在 API 账单上？](model/prefix-reuse-and-prompt-caching.md)

### 模型每次该看见什么，才能凭证据回答？

- [模型这次能看见什么，提示词该怎样写成可验收的契约？](context/model-input-and-prompt-contract.md)
- [简单提示失败后，怎样选择并评估提示技巧？](context/prompting-techniques-after-failure.md)
- [每次调用的上下文预算该怎样分配，哪些状态必须留在应用里？](context/context-budget-and-state-layers.md)
- [Claude Code、Codex、Devin 和 Cursor 怎样恢复同一条任务事实？](context/coding-agent-task-recovery.md)
- [怎样从授权文档里找到回答依据？](context/rag-indexing-and-retrieval.md)
- [HNSW 怎样逐层找近邻，怎样知道搜索得够不够？](context/hnsw-vector-index-search.md)
- [回答写好后，怎样逐条核对证据，答错时又怎样找到坏掉的一环？](context/claim-verification-and-failure-localization.md)
- [什么时候值得把历史加工成 Agent 记忆？](context/agent-memory-design-and-evaluation.md)

### 模型提出的动作，应用凭什么放行？

- [什么时候该让模型决定下一步？](actions/when-the-model-decides.md)
- [模型“调用工具”时实际发生了什么，工具契约该怎样设计？](actions/tool-calls-are-requests.md)
- [MCP 2026-07-28 怎样把工具从发现接到有权限的执行？](actions/mcp-protocol.md)
- [模型提出 `create_issue` 后，应用要过哪几道关才能放行？](actions/authorization-gates-for-actions.md)
- [模型选到 shell 或文件工具后，由谁决定能否执行？](actions/coding-agent-harness.md)
- [为什么提示注入防不住“模型听话”，应用该在哪里拦？](actions/prompt-injection-as-permission-confusion.md)
- [多阶段 AI 任务该按什么结构组织，怎样知道它在原地打转？](actions/multi-stage-orchestration.md)

### 动作执行到一半出事，怎样既不丢结果也不重复？

- [一次 AI 运行断线或崩溃后，凭什么恢复？](runs/run-identity-and-authoritative-state.md)
- [怎样让一次模型 API 调用在限额、失败和截止时间内有界？](runs/bounded-model-api-calls.md)
- [AI 运行怎样持久受理、补投唤醒，并在接手时守住状态推进权？](runs/accepting-queuing-and-claiming-runs.md)
- [退款请求超时后，怎样查清结果而不重复退款？](runs/external-writes-and-reconciliation.md)
- [LangGraph 能恢复什么，又不替应用记住什么？](runs/langgraph-recovery-boundaries.md)
- [用户撤权或令牌失效后，进行中的写入怎样安全恢复？](runs/revocation-and-reauthorization.md)
- [用户断线、取消或要回答一个问题时，同一次运行怎样继续？](runs/disconnect-cancel-and-user-input.md)

### 改动怎样证明值得保留并上线？

- [“回答得好”怎样写成可检查的任务契约？](evaluation-and-release/task-contracts-and-quality-dimensions.md)
- [候选 B 比 A 好，是真改善还是抽样波动？](evaluation-and-release/holdout-acceptance-and-paired-statistics.md)
- [上线后，怎样从一条错误建议找回可修复的证据？](evaluation-and-release/production-traces-and-metric-denominators.md)
- [让助手以后不再误诊，该改提示词、工具、脚手架还是权重？](evaluation-and-release/choosing-what-to-change.md)
- [什么时候该微调，LoRA、SFT 和 DPO 各改了什么？](evaluation-and-release/fine-tuning-lora-sft-dpo.md)
- [训练损失怎样变成每个权重矩阵的更新？](evaluation-and-release/training-gradients-and-optimizers.md)
- [可验证奖励怎样训练推理能力？](evaluation-and-release/reward-based-reasoning-training.md)
- [研究里的自动改进方法，哪些证据能借到工程里？](evaluation-and-release/automated-improvement-research.md)
- [月报助手该选哪个模型，每份成功报告要花多少钱？](evaluation-and-release/model-selection-and-unit-cost.md)
- [候选版本从离线通过到全量，要经过哪些关，回滚又撤得回什么？](evaluation-and-release/deployment-rollout-and-rollback.md)

### 收尾

- [拿到一道 AI 系统设计题，怎样从风险推导出架构？](design-cases/ai-system-design-cases.md)

## 跨域脉络

生产级 AI 应用依赖通用网络与安全机制：[HTTP 请求](../engineering-foundations/services/http-semantics-and-transport.md)解释单次交换，[轮询、SSE 与 WebSocket](../engineering-foundations/services/real-time-channels-and-resume.md)解释持续更新；[Cookie 会话与 OIDC](../engineering-foundations/services/sessions-and-browser-boundaries.md)建立身份，[租户资源授权](../engineering-foundations/services/per-request-authorization.md)决定每次操作能访问什么。聊天界面怎样应用重放事件，见前端的 [AI 聊天界面](../frontend/ui-state/streaming-ai-chat.md)。
