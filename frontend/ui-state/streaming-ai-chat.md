# AI 聊天界面怎样应用重放事件、安全渲染 Markdown，并处理停止与重试？

报表的每条更新都可以包含完整视图。聊天里的文本分片和工具结果通常只更新界面的一部分。重复应用会多出一截文字或一张工具卡，漏掉一条也可能让后续结果找不到对应的卡。本章沿一次可断线恢复的 AI 运行，说明怎样应用增量、呈现 Markdown，以及收发事件与“停止”“继续”“重试”各改变什么。[服务端持续推送时，界面怎样合并更新并从断线恢复？](streaming-updates-and-resume.md)

## 案例：先审核再建单的一轮聊天

这里换成一个独立的构建排查案例。开发者要求解释 build 42 的失败并准备缺陷单，提交前由自己审核。服务端创建持久运行 `run-r42-7`，浏览器可以断开后再回到这一轮。流程先读取日志，等草稿获批后才提交工单，若写入结果未知则等服务端核对。标识和结果均为合成数据。

客户端用服务端事件更新同一份界面记录，它叫 projection (投影)，里面有现在显示的文字、工具卡和运行状态。下表从一份空投影出发。先看 `c1` 如何从读取中变成已完成，再看审核、建单两阶段何时更新 `c2`。

| 序号与事件 | 客户端投影 | 此时不能误报什么 |
|---|---|---|
| `seq=1`：`run.status` → `running` | 本轮显示“正在检查” | 不能称为已完成 |
| `seq=2`：`assistant.delta` | 助手气泡出现“正在读取 build 42 日志” | 证据还没到，不能先写根因 |
| `seq=3`：`tool.started(c1)` | 为只读工具 `read_build_log` 建立进行中的卡片 | 重放不能再建一张卡 |
| `seq=4`：`tool.completed(c1)` | 原卡显示 `unit-tests` 的 `reject_empty_name` 预期 HTTP 400、实际 200，进程退出码 1 | 只读结果已经拿到，建单还未开始 |
| `seq=5`：`assistant.delta` | 同一气泡解释观测结果，说明正在准备草稿 | 草稿仍在生成 |
| `seq=6`：`run.status` → `awaiting_approval` | 显示已保存的仓库、标题、正文、证据摘要和审核入口 | 工单尚未创建 |
| `seq=7`：`run.status` → `running` | 审核人批准后，同一轮恢复 | `runId` 不变，序号接续 |
| `seq=8`：`tool.started(c2)` | 为写工具 `create_issue` 建立“创建缺陷单”卡片 | 卡片只表示操作开始，仍未确认建单结果 |
| `seq=9–10`：`tool.effect_unknown(c2)`、`run.status` → `effect_unknown` | 卡片与运行都显示“提交结果待对账” | 超时不等于失败，也不等于未创建 |
| `seq=11`：`tool.completed(c2)` | 同一张 `c2` 卡显示经对账确认的 `ISSUE-842` | 不新建运行或第二张卡 |
| `seq=12–13`：`assistant.delta`、`run.status` → `completed` | 同一气泡告知工单已存在，本轮结束 | 只有运行服务确认后才显示完成 |

## 四类标识各管什么？

这些事件字段是本例应用自己约定的格式，不是 Server-Sent Events (服务器发送事件，SSE)、Fetch 或 Model Context Protocol (模型上下文协议，MCP) 自带的。四类标识各管一件事：

| 标识 | 本例取值 | 管什么 | 不能拿来做什么 |
|---|---|---|---|
| `runId` | `run-r42-7` | 一次持久运行；断线、审批、对账前后不变 | 不是凭证，不授权任何操作 |
| `seq` | 1 至 13 | 该运行中客户端可见事件的顺序，用于续读和去重 | 只在同一 `runId` 内有意义 |
| `toolCallId` | `c1`、`c2` | 把模型发出的工具请求与结果配对，也是工具卡的身份 | 不是远端写操作的去重键 |
| 幂等键 | `run-r42-7:create-issue:v1` | 让远端系统识别“同一次建单” | 由运行服务使用，客户端不拼装 |

