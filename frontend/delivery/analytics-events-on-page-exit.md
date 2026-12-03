# 页面离开时，分析事件怎样尽力送出，又能确认什么？

上一章用现场数据判断哪些操作慢。这样的数据先要从浏览器送到收集端。本章用两条更简单的 analytics event (分析事件)演示投递，分别记录打开报表和改变排序。这类统计可以容忍少量丢失。逐条立即发送会增加请求，等定时器批量发送又可能遇到用户先离开。下面跟着最后一批事件，从内存排队走到服务端，看看每一步留有什么证据。

案例仍从 `/reports/42?sort=recent#summary` 开始。用户点“最早优先”，地址变为 `?sort=oldest#summary`，随后在 10 秒定时器触发前点普通链接 `<a href="/help">帮助</a>`，进入新文档。报表页把 `report_opened` 和 `sort_changed` 两条事件留在内存，页面代号都是 `report_detail`。队列大小、批量和间隔是合成设计，文中实测使用 Chromium `157.0.8103.51` 和本地 Node HTTP 服务。

## 先限定采集什么、积压多少

收集端只需要知道哪种页面上发生了哪种操作。入队时先约束事件字段及其取值，再决定一批可以积压多久。

- **事件名与页面代号**只接受登记过的值：`report_opened`、`sort_changed`；`report_list`、`report_detail`。
- **每条事件只有四个字段**：事件 ID、名称、页面代号、时间戳。搜索框原文、完整 URL、用户令牌和身份字段都不进入载荷。
- **事件 ID 在入队时生成**，用 `crypto.randomUUID()` 得到 v4 UUID (通用唯一标识符)，原样放进载荷，供服务端识别同一事件的重复提交。该 API 需要安全上下文，例如 HTTPS 或本机 loopback。
- **用户退出可选采集时**，停止新入队，并清空内存里尚未发送的事件。已经交给浏览器的请求无法由这个开关撤回。

再给积压量设上界：

| 规则 | 值 | 作用 |
|---|---|---|
| 队列上限 | 200 条 | 满了丢最旧的一条，内存有界 |
| 分批门槛 | 50 条 | 积累到这个数就安排一次分批发送 |
| 定时发送 | 每 10 秒 | 不满 50 条也定期送出一批 |
| 每批请求体上限 | 8 KiB（UTF-8 编码后） | 只限条数限不住字节数，单独限制 |

每条事件字段固定、长度有界，所以任何一条单独成批都远小于 8 KiB。以后若加入自由文本字段，要重新检查字节上限，并决定超大的单条怎样处理。

案例里的队列这样变化：

| 时点 | 页面内存队列 | 接下来 |
|---|---|---|
| 打开 `/reports/42?sort=recent#summary` | `report_opened` | 尚未离开页面 |
| 点“最早优先” | `report_opened`、`sort_changed` | 第二条同样只有 ID、事件名、页面代号和时间戳，两条都还在内存 |
| 10 秒定时器前点“帮助” | 同上 | 文档变为 `hidden`，取出一批尝试发送 |

## 离页时，哪个事件还靠得住？

这两条事件原本要等下一次定时发送。若只在 `unload` 时补发，手机切到后台后可能直接结束进程，回调来不及运行。页面用 `visibilitychange` 观察可见性，变为 `hidden` 就把当时排队的一批先交出去。

- **`hidden` 不等于离开。** 它只表示页面变得不可见；切换标签页、应用进入后台时也会出现。在移动端，它往往是最后一个能可靠观察到的生命周期状态，进程之后可能被系统直接结束。
- **单页应用的路由切换通常不触发它。** 同一文档内改路由，文档仍然可见。产品若要在路由边界提交队列，应由路由层显式调用队列模块的分批函数，不能指望生命周期事件代劳。
- **`pagehide` 在浏览器隐藏当前文档以切走页面时触发。** 它的 `persisted` 为 `true` 时，页面可能进入 back-forward cache (往返缓存，BFCache)，之后还会恢复。移动端切到后台后直接结束应用，有时也观察不到这个事件。页面生命周期与 BFCache 的完整说明见[浏览器能把状态存在哪里，标签页和窗口之间怎样互相通知？](../ui-state/browser-storage-and-cross-context-messaging.md)。

