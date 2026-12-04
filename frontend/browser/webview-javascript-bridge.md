# 嵌入原生应用的页面，怎样安全地调用原生能力并更新页面包？

[上一章](navigation-history-and-url-state.md)的报表页已能在浏览器里排序和恢复地址。现在把它打包放进原生 App 的 WebView。用户仍在看报表 42，点“打开详情”却要由 App 打开原生界面。网页要向 App（下文称宿主）发送消息并等待回复，这条受控通道称为 bridge (桥接)。宿主要判断谁在请求、请求什么、当前用户能不能做。

先跟踪页面包 **report-web-17** 的一次请求，再看独立更新如何改变宿主加载的页面代码。更新源分别提供 **report-web-18** 和 **report-web-18a**，但宿主的 API 仍是 **2.0**。包名、版本、来源和返回值都是教学用值。

## 包 ID 和两个版本号各管什么

先认清三个标识。包 ID `report-web-17` 指一套具体的 HTML 和资源。bridge API 版本（2.0、2.1）说的是宿主提供哪些能力，页面包更新时用它判断能否在当前宿主上运行。每条消息里的 `protocolVersion: 1` 则让接收方知道怎样解读消息结构。这个结构称为 envelope (信封)，下例用同一个版本装入请求 ID、操作名和参数。

## 一条请求要过哪三道检查？

页面只需提出“打开报表 42”。宿主把 `openReport` 映射到自己选定的原生方法，消息传报表 ID 即可。下面用这个页面实例发出的第 17 条消息演示。

~~~json
{
  "protocolVersion": 1,
  "id": "web-17:request-17",
  "operation": "openReport",
  "payload": { "reportId": 42 }
}
~~~

宿主收到的有两部分，WebView 提供的来源信息和网页写的信封。知道页面想打开哪份报表后，还要从宿主的登录态取用户身份。

| 检查 | 回答的问题 | 依据 |
|---|---|---|
| 来源 | 哪个网页上下文发来的？ | WebView 回调的 origin、frame 信息和宿主的装载记录 |
| 参数 | 请求的是什么，格式对不对？ | 消息正文，按协议严格解析 |
| 授权 | 当前用户此刻能不能做这件事？ | 原生登录态与业务数据 |

`id` 用于把回复送回页面正在等待的请求。来源看 WebView 回调和宿主装载记录，用户是谁则从宿主的登录态取。正文里自己填的 `origin`、`isMainFrame` 或 `userId` 不参与这些判断。

### 来源检查能证明什么，不能证明什么？