SSE 的 `id` 标记浏览器解析到的位置。JSON-RPC (基于 JSON 的远程过程调用) 请求的 `id` 配对一次请求与回复。应用仍用自己的 `(runId, seq)` 记录已经应用了哪些事件。[Last-Event-ID 只是解析位置，不是确认](streaming-updates-and-resume.md#Last-Event-ID%20只是解析位置，不是确认)

> [!info] 实例：Codex App Server 的事件怎样落到界面（CLI 0.167.0）
> 只显示最终答案时，等 item 完成后展示一次即可。若还要显示执行中的日志，工具卡已经因增量而存在，再把最终 item 当成新卡追加，就会出现两张卡。
>
> 适配器用 `threadId` 和 `turnId` 定位会话与轮次。`item/started` 带一个 item，例如一条助手消息或一次命令执行。用其中的 `item.id` 建立对应气泡或工具卡。之后按通知里的 `itemId` 把 `item/agentMessage/delta` 追加到气泡，把 `item/commandExecution/outputDelta` 追加到工具卡。收到 `item/completed` 时，用最终 item 的字段更新原来的元素，避免把全文再追加一次。
>
> 命令审批请求可按 `itemId` 关联工具卡。提交批准或拒绝时，用那次 JSON-RPC 请求的 `id` 配对答复。若应用需要支持断线重放，应把要续读的更新按自己的 `(runId, seq)` 持久化，再按[下文的重放规则](#怎样应用重放事件而不重复消息或工具卡？)提供续读和快照。

## 怎样应用重放事件而不重复消息或工具卡？

连续到达的事件可以逐条应用。但在已读到第 10 条时重放第 8 至 11 条，如果再执行第 8 条，界面就会多一张 c2 卡。若直接跳过缺少的第 8 条又会遇到第 11 条找不到卡。因此要把已应用序号和它对应的气泡、卡片一起保存，再决定下一条事件是否能用。

对同一个运行，`lastSeq=10` 约定为第 1 至 10 条都已应用。收到有效且属于这个运行的事件后，比较它与这个位置：

- **`seq === lastSeq + 1`：** 正好是下一条，应用它并推进 `lastSeq`。
- **`seq <= lastSeq`：** 重放的旧事件，忽略，投影不变。
- **`seq > lastSeq + 1`：** 跳号。先向同一个 `runId` 补读缺失的事件；服务端已不保留这段历史时，取一份内容与游标一致的新快照。补齐前，已有文本和卡片保持不变。

下图把视角拉回第 3 条，观察一次工具更新。先在顶部把当前投影和第 4 条对上，更新 c1，再以新的 `lastSeq=4` 判断后续事件。

![同一运行的快照与事件怎样更新既有投影，重复序号和序号缺口分别怎样处理](resources/streaming-ai-chat-projection.svg)

### 三种恢复起点

**界面还在，续读。** 浏览器断线前已处理到 `seq=10`，`c2` 卡显示“提交结果待对账”。只要服务端还保留后续事件，重连时就用原运行 ID 请求 `events?after=10`。第 11 条把 `ISSUE-842` 填进原来的 `c2` 卡，第 12 条补上答复，第 13 条把本轮标为完成。若重连先收到服务端重发的 `seq=8` 至 `seq=11`，忽略 8 至 10，再正常应用 11。

**界面丢了或游标过期，取一致快照。** 换了新窗口，或服务端返回 `reset`、提示事件保留期已过时，取一份完整的界面快照：当前文本、工具卡、运行状态和对应的 `lastSeq`；仍在等待审批时，还要带上待审草稿的完整预览与版本摘要。内容和序号必须来自同一次一致读取，客户端才能整体替换旧投影，再从这个序号往后读。服务端也可以在同一响应里返回当前用户有权查看的运行记录，用来呈现审批、取消和建单结果。

在图里的 `lastSeq=3`，快照须含第 2 条写的文本和第 3 条建立的 `c1` 卡。即使一个缺卡的快照通过了字段类型校验，第 4 条也找不到它要更新的卡。这时保留原投影和游标，重新核实快照与事件能否接在一起。

**缺少可恢复的投影，按可用证据显示。** 如果没有本地投影或完整快照，但服务端还保留整段历史，可以从 `seq=1` 重建。若历史也不完整，只显示能核实的运行状态。仅知道最新序号并不能找回缺的文本和工具卡。

### 逐字段校验事件

先校验事件的通用字段和各事件类型要求的数据，再核对运行 ID 和序号，最后更新投影。若第 4 条引用的卡不存在，下面的函数会在交付新投影前抛错，调用方仍持有原游标。折叠块里的 `snapshotAt3` 是从已校验的快照构造的客户端对象，网络 JSON 还要经过快照自己的结构校验。实际接入时，也要按应用协议限定文本长度和允许的状态转换。[TypeScript 能保证什么，外部数据又该怎样验证？](../javascript/typescript-guarantees-and-runtime-validation.md)

> [!example]- 代码：校验事件并按运行游标投影
> ~~~javascript
> const RUN_STATUSES = new Set([
>   "running", "awaiting_approval", "effect_unknown", "completed",
>   "failed", "rejected", "cancel_requested", "canceled"
> ]);
> const TOOL_NAMES = new Set(["read_build_log", "create_issue"]);
>
> function isRecord(value) {
>   return value !== null && typeof value === "object" && !Array.isArray(value);
> }
>
> function validateRunEvent(raw) {
>   if (!isRecord(raw) || typeof raw.runId !== "string" || !raw.runId ||
>       !Number.isSafeInteger(raw.seq) || raw.seq < 1) {
>     throw new Error("Invalid event identity");
>   }
>   switch (raw.type) {
>     case "assistant.delta":
>       if (typeof raw.text !== "string") throw new Error("Invalid text delta");
>       break;
>     case "tool.started":
>       if (typeof raw.toolCallId !== "string" || !raw.toolCallId ||
>           !TOOL_NAMES.has(raw.toolName)) throw new Error("Invalid tool start");
>       break;
>     case "tool.effect_unknown":
>       if (typeof raw.toolCallId !== "string" || !raw.toolCallId) {
>         throw new Error("Invalid unknown effect");
>       }
>       break;
>     case "tool.completed":
>       if (typeof raw.toolCallId !== "string" || !raw.toolCallId ||
>           typeof raw.summary !== "string") throw new Error("Invalid tool result");
>       break;
>     case "run.status":
>       if (!RUN_STATUSES.has(raw.status)) throw new Error("Invalid run status");
>       if (raw.status === "awaiting_approval" &&
>           (!isRecord(raw.approvalDraft) ||
>            typeof raw.approvalDraft.repositoryId !== "string" ||
>            typeof raw.approvalDraft.title !== "string" ||
>            typeof raw.approvalDraft.body !== "string" ||
>            typeof raw.approvalDraft.evidenceSummary !== "string" ||
>            typeof raw.approvalDraft.payloadHash !== "string")) {
>         throw new Error("Missing persisted approval draft");
>       }
>       break;
>     default:
>       throw new Error("Unknown event type");
>   }
>   return raw;
> }
>
> function applyRunEvent(view, raw) {
>   const event = validateRunEvent(raw);
>   if (event.runId !== view.runId) throw new Error("Wrong run");
>   if (event.seq <= view.lastSeq) return { kind: "ignore", view };
>   if (event.seq !== view.lastSeq + 1) return { kind: "catch-up", view };
>
>   const next = { ...view, lastSeq: event.seq, tools: new Map(view.tools) };
>   switch (event.type) {
>     case "assistant.delta":
>       next.assistantText += event.text;
>       break;
>     case "tool.started": {
>       const prior = next.tools.get(event.toolCallId);
>       if (prior && prior.name !== event.toolName) throw new Error("Tool ID reused");
>       if (!prior) next.tools.set(event.toolCallId, {
>         name: event.toolName, status: "running"
>       });
>       break;
>     }
>     case "tool.effect_unknown": {
>       const prior = next.tools.get(event.toolCallId);
>       if (!prior || prior.status === "completed") throw new Error("Unknown tool card");
>       next.tools.set(event.toolCallId, { ...prior, status: "effect_unknown" });
>       break;
>     }
>     case "tool.completed": {
>       const prior = next.tools.get(event.toolCallId);
>       if (!prior || prior.status === "completed") throw new Error("No pending tool card");
>       next.tools.set(event.toolCallId, {
>         ...prior, status: "completed", summary: event.summary
>       });
>       break;
>     }
>     case "run.status":
>       next.runStatus = event.status;
>       if (event.status === "awaiting_approval") {
>         next.approvalDraft = event.approvalDraft;
>       }
>       break;
>   }
>   return { kind: "applied", view: next };
> }
>
> const snapshotAt3 = {
>   runId: "run-r42-7",
>   lastSeq: 3,
>   assistantText: "正在读取 build 42 日志",
>   tools: new Map([["c1", { name: "read_build_log", status: "running" }]]),
>   runStatus: "running"
> };
> const seq4 = {
>   runId: "run-r42-7", seq: 4, type: "tool.completed", toolCallId: "c1",
>   summary: "reject_empty_name: expected HTTP 400, actual HTTP 200, exit 1"
> };
> const after4 = applyRunEvent(snapshotAt3, seq4);
> const duplicate4 = applyRunEvent(after4.view, seq4);
> const seq5 = {
>   runId: "run-r42-7", seq: 5, type: "assistant.delta",
>   text: "；reject_empty_name 预期 HTTP 400，实际返回 HTTP 200，导致 unit-tests 失败（退出码 1）。正在准备缺陷单草稿。"
> };
> const seq6 = {
>   runId: "run-r42-7", seq: 6, type: "run.status",
>   status: "awaiting_approval",
>   approvalDraft: {
>     repositoryId: "build-service",
>     title: "Build 42: reject_empty_name returned HTTP 200",
>     body: "The unit-tests check for reject_empty_name expected HTTP 400 but returned HTTP 200 (process exit 1).",
>     evidenceSummary: "Build 42 / unit-tests / reject_empty_name: expected HTTP 400; actual HTTP 200; exit 1.",
>     payloadHash: "synthetic-build-42-draft-v1"
>   }
> };
> const gap6 = applyRunEvent(after4.view, seq6);
> const after5 = applyRunEvent(gap6.view, seq5);
> const after6 = applyRunEvent(after5.view, seq6);
> const seq7 = { runId: "run-r42-7", seq: 7, type: "run.status", status: "running" };
> const after7 = applyRunEvent(after6.view, seq7);
> globalThis.projectionDemo = { snapshotAt3, after4, duplicate4, seq5, seq6, seq7, gap6, after5, after6, after7 };
> ~~~

代码末尾的演示从 `lastSeq=3` 的快照出发，依次走过各个分支（2026-11-26 在 Node 26.13.1 重跑，结果如下）：

- `after4`：`seq=4` 更新已有的 `c1` 卡，状态变为 `completed` 并附上摘要，`lastSeq` 变为 4。
- `duplicate4`：同一个 `seq=4` 再到一次，返回 `ignore`，不重复追加，`lastSeq` 仍是 4。
- `gap6`：在 `lastSeq=4` 时先收到 `seq=6`，返回 `catch-up`，投影不变。
- `after5`、`after6`：补上 `seq=5` 后文本追加、`lastSeq` 为 5；再应用同一条 `seq=6`，投影进入 `awaiting_approval` 并保存草稿。
- `after7`：`seq=7` 让运行回到 `running`。草稿作为历史仍在投影里，界面按 `runStatus` 隐藏审批入口。

### 气泡和工具卡的 key

投影里按工具调用 ID 更新 c1 的内容。交给 React 显示时，还要用稳定 key 让这次更新落到同一个卡片组件，保留诸如展开状态之类的局部值。[key 决定状态属于谁](react-update-model.md#key%20决定状态属于谁)

- 每个运行只有一个助手气泡时，气泡 key 用 `runId`；一个运行可能产生多条消息时，事件和快照里要有稳定的 `messageId`，key 改为 `(runId, messageId)`。
- 工具卡的 key 始终用 `(runId, toolCallId)`。不要用数组下标或随机值：下标会在插入时错位，随机值会让每次渲染都重建卡片。

## 不完整的 Markdown 怎样安全显示？

如果只需要字面文字，直接把累计文本写入 `textContent` 就能逐段显示。要显示代码块、列表和链接时，语法可能跨过事件边界。下面把聊天里的真实文本换成独立的三段测试输入，观察同一条消息从代码围栏未闭合，到围栏闭合、链接还缺后半截，再到出现完整链接的过程。

~~~javascript
const chunks = [
  "日志显示为：\n\n```text\n<not executed>\n",
  "```\n\n[打开链接](java",
  "script:alert(1))"
];
let accumulated = "";
const frames = [];
for (const chunk of chunks) {
  accumulated += chunk;
  frames.push(accumulated);
}
~~~

第二次显示时，`[打开链接](java` 仍以普通文字出现。第三段追加后，整条消息再解析就会产生链接。要在每次显示时从累计 Markdown 重新解析，并在交给 HTML sink (接收 HTML 字符串的接口，例如 `innerHTML`) 之前净化。否则前两次按片解析的结果拼不到同一个语法结构中。

![完整文本如何经过解析、受限 HTML 消毒与链接策略，再进入呈现边界](resources/streaming-ai-chat-rendering.svg)

图里从同一份累计 Markdown 往下读。上半张图是要呈现格式的路径，下半张图是工具摘要和无法净化时的纯文本路径。

1. **拼出完整消息。**
2. **Markdown 解析器把它转成 HTML。** 解析器只管语法，输出未经净化。
3. **HTML 净化器按允许列表保留元素和属性。** 本例允许段落、标题、强调、列表、引用、代码块和普通链接；不允许图片、表单控件、样式、脚本和新窗口属性。
4. **链接策略检查每个链接最终解析到的 URL。** 不允许的只去掉 `href`，保留链接文字。
5. **结果交给 HTML sink。**

每次重解析会随已累计的文字增加工作量。长回复可按帧合并更新，并保留纯文本作为降级。工具摘要和净化器不可用时的原始 Markdown 都走同一条纯文本路径。

### 链接策略：按最终 URL 判断，而不是看字符串前缀

链接在净化后的 DOM 里读取，再用浏览器的 `URL` 解析器算出最终目标，按写法分别检查：

- 包含用户名或密码的 URL 一律拒绝；
- `/docs/guide` 这样的站内根路径，必须解析回当前 origin；
- `//other.example/path`（协议相对地址）不在允许的写法内；
- 片段 `#...` 只能指向当前文档；
- 绝对链接只允许 HTTP(S)。

这比用字符串前缀判断“看起来像站内路径”可靠。不允许的 URL 只移除 `<a>` 的 `href`：上面拼出的“打开链接”仍然可读，但不能点击。这套允许范围是本例组件的选择，不代表所有产品都该开放相同的标签或协议。

### 实例：Marked 18.2.0 与 DOMPurify 3.4.17

下例用 Marked 解析 Markdown，再用 DOMPurify 净化。`safeMarkdown` 返回可写入 HTML 的字符串，或用 `null` 表示应退回纯文本。调用方通过 `renderAssistantMarkdown` 接好这个分支。

> [!example]- 代码：最小显示策略
> ~~~javascript
> const chatPolicy = {
>   ALLOWED_TAGS: [
>     "a", "p", "br", "em", "strong", "del", "code", "pre",
>     "blockquote", "ul", "ol", "li", "h1", "h2", "h3", "h4",
>     "h5", "h6", "hr"
>   ],
>   ALLOWED_ATTR: ["href"],
>   ALLOW_DATA_ATTR: false,
>   ALLOW_ARIA_ATTR: false
> };
>
> function allowedHref(raw) {
>   if (typeof raw !== "string" || raw.trim() !== raw || raw === "") return null;
>   try {
>     const resolved = new URL(raw, window.location.href);
>     if (resolved.username || resolved.password) return null;
>     if (raw.startsWith("/") && !raw.startsWith("//") &&
>         resolved.origin === window.location.origin) return resolved.href;
>     if (raw.startsWith("#") && resolved.origin === window.location.origin &&
>         resolved.pathname === window.location.pathname &&
>         resolved.search === window.location.search) return resolved.href;
>     if (/^https?:\/\//i.test(raw) &&
>         (resolved.protocol === "http:" || resolved.protocol === "https:")) return resolved.href;
>   } catch {
>     return null;
>   }
>   return null;
> }
>
> function safeMarkdown(source) {
>   if (typeof DOMPurify === "undefined" || !DOMPurify.isSupported) return null;
>   const generated = marked.parse(source, { async: false });
>   if (typeof generated !== "string") throw new Error("Expected synchronous HTML");
>   const sanitized = DOMPurify.sanitize(generated, chatPolicy);
>   const template = document.createElement("template");
>   template.innerHTML = sanitized;
>   template.content.querySelectorAll("a[href]").forEach((link) => {
>     const href = allowedHref(link.getAttribute("href"));
>     if (href) link.setAttribute("href", href);
>     else link.removeAttribute("href");
>   });
>   return template.innerHTML;
> }
>
> function renderAssistantMarkdown(element, source) {
>   const html = safeMarkdown(source);
>   if (html === null) {
>     element.textContent = source;
>     return;
>   }
>   element.innerHTML = html;
> }
>
> window.safeMarkdown = safeMarkdown;
> ~~~

两个库的分工：Marked 只解析 Markdown，README 明确警告它不净化输出；DOMPurify 负责净化，并允许用 `ALLOWED_TAGS`、`ALLOWED_ATTR` 替换默认的允许列表。本例列出的范围比 DOMPurify 自带的宽泛 HTML 配置更窄。

有三个使用条件会改变结论：

- DOMPurify 在不支持的旧浏览器上可能原样返回输入。示例在解析前检查 `isSupported`，否则转纯文本。
- React 若用 `dangerouslySetInnerHTML`，同样先分支处理 `null`，把原文作为普通文本子节点。HTML 路径只接净化和链接检查都完成的字符串。
- 示例在净化后对链接只执行前节允许的移除或规范化。若语法高亮器或插件会再生成标记，应让最终输出重新经过净化与链接检查。

> [!info] 复核结果（2026-11-26）
> 用 Node 26.13.1、jsdom 31.0.1、Marked 18.2.0、DOMPurify 3.4.17 重跑上面的三帧输入：第三帧 Marked 的原始输出是 `<a href="javascript:alert(1)">打开链接</a>`，经 `safeMarkdown` 后变成没有 `href` 的 `<a>打开链接</a>`；代码块内的 `<not executed>` 保持为转义文本，`class="language-text"` 因不在允许属性内被去掉。在这个环境里，`javascript:` 地址已被 DOMPurify 的默认 URI 检查移除，链接策略是第二层，额外挡住了 `//other.example/path` 和带用户名密码的地址；`/docs/guide` 和 `#sec` 被解析为当前 origin 下的绝对地址。Markdown 图片 `![img](...)` 和原始 HTML `<img src=x onerror=...>` 都没有进入输出。原稿另在 Chromium 131.0.6778.33 中拦截渲染请求，确认这些图片元素不会发出远程请求。以上只覆盖这组输入和版本，不是跨浏览器保证。

## 工具结果和卡片状态为什么不能照单全收？

上面的 `seq=4` 事件收到的是一条 `summary` 字符串。验证类型后用 `element.textContent = tool.summary` 作为字面文字显示。如果界面要把测试步骤、预期值、实际值和退出码分别排版，也应分别把字段作为文本写入。工具内容能否影响后续模型动作由服务端的权限检查决定。[为什么提示注入防不住“模型听话”，应用该在哪里拦？](../../ai-engineering/actions/prompt-injection-as-permission-confusion.md)

卡片显示什么状态，只看运行事件（`tool.started`、`tool.effect_unknown`、`tool.completed`），而不看工具返回正文里的 HTML 或 “success” 字样。渲染本身不执行任何工具请求；校验并执行工具调用是运行服务的责任，见[模型“调用工具”时实际发生了什么，工具契约该怎样设计](../../ai-engineering/actions/tool-calls-are-requests.md)。同样，界面上的成功图标不等于服务端已确认操作：`c2` 只有在收到经对账的 `seq=11` 后才显示 `ISSUE-842`。

## 停止、继续和重试分别改变什么？

收到事件只是更新界面。点按钮则可能改变服务端的一次运行。判断按钮可用、请求发送后显示什么时，要分别看连接、运行和外部操作：

- **连接状态：** 事件通道是否打开。传输层重连只恢复事件投递。
- **运行状态：** `running`、`awaiting_approval`、`effect_unknown`、`completed` 等，只来自运行服务。
- **审批与副作用状态：** 草稿是否获批、建单是否确认。

`EventSource` 连着，不代表后台运行还在进行；连接断了，也不代表运行停了。每个操作都要向运行服务发经过鉴权的请求，再按服务端状态更新界面。服务端那一侧怎样处理断线、取消和外部写入，AI 工程领域用一个退款案例讲同一套状态机：[用户断线、取消或要回答一个问题时，同一次运行怎样继续](../../ai-engineering/runs/disconnect-cancel-and-user-input.md)，以及[退款请求超时后，怎样查清结果而不重复退款](../../ai-engineering/runs/external-writes-and-reconciliation.md)。

### 继续：批准一个确切的草稿版本

`seq=6` 带来服务端保存的待审草稿。审核人看目标仓库、标题、正文和证据摘要，客户端保存该版本的摘要 `payloadHash`。这样即使批准送达前草稿已修改，服务端也能识别批准指的是上一版。代码里的 `"synthetic-build-42-draft-v1"` 为教学占位。审核内容由预览完整展示，摘要只用来比对版本。[运行记录怎样区分请求与操作身份](../../ai-engineering/runs/run-identity-and-authoritative-state.md)

![审核精确草稿后，同一持久运行怎样开始写入](resources/streaming-ai-chat-approval-effect.svg)

客户端这一侧的流程：

1. **提交 `runId` 和 `payloadHash`，不在点击时重新拼装写入内容。** `payloadHash` 只标识版本，不是身份或授权凭据。
2. **界面上的审批入口只是显示。** 客户端按投影状态、草稿版本和已知权限决定是否显示按钮，但这些字段不授予批准权。服务端受理时按权威记录核对：运行仍在 `awaiting_approval`，哈希与当前草稿一致，审批人此刻仍有权限；并用条件事务保证一个决定只被消费一次，重复、过期或针对旧版本的决定都不会再次入队。
3. **`seq=7` 要等后台真正接手。** 批准事务写入决定、`queued` 状态和唤醒记录；worker 领取运行后，客户端才收到 `seq=7` 的 `running`。事件表只列客户端可见的进度，省略了排队和领取，见[worker 怎样领取运行并取得状态推进权？](../../ai-engineering/runs/accepting-queuing-and-claiming-runs.md#worker%20怎样领取运行并取得状态推进权？)。
4. **恢复的仍是 `run-r42-7`，序号接续。** 真正发出建单请求前，运行服务还会再核对一次版本、租约、写权限和取消状态，并用稳定键 `run-r42-7:create-issue:v1` 调用远端。批准过一次，不代表以后任何时候都能直接发送。

`seq=7` 之后草稿仍作为历史留在投影里。草稿若被改动，就是一个新版本，必须重新审核。

### 重试：结果未知时先对账，不重发

建单请求超时，远端可能已经建好了工单，只是回执没回来。这时保留原来的 `c2` 卡和运行的 `effect_unknown` 状态，等运行服务按原操作身份只读对账：查到 `ISSUE-842` 后，用 `seq=11` 更新原卡片，再由 `seq=12–13` 显示最终结果。

![写入结果未知时，按原操作身份只读对账并更新原卡片](resources/streaming-ai-chat-effect-reconciliation.svg)

暂时查不到记录，不能证明旧请求以后不会到达。结果仍未知时，界面不提供“再提交一次”，也不另建一个做同样事情的运行。只有远端接口的约定能确认旧写入没有发生、已发出的请求也不可能迟到，并且用户仍想再试时，才为新尝试创建新的 `runId`；旧运行和旧卡片留作审计。

### 停止：取消请求，不是关闭连接

`AbortController.abort()` 按 Fetch 的 abort 算法结束这次 fetch 调用或响应体读取；关闭 `EventSource` 或 Fetch 的 reader，结束的也只是当前的事件通道。这些客户端操作不会替应用写入持久的取消状态，也证明不了服务端任务已停止或副作用已回滚，见[取消、超时和并发上限各自停得住什么](../javascript/cancellation-timeouts-and-concurrency.md)。

所以“停止”按钮调用运行服务的取消操作，再查询权威状态。发出取消请求后仍可能收到事件，界面保留已应用的内容，继续按服务端状态更新。取消确认前显示“正在取消”。如果用户点停止时，运行已经为建单登记了发送意图，服务端会进入 `cancel_requested` 并继续对账；在外部结果确认之前，界面不能显示“取消成功”。

| 用户操作 | 客户端做什么 | 运行身份与显示 |
|---|---|---|
| 重连 | 用最后已应用的 `seq` 续读；重放忽略，缺口补齐或重取一致快照 | 仍是 `run-r42-7`；保留已有文本和卡片 |
| 停止 | 调用运行服务的取消操作，查询权威状态 | 仍是 `run-r42-7`；确认前显示“正在取消”；已有发送意图时等对账结果 |
| 继续 | 批准未变化的持久草稿版本，恢复暂停的运行 | `runId` 与序号延续；草稿变了必须重新审核 |
| 重试 | 仅在旧操作确定未发生且不能迟到后，按用户意图创建新运行 | 新请求用新 `runId`；旧运行和旧卡片留作审计 |

普通问答同样用快照、序号、key 和 Markdown 规则。表里的审批和建单结果未知后的重试门槛，来自这个案例会修改外部系统的条件。

## 离开聊天后怎样接回来？

关掉浏览器后再回来，可以用原来的 `runId` 向运行服务读投影和游标。已确认的 `ISSUE-842` 会填回原卡片，仍在核对则恢复“提交结果待对账”。这要求后台在浏览器离线时保留运行身份、审批决定和写入结果。[一次 AI 运行断线或崩溃后，凭什么恢复？](../../ai-engineering/runs/run-identity-and-authoritative-state.md)

> [!info]- 来源
> - 快照与事件游标的一致性、续读与重连规则（“怎样应用重放事件而不重复消息或工具卡？”）：沿用[服务端持续推送时，界面怎样合并更新并从断线恢复](streaming-updates-and-resume.md)的应用层约定；本章换用独立的 AI 运行 ID 与事件序号。
> - 传输重连与请求 ID（“四类标识各管什么？”）。WHATWG，[Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html#the-last-event-id-header) 的 `Last-Event-ID` 说明，[MCP 2026-07-28 规范](https://modelcontextprotocol.io/specification/2026-07-28) 的 Overview/Base Protocol，[JSON-RPC 2.0 §4 Request Object](https://www.jsonrpc.org/specification#request_object) 的 `id` 定义。运行和投影的标识由本例应用定义。
> - Codex 的气泡、工具卡和审批怎样关联（“四类标识各管什么？”的 App Server 实例）。OpenAI，[Codex App Server](https://developers.openai.com/codex/app-server)，2026-12-01 核对，Items、Item deltas 和 Command execution approvals。CLI 0.167.0、commit `086ccc8` 的[协议 schema](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/app-server-protocol/schema/json/codex_app_server_protocol.v2.schemas.json)中 `ItemStartedNotification`、`ItemCompletedNotification`、`AgentMessageDeltaNotification` 和 `CommandExecutionOutputDeltaNotification`。
> - 权威运行记录、审批消费、发送意图、`effect_unknown` 对账与取消的状态转移（“停止、继续和重试分别改变什么？”）：[用户断线、取消或要回答一个问题时，同一次运行怎样继续](../../ai-engineering/runs/disconnect-cancel-and-user-input.md)、[退款请求超时后，怎样查清结果而不重复退款](../../ai-engineering/runs/external-writes-and-reconciliation.md)、[一次 AI 运行断线或崩溃后，凭什么恢复](../../ai-engineering/runs/run-identity-and-authoritative-state.md)（`plan_digest` 与 `request_digest` 的区分见其标识符表）。本章的 `run-r42-7`、`c1/c2`、`run-r42-7:create-issue:v1`、`ISSUE-842` 与原 AI 应用架构章的建单案例一致。
> - Marked 输出未净化（“实例：Marked 18.2.0 与 DOMPurify 3.4.17”）：[Marked 18.2.0 npm README](https://www.npmjs.com/package/marked/v/18.2.0) 的 “Warning” 与 Browser/Node 使用段，2026-11-12 核对。
> - DOMPurify 的 `sanitize`、可配置 `ALLOWED_TAGS`/`ALLOWED_ATTR`、旧浏览器不支持时原样返回（同上节）：[DOMPurify 3.4.17 README](https://github.com/cure53/DOMPurify/blob/3.4.17/README.md) 的 Basic Usage、HTML profile、configuration 与 legacy browser 各段；[3.4.17 release](https://github.com/cure53/DOMPurify/releases/tag/3.4.17)，2026-11-12 核对。
> - `dangerouslySetInnerHTML` 把字符串交给 `innerHTML`，不可信数据进入 raw HTML sink 有 XSS 风险（同上节）：[React DOM 常见组件文档，Dangerously setting the inner HTML](https://react.dev/reference/react-dom/components/common#dangerously-setting-the-inner-html)，2026-11-12 核对。
> - 工具摘要用 `textContent` 显示字面文本（“工具结果和卡片状态为什么不能照单全收？”）：[WHATWG DOM Standard，`textContent`](https://dom.spec.whatwg.org/#dom-node-textcontent)；校验与赋值逻辑是本章示例。
> - 传输取消与运行取消的区别（“停止：取消请求，不是关闭连接”）：[WHATWG DOM Standard §3 Aborting ongoing activities](https://dom.spec.whatwg.org/#aborting-ongoing-activities) 说明 signal 的取消语义由接受它的 API 定义；[Fetch Standard，abort fetch call](https://fetch.spec.whatwg.org/#abort-fetch) 处理 fetch 调用和请求/响应体。2026-11-12 核对。
> - 实测：原稿用 Node.js 26.13.0、Marked 18.2.0、DOMPurify 3.4.17 与 Chromium 131.0.6778.33 运行了完整投影序列、重复/缺口分支和浏览器渲染请求拦截；2026-11-26 用 Node 26.13.1（投影演示）与 jsdom 31.0.1 + Marked 18.2.0 + DOMPurify 3.4.17（三帧 Markdown 与链接样例）复核。测试使用模拟事件，不代表生产服务或跨浏览器保证。