本例点“帮助”会切换文档，收到 `hidden` 后只尝试发送一批。如果积压超过一批，后续定时任务可能来不及运行。因此平时也按条数和时间阈值送出已积压的事件。

## 用哪条通道发出去？

普通 `fetch()` 可以在页面还运行时发送数据并读回响应。页面销毁后，尚未完成的普通请求可能被取消。离页发送要把这批数据交给能在发起它的页面销毁后继续尝试的通道。

**Beacon API (信标接口)的 `navigator.sendBeacon()`** 会安排一次 POST，并马上返回浏览器是否接受了排队。它自动使用 `keepalive`，页面不能给它自定义请求头或注册响应回调。规范要求文档变为 `hidden` 时安排立即传输已排队的信标；浏览器进程能否继续运行、请求能否到达仍是两回事。

**Fetch API 加 `keepalive: true`** 也可以让请求在发起页面销毁后继续处理。页面仍能运行时，调用者可以通过 Promise 读响应；离页的流程不能依赖这段页面代码还能运行，也要区分服务返回响应和事件真正写入。

本例统一使用同一套发送函数，平时批量和离页都先试 Beacon，接口不存在或拒绝排队时再试 keepalive Fetch。必须自定义请求头或方法时可直接用 Fetch。

### 两条通道共享 64 KiB 在途额度

Beacon 与 keepalive Fetch 会把在途的请求体字节计入同一个 fetch group (Fetch 组)。本页发起的两种请求共用这个组。对正文长度已知的请求，Fetch 标准会把新请求的字节数加到尚未结束的 keepalive 请求上，合计超过 64 KiB（65,536 字节）时拒绝请求。

> [!example] 8 KiB 为什么只是余量
> 如果一批恰好达到代码设置的 8 KiB 上限，它有 8,192 字节，占整个额度的 `8,192 ÷ 65,536 = 1/8`。其他在途请求若已占 60,000 字节，加上这批就是 `8,192 + 60,000 = 68,192 > 65,536`，仍会被拒绝。
>
> 此时从 Beacon 回退到 Fetch 也没用：两者共享同一份额度。

### 取消了的请求，服务端可能已经读到正文

本地测试让服务端延迟响应，分开看读取正文和返回响应两个时点。导航后，服务端在普通 Fetch 的连接关闭前已经读到了正文；keepalive Fetch 则等到了延迟返回的 `204`。只看到浏览器侧取消请求时，是否已经收到正文，要去服务端查相应的记录。

## 把规则写成代码

发送函数先调用 `takeBatchBody()`，按入队顺序取最多 50 条，编码后的正文最多 8 KiB。取出的事件在调用发送 API 前就会移出队列。这批如果发送失败，本例接受它丢失。下面最后三行模拟用户已允许采集、打开页面、改变排序三步；实际页面在对应的操作发生时调用它们。

> [!example]- 实现：同一事件 ID、大小限制与尽力发送
> 运行条件：安全上下文，`/analytics` 与页面同源。复现离页分支时，在 10 秒定时器触发前点击会加载新文档的普通链接；只在单页应用内改路由不会触发这里的 `hidden` 处理器。
>
> ~~~javascript
> const MAX_PENDING = 200;
> const BATCH_SIZE = 50;
> const MAX_BATCH_BYTES = 8 * 1024;
> const allowedNames = new Set([
>   "report_opened",
>   "sort_changed",
> ]);
> const allowedScreens = new Set([
>   "report_list",
>   "report_detail",
> ]);
> const queue = [];
> const encoder = new TextEncoder();
> let collectionEnabled = false;
> let flushScheduled = false;
>
> function setCollectionEnabled(enabled) {
>   collectionEnabled = enabled;
>   if (!enabled) queue.length = 0;
> }
>
> function takeBatchBody() {
>   const batch = [];
>   let body = "[]";
>   while (queue.length && batch.length < BATCH_SIZE) {
>     const candidate = [...batch, queue[0]];
>     const candidateBody = JSON.stringify(candidate);
>     if (encoder.encode(candidateBody).byteLength > MAX_BATCH_BYTES) break;
>     batch.push(queue.shift());
>     body = candidateBody;
>   }
>   return batch.length ? body : null;
> }
>
> function flushOneBatch() {
>   const body = takeBatchBody();
>   if (body === null) return;
>   const payload = new Blob([body], { type: "application/json" });
>   // 同源端点。true 只表示浏览器接受了排队，不是服务器确认。
>   if (navigator.sendBeacon?.("/analytics", payload)) return;
>   // Beacon 不可用或拒绝时尝试 Fetch；两者共用 keepalive 在途字节额度。
>   void fetch("/analytics", {
>     method: "POST",
>     body: payload,
>     keepalive: true,
>     credentials: "same-origin",
>   }).catch(() => {});
> }
>
> function scheduleFlush() {
>   if (flushScheduled) return;
>   flushScheduled = true;
>   setTimeout(() => {
>     flushScheduled = false;
>     flushOneBatch();
>     if (queue.length >= BATCH_SIZE) scheduleFlush();
>   }, 0);
> }
>
> function trackEvent(name, screen) {
>   if (
>     !collectionEnabled ||
>     !allowedNames.has(name) ||
>     !allowedScreens.has(screen)
>   ) return;
>   if (queue.length === MAX_PENDING) queue.shift();
>   queue.push({
>     id: crypto.randomUUID(),
>     name,
>     screen,
>     ts: Date.now(),
>   });
>   if (queue.length >= BATCH_SIZE) scheduleFlush();
> }
>
> setInterval(flushOneBatch, 10_000);
> document.addEventListener("visibilitychange", () => {
>   if (document.visibilityState === "hidden") flushOneBatch();
> });
>
> setCollectionEnabled(true);
> trackEvent("report_opened", "report_detail");
> trackEvent("sort_changed", "report_detail");
> ~~~