先用[导航一章的 origin (源)](navigation-history-and-url-state.md)概念比较来源。即使同源，消息仍可能来自页面内嵌的 iframe，所以还要检查它来自 main frame (主框架)，即 WebView 顶层的文档。最后用宿主的装载记录确认这次回调属于当前获准的文档，避免同源的其他页面或已替换的旧 WebView 沿用许可。装载绑定怎样建立，见[选中的目录，怎样保证就是 WebView 执行的文件？](#选中的目录，怎样保证就是%20WebView%20执行的文件？)。

文档里各段脚本共享它的来源和 frame。于是能在这份文档里运行的脚本都进入桥接的信任边界，包括第三方脚本，以及因 cross-site scripting (跨站脚本，XSS)而进入的代码。若还要展示宿主控制不了的同源内容，应当用另一来源或另一 WebView 隔离，或者不给它原生能力。页面内容的验证见[不可信报表标题怎样安全显示？](../../engineering-foundations/services/sessions-and-browser-boundaries.md#不可信报表标题怎样安全显示？)。

### 宿主按什么顺序处理？

以上面这条 `openReport` 为例，逐步看宿主什么时候可以真正打开详情。

1. **确认来源。** 用平台回调和当前装载绑定做上述检查，判断能否处理这份文档的消息。
2. **解析信封。** 限制消息大小和字段，确认 `protocolVersion`、`id`、`operation`、`payload` 符合协议。
3. **判断当前能否接业务。** 每次装载时宿主的 `businessReady` 从 `false` 开始。此时只接收启动用的 `bridgeHello`，等文档通过[握手和健康检查](#新包怎样试启并晋升为稳定包？)，再开放业务调用。
4. **核对操作和参数。** 根据允许列表挑选宿主写好的处理函数。`openReport` 只接受正的安全整数 `reportId`，本例是 42。
5. **逐次判断权限。** 从原生登录态取当前主体，检查它是否有对报表 42 的 `report:read` 权限。按钮是否显示和编号是否难猜都不能说明用户权限。详见[服务怎样逐次确认这个主体能对这份资源做这个动作？](../../engineering-foundations/services/per-request-authorization.md)。
6. **执行并回复。** 宿主调用固定方法，按原请求 `id` 回信。在成功信封里，`ok` 为 `true`，`payload` 为 `{ opened: true, reportId: 42 }`。

> [!example]- 宿主入口的业务分支（中立伪代码）
> ~~~text
> handle(platformContext, isMainFrame, untrustedBody):
>   reject without executing unless platformContext.origin == platformContext.packageOrigin
>   reject without executing unless isMainFrame
>   reject without executing unless platformContext.callbackBelongsToBoundDocument
>     # 宿主由实际装载与导航建立的绑定，不是正文字段
>   request = parseAndValidateEnvelope(untrustedBody)
>   if request.operation == "bridgeHello":
>     return handleHello(request)          # 见试启一节
>   reject unless request.operation == "openReport" and businessReady
>   reject unless request.payload.reportId is a positive safe integer
>   reject unless currentNativeUser may perform report:read on request.payload.reportId
>   result = openNativeReportDetail(request.payload.reportId)
>   return { protocolVersion: 1, id: request.id, ok: true, payload: normalize(result) }
> ~~~
>
> `callbackBelongsToBoundDocument` 表示宿主的装载器和导航策略已把这个回调绑定到当前实际加载的已验证包；它不假设平台提供了可直接比较的文档 ID，具体怎样建立见[更新包要过哪三道信任检查？](#更新包要过哪三道信任检查？)。

### 被拒绝时回什么？

- 来源或 frame 不满足要求时，宿主拒绝执行。Android 可以忽略，Apple 可以用平台回复接口拒绝这次调用。两条回复路径见下一节。
- 来源通过且能取得合法的 `id` 时，可以回 `{ protocolVersion: 1, id, ok: false, error: { code: "INVALID_REQUEST" } }`。这个码表示参数或格式有误。权限不足可以用 `FORBIDDEN`，信封格式相同。

## Android 与 Apple 的桥接接口有什么不同？

两端复用上面的消息格式和宿主检查。平台决定两件事，宿主从哪里读来源，以及页面从哪里等回复。先看表中 Android 的现代入口和 Apple 的 WithReply，就能跟踪同一条 `openReport` 在两边怎样往返。

| 平台入口 | 桥接形状 | 来源信息 | 回复方式 |
|---|---|---|---|
| Android `addWebMessageListener`（现代） | 异步消息对象 | 回调给 `sourceOrigin`、`isMainFrame` | `JavaScriptReplyProxy`，按 frame 回消息 |
| Android `addJavascriptInterface`（旧） | 注入的 Java 对象 | 没有逐消息来源；所有 frame 可见 | 页面同步等待 Java 方法返回 |
| Apple `WKScriptMessageHandler` | 单向通知 | `WKScriptMessage.frameInfo` | 不返回值 |
| Apple `WKScriptMessageHandlerWithReply` | 逐调用回复 | `WKScriptMessage.frameInfo` | 该次 `postMessage()` 返回的 Promise |

### Android：addWebMessageListener

在仅加载应用自带内容的旧 WebView 里，`addJavascriptInterface` 可以直接调用受控的 Java 方法。若页面还嵌入其他来源的 frame，旧接口会给所有 frame 暴露对象，宿主无法从调用得知它来自哪里。现代接口保留“网页请求、宿主执行”的分工，把暴露范围和来源信息交给平台，并把调用改成异步消息。页面因此需要处理回复匹配与超时。

这是 AndroidX WebKit 的 `WebViewCompat.addWebMessageListener()`，1.3.0 起提供。

- **要先探测能力。** 运行时用 `WebViewFeature.WEB_MESSAGE_LISTENER` 确认当前 WebView 支持，并在 `loadUrl()` 等导航之前注册。不支持时禁用原生功能或走不含桥接的网页路径，不能静默降级成没有来源检查的旧接口。
- **规则匹配 origin。** 在本例中写 `https://reports.example`。同一源下的 `/app/report-web-17/` 和其他路径都会匹配，具体允许装载哪个包由宿主管。
- **子 frame 也会拿到对象。** 对象注入所有匹配来源的 frame，所以每条消息仍要检查 `isMainFrame` 为真。
- **回复走代理。** 回调提供 `sourceOrigin`、`isMainFrame`、消息和 `JavaScriptReplyProxy`。宿主把序列化后的响应字符串交给 `replyProxy.postMessage()`；页面从注入对象的 `message` 事件收到结果，再按信封 `id` 找到等待项。这个代理对应发消息的 frame，可以保留并多次发送；frame 导航或销毁后再发会被静默忽略。
- **拒绝时可以不回。** 来源或 frame 不可信时，宿主可以不发回任何事件，让页面在本地超时后结束等待。

### Android：addJavascriptInterface（旧入口）

它把带 `@JavascriptInterface` 的方法放到网页可见的对象上。

- Android 4.2（API 17）起、且应用 target API 17 或更高时，只有带此注解的方法可从 JavaScript 调用；面向更旧 target 的应用可能暴露更多 Java 方法。
- 无论哪种 target，对象都对 WebView 里所有 frame 可见，平台不给逐消息的来源身份。
- Java 方法在 WebView 的后台线程执行，发起调用的 JavaScript 同步等待它返回。

因此它只适合内容与导航都由宿主严格控制的遗留 WebView。

### Apple：WKScriptMessageHandler 与 WithReply

只记录页面通知时，`WKScriptMessageHandler` 足够。若页面还要知道报表 42 是否真正打开，单向通知就得另造返回通道，并处理页面离开或两次调用乱序。WithReply 由 WebKit 把每个回复交给对应调用的 Promise，保留原来的消息入口和 frame 信息。宿主仍要约定失败时怎样结束这次等待。

在创建 `WKWebView` 之前，把 `WKUserContentController` 放进 configuration，再注册具名 handler。

- **两种 handler。** 普通 `WKScriptMessageHandler` 只通知宿主，不返回值。`WKScriptMessageHandlerWithReply` 的 `postMessage(body)` 返回一个只属于本次调用的 Promise；宿主调用 `replyHandler(responseDictionary, nil)` 让它兑现。reply handler 最多调用一次。
- **版本要求。** WithReply 以及按 `WKContentWorld` 指定 handler 的注册方式要求 iOS 14 / macOS 11 或更新。较旧系统应关闭这条回复式能力，或另行定义并审查平台专属通道。
- **注册时不能限定来源。** Apple 的 handler 注册接口不接受 origin 白名单，所以宿主要在每次回调里读 `frameInfo.securityOrigin` 的 scheme、host、port，并检查 `frameInfo.isMainFrame`。`WKFrameInfo` 是这次回调的瞬时资料，不能存起来当作该 frame 永远不变的身份。
- **比较前统一端口表示。** 本例的包入口使用 `reportassets://bundle/<bundleId>/index.html`。对这样的装载地址，回调中的端口 0 对应“无端口”，比较对象是 `(reportassets, bundle, 无端口)`。若是无显式端口的 HTTPS 入口，则按有效端口 443 比较。
- **拒绝会让 Promise 失败。** 来源不可信时可以调用 `replyHandler(nil, "BRIDGE_REJECTED")`，页面的 Promise 随之 reject。在调用 reply handler 之前就释放它，Promise 也会 reject。所以 Apple 上“没有业务回复”不只表现为超时。
- **WKContentWorld 只隔离变量。** 它隔开宿主脚本与网页脚本的 JavaScript 变量，不隔开 DOM，也不能代替 frame/origin 判断。页面要主动调用的 handler 必须装在网页可调用的 content world 里。

两个平台分别把结果送到 Android 的消息事件和 Apple 的单次 Promise，返回的业务信封仍带原请求 ID。下一步由页面把这个回复还给对应的调用者。

### 线程、旧式 URL 拦截与已有 Web API

**回调要尽快返回。** Android WebMessageListener 和 Apple 消息回调都运行在应用 UI 线程 / main actor 上，不能在里面等网络或做长耗时数据库工作。异步查询，再把 UI 更新或回复送回平台要求的线程。旧 `addJavascriptInterface()` 是另一套线程模型，不能照搬。

**旧式桥接用导航请求触发原生动作。** 早年可以令隐藏 iframe 打开自定义地址，再由宿主拦截。回复通道、请求 ID 和错误处理都要自己设计，来源尤其难确认。Android `WebResourceRequest.isForMainFrame()` 回答的是该请求要加载哪个框架，URL 则是它要去的地址。Apple 的导航回调另外提供 `WKNavigationAction.sourceFrame`，可以检查请求从哪个框架发起。只有目标 URL 的旧入口，应限于宿主全程控制内容和导航的 WebView，继续逐次校验正文和权限。下文的本地包加载服务则用自定义地址找到包内文件，原生业务调用仍走桥接。

**已有 Web API 不必再桥一次。** 例如 Android WebView 里的 `navigator.geolocation` 不会绕过宿主：在安全 origin 上调用、且 WebView 尚无该 origin 的权限决定时，会进入 `WebChromeClient.onGeolocationPermissionsShowPrompt(origin, callback)`，由宿主通过 callback 决定网页能否用这个 Web API；原生应用自己能否读设备位置，还要走 Android 的运行时位置权限流程。不要只为转发一个已有 Web API 就开放泛化的桥接方法。

## 页面端怎样等待回复、处理超时和离页？

同一个报表页可能连续发两条请求。先为 `web-17:request-17` 建一个等待项，再为 `web-17:request-18` 建第二个。若第二条先完成，按回复的 `id` 就能找到并移除第二个等待项，第一条继续等自己的结果。未知、超时或重复的回复没有对应的等待项，可以丢弃。

这里的 `web-17` 是本次页面实例的代号。同一个包重新装载也要换实例代号，免得迟到的回复撞上新页面的请求。会改变状态的操作还需要宿主层面的幂等规则，页面内的请求 ID 只用来收回复。

> [!example]- 页面端请求管理：按 ID 匹配、超时与清理
> `transport.send()` 是每个平台各自的适配器：
>
> - Android：调用注入对象的 `postMessage(JSON.stringify(envelope))`，并把该对象的 `message` 事件交给 `bridge.receive(event.data)`。
> - Apple：只调用 `window.webkit.messageHandlers.reportBridge.postMessage(envelope)`，把返回的原生 Promise 直接交给 `request()`。`request()` 会用本次 `id` 检查 Promise 结果，所以 Apple 适配器不要再调用一次 `receive()`。
>
> 把一次等待拆成三步。`request()` 先登记 `pending`，再发送消息。`receive()` 按 ID 查表，找到就清计时器并兑现或拒绝相应 Promise。超时或离页也会清表。`generation` 是页面实例代号，生产环境可由宿主提供，或在可用时使用 `crypto.randomUUID()` 等方式生成。
>
> ~~~javascript
> function createPageBridge(transport, generation, timeoutMs = 8000) {
>   if (typeof generation !== "string" || generation.length === 0) {
>     throw new TypeError("A page-instance generation is required");
>   }
>   const pending = new Map();
>   let nextId = 0;
>   let disposed = false;
>
>   function fail(id, code) {
>     const waiter = pending.get(id);
>     if (!waiter) return false;
>     pending.delete(id);
>     clearTimeout(waiter.timer);
>     waiter.reject(new Error(code));
>     return true;
>   }
>
>   function receive(value, expectedId) {
>     let reply;
>     try {
>       reply = typeof value === "string" ? JSON.parse(value) : value;
>     } catch {
>       return false;
>     }
>     if (!reply || reply.protocolVersion !== 1 || typeof reply.id !== "string") return false;
>     if (expectedId !== undefined && reply.id !== expectedId) return false;
>     const waiter = pending.get(reply.id);
>     if (!waiter) return false; // 超时、重复或旧页面代号的迟到响应
>     pending.delete(reply.id);
>     clearTimeout(waiter.timer);
>     if (reply.ok === true) {
>       waiter.resolve(reply.payload);
>     } else if (reply.ok === false && typeof reply.error?.code === "string") {
>       waiter.reject(new Error(reply.error.code));
>     } else {
>       waiter.reject(new Error("INVALID_BRIDGE_REPLY"));
>     }
>     return true;
>   }
>
>   function request(operation, payload, requestTimeoutMs = timeoutMs) {
>     if (disposed) return Promise.reject(new Error("BRIDGE_CONTEXT_GONE"));
>     const id = generation + ":request-" + (++nextId);
>     const envelope = { protocolVersion: 1, id, operation, payload };
>     return new Promise((resolve, reject) => {
>       const timer = setTimeout(() => fail(id, "BRIDGE_TIMEOUT"), requestTimeoutMs);
>       pending.set(id, { resolve, reject, timer });
>       try {
>         const response = transport.send(envelope);
>         if (response && typeof response.then === "function") {
>           response.then(
>             value => {
>               if (!receive(value, id)) fail(id, "INVALID_BRIDGE_REPLY");
>             },
>             () => fail(id, "BRIDGE_TRANSPORT_ERROR"),
>           );
>         }
>       } catch {
>         fail(id, "BRIDGE_SEND_FAILED");
>       }
>     });
>   }
>
>   function dispose() {
>     if (disposed) return;
>     disposed = true;
>     for (const id of pending.keys()) fail(id, "BRIDGE_CONTEXT_GONE");
>   }
>
>   return { request, receive, dispose };
> }
> ~~~
>
> Apple 的 Promise 成功回调会传入本次的 `expectedId`。若 A 的 Promise 意外收到声称属于 B 的信封，`receive` 在查找 B 之前就判为错配，A 以 `INVALID_BRIDGE_REPLY` 结束，B 继续等自己的 Promise。Apple 宿主的 `BRIDGE_REJECTED` 让 Promise reject，在这里映射为 `BRIDGE_TRANSPORT_ERROR`。Android 的 `message` 事件没有逐调用 Promise，只能按信封 `id` 匹配。

超时和离页只结束页面这一侧的等待：

- **离页时调用 `dispose()`。** 它清掉计时器，以本地错误结束所有等待。随后到达的 Android 回复或 Apple Promise 结果会被丢弃，因为对应的 `id` 已从 `pending` 清除。页面从 back/forward cache (前进/后退缓存，BFCache) 恢复后，分配新的页面实例代号并重建通道。
- **没收到回复不等于没发生。** 宿主可能已经打开了详情。有业务副作用的操作要另定取消、查状态或幂等策略，不能自动盲目重放。
- **宿主也要清理。** 更换或销毁 WebView 时撤销 handler，取消对旧页面的回调，释放等待对象。

取消是另一条协议消息，不是页面清掉计时器。只有宿主操作本身可取消、原生侧保存了取消句柄，并校验取消消息的请求 ID 与权限时，取消才停得住工作；已经发生的副作用，超时或取消都不保证回滚。操作不可取消时，宿主照常完成，旧页面的迟到结果被丢弃。超时与取消各停得住什么，通用规则见[取消、超时和并发上限各自停得住什么？](../javascript/cancellation-timeouts-and-concurrency.md)。

## 更新包要过哪三道信任检查？

页面随 App 一起发布时，两端可以一起验收，但调整网页也得重新发 App。一旦允许单独更新，下载的页面包可能需要当前宿主还没有实现的能力。直接覆盖旧目录还可能把旧 HTML 和新脚本混在一起。为此先保留能启动的稳定包，再检查候选包能否独立加载。

在 `report-web-17` 已能正常处理请求的基础上，更新要解决三个问题。前两项决定候选包有没有资格试启，第三项把已验证的候选落实到真正运行的代码。

| 检查 | 要回答的问题 | 判断依据 |
|---|---|---|
| 发布者与文件 | 下载的是获准发布者发布的那套文件吗？ | 验发布者签名，再比对文件与已签名的清单 |
| API 兼容 | 这套页面代码能在 API 2.0 的宿主上运行吗？ | 当前 API 版本是否落在清单声明的范围内 |
| 实际装载 | 收到请求的 WebView 真正在运行哪一套文件？ | 由宿主控制装载目录、资源和导航，并绑定到当前 WebView |

试启通过后，运行时仍按[每次请求的检查](#一条请求要过哪三道检查？)决定某个用户能否打开特定报表。

### 怎样得到一个可信且兼容的候选包？

1. **先启动稳定包。** 宿主读持久化记录，先处理上次可能中断的试启，再加载稳定包。本次从 `report-web-17` 开始，更新检查在后台做。中断后怎样选回稳定包，见[恢复分界在哪里](#恢复分界在哪里？)。
2. **从允许的更新源取候选。** 从 `https://updates.example/packages/<bundleId>.zip` 下载到候选目录，按策略限制重定向。manifest (清单)写明不可变包 ID、所需 API、入口和资源列表，给出每个文件的大小和摘要。应用用内置的发布者信任信息验清单签名。
3. **验证候选文件。** 用已验签的清单比对包 ID、文件大小和摘要。摘要用来确认收到的字节符合签名者声明的内容。若只拿下载响应自己附带的摘要对比，就还缺少发布者身份的依据。不符时放弃候选，继续用 17。
4. **比较 API 范围。** 独立验过签名和文件的 `report-web-18` 最低需要 2.1，当前宿主的 2.0 达不到。另一个候选 `report-web-18a` 用它自己的清单和签名通过验证，声明范围包含 2.0，可以进入试启。

图中两条分支都从自己的候选包出发，目录、签名和兼容性分别判断。

![更新源分别提供 report-web-18 与 report-web-18a：前者最低需要 API 2.1 而被拒绝；后者单独通过完整性校验且兼容 API 2.0，才进入试启](resources/webview-bundle-compatibility.svg)

### 选中的目录，怎样保证就是 WebView 执行的文件？

现在宿主已经选出可以试启的候选目录。要兑现刚才的逐文件检查，WebView 请求入口和脚本时就得从这个目录取得字节。如果缺失文件时仍能到同源网络上拿脚本，页面的 origin 一样，实际执行的代码却会变。因此要把装载和导航也交给宿主管理。

- **包内资源未命中就失败。** 宿主装载器从选中的不可变目录读入口 HTML、JavaScript 和其他可执行资源；找不到就加载失败，不回源到同域网络。
- **不载入包外可执行脚本。** 产品若确实需要远程脚本，它的供应方也进入可信边界，不能算作已被本地包摘要验证。
- **限制主 frame 导航。** 带原生能力的 WebView 只装载宿主认可的包入口。
- **每次装载建立一份绑定。** 本例换包或重载时新建 WebView 和 handler，handler 关联实际加载的包 ID 与宿主分配的实例代号。这个代号由宿主管理，用于判断回调属于哪个 WebView。切换或销毁前先关闭旧实例的业务入口并撤销绑定。宿主收到回调时只认当前有效的绑定。
- **包 ID 以装载记录为准。** 页面在握手里自报的包 ID 只用来发现不匹配，不单独证明脚本来源。

两个平台把已验证目录映射成页面 origin 的方式不同：

- **Android `WebViewAssetLoader`** 把本例目录映射到 `https://reports.example/app/<bundleId>/index.html`。它本身不验证包签名；默认 path handler 未命中时可以回退到网络，所以持有原生能力的装载器必须对包内资源未命中 fail closed (失败即拒绝)。
- **Apple `WKURLSchemeHandler`** 只服务 WebKit 不原生处理的自定义 scheme，不能注册 `https`。本例用 `reportassets://bundle/<bundleId>/index.html`，在 handler 里从对应不可变目录读入口与资源。

> [!info] 自定义 scheme 页面的 origin 是否 opaque（WebKit 固定提交，核对于 2026-11-13）
> opaque origin (不透明源)不能当成预期的 scheme、host、port 元组比较。WebKit 的 Cocoa 实现按 App 链接的 SDK 分两种行为。旧 SDK 在 URL 有效且通过 no-access 检查后建立元组，新 SDK 还要求自定义 scheme 已注册 handler。本例的 `reportassets` 已注册，在核对的代码中对应 `(reportassets, bundle, 无端口)`。宿主应核对目标 SDK 与系统的实际回调。若换成 `loadFileURL`，也要重新核对来源。

更新包从 `https://updates.example/packages/<bundleId>.zip` 下载，但这个下载地址不会成为 WebView 里文档的 origin。下载源负责“从哪取”，来源门比较的是上面映射出的页面 origin；两者分开配置。

## 新包怎样试启并晋升为稳定包？

最直接的切换是验签、校验版本后就把 18a 标为稳定。如果它实际加载失败，下一次启动仍会选择 18a。先保留稳定指针和恢复记录，再用独立的 WebView 试启，就能在确认之前回到 17。需要暂存两个版本，并把恢复、超时和晋升写进同一个状态机。

### 先写恢复记录，再切换

先持久化 `{ stable: "report-web-17", trial: "report-web-18a", pending: true }`。`stable` 指向可以恢复的包，`trial` 记录本次候选，`pending` 表示试启还没有确认。确认写入后，宿主才在新的 WebView 里装载 18a 并建立绑定。此刻 18a 是当前正在试的页面，持久化的稳定包仍是 17。

页面加载后通过同一桥接入口发出 `bridgeHello`。在这个新实例里它是第一条消息。

~~~json
{ "protocolVersion": 1, "id": "web-18a:request-1",
  "operation": "bridgeHello", "payload": { "bundleId": "report-web-18a" } }
~~~

`bridgeHello` 先过业务请求也要经过的来源、主 frame、装载绑定和信封检查。它是 `businessReady` 为 `false` 时唯一能继续处理的消息，页面还不能打开报表详情。

### 15 秒内完成健康检查和晋升

宿主收到这次 hello 后，还要确认文档已真正可用。以下步骤必须在宿主从持久化 pending 记录起算的 15 秒内完成。

1. 用实际绑定的包 ID 核对页面自报的 `bundleId`，确认 API 2.0 符合这份候选清单。
2. 检查文档和资源是否正常加载，并执行无副作用的原生探测，例如确认宿主能调用已注册的 API 处理路径。
3. 原子提交 `stable=18a, pending=false`。从这次提交起，下一次启动会选择 18a。

只有提交成功后，宿主才置 `businessReady=true`，并按原 `id` 回复：

~~~json
{ "protocolVersion": 1, "id": "web-18a:request-1", "ok": true,
  "payload": { "bridgeApi": "2.0", "businessReady": true } }
~~~

页面用 `bridge.request("bridgeHello", { bundleId: "report-web-18a" }, 20_000)` 发出这条消息。得到已匹配 ID 的成功回复后，再根据返回的 `payload.businessReady === true` 启用“打开详情”。

> [!example]- 宿主入口的 bridgeHello 分支（中立伪代码）
> ~~~text
> handleHello(request):
>   require protocol 1, valid id, request.payload.bundleId == boundBundleId
>   require selectedBridgeApi in verifiedManifest.apiRange
>   run host-owned document/API checks and harmless health probe before startupDeadline
>   if trialPending:
>     atomically persist stable=candidate, pending=false before startupDeadline
>     # 这次持久提交就是恢复分界；之后回复迟到也不能撤销它
>   businessReady = true
>   return { protocolVersion: 1, id: request.id, ok: true,
>            payload: { bridgeApi: selectedBridgeApi, businessReady: true } }
>
> while trialPending, on failure or startupDeadline expiry:
>   keep businessReady = false
>   reply { protocolVersion: 1, id: request.id, ok: false, error: { code: "TRIAL_FAILED" } }
>     only when a valid id and live reply channel remain
>   destroy trial WebView; reload stable bundle
>   clear pending durably, or retain it so the next startup restores stable first
> ~~~

两端的计时器各管各的：

| 计时器 | 时长 | 由谁负责 | 到期做什么 |
|---|---|---|---|
| 宿主试启 deadline | 15 秒，从 pending 记录写入成功起算 | 宿主 | 覆盖装载、有效 hello、健康检查和晋升提交；提交前到期就恢复 17 |
| 页面等待 hello | 20 秒，从发起 hello 开始 | 页面 `request()` | 只结束页面等待 |
| 页面等待普通业务请求 | 8 秒，从发起该请求开始 | 页面 `request()` | 只结束页面等待 |

把 pending 写入的时刻记作第 0 秒。如果页面在第 4 秒发 hello，宿主仍须在第 15 秒前完成，页面的本地等待最早在第 `4 + 20 = 24` 秒到期。这给原生侧留出处理失败的余量。宿主要让到期处理和晋升提交服从同一个状态转换，避免一边提交 18a、一边恢复 17。

读图时先沿中间走到健康检查，再看是否已持久化晋升结果。页面只有在提交之后才能收到成功回复。

![report-web-18a 按 Android HTTPS 与 Apple 自定义 scheme 的实际 origin 装载；同 ID bridgeHello 在 15 秒宿主限时内完成健康检查，原子晋升后才报告 businessReady；提交前加载、握手、探测或晋升失败回退 17，晋升提交前进程退出由 pending 启动恢复](resources/webview-bundle-trial-recovery.svg)

### 恢复分界在哪里？

下次启动该选 17 还是 18a，要看 `stable=18a, pending=false` 是否已经持久化。

| 失败时点 | 宿主如何恢复 |
|---|---|
| 提交前，进程仍在 | 加载、握手、探测或持久提交失败时，业务保持关闭。有可用回复通道就先尝试返回 `TRIAL_FAILED`，然后销毁试启 WebView，装回 17。到期但未提交也走这里。 |
| 提交前，进程已退出 | 下次启动看到 `pending=true`，先恢复 17，再建立有桥接能力的 WebView。 |
| 提交后，启动就绪回复尚未送达 | 18a 已是稳定包。下次装载 18a，重新走该次启动的检查和握手。 |

恢复 17 后清除 `pending`。清除失败时保留记录，下次启动仍可选回 17。本次更新周期内不再试同一个不可变包 ID，后续按更新策略退避。

稳定包（无论 17 还是晋升后的 18a）的每次重载都走同样的检查和健康门，只有 `bridgeHello` 成功才返回业务就绪。稳定页自己加载或握手失败时，桥保持关闭，宿主显示错误与重试界面。

### 握手证明了什么？

收到合法的 hello，说明这份文档能与宿主用约定的信封通信。收到 `businessReady: true`，说明宿主还完成了装载核验、兼容和健康检查，对试启包也已经持久化晋升。页面自报的 ID 用来核对，文档的内容身份以宿主的实际装载为准。若新包换了 origin，也要同时更新装载和桥接的来源配置。

## 工程信任之外还有哪些约束？

**应用商店政策。** 原子切换、签名和桥接白名单解决的是工程信任，不能替代对分发政策的判断：

- Apple 当前审核指南限制下载或执行会改变 App 功能的代码；若产品属于指南列出的 HTML5/JavaScript 小程序等软件类别，还有额外规则，包括未经 Apple 事先许可不得向这些软件开放原生平台 API。
- Google Play 把 WebView 里的 JavaScript 列为解释执行代码的例外之一，但解释代码仍不得造成违反 Play 政策的功能。这不是对任意热更新的批准。

具体应用是否合规，取决于实际产品与当时的规则。

**密钥与日志。** 页面包不持有长期密钥、原生登录凭证或最终权限。秘密留在原生安全存储或服务端，每次敏感调用仍从当前原生会话和业务数据做授权。按包版本记录签名/摘要验证和兼容结果，按调用记录操作、授权结果和关联 ID，有助于定位错误和决定回滚；日志里不写会话秘密或完整的敏感 payload。

## 本章交出了什么？

对同一个“打开详情”按钮，页面拿到的是一条可以等待结果的消息通道。宿主只有确认当前文档、操作和权限后才打开详情。即使换了包，晋升前仍能恢复旧版本，晋升后每次请求也继续走同一套检查。

浏览器窗口之间通过 `postMessage` 通信时，也要根据平台提供的信息核对来源，再检查正文。对应规则见[浏览器能把状态存在哪里，标签页和窗口之间怎样互相通知？](../ui-state/browser-storage-and-cross-context-messaging.md)。

回到主线阅读，下一组章节用同一份报表讨论[页面结构怎样让所有人都能读懂和操作](../html-css/semantic-structure-and-accessibility.md)。

> [!info]- 来源
> - **Android 现代桥接与旧入口概览。** Android Developers，[Access native APIs with JavaScript bridge](https://developer.android.com/develop/ui/views/layout/webapps/native-api-access-jsbridge)：Use addWebMessageListener、Initialization、Key features、addJavascriptInterface 及线程/frame 边界，2026-11-12 核对。支持“Android：addWebMessageListener”“Android：addJavascriptInterface（旧入口）”。
> - **AndroidX 接口细节。** [WebViewCompat.addWebMessageListener](https://developer.android.com/reference/androidx/webkit/WebViewCompat)（1.3.0 起、运行时 feature check、origin rule 格式、对象注入与回复代理）；[WebMessageListener](https://developer.android.com/reference/androidx/webkit/WebViewCompat.WebMessageListener)（`sourceOrigin`、`isMainFrame`、`replyProxy`、UI 线程、`file:`/`content:` 的 opaque origin），2026-11-12 核对。
> - **Android 旧桥接风险与导航拦截语义。** [WebView.addJavascriptInterface](https://developer.android.com/reference/android/webkit/WebView)（全 frame 暴露、旧 target 的注解边界、调用线程与返回行为）；[Insecure WebView native bridges](https://developer.android.com/privacy-and-security/risks/insecure-webview-native-bridges)；[WebResourceRequest](https://developer.android.com/reference/android/webkit/WebResourceRequest)（`isForMainFrame()` 与目标 URL），2026-11-12 核对。支持“线程、旧式 URL 拦截与已有 Web API”。
> - **Apple 消息、回复与 frame。** Apple Developer Documentation：[WKScriptMessageHandler](https://developer.apple.com/documentation/webkit/wkscriptmessagehandler)、[WKScriptMessageHandlerWithReply](https://developer.apple.com/documentation/webkit/wkscriptmessagehandlerwithreply)、[WKUserContentController](https://developer.apple.com/documentation/webkit/wkusercontentcontroller)、[WKFrameInfo](https://developer.apple.com/documentation/webkit/wkframeinfo)、[WKNavigationAction.sourceFrame](https://developer.apple.com/documentation/webkit/wknavigationaction/sourceframe)，2026-11-12 核对。支持“Apple：WKScriptMessageHandler 与 WithReply”。
> - **Apple WithReply 版本与 Promise 失败。** WebKit 头文件 [`WKScriptMessageHandlerWithReply.h`](https://github.com/WebKit/WebKit/blob/main/Source/WebKit/UIProcess/API/Cocoa/WKScriptMessageHandlerWithReply.h)：reply handler 最多调用一次、传入 error 字符串使 Promise reject、调用前释放也 reject；[`WKUserContentController.h`](https://github.com/WebKit/WebKit/blob/main/Source/WebKit/UIProcess/API/Cocoa/WKUserContentController.h)：WithReply 与 contentWorld 注册入口 iOS 14 / macOS 11 起可用。WWDC20 [Discover WKWebView enhancements](https://developer.apple.com/videos/play/wwdc2020/10188/) 09:03–09:55（content world 变量隔离）、13:47–14:45（WithReply Promise）；[WKContentWorld](https://developer.apple.com/documentation/webkit/wkcontentworld)（DOM 由不同 world 共用）。版本边界以公开头文件与文档为准，2026-11-12 核对。
> - **Apple origin 端口规范化。** [WKSecurityOrigin](https://developer.apple.com/documentation/webkit/wksecurityorigin) 的 scheme/host/port 与 [WebKit 实现](https://github.com/WebKit/WebKit/blob/e95d3cb282b586c54897b153b498c4fa46310d0a/Source/WebKit/UIProcess/API/Cocoa/WKSecurityOrigin.mm#L53-L66)，2026-11-12 核对；比较前按 origin 语义换算有效端口。
> - **WebView 中的 Web API 权限。** Android [WebChromeClient.onGeolocationPermissionsShowPrompt](https://developer.android.com/reference/android/webkit/WebChromeClient#onGeolocationPermissionsShowPrompt(java.lang.String,android.webkit.GeolocationPermissions.Callback))；[Request location permissions](https://developer.android.com/develop/sensors-and-location/location/permissions)，2026-11-12 核对。
> - **本地资源的 origin 与回源。** Android [Load in-app content](https://developer.android.com/develop/ui/views/layout/webapps/load-local-content)（WebViewAssetLoader 与未命中回源）；Apple [WKURLSchemeHandler](https://developer.apple.com/documentation/webkit/wkurlschemehandler)、[setURLSchemeHandler](https://developer.apple.com/documentation/webkit/wkwebviewconfiguration/seturlschemehandler%28_%3Aforurlscheme%3A%29)（不能接管 `https`）；WebKit [`SecurityOriginData.cpp`](https://github.com/WebKit/WebKit/blob/e95d3cb282b586c54897b153b498c4fa46310d0a/Source/WebCore/page/SecurityOriginData.cpp#L211-L231) 的 Cocoa 条件分支，2026-11-13 核对。支持“选中的目录，怎样保证就是 WebView 执行的文件？”。
> - **发布签名与文件摘要的分工。** [The Update Framework Specification，Targets role](https://theupdateframework.github.io/specification/latest/#targets) 与 [Targets metadata](https://theupdateframework.github.io/specification/latest/#file-formats-targets)，支持用签名保护清单、用清单中的文件长度与摘要验证字节。本章的包格式和试启记录是合成设计。
> - **页面代码的应用商店分发。** Apple [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/) §2.5.2（自包含、下载/执行改变功能的代码）、§4.7.2（该类小程序暴露原生 API 的限制）；Google Play [Developer Program Policy](https://support.google.com/googleplay/android-developer/answer/18265346) Device and Network Abuse（解释器代码例外，该版自 2026-10-29 生效），2026-11-12 核对。
> - 试启协议（pending 记录、15/20/8 秒计时、恢复分界）、`bridgeHello` 信封与包名均为本章合成设计，不出自平台文档。
