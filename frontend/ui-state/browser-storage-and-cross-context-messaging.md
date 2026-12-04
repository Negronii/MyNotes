# 浏览器能把状态存在哪里，标签页和窗口之间怎样互相通知？

同一个用户开了两个报表标签页。改“紧凑列”时，希望另一个标签页也采用这个偏好。另一种变化发生在服务器：B 重新生成报表后，A 也要更新进度。这两件事都涉及通知，写入和回读的位置却不同。偏好可以存在浏览器，报表还是要读服务端。

**案例。** 沿用主线一的报表页 `/reports/42?sort=recent#summary`。本章新增三样东西，都是教学用合成数据：

- **本地偏好** `localStorage` 条目 `reports:compact-columns` 保存字符串 `"true"` 或 `"false"`。
- **服务端状态** 同一账户下的 A、B 初始显示报表 42 的版本 9（`running`）。B 重新生成后拿到已提交的版本 11（`ready`）。A 必须从服务端查到新状态才能更新画面。版本号在本例中可以按数值比较。

## 浏览器提供了哪些存储与通信原语？

先问要保存一份值，还是给已经打开的页面送信。浏览器用 storage key (存储键) 区分作用域，同一存储键的文档才可能共用存储区。它决定去哪片存储里找值，像 `reports:compact-columns` 这样的条目名决定在这片存储里找哪一项。各份值的所有权仍由应用决定。[一份界面状态该由谁持有？](state-ownership-and-composition.md)

| 原语 | 谁能看见 | 形态 | 主要边界 |
|---|---|---|---|
| `localStorage` | 有权限访问同一存储区的页面，通常跨标签页和重载保留 | 同步字符串键值 | 无事务、无锁、无过期；浏览器可清除或限制 |
| `sessionStorage` | 同一来源、同一顶层浏览上下文（通常是一个标签页） | 同步字符串键值 | 另一个标签页有自己的一份 |
| IndexedDB (索引数据库) | 同一存储键 | 异步请求，结构化记录 | `readwrite` 事务内的改动原子提交 |
| `HttpOnly` Cookie | 浏览器按 Cookie 规则随请求发送，脚本读不到 | 由服务端设置 | 需要服务端防 CSRF |
| `storage` 事件 | 共享同一存储区的其他文档 | 写入后的变化通知 | 写入者自己收不到；不重放历史 |
| `BroadcastChannel` | 同一存储键、同一频道名中符合接收条件的上下文 | 结构化克隆的广播消息 | 无历史，发送消息的频道对象不接收自己的消息 |
| `SharedWorker` | 满足复用条件的页面，经各自的 `MessagePort` 连接 | worker 内存中的协调者 | 内存不是持久状态；没有通用的对端关闭事件 |
| `window.postMessage()` | 指定的另一个窗口或 iframe，可以跨源 | 定向消息 | 发送方限定目标来源，接收方校验来源、窗口和数据 |
| Server-Sent Events (服务器发送事件，SSE)、Fetch 流、WebSocket | 浏览器页面与服务端 | 服务端推送或双向消息 | 补发、去重和恢复要靠应用协议 |