点“帮助”后，这两条事件都装进了同一批。此时本地队列已经为空，`sendBeacon()` 返回 `true`，页面只知道浏览器接收了这批。后面的证据要在网络或服务端观察。

## 请求里还带了哪些载荷之外的信息？

这批 JSON 只有四种字段。浏览器还会按请求规则附加 Cookie 和 `Referer`，收集端实际看到的信息要把这些也算上。

**凭证。** 本例发往同源 `/analytics`，两条发送路径都可能带上当前站点的 Cookie。

- Beacon 规范的凭证模式是 `include`，同源请求会带上适用的 Cookie。实测的同源请求携带了合成 Cookie `report_session=synthetic`。
- Fetch 样例显式写 `credentials: "same-origin"`，这也是 Fetch 的默认值。
- 不要把身份令牌放进事件正文。

> [!info]- 把端点改成跨源时
> JSON Blob 的 `Content-Type: application/json` 会触发 CORS (跨源资源共享)检查。预检缓存没有匹配项时，浏览器先发不带凭证的 `OPTIONS`，通过后才发 Beacon POST。Beacon 的凭证模式固定为 `include`，服务端要按规范回应允许的来源、凭证与请求头。Fetch 跨源要带凭证，需显式设 `credentials: "include"`，并满足 CORS 与 Cookie 策略。

**`Referer`。** 浏览器可能自动带上来源页地址。没有设置 `Referrer-Policy` 时，同源请求的 `Referer` 可以含完整路径和查询串，本例点“帮助”时文档地址已是 `sort=oldest`，`Referer` 就是 `https://reports.example/reports/42?sort=oldest` 这类值（片段不发送）；实测的同源合成请求确实带上了来源页的路径与查询参数。若路径或查询串可能含敏感值：

- 在文档响应头设置 `Referrer-Policy: strict-origin`，只发 origin (源)，或使用 `no-referrer` 省去来源地址。
- `sendBeacon()` 不能单独改请求头，只能靠文档或站点策略控制；
- Fetch 可以逐次设置 `referrerPolicy`，但两条发送路径应遵守同一策略。

## 每个阶段能证明什么？

下图左列沿着这批数据的路径走，从内存队列到浏览器排队，再到服务端入口和写入。右列给出各步可观察的信号。关键是看证据停在哪一步：页面能直接观察 Beacon 接收排队，服务端日志能说明请求抵达入口，写入还要看存储结果。

![离页分析事件从内存队列经 hidden、takeBatchBody、Beacon 或 keepalive Fetch 到服务端入口和去重提交，每步能证明与不能证明的内容及可能丢失的位置](resources/analytics-exit-delivery-chain.svg)

两次对照分别检查了链路的不同断点。一轮实验在浏览器接受排队后拦截并中止请求，服务端没有这条记录。另一轮主动调用两次 Beacon，发送的是同一个事件 ID；服务端收到两条原始记录，按 ID 去重后才只剩 1 条。报表案例正常打开、排序产生的是两个不同事件，这轮重复实验专门将同一个事件提交两次。

