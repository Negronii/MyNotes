# LangGraph 能恢复什么，又不替应用记住什么？

固定的[退款流程](run-identity-and-authoritative-state.md#退款助手的一笔退款停在了哪里？)已经能凭运行记录和检查点继续。如果许多分支都需要暂停，应用得逐一记下停在哪一步、等什么、收到答案后接哪一步。LangGraph Python 可以把这些编排步骤写成图，并由框架保存和恢复图的进度。代价是要维护图、线程和持久化后端。本章用一次故障演示图能记住什么，以及恢复退款结果仍要从账本取哪些证据。文档对照 LangGraph Python `1.2.20`，示例实跑于 `1.2.19`、Python `3.11.13`。

## 图状态、检查点和 `thread_id` 各管什么？

本例的 `StateGraph` 有三步。`prepare` 把订单观察和 `Q-204` 交给 `approve`。`approve` 等客户确认，只有确认分支才进入 `create_refund`。要记住走到哪一步，还要能找回当时各节点交出的资料。

- **state (图状态)** 是节点之间传递的数据。这里用 `observations` 列表传订单观察、方案、确认结论和写入节点返回的回执副本。
- **reducer (归并函数)** 决定新数据如何并入 state。这里 `operator.add` 拼接列表，所以 `approve` 只要返回一条确认，也能保留 `prepare` 留下的观察和方案。节点暂停或抛出异常时，没有这次返回值可追加。
- **checkpointer (检查点保存器)** 按 `thread_id`（图线程标识）保存进度。应用用原线程找回 state 和下一步待执行的节点。

应用用 `runId` 对外定位运行，另存 `thread_id` 以便框架恢复图。譬如图已走到 `create_refund`，只能据此知道框架下一步要调用哪个节点。客户确认的版本、该操作的发送意图和实际退款结果，要到应用自己的运行记录和操作账本查。[哪些记录能证明运行到了哪一步？](run-identity-and-authoritative-state.md#哪些记录能证明运行到了哪一步？)

## `interrupt()` 恢复时为什么会重跑节点？

`approve` 节点读到 `Q-204` 后，用 `interrupt()` 把待确认内容交给调用方。框架保留这个等待位置。收到答复后，应用先核对其对应的方案，再带上相同的 `thread_id` 和 `Command(resume=...)` 继续。[应用怎样保存和核验确认？](external-writes-and-reconciliation.md#确认怎样绑定一份不可变方案？)

恢复时，框架从 **`approve` 节点的开头**执行。节点会再读一次方案，走到 `interrupt()` 时拿到这次提交的答复，再把确认返回给图。框架要求 `interrupt()` 前有副作用的代码能幂等执行，因为这段代码可能再次运行。

把退款放在确认之后的单独节点，可以让 `approve` 重跑时只处理确认，但 `create_refund` 本身也可能重跑。支付方若已创建退款，而节点在返回之前失败，图里没有回执。真实的写入节点再进入时，先查 `R-204`：已保存结果就直接用原结果，发送过却没有结论就先对账。只有满足发送闸门和同键重放的条件，才考虑再发。[同键重放要满足哪些前提？](external-writes-and-reconciliation.md#同键重放要满足哪些前提？)

## 用一段可运行代码看边界

下面用同一进程中的模拟故障演示节点怎样重跑。示例做了三处简化。

- `R-204`、`K-R204` 和模拟请求都在演示开始时给定，写入节点实际运行时才建立账本条目。代码中的 `digest` 用于比较模拟请求参数。主案例另用 `plan_digest` 核对获批的方案版本。
- 模拟提供方 `FakeProvider` 在整个演示期间保留去重记录，同键同参会取回原退款 ID，同键异参会报错。
- `InMemorySaver`、模拟应用账本 `ledger` 和提供方都留在同一个进程。

下图跟踪同一 `thread_id` 的三次调用，标出图何时拿到确认与回执，模拟支付方又在何时创建退款。

~~~mermaid
%%{init: {"theme": "neutral", "sequence": {"actorMargin": 32, "width": 126, "height": 38, "mirrorActors": false, "messageFontSize": 16, "noteFontSize": 15}}}%%
sequenceDiagram
    accTitle: 同一图线程里暂停、异常与再次执行
    accDescr: approve 在恢复确认时重跑。第一次写入创建退款后节点抛异常。第二次写入按模拟去重规则取回原退款，图收到回执。
    participant A as 应用
    participant G as LangGraph
    participant P as 模拟支付方
    A->>G: 初次 graph.invoke(...)
    Note over G: prepare 追加观察和 Q-204<br/>approve 执行至 interrupt()
    G-->>A: 暂停，返回待确认方案
    A->>G: graph.invoke(<br/>Command(resume=...), config)
    Note over G: approve 从头执行，追加确认
    Note over G: create_refund 节点登记 R-204<br/>模拟账本记为 effect_in_flight
    G->>P: 第一次调用支付方<br/>幂等键 K-R204
    P-->>G: 创建并返回 re_demo_204
    G-->>A: 写入节点抛异常<br/>图已保存确认，尚无回执
    A->>G: graph.invoke(None, config)
    G->>P: 写入节点重跑，再调用支付方<br/>沿用原键与参数
    P-->>G: 返回原 re_demo_204
    Note over G: 模拟账本将 R-204 记为 completed<br/>图追加 provider_receipt
    G-->>A: 返回含回执的图状态
~~~

本例的两次发送只产生一笔退款，靠的是模拟支付方的去重规则。接收方若把重试当成新操作，节点重跑就可能多退一笔。实际写入结果不明时，重进节点须先查 `R-204`，按前文的发送和对账规则处理。

> [!example]- 可运行代码：LangGraph Python（无密钥，实跑于 1.2.19）
>
> ```python
> from hashlib import sha256
> from importlib.metadata import version
> import json
> from operator import add
> from typing import Annotated, Any, TypedDict
> from langgraph.checkpoint.memory import InMemorySaver
> from langgraph.graph import END, START, StateGraph
> from langgraph.types import Command, interrupt
>
> run_id, thread_id = "run-o73-1", "lg-thread-run-o73-1"
> operation_id, key = "R-204", "K-R204"
> params = {"account": "acct-M9", "charge": "P-73", "amount": 2000,
>           "currency": "usd", "metadata": {"operation_id": operation_id}}
> digest = sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()
>
> class State(TypedDict):
>     observations: Annotated[list[dict[str, Any]], add]
>
> class FakeProvider:
>     """模拟接收方：同键同参返回原退款，同键异参拒绝。"""
>     def __init__(self): self.requests, self.created = 0, {}
>     def create_refund(self, idem_key, body_digest):
>         self.requests += 1
>         if idem_key in self.created:
>             old_digest, refund_id = self.created[idem_key]
>             if old_digest != body_digest: raise ValueError("same key, different params")
>             return refund_id
>         self.created[idem_key] = (body_digest, "re_demo_204")
>         return "re_demo_204"
>
> provider, ledger = FakeProvider(), {}
> stats, crash_once = {"approval_node": 0, "side_effect_node": 0}, [True]
>
> def prepare(_):
>     return {"observations": [
>         {"kind": "evidence", "source_call_id": "call-r1", "order": "O-73",
>          "charge": "P-73", "refundable": 2000, "currency": "usd"},
>         {"kind": "plan", "plan_id": "Q-204", "params": params,
>          "operation_id": operation_id, "idempotency_key": key}]}
>
> def approve(state):
>     stats["approval_node"] += 1
>     plan = next(x for x in state["observations"] if x["kind"] == "plan")
>     answer = interrupt({"run_id": run_id, "plan_id": plan["plan_id"],
>                         "params": plan["params"]})
>     return {"observations": [{"kind": "confirmation", "decision": answer["decision"]}]}
>
> def route(state):
>     decision = next(x for x in reversed(state["observations"])
>                     if x["kind"] == "confirmation")["decision"]
>     return "create_refund" if decision == "confirm" else END
>
> def create_refund(_):
>     stats["side_effect_node"] += 1
>     ledger.setdefault(operation_id, {"digest": digest, "status": "effect_in_flight"})
>     if ledger[operation_id]["digest"] != digest: raise ValueError("operation params changed")
>     refund_id = provider.create_refund(key, digest)
>     if crash_once[0]:
>         crash_once[0] = False
>         raise RuntimeError("simulated crash after provider commit")
>     ledger[operation_id] = {"digest": digest, "status": "completed", "refund_id": refund_id}
>     return {"observations": [{"kind": "provider_receipt", "operation_id": operation_id,
>                               "refund_id": refund_id}]}
>
> builder = StateGraph(State)
> builder.add_node("prepare", prepare).add_node("approve", approve)
> builder.add_node("create_refund", create_refund)
> builder.add_edge(START, "prepare").add_edge("prepare", "approve")
> builder.add_conditional_edges("approve", route, {"create_refund": "create_refund", END: END})
> builder.add_edge("create_refund", END)
> graph = builder.compile(checkpointer=InMemorySaver())
> config = {"configurable": {"thread_id": thread_id}}
>
> paused = graph.invoke({"observations": []}, config)
> print(f"langgraph_version={version('langgraph')} run_id={run_id} thread_id={thread_id}")
> print(f"interrupt_pauses={len(paused.get('__interrupt__', []))} "
>       f"approval_node_runs_after_pause={stats['approval_node']}")
> try:
>     graph.invoke(Command(resume={"decision": "confirm"}), config)
> except RuntimeError as error:
>     print(f"simulated_failure={error}")
> final = graph.invoke(None, config)
> print(f"approval_node_runs_total={stats['approval_node']} "
>       f"side_effect_node_runs={stats['side_effect_node']}")
> print(f"provider_requests={provider.requests} provider_refunds={len(provider.created)}")
> print(f"operation_ledger_status={ledger[operation_id]['status']} "
>       f"refund_id={ledger[operation_id]['refund_id']}")
> print("observation_kinds=" + ",".join(x["kind"] for x in final["observations"]))
> ```
>
> 实际输出：
>
> ```text
> langgraph_version=1.2.19 run_id=run-o73-1 thread_id=lg-thread-run-o73-1
> interrupt_pauses=1 approval_node_runs_after_pause=1
> simulated_failure=simulated crash after provider commit
> approval_node_runs_total=2 side_effect_node_runs=2
> provider_requests=2 provider_refunds=1
> operation_ledger_status=completed refund_id=re_demo_204
> observation_kinds=evidence,plan,confirmation,provider_receipt
> ```

## 示例没有替你做什么？

要把这个暂停点用在实际退款上，图和应用要分别保留各自的恢复依据：

- **图进度。** `InMemorySaver` 随进程退出而丢失。需要跨进程恢复时，使用持久化的 checkpointer，例如数据库支持的 `PostgresSaver`，以便接手者找回同一个线程。
- **退款事实。** 应用持久保存确认、`R-204` 和发送意图，再按原规则核验才可发送。图获知取消或方案变化后，由应用检查当前状态和是否已有发送意图。[发送闸门怎样核验？](external-writes-and-reconciliation.md#发送前，闸门要核验什么？) · [客户取消后怎样收尾？](disconnect-cancel-and-user-input.md#取消请求怎样按运行进度处理？)

## middleware、`StateGraph` 和 Deep Agents 不在同一层

本例选 `StateGraph`，因为要决定具体在哪个节点等确认、失败后回哪一步。若需求只是给已有的模型—工具循环加日志或受控重试，可以用 middleware (中间件)。若还需要一套现成的计划、文件和子智能体能力，可以从 Deep Agents 的入口开始。[固定图、单主循环和 harness 怎样分工？](../actions/multi-stage-orchestration.md#固定图、单主循环和%20harness%20可以分层共存)

| 名字 | 所在包与入口 | 它是什么 | 什么时候选 |
|---|---|---|---|
| Agent middleware (智能体中间件) | `langchain.agents.create_agent(...)` 接收 `langchain.agents.middleware` 中的 middleware | 常规模型—工具循环内部的生命周期钩子，围绕模型调用或工具步骤做记录、转换、限流、guardrail (行为约束)或受控重试；底层 agent 图由 LangGraph 执行，它本身不是另一套持久化运行时 | 想在常见 agent loop 里加局部钩子 |
| `StateGraph` | `langgraph.graph.StateGraph` | 显式声明节点、条件分支、人工审批和恢复边界的图 | 需要由应用精确定义确认点、运行账本与副作用对账，例如本例 |
| Deep Agents | `from deepagents import create_deep_agent` | 更高层的 agent harness (智能体运行框架)，把计划、虚拟文件系统上下文、子智能体和长期记忆等预制能力组合起来，建立在 LangChain 与 LangGraph 之上 | 任务正好符合这些预制能力 |

## 框架恢复的是图，账本仍归应用

图恢复之后，可以继续处理原 `Q-204`、原 `R-204`。执行到写入节点时，还要确定当前是否仍有权发送。下一条支线沿用这笔退款，看[商户撤销 `g-58` 后还能做哪些事](revocation-and-reauthorization.md)。

> [!info]- 来源
>
> - **图状态与 reducer**（“图状态、检查点和 `thread_id` 各管什么”）。LangGraph，[Define and update state](https://docs.langchain.com/oss/python/langgraph/graph-api-state)，“State”“Reducers”；对照 LangGraph Python [1.2.20](https://pypi.org/project/langgraph/1.2.20/) 文档核对。
> - **中断恢复时节点从头重跑、中断前的副作用须幂等**（“`interrupt()` 恢复时为什么会重跑节点”）。LangGraph，[Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)，“Rules of interrupts”“Side effects called before interrupt must be idempotent”。
> - **按线程保存节点进度、故障续接与持久化后端**（章首、“图状态、检查点和 `thread_id` 各管什么？”和“示例没有替你做什么？”）。LangGraph，[Checkpointers](https://docs.langchain.com/oss/python/langgraph/checkpointers)，“Why use checkpointers”“Fault tolerance”与后端说明，以及 [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) 对 checkpointer 和 store 的分工。
> - **可运行示例的环境**（“用一段可运行代码看边界”）。LangGraph 1.2.19、Python 3.11.13。模拟提供方按同键同参返回原退款 ID，应用账本和检查点保存在同一个进程中。
> - **middleware 与 Deep Agents 的层次与入口所属包**（“middleware、`StateGraph` 和 Deep Agents 不在同一层”）。LangChain，[Middleware overview](https://docs.langchain.com/oss/python/langchain/middleware/overview)，“Agent loop”“Use middleware inside a LangGraph workflow”；Deep Agents，[Overview](https://docs.langchain.com/oss/python/deepagents/overview) 与 [Quickstart](https://docs.langchain.com/oss/python/deepagents/quickstart)，截至 2026-11-09 核对。