前四行是存储，后五行是通信。下面先讲存储，再讲通信；两部分在“[收到通知后，向权威核实](#收到通知后，向权威核实)”一节汇合。

## Web Storage：同步的字符串键值表

只在当前页面有效的选择可以留在内存。用户希望重载后仍显示“紧凑列”时，就要把偏好存下来。只在本标签页保留可用 `sessionStorage`，需要跨标签页复用时可用 `localStorage`。

Web Storage (网页存储) 指 `localStorage` 和 `sessionStorage`。两者接口相同：`getItem`、`setItem`、`removeItem`、`clear`。它们有三个共同特点，决定了适用范围：

- **同步。** 每次读写都在当前 JavaScript 执行中完成，会阻塞主线程。
- **只存字符串。** `setItem(key, true)` 存进去的是 `"true"`，存一个对象会变成 `"[object Object]"`；结构化数据要自己 `JSON.stringify`。
- **没有条目过期，也没有多键事务。** 第一个键写成功、第二个键因为配额写失败时，第一个写入仍会保留。

小型、可重建的偏好适合这里；结构化的大记录，或多个键必须一起提交的数据，改用 IndexedDB。

### localStorage 和 sessionStorage 的作用域

`localStorage` 不按 URL 路径区分页面：同一来源下 `/reports/42` 和 `/settings` 通常读写同一个存储区。但“同源就共享”并不总成立。存储按 storage key 划分，它目前以来源为主，浏览器可能再按顶层站点分区：同一来源的页面嵌在不同网站里时，可能拿到不同的存储区，也可能被禁止访问。

`sessionStorage` 再按顶层浏览上下文隔离。同一标签页里导航到另一个来源，新来源读写自己的存储区；回到原来源或重载后，原来的值还在。另一个标签页则有自己独立的一份。关闭标签页通常结束这份会话存储；浏览器恢复已关闭的标签页时是否连同值一起恢复，取决于用户代理，所以它不能保存需要跨会话保留的数据。用带 `opener` 的方式打开同源新窗口时，新窗口一开始可能拿到一份 `sessionStorage` 副本，之后两边各改各的，这只是初始复制，不是持续共享。

规范建议每个存储端点（`localStorage`、`sessionStorage` 各算一个）配额 5 MiB；这只是建议值，浏览器策略仍可能让读取不可用或写入失败。`navigator.storage.estimate()` 返回的是整个 local storage shelf (本地存储架)的近似用量和配额，不是 `localStorage` 还剩多少空间。

### 读写会失败

Web Storage 有两个真实的异常分支：

- 取 `window.localStorage` 或 `window.sessionStorage` 这个对象本身就可能抛 `SecurityError`，例如策略禁止访问或文档是不透明来源。
- `setItem()` 存不下新值时抛 `QuotaExceededError`，存储区保持原值。

失败时不能假定值已写入。合理的做法是在当前页面的内存里保留用户的选择，让界面照常生效，同时告诉用户“这项偏好没有保存”。

### setItem 不是跨标签页的锁

紧凑列只需覆盖一个值。为观察并发问题，换用一个计数器：A、B 都读到 `4`，各自加一后先后写回 `5`。串行执行两次本该得到 `6`，现在丢了一次更新。下一节的 `storage` 事件要等写入才通知，来不及保护这段读、算、写。需要把三步当成一个操作时，可以用覆盖这些记录的 IndexedDB `readwrite` 事务，或让一个明确的协调者负责所有写入。

## storage 事件只说明“存储发生过变化”

B 把“紧凑列”从 `"false"` 写成 `"true"` 时，先更新存储区，再为共享该区的其他文档排入 `storage` 任务。图末左框是 B 的 `setItem()` 返回，右框是 A 在自己的事件循环中处理通知。B 要直接更新自己的界面。

![获取 localStorage、setItem 的同值与配额分支，以及成功写入时先更新存储区并在返回前排队、稍后派发给其他文档的 storage 事件](resources/browser-storage-write-notification.svg)

图里还有两个不发事件的分支：新字符串与旧值相同时，`setItem()` 直接返回，既不更新也不通知；配额不够时抛异常，同样没有通知。`removeItem()` 和 `clear()` 只在真的删掉数据时才通知，`clear()` 的事件 `key` 为 `null`。事件的 `storageArea` 是接收文档自己的 `Storage` 对象，指向刚才变化的存储区；A 应拿它和自己的 `window.localStorage` 比较，A、B 并不共享同一个 JavaScript 对象。

这条通知有两个限制，决定了接收方的写法：

1. **不重放历史。** A 刚打开或刚重载时，之前发生过的写入不会再通知一次，所以 A 必须主动读一次当前值。顺序是先注册监听器、再读取，这样两步之间发生的写入也不会漏掉。
2. **`newValue` 只描述触发这次事件的那一次写入。** 同一个键之后可能又被改过，处理器重新 `getItem()` 才能拿到当前值。

> [!example] 两个标签页怎样保存并同步“紧凑列”
> 两个标签页都能访问同一个存储区。下方拆开 A 的监听和 B 的写入，方便跟踪一次更新。若两个标签页都允许修改，两边可以各装同一个监听器，并在自己的点击里立即应用选择。
>
> 标签页 A：
>
> ~~~javascript
> const compactKey = "reports:compact-columns";
>
> window.addEventListener("storage", event => {
>   try {
>     if (event.storageArea !== window.localStorage) return;
>     if (event.key !== compactKey && event.key !== null) return;
>     applyCompactColumns(window.localStorage.getItem(compactKey) === "true");
>   } catch {
>     showPreferenceStorageUnavailable();
>   }
> });
>
> try {
>   applyCompactColumns(window.localStorage.getItem(compactKey) === "true");
> } catch {
>   showPreferenceStorageUnavailable();
> }
> ~~~
>
> 标签页 B：
>
> ~~~javascript
> const compactKey = "reports:compact-columns";
>
> try {
>   applyCompactColumns(localStorage.getItem(compactKey) === "true");
> } catch {
>   showPreferenceStorageUnavailable();
> }
>
> function chooseCompactColumns(enabled) {
>   applyCompactColumns(enabled);
>   try {
>     localStorage.setItem(compactKey, String(enabled));
>     showPreferenceSaved();
>   } catch {
>     showPreferenceNotSaved();
>   }
> }
>
> chooseCompactColumns(true);
> ~~~
>
> B 把值从 `"false"` 改成 `"true"` 后，A 在后续任务里收到事件，重读得到 `"true"`，应用紧凑列。若 B 再次写 `"true"`，值没变，A 不会收到任何事件。

## 读回来的值是不可信输入

`getItem()` 只保证返回字符串或 `null`。值可能来自旧版本代码、用户手动修改、浏览器扩展，或同源下另一段脚本。TypeScript 里写 `JSON.parse(raw) as Prefs` 只改变编译期类型，运行时什么也不检查；为什么类型声明管不到运行时，见[TypeScript 保证什么，运行时还要校验什么](../javascript/typescript-guarantees-and-runtime-validation.md)。

> [!example] 实例：带格式版本的偏好读写
> 偏好变多时，可以另设 `reports:prefs` 存一个 JSON 对象。`v` 表示对象采用哪一版存储格式，和服务端报表的版本各管一件事。读到无效保存值时回到默认偏好。
>
> ~~~javascript
> const prefsKey = "reports:prefs";
> const defaultPrefs = { compact: false };
>
> function readPrefs() {
>   const raw = localStorage.getItem(prefsKey); // 可能抛 SecurityError，按上一节处理
>   if (raw === null) return defaultPrefs;
>   let data;
>   try {
>     data = JSON.parse(raw);
>   } catch {
>     return defaultPrefs; // 不是 JSON：旧格式或被改坏
>   }
>   if (data === null || typeof data !== "object" ||
>       data.v !== 1 || typeof data.compact !== "boolean") {
>     return defaultPrefs;
>   }
>   return { compact: data.compact };
> }
>
> function writePrefs(prefs) {
>   localStorage.setItem(prefsKey, JSON.stringify({ v: 1, compact: prefs.compact }));
> }
> ~~~
>
> 若存储中是 `{"v":1,"compact":"yes"}`，解析后字段类型校验失败，得到默认值 `{ compact: false }`。若直接把对象交给 `setItem`，得到的字符串内容是 `[object Object]`，在 `JSON.parse` 就会失败。

## 登录会话为什么不放 Web Storage？

Web Storage 里的内容，当前页面上任何脚本都能读。页面一旦出现 cross-site scripting (跨站脚本攻击，XSS)，存在那里的 bearer token (持有者令牌) 也可能被读走。服务端设置的 `HttpOnly` Cookie 不向页面脚本开放，这是会话标识通常放在 Cookie 里的原因。代价是浏览器会按规则自动附带它，于是服务端必须防护 Cross-Site Request Forgery (跨站请求伪造，CSRF)。

浏览器是否附带 Cookie，由 host-only 或 `Domain`、`Path`、`Secure`、`SameSite` 决定（Cookie 不按端口隔离），`HttpOnly` 让脚本读不到它；会话 Cookie 该怎样设这些属性、怎样换 ID 和超时，以[服务端会话 Cookie 怎样设计](../../engineering-foundations/services/sessions-and-browser-boundaries.md#服务端会话%20Cookie%20怎样设计)为准，CSRF 与 SameSite 的局限见同章[Cookie 自动发送时，怎样防止伪造变更？](../../engineering-foundations/services/sessions-and-browser-boundaries.md#Cookie%20自动发送时，怎样防止伪造变更？)。

换一个存储位置本身不完成认证或授权：每次读写仍要由服务端逐次授权，见[服务怎样逐次确认这个主体能对这份资源做这个动作？](../../engineering-foundations/services/per-request-authorization.md)。

## 收到通知后，向权威核实

A 收到 `storage` 事件时，只需要确认存储区和条目名，然后重新 `getItem()`。报表提示则带报表 ID 和可能的新版本。A 要先校验消息类型、资源和版本，再请求服务端快照，才能核实报表是否真的已经更新。若同时收到几个版本的提示，可以只记最高的目标。显示内容仍以验证通过的快照为准。

这类通知通道没有历史供新开的页面重读。初始化或恢复时，先装监听器再主动读一次；收到消息就用同一个读取入口核实。若多个读取同时在途，再用报表版本判断能否推进画面。[异步结果按身份归属](server-state-and-optimistic-updates.md#异步结果按身份归属)

## BroadcastChannel：同一浏览器里的临时广播

若只要求重新打开时拿到新状态，各页初始化读一次快照即可。若 B 更新到 v11 时 A 还开着，A 可能一直停在 v9。轮询要定期发请求，借用 `storage` 事件则要维护一个本地键。`BroadcastChannel` 可以直接通知同一存储分区中仍活跃的页面。报表仍向服务器读取，错过的消息靠下次主动核实补上。

`new BroadcastChannel("reports")` 按频道名和存储键找到可以接收的活动上下文。几条语义决定了它只能当通知用：

- **发送用的频道对象不接收自己的消息。** 同一页面另开的匹配频道对象仍可能接收。
- **存储键可能包含顶层站点。** 同一来源的页面嵌在不同网站下时会被分区隔开，同源不保证能互通。
- **对象按 structured clone (结构化克隆) 序列化**，每个接收方得到自己的副本。
- **不保存历史。** 刚打开、已关闭或当时不符合条件的页面，收不到之前的消息。
- **发送不等待处理。** `postMessage()` 序列化消息，为每个接收方排一个 message task (消息任务) 后就返回；接收方的处理器在各自的事件循环里运行。

### 两个版本：当前显示与待确认

若收到 v11 提示就把“当前版本”设为 11，接下来读到的 v10 会被当成回退丢弃，尽管屏幕上其实还是 v9。分别记录当前显示版和待确认版，才能先显示 v10，并继续等到 v11 或更高才收起提示。

图从两个标签页已显示 v9 开始。沿 B 的提交回执、广播、A 的 GET 这三段读，可以看到 v11 先是 B 上的已确认值，再是 A 上待核实的目标，最后才可能成为 A 正在显示的值。

![A 带着已显示的 v9 初次对账，B 提交成功后发出 v11 提示，A 按实际读到的快照决定是否追平](resources/report-tab-notification-snapshot.svg)

逐步看：

1. A、B 已有首屏 v9。初始化时先装监听器，再 GET 核对当前版本，这次仍读到 v9，画面不变。
2. B 的重新生成请求成功，响应里是版本 11、状态 `ready`。B 先更新自己的画面，再广播 `{ type: "report:changed", reportId: 42, version: 11 }`。消息里只有 ID 和版本，没有报表内容。
3. A 收到提示，校验通过，11 高于当前的 9，于是把**待确认版本**提高到 11，并调用与初始化相同的快照函数。
4. 快照 GET 返回什么，决定 A 的下一步：
   - 返回有效的 v11：渲染 v11，待确认版本已达到，清除“待刷新”提示。
   - 返回有效的 v10（例如读到了一个稍旧的副本）：v10 比 v9 新，照样渲染；但待确认版本仍是 11，继续等待。
   - 网络错误、非 2xx、缺字段：保留 v9 画面，提示“v11 暂时取不到”。

A 因此要分开记两个数。`currentVersion` 是已显示版本，`pendingVersion` 是已收到提示的最高目标。获取不低于目标的有效快照后才算追平。若读取失败，下一次提示、历史缓存恢复、重载或用户手动重试都可以触发重读。普通标签页切换在本例中没有额外的读取入口。

### 序列化失败与并发的快照请求

消息无法结构化克隆时，发送方的 `postMessage()` 同步抛 `DataCloneError`；接收方无法反序列化时会收到 `messageerror` 事件。本例收到 `messageerror` 就提示协议异常，并强制重读一次快照。

一个页面可能先后发出几个快照请求，它们的完成顺序不确定。代码用两条规则防止迟到的结果搞乱界面：

- **每个有效响应只能把版本向前推。** 晚到的 v10 不会覆盖已显示的 v11。
- **失败提示由最近一次请求决定。** `refreshRequestId` 标识该请求，失败时重新比较已显示版本与目标。只要画面仍低于 v11，即使已经从 v9 更新到 v10，最新请求失败仍会提示“v11 暂不可用”。若另一请求已成功应用 v11，迟到的失败无需替代它的画面。能达到目标的有效响应可以清除对应的等待提示。

### 提交结果不明时不广播

B 只在服务端确认提交后才广播。按本例的合成 API 契约，收到非 2xx 表示服务端未提交，B 显示错误。请求断线或成功响应体解析失败时，B 显示“结果待确认”，并用 GET 核对报表当前状态。要核实原操作的结果或安全重放，需沿用原操作的身份。[超时之后怎样用幂等键找回原操作并查询状态](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md#超时之后，调用方处于什么状态？) · [编辑表单怎样保留草稿并核对当前资源](editing-sessions-and-conditional-writes.md#结果不明的写入)

反过来，即使 B 的广播失败，服务端已提交的 v11 依然有效，A 会在下一次对账时取回它。

> [!example]- 可选实现：广播提示触发可恢复的重读
> 片段用于已经显示版本 9 的 A 和 B，两页运行同一段代码；只有 B 在重新生成请求成功后调用 `announceCommittedSnapshot`。`renderReport`、`showRefreshUnavailable` 等界面函数由页面提供，测试时可用记录调用的替身代替。`showRefreshUnavailable(version)` 表示该版本目标尚未核实；不带参数表示初次或恢复读取失败、当前没有可确认的新目标。
>
> ~~~javascript
> const reportId = 42;
> let currentVersion = 9;
> let pendingVersion = currentVersion;
> let channel = null;
> let refreshRequestId = 0;
>
> function isReportSnapshot(value, id) {
>   return value !== null &&
>     typeof value === "object" &&
>     value.id === id &&
>     Number.isSafeInteger(value.version) &&
>     value.version >= 0 &&
>     typeof value.status === "string";
> }
>
> function receiveReportHint(message) {
>   if (!message ||
>       message.type !== "report:changed" ||
>       message.reportId !== reportId ||
>       !Number.isSafeInteger(message.version) ||
>       message.version < 0) return;
>   if (message.version <= currentVersion) return;
>
>   pendingVersion = Math.max(pendingVersion, message.version);
>   void reloadReportFromServer(reportId, pendingVersion);
> }
>
> async function reloadReportFromServer(
>   id,
>   minimumVersion = currentVersion,
>   { requireFreshRead = false } = {}
> ) {
>   const requestId = ++refreshRequestId;
>   const versionAtStart = currentVersion;
>   pendingVersion = Math.max(pendingVersion, minimumVersion);
>   try {
>     const response = await fetch("/api/reports/" + id, { cache: "no-store" });
>     if (!response.ok) throw new Error("Snapshot request failed");
>     const snapshot = await response.json();
>     if (!isReportSnapshot(snapshot, id)) throw new Error("Invalid snapshot");
>
>     const hadPendingVersion = pendingVersion > currentVersion;
>     if (snapshot.version > currentVersion) {
>       currentVersion = snapshot.version;
>       renderReport(snapshot);
>     }
>     if (currentVersion >= pendingVersion) {
>       pendingVersion = currentVersion;
>       if (hadPendingVersion || requestId === refreshRequestId) clearRefreshMessage();
>     } else if (requestId === refreshRequestId) {
>       showRefreshPending(pendingVersion);
>     }
>   } catch {
>     if (requestId !== refreshRequestId) return;
>     if (currentVersion >= pendingVersion) {
>       pendingVersion = currentVersion;
>       clearRefreshMessage();
>       if (requireFreshRead && currentVersion === versionAtStart) {
>         showRefreshUnavailable();
>       }
>     } else {
>       showRefreshUnavailable(pendingVersion);
>     }
>   }
> }
>
> function connectReportChannel() {
>   channel?.close();
>   try {
>     channel = new BroadcastChannel("reports");
>     channel.addEventListener("message", event => receiveReportHint(event.data));
>     channel.addEventListener("messageerror", () => {
>       showMessageDecodeError();
>       void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>     });
>   } catch {
>     channel = null;
>     showCrossTabSyncUnavailable();
>   }
>   void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
> }
>
> function closeReportChannel() {
>   channel?.close();
>   channel = null;
> }
>
> function announceCommittedSnapshot(committed) {
>   if (!isReportSnapshot(committed, reportId)) {
>     showRegenerationOutcomeUnknown();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>     return;
>   }
>   if (committed.version > currentVersion) {
>     currentVersion = committed.version;
>     renderReport(committed);
>   }
>   pendingVersion = Math.max(pendingVersion, currentVersion);
>   if (currentVersion >= pendingVersion) {
>     pendingVersion = currentVersion;
>     clearRefreshMessage();
>   }
>   try {
>     if (!channel) throw new Error("Channel is unavailable");
>     channel.postMessage({
>       type: "report:changed",
>       reportId,
>       version: committed.version
>     });
>   } catch {
>     showOtherTabsMayBeStale();
>   }
> }
>
> async function regenerateReport() {
>   let response;
>   try {
>     response = await fetch("/api/reports/42/regenerate", { method: "POST" });
>   } catch {
>     showRegenerationOutcomeUnknown();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>     return;
>   }
>   if (!response.ok) {
>     showRegenerationError();
>     return;
>   }
>   try {
>     announceCommittedSnapshot(await response.json());
>   } catch {
>     showRegenerationOutcomeUnknown();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>   }
> }
>
> connectReportChannel();
> window.addEventListener("pagehide", closeReportChannel);
> window.addEventListener("pageshow", event => {
>   if (event.persisted) connectReportChannel();
> });
> ~~~
>
> 初次连接、`pageshow.persisted` 为真时的重连和结果未知后的对账都带 `requireFreshRead`。即使没有更高的目标版本，读取失败也显示通用的不可用提示。

## 页面离开和返回时，关闭通道并重新对账

页面离开时，`pagehide` 关闭频道。浏览器从 back/forward cache (前进/后退缓存，BFCache) 恢复旧文档时，`pageshow.persisted` 为真。离开期间可能错过广播，恢复时要重新接频道，再主动 GET 核对。这个恢复入口由浏览器历史遍历触发。[浏览器后退时怎样恢复旧页面](../browser/navigation-history-and-url-state.md#让排序跟随地址栏与前进后退)

`pagehide` 只是尽力而为的清理时机，不能证明页面已经退出。浏览器可能冻结或直接丢弃后台页面，丢弃时脚本没有机会运行清理代码；重新加载时会走初始化路径，同样会主动读取。具体的冻结与丢弃策略由用户代理决定。

## SharedWorker：多个页面需要一个协调者时

只广播变更时，`BroadcastChannel` 就够了。若 A、B 都需要同一个连接或同一个协调者，可以用 `SharedWorker` (共享工作线程)。下面只演示它如何登记两个页面并转发同样的报表提示，浏览器与服务器的长连接留到下一章。

浏览器按调用者的存储键、脚本 URL、名字和相关选项决定能否复用已有的 worker。每页通过自己的 `MessagePort` (消息端口) 收发。B 送来 `report:changed` 后，worker 把提示转给 A，A 沿用上一节的版本检查和快照读取。

使用时有三个要点：

- **启动时序要握手。** worker 处理 `connect` 是一个异步任务，页面拿到端口时，worker 可能还没把它加入转发集合。下面的实现让 worker 先登记端口、装监听、启动端口，再发 `worker:ready`；页面收到 ready 后才做初始对账。握手前发生的提交，页面只暂存该报表最新的一条提示，ready 后再转发。
- **没有通用的对端关闭事件。** 端口接口只定义了 `message` 和 `messageerror`。正常 `pagehide` 时页面发注销消息并关闭端口；崩溃或资源回收可能跳过这一步。必须及时清除失联端口时，可以按业务需要加心跳或租约。
- **内存不是持久状态。** worker 的端口集合和页面端口只活在各自的生命周期里。BFCache 恢复时重连；重载自然重新初始化。

换成 worker 后，`receiveReportHint` 和快照函数可照用。只替换发送方式、初始化和生命周期监听。构造失败、worker 报错或页面的端口无法解码时，示例会主动 GET。握手只有等到 ready 或收到显式错误才会触发读取，示例没有为静默的 worker 设置超时。

> [!example]- 可选实现：SharedWorker 内存中继
> worker 独立运行，所以在 worker 里也要校验报表 ID 和版本字段；生产代码还应按报表权限过滤哪些端口能收到哪些记录。页面侧复用上一节的 `isReportSnapshot`、`receiveReportHint` 与 `reloadReportFromServer`。
>
> worker（`/report-worker.js`）：
>
> ~~~javascript
> const ports = new Set();
>
> function validReportHint(data) {
>   return data !== null &&
>     typeof data === "object" &&
>     data.type === "report:changed" &&
>     data.reportId === 42 &&
>     Number.isSafeInteger(data.version) &&
>     data.version >= 0;
> }
>
> function dropPort(port) {
>   ports.delete(port);
>   port.close();
> }
>
> self.addEventListener("connect", event => {
>   const port = event.ports[0];
>   ports.add(port);
>   port.addEventListener("message", ({ data }) => {
>     if (data?.type === "report:disconnect" && data.reportId === 42) {
>       dropPort(port);
>       return;
>     }
>     if (!validReportHint(data)) return;
>     for (const peer of ports) {
>       if (peer !== port) peer.postMessage(data);
>     }
>   });
>   port.addEventListener("messageerror", () => dropPort(port));
>   port.start();
>   port.postMessage({ type: "worker:ready" });
> });
> ~~~
>
> 页面：
>
> ~~~javascript
> let reportPort = null;
> let reportWorkerReady = false;
> let queuedWorkerHint = null;
>
> function connectReportWorker() {
>   if (typeof SharedWorker === "undefined") {
>     showWorkerUnavailable();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>     return;
>   }
>   let worker;
>   try {
>     worker = new SharedWorker("/report-worker.js", { name: "reports" });
>   } catch {
>     showWorkerUnavailable();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>     return;
>   }
>   reportWorkerReady = false;
>   worker.onerror = () => {
>     showWorkerUnavailable();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>   };
>   const port = worker.port;
>   reportPort = port;
>   port.addEventListener("message", event => {
>     if (reportPort !== port) return;
>     const message = event.data;
>     if (message?.type === "worker:ready") {
>       reportWorkerReady = true;
>       if (queuedWorkerHint) {
>         try {
>           port.postMessage(queuedWorkerHint);
>           queuedWorkerHint = null;
>         } catch {
>           showOtherTabsMayBeStale();
>         }
>       }
>       void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>       return;
>     }
>     if (reportWorkerReady) receiveReportHint(message);
>   });
>   port.addEventListener("messageerror", () => {
>     showMessageDecodeError();
>     void reloadReportFromServer(reportId, currentVersion, { requireFreshRead: true });
>   });
>   port.start();
> }
>
> function disconnectReportWorker() {
>   const port = reportPort;
>   reportPort = null;
>   reportWorkerReady = false;
>   if (!port) return;
>   port.postMessage({ type: "report:disconnect", reportId: 42 });
>   port.close();
> }
>
> function announceThroughWorker(snapshot) {
>   if (!isReportSnapshot(snapshot, reportId)) return;
>   if (snapshot.version > currentVersion) {
>     currentVersion = snapshot.version;
>     renderReport(snapshot);
>   }
>   pendingVersion = Math.max(pendingVersion, currentVersion);
>   if (currentVersion >= pendingVersion) {
>     pendingVersion = currentVersion;
>     clearRefreshMessage();
>   }
>   const hint = {
>     type: "report:changed",
>     reportId,
>     version: snapshot.version
>   };
>   if (!reportPort) {
>     showOtherTabsMayBeStale();
>     return;
>   }
>   if (!reportWorkerReady) {
>     if (!queuedWorkerHint || hint.version > queuedWorkerHint.version) {
>       queuedWorkerHint = hint;
>     }
>     return;
>   }
>   try {
>     reportPort.postMessage(hint);
>   } catch {
>     showOtherTabsMayBeStale();
>   }
> }
>
> connectReportWorker();
> window.addEventListener("pagehide", disconnectReportWorker);
> window.addEventListener("pageshow", event => {
>   if (event.persisted) connectReportWorker();
> });
> ~~~
>
> B 的 POST 仍按上一节处理 HTTP 失败、断线和解析错误；收到成功响应体后先用 `isReportSnapshot` 验证，有效才交给 `announceThroughWorker`，无效则显示结果待确认并 GET 对账。

## 跨源窗口：postMessage 的三道校验与握手

前面的机制都只在同一个存储分区内有效。如果报表以 iframe 嵌在另一个来源的页面里，同源策略限制两边直接读对方的页面对象；互相合作的父页和 iframe 可以用 `window.postMessage(data, targetOrigin)` 交换有限的消息。

发送者用精确的 `targetOrigin` 限定接收方。浏览器只按协议、主机名和端口比较来源，路径会被忽略。若目标窗口已导航到别的来源，消息会被丢弃。接收者把 `event.origin` 和约定的精确来源比较，用 `event.source` 核对消息来自预期窗口，再检查消息类型和字段。可信来源也可能有 XSS，本例只允许消息触发读取指定报表，服务端仍用子页自己的会话检查访问权限。

父页的命令可能早于子页的监听器到达。下图追踪父子窗口如何用 `ready` 确认双方已就绪，再读取报表 42。

~~~mermaid
%%{init: {"sequence": {"mirrorActors": false, "actorMargin": 36}}}%%
sequenceDiagram
    participant P as 父页
    participant I as 报表 iframe
    participant S as 报表服务端
    Note over P: 先装 message 监听器
    P->>I: 设置 src 并挂载 iframe
    Note over I: 先装 message 监听器
    I->>P: ready，reportId = 42<br/>targetOrigin 设为父页来源
    Note over P: 核对来源、窗口和数据
    P->>I: refresh，reportId = 42<br/>targetOrigin 设为子页来源
    Note over I: 核对来源、窗口和数据
    I->>S: 用子页会话读取报表 42
    S-->>I: 授权通过后返回快照
~~~

> [!example] 父页与报表 iframe 握手
> `https://app.example` 与 `https://reports.example` 是合成来源，部署时换成实际允许的精确来源。父页的容器 `#report-slot` 已存在。
>
> ~~~javascript
> // 父页：https://app.example
> const childOrigin = "https://reports.example";
> const frame = document.createElement("iframe");
>
> window.addEventListener("message", event => {
>   if (event.origin !== childOrigin || event.source !== frame.contentWindow) return;
>   if (!event.data ||
>       event.data.type !== "ready" ||
>       event.data.reportId !== 42) return;
>   frame.contentWindow.postMessage(
>     { type: "refresh", reportId: 42 },
>     childOrigin
>   );
> });
>
> frame.src = childOrigin + "/embed/reports/42";
> document.querySelector("#report-slot").append(frame);
> ~~~
>
> ~~~javascript
> // 子页：https://reports.example
> const parentOrigin = "https://app.example";
>
> window.addEventListener("message", event => {
>   if (event.origin !== parentOrigin || event.source !== window.parent) return;
>   if (!event.data ||
>       event.data.type !== "refresh" ||
>       event.data.reportId !== 42) return;
>   refreshEmbeddedReport();
> });
>
> window.parent.postMessage(
>   { type: "ready", reportId: 42 },
>   parentOrigin
> );
> ~~~
>
> 响应是否更新画面由服务端快照决定。数据无法结构化克隆时，发送方会得到 `DataCloneError`。

## 更新来自服务端时，换用推送通道

标签页间的广播要有一个页面先知道变化。若服务端自己生成了报表，或另一个设备已经触发更新，正在查看的页面就要从服务端收消息。本例只需报告进度，可以用 SSE。需要自定义请求形状时可以读 Fetch 响应流，双方都要主动发消息时再看 WebSocket。[按方向、请求形状和恢复责任选通道](../../engineering-foundations/services/real-time-channels-and-resume.md#按方向、请求形状和恢复责任选通道)

## 下一步：推送事件怎样接上快照

A 的 GET 能取得整份快照，v9 是起点、v11 是已经确认的新版本。若想看到中间的进度，下一章回到 v9，在同一份快照里加上 `event_cursor: "103"`，用它续读服务端日志。版本号仍决定画面是否更新，游标决定从哪条事件之后读。[服务端持续推送时，界面怎样合并更新并从断线恢复？](streaming-updates-and-resume.md)

> [!info]- 来源
> - Web Storage 接口、`localStorage`/`sessionStorage` 的来源与顶层浏览上下文作用域、`opener` 初始复制、同值写入不发事件、`SecurityError`/`QuotaExceededError`、`storage` 事件任务与 `storageArea`、读—改—写不加锁（“Web Storage：同步的字符串键值表”“storage 事件只说明‘存储发生过变化’”）：[WHATWG HTML Standard，Web Storage §§12.1–12.2.4](https://html.spec.whatwg.org/multipage/webstorage.html)，Living Standard 更新于 2026-11-11；2026-11-12 核对。
> - 两种 Web Storage 端点各自建议 5 MiB；存储键当前按来源定义、第三方存储分区模型仍在演进；`navigator.storage.estimate()` 返回 local storage shelf 的近似用量与配额（“localStorage 和 sessionStorage 的作用域”）：[WHATWG Storage Standard §§4.1–4.2、6、8](https://storage.spec.whatwg.org/)，Living Standard 更新于 2026-10-19；2026-11-12 核对。
> - 用户代理可限制第三方文档访问 `localStorage`；Chrome 115+ 按顶层站点分区第三方存储，WebKit 按第一方网站分区第三方 `localStorage` 与 IndexedDB（同上节）：[WHATWG HTML Standard §12.3.1](https://html.spec.whatwg.org/multipage/webstorage.html#user-tracking)、[Chrome Storage Partitioning](https://privacysandbox.google.com/cookies/storage-partitioning)、[WebKit Tracking Prevention](https://webkit.org/tracking-prevention/#partitioned-third-party-storage)，2026-11-12 核对。
> - IndexedDB `readwrite` 事务的作用域、原子提交与失败回滚（“setItem 不是跨标签页的锁”）：[Indexed Database API 3.0 §2.7.1](https://www.w3.org/TR/2026/WD-IndexedDB-3-20261030/)，W3C Working Draft 2026-10-30；2026-11-12 核对。
> - Cookie 的 host-only/`Domain`、`Path`、`Secure`、`HttpOnly` 与发送规则，§8.5 说明 Cookie 不按端口隔离（“登录会话为什么不放 Web Storage？”）：[RFC 6265 §§4.1.2.3–4.1.2.6、5.1.3–5.1.4、5.3–5.4、8.5](https://www.rfc-editor.org/rfc/rfc6265.html)，2011-04。
> - `BroadcastChannel` 的接收条件及排除发信对象（“BroadcastChannel”）：[WHATWG HTML Standard — postMessage broadcasting steps](https://html.spec.whatwg.org/multipage/web-messaging.html#dom-broadcastchannel-postmessage)。跨窗口消息的来源校验、消息任务、序列化错误及 `MessagePort` 事件（“跨源窗口”“SharedWorker”）：[WHATWG HTML Standard，Web Messaging §§9.3、9.4.4、9.5](https://html.spec.whatwg.org/multipage/web-messaging.html)。
> - 结构化克隆副本与 `DataCloneError`（“序列化失败与并发的快照请求”）：[WHATWG HTML Standard，Structured data §2.7](https://html.spec.whatwg.org/multipage/structured-data.html)，2026-11-12 核对。
> - SharedWorker 连接、复用条件与 worker 生命周期（“SharedWorker”）：[WHATWG HTML Standard，Web Workers §§10.1.3.3、10.2.3、10.2.6.4](https://html.spec.whatwg.org/multipage/workers.html)，Living Standard 更新于 2026-11-12；2026-11-12 核对。
> - `pageshow`/`pagehide` 的 `persisted` 与历史缓存复用（“页面离开和返回时”）：[WHATWG HTML Standard §7.2.7.6](https://html.spec.whatwg.org/multipage/nav-history-apis.html#the-pagetransitionevent-interface)，2026-11-12 核对；后台页面可能被冻结或丢弃、丢弃时不运行脚本：[Chrome Page Lifecycle API](https://developer.chrome.com/docs/web-platform/page-lifecycle-api)，最后更新 2026-10-16；2026-11-12 核对。
> - Fetch 响应体流与 `websocket` 请求模式（“更新来自服务端时”）：[WHATWG Fetch Standard §§2.2.5、5.3、5.6](https://fetch.spec.whatwg.org/)，Living Standard 更新于 2026-10-19；SSE 重连与 `Last-Event-ID`：[WHATWG HTML Standard §§9.2.2–9.2.5](https://html.spec.whatwg.org/multipage/server-sent-events.html)；WebSocket 握手与 Fetch 集成：[WHATWG WebSockets Standard §§2.1–2.2](https://websockets.spec.whatwg.org/)；浏览器来源检查与非浏览器客户端可伪造 `Origin`：[RFC 6455 §§4.2.1、10.1–10.2](https://www.rfc-editor.org/rfc/rfc6455.html)。均于 2026-11-12 核对。服务端保留历史并按 ID 重放是应用协议的条件。