## 什么时候这套尽力发送不够用？

使用这类遥测做现场统计时，要知道服务端只能汇总实际收到的事件。若产品要求消息可以在页面关闭后恢复、确认是否写入，就要保存待发送记录，配合服务器确认和重试。重试沿用事件 ID，才能让服务端识别同一次提交。可靠投递与幂等写入见[写请求超时后，怎样查清结果并安全重试？](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md)，服务端持续推送的恢复见[怎样合并更新并从断线恢复](../ui-state/streaming-updates-and-resume.md)。

回到[性能诊断的主线](performance-metrics-and-diagnosis.md#从症状到证据，先看哪一段？)，现场样本帮我们挑中要录的动作。若轨迹把耗时指向组件渲染，接下来查[React 渲染慢时，先改什么？](react-rendering-optimization.md)。

> [!info]- 来源
> - `sendBeacon()` 返回值只表示成功排队、无响应回调、自动 `keepalive`，并在 `visibilityState` 变为 `hidden` 时安排传输：[W3C Beacon API](https://www.w3.org/TR/beacon/)，§3.1、§3.2，2026-11-12 核对。支持“用哪条通道发出去？”。
> - Beacon 凭证模式 `include`、`Blob` 的 `Content-Type` 与 CORS 模式选择：[W3C Beacon API](https://www.w3.org/TR/beacon/)，§3.2；跨源预检 `OPTIONS` 与预检缓存：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/)，§§3.3.2、4.8–4.10，2026-11-12 核对。支持“请求里还带了哪些载荷之外的信息？”。
> - keepalive 在途字节累计规则与 64 KiB 上限：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/)，“HTTP-network-or-cache fetch”中对 `inflightKeepaliveBytes` 的检查，2026-11-12 核对。
> - 文档 Fetch 组销毁时终止未完成且未设 `keepalive` 的请求，keepalive 请求可在环境销毁后继续：[WHATWG Fetch Standard](https://fetch.spec.whatwg.org/)，§2.2.5、§2.4；文档销毁步骤：[WHATWG HTML Standard](https://html.spec.whatwg.org/multipage/document-lifecycle.html)，§7.5.10，2026-11-12 核对。
> - `visibilityState` 与页面可见性：[WHATWG HTML Standard，Page visibility](https://html.spec.whatwg.org/multipage/interaction.html#page-visibility)；`pagehide` 与文档生命周期顺序：[WHATWG HTML Standard，Document lifecycle](https://html.spec.whatwg.org/multipage/document-lifecycle.html)，2026-11-12 核对。
> - `hidden` 往往是移动端最后可靠观察到的状态、`pagehide` 可能伴随进入 BFCache、`unload` 不可靠：[Chrome for Developers，Page Lifecycle API](https://developer.chrome.com/docs/web-platform/page-lifecycle-api)，Developer recommendations for each state 与 Events，2026-11-12 核对。支持“离页时，哪个事件还靠得住？”。
> - `crypto.randomUUID()` 生成 v4 UUID 且仅在安全上下文可用：[MDN，Crypto.randomUUID()](https://developer.mozilla.org/en-US/docs/Web/API/Crypto/randomUUID)，2026-11-12 核对。
> - Fetch credentials 默认值与跨源凭证的 CORS 要求：[MDN，Using the Fetch API](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch)，“Including credentials”，2026-11-12 核对。
> - 同源请求的 `Referer` 可含路径与查询串，`strict-origin` 只发 origin，`no-referrer` 不发：[W3C Referrer Policy](https://www.w3.org/TR/referrer-policy/)，§§3.4–3.5、8.3，2026-11-12 核对。
> - 实测（代码分支、导航期间生命周期顺序、Beacon 回退、在途额度、主动重复提交、网络拦截、普通与 keepalive Fetch 的延迟响应、凭证与 `Referer` 在默认策略和 `strict-origin` 下的请求头）：Chromium `157.0.8103.51`，本地 HTTP 页面与 Node 服务器，合成两事件在离页时成批 POST（实测时第二个事件名为 `filter_applied`，本章为对齐案例改称 `sort_changed`，字段形状不变）。观察仅限该本地环境。
