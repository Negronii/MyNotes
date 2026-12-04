# 服务进程收到停止信号后，怎样排空工作并安全退出？

[上一章](stream-backpressure-and-partial-output.md)把一次导出拆成等待查询、压缩、写入和发布几个能观察的阶段。现在部署平台要求整个进程退出，除了等这些阶段收尾，还得先停掉新工作的入口，才有机会把手上的工作减到零。

## 收到 SIGTERM 时，手上有哪两类工作？

报表服务滚动发布时，API 进程和导出进程分别收到 `SIGTERM`，也就是请求终止的信号。两边要收尾的工作不同。

- **API 进程**正给一个 HTTP 客户端发送 `acct-17` 的三行 CSV。它可以继续发完，也可以在请求断开或用尽关停预算时中止生成器。客户端可能只收到一部分。
- **导出进程**持有 `job-demo-731` 的 attempt 1。发起这项作业的 HTTP 请求早已结束，后续由持久 job 记录和队列接手。若时间只够停下这次本地执行，持久作业仍需要有人恢复。

先看 API 进程怎样让现有响应继续、拒绝后来者，再把同一顺序用到导出进程的任务领取和归还。

## 为什么先拒绝新工作，再关连接？

如果进程直接退出，已经写出表头的响应就会被截断。如果只通知负载均衡器摘流量，路由更新前依旧有请求能进来。graceful shutdown (优雅关停) 先停止接受新工作，再排空，也就是给已开始的工作留一段时间完成，超时后转为取消和清理。

1. **先在进程内停止接单。** 在信号回调里同步设置 `draining = true`，请求入口在开始新报表或产生副作用之前检查它。即使新请求走已经建立的 keep-alive (持久连接)，入口也返回 `503` 和 `Connection: close`。
2. **收起外部入口。** 把 readiness (就绪状态) 设为 false，让平台开始摘流量，同时调用 `server.close()` 停止接受新的 TCP 连接。Node.js v19 起也会清理调用时已空闲的连接，正在写的响应仍可继续。
3. **补关新近空闲的连接。** 等在途请求处理函数（handler）都退出后，本例调用 `server.closeIdleConnections()`。第一次扫连接时，有的 keep-alive 连接还在发正文，发完才空闲，补扫可以更早关闭它们。

## HTTP 关闭完成为什么不等于工作结束？

假设客户端主动断开，连接已经没了，handler 却可能还在等刚发出去的数据库查询。因此发起 `server.close()` 后，进程同时等 HTTP 服务器的关闭回调和在途 handler 的完整 Promise。等到 handler 结算，可以知道它已经退出，再按各资源的清理结果决定是否能关闭共享依赖。

进程内的截止时间到了，可以先通知在途任务协作取消，再用 `server.closeAllConnections()` 强关普通 HTTP(S) 连接。这一步放在 `server.close()` 之后，保证已停止接受新连接。WebSocket 或 HTTP/2 由相应的 server 或 session 管理方关闭并确认。平台上的 supervisor (进程监管者) 另行计时，进程内的取消和后续清理都得在它允许的时间内完成。

## 关停代码怎样组织？

回放用可取消的计时器代替每行的数据库等待。表头先发，之后默认每 100 ms 发一行，`--slow` 则每 600 ms 发一行。收到信号后给自然完成留 1 s，正好能比较同一份响应在预算内写完和到期被截断两种结果。

看图时，先顺着最上方的 API 路径走到并行等待。两边都能自然结束时，直接走清理。到期则先发取消，再继续等两边收尾。左侧红线是从进程外部开始的独立计时。

![API 进程同步关闸后分别等连接和应用工作，内部到期只改变收尾方式](resources/node-service-shutdown-lifecycle.svg)

代码在关闸后取 `inFlight` 的快照，其中是已接收 handler 的完整 Promise，覆盖流和 `finally`。响应提前关闭时，请求自己的控制器发出取消。若该信号已触发，`AbortError` 或过早关闭可以按预期的中止处理。其他错误由请求失败路径记录。两个关停等待都明确走完后，示例才记录依赖清理。重复的停止信号复用同一个 `shutdownPromise`。

> [!example]- 可运行的关停回放
> ~~~javascript
> // 保存为 shutdown-demo.cjs，分别运行下面两条命令。
> // node shutdown-demo.cjs
> // node shutdown-demo.cjs --slow
> const http = require('node:http');
> const { Readable } = require('node:stream');
> const { pipeline } = require('node:stream/promises');
> const { setTimeout: sleep } = require('node:timers/promises');
>
> const rowDelayMs = process.argv.includes('--slow') ? 600 : 100;
> const rows = ['event-1,acct-17,12', 'event-2,acct-17,8', 'event-3,acct-17,-2'];
> const inFlight = new Set();
> const requestControllers = new Set();
> let draining = false;
> let shutdownPromise;
>
> function track(promise) {
>   inFlight.add(promise);
>   promise.then(() => inFlight.delete(promise), () => inFlight.delete(promise));
>   return promise;
> }
>
> async function* acct17Csv(signal) {
>   try {
>     yield 'id,accountId,amount\n';
>     for (const row of rows) {
>       await sleep(rowDelayMs, undefined, { signal });
>       signal.throwIfAborted();
>       yield row + '\n';
>     }
>   } finally {
>     console.log('report source cleanup complete');
>   }
> }
>
> async function handleRequest(request, response) {
>   if (request.method !== 'GET' || request.url !== '/reports/acct-17.csv') {
>     response.writeHead(404, { Connection: 'close' });
>     response.end('not found');
>     return;
>   }
>
>   const controller = new AbortController();
>   requestControllers.add(controller);
>   const abortOnPrematureClose = () => {
>     if (!response.writableFinished) controller.abort(new Error('client disconnected'));
>   };
>   response.once('close', abortOnPrematureClose);
>
>   try {
>     response.writeHead(200, { 'Content-Type': 'text/csv; charset=utf-8' });
>     await pipeline(
>       Readable.from(acct17Csv(controller.signal), { objectMode: false }),
>       response,
>       { signal: controller.signal },
>     );
>   } catch (error) {
>     const expectedStop = controller.signal.aborted &&
>       (error.name === 'AbortError' || error.code === 'ERR_STREAM_PREMATURE_CLOSE');
>     if (!expectedStop) throw error;
>     console.log('report response stopped:', error.message);
>   } finally {
>     response.off('close', abortOnPrematureClose);
>     requestControllers.delete(controller);
>   }
> }
>
> const server = http.createServer((request, response) => {
>   if (draining) {
>     response.writeHead(503, { Connection: 'close' });
>     response.end('service draining');
>     return;
>   }
>   track(handleRequest(request, response)).catch(error => {
>     console.error('request failed:', error);
>     process.exitCode = 1;
>     if (!response.destroyed) response.destroy(error);
>   });
> });
>
> function markReadiness(ready) {
>   console.log('ready:', ready);
> }
>
> async function closeOwnedResources() {
>   // 本回放没有外部资源；生产在这里逐个等待资源所有者确认释放。
>   console.log('resource cleanup complete');
> }
>
> const listening = new Promise((resolve, reject) => {
>   const onListening = () => { server.off('error', onError); resolve(); };
>   const onError = error => { server.off('listening', onListening); reject(error); };
>   server.once('listening', onListening);
>   server.once('error', onError);
> });
> listening.catch(error => {
>   console.error('server startup failed:', error);
>   process.exitCode = 1;
> });
> server.listen(0, '127.0.0.1', () => {
>   if (!draining) markReadiness(true);
>   console.log('listening:', server.address().port);
> });
>
> function shutdown(signal) {
>   if (shutdownPromise) return shutdownPromise;
>   draining = true;
>   markReadiness(false);
>   console.log('received:', signal);
>
>   const serverClosed = listening.then(() => new Promise((resolve, reject) => {
>     server.close(error => (error ? reject(error) : resolve()));
>   }));
>   const workFinished = Promise.allSettled([...inFlight])
>     .then(() => server.closeIdleConnections());
>
>   const deadline = setTimeout(() => {
>     console.log('deadline: abort in-flight request streams and close HTTP connections');
>     for (const controller of requestControllers) controller.abort(new Error('shutdown deadline'));
>     // 启动时收到信号，也先由 serverClosed 那一路发起 server.close()。
>     listening.then(() => server.closeAllConnections(), () => {});
>   }, 1_000);
>
>   shutdownPromise = (async () => {
>     try {
>       const waits = await Promise.allSettled([serverClosed, workFinished]);
>       const failures = waits.filter(result => result.status === 'rejected');
>       if (failures.length > 0) {
>         for (const failure of failures) console.error('shutdown wait failed:', failure.reason);
>         process.exitCode = 1;
>         return;                       // 无法确认 HTTP 或应用工作已结束：保留依赖
>       }
>       clearTimeout(deadline);
>       try {
>         await closeOwnedResources();
>       } catch (error) {
>         console.error('resource cleanup failed:', error);
>         process.exitCode = 1;
>       }
>     } finally {
>       clearTimeout(deadline);
>     }
>   })();
>   return shutdownPromise;
> }
>
> function onShutdown(signal) {
>   shutdown(signal).catch(error => {
>     console.error('shutdown failed:', error);
>     process.exitCode = 1;
>   });
> }
>
> process.on('SIGTERM', onShutdown);
> process.on('SIGINT', onShutdown);
> ~~~

在 Node.js v26.13.1 上，客户端从日志里的端口请求 `/reports/acct-17.csv`。它在收到第一个响应块（表头）的 `data` 事件时向服务进程发 `SIGTERM`。下面的行发送时间从开始送正文算起，发信号后的等待预算是 1 s。

- **默认模式**每 100 ms 发一行。三行约 300 ms 发完，客户端收到完整的 CSV。生成器清理、HTTP 关闭和资源清理都在 1 s 截止时间前完成，进程以 0 退出。
- **`--slow` 模式**每 600 ms 发一行。第一行约 600 ms 发出，第二行要到约 1,200 ms。客户端收到表头和 `event-1` 后连接中断。服务到期发出取消并关闭连接，生成器执行 `finally`，handler 随后结束，进程以 0 退出。
- **重复信号**时，慢模式下间隔 150 ms 连发两次 `SIGTERM`。两次拿到的是同一个 `shutdownPromise`，流程只走一遍，退出码为 0。

保留客户端 keep-alive，单独去掉回复结束后的补扫做对照。正文仍完整送达，HTTP 持久连接却继续闲置，直到 1 s 的强关分支才关闭。这解释了为什么客户端收到末行和 HTTP 服务器报告关闭可能相差一段时间。

## 各类资源等到什么状态才能关闭？

例子中，应用侧的 `Promise.allSettled([...inFlight])` 是为了等所有 handler 都退出，其中可以有失败的响应。示例只有合成计时器。若 handler 等的是数据库、工作线程或文件，退出前应把收尾结果交给关停协调者。这样，协调者知道何时可以关掉共享依赖。

| 资源或副作用 | 等到什么状态 | 可以做的下一步 |
| --- | --- | --- |
| 监听入口和普通 HTTP(S) 连接 | `server.close()` 的回调报告成功 | 记录 HTTP 已结束，继续等应用工作 |
| 请求内的 CSV 流 | 管线结算，生成器已完成自己的清理（本例为 `finally` 的日志） | 将这个 handler 从在途工作中移除 |
| 数据库游标与连接 | 查询返回或驱动确认取消，游标关闭已完成 | 归还连接，各使用者都确认后再关池 |
| 对照方案的工作线程 | 收到[压缩结束或停止确认](node-threads-processes-and-workers.md#worker%20为什么收不到取消消息？)，或已观察到线程退出并按失败处理 | 按工作线程协议归还或补充一个槽 |
| 写入和本地发布 | 在途写入收尾且文件关闭。若已提交改名，还需取得改名结果 | 按[管线和发布的完成信号](stream-backpressure-and-partial-output.md#中途失败留下什么：部分输出与发布裁决)处理路径和清理 |

若 HTTP 关闭失败，或仍有资源的使用状态未知，按失败路径保留仍可能被占用的依赖并记录原因。已完成的响应是否成功和进程能否安全释放资源需要分别判断。

## 持久作业在关停中怎样处理？

导出进程也先关入口，让队列消费者停止领取新 job。broker (消息代理) 已送来但还没开始处理的投递，可以按队列契约退回，或随消费者连接关闭交还给 broker。接下来只处理手上的 attempt 1。

- **能在预算内做完，就做完。** 读完剩余页、压缩、写出、发布，由协调者按 attempt 条件提交结果，再确认这条消息。
- **做不完，就交给恢复流程。** 协调者停止取新页，让默认 gzip 管线、在途查询和写入各自收尾。若用了对照方案，再等工作线程的停止或收尾确认。本地资源清理后，保留未确认的投递，让恢复流程接手这次 attempt。

成功路径要等数据库提交结果后才发 acknowledgement (确认，ACK)。做不完时，队列按未确认投递的规则处理消息，作业能否接管仍由持久状态和租约决定。领取和接管见[租约与栅栏](../services/job-claims-leases-and-fencing.md)，何时允许确认见[消费者确认与业务完成](../services/queue-delivery-and-acknowledgement.md)。

若此时临时文件已经关闭，沿[流一章的发布裁决](stream-backpressure-and-partial-output.md#中途失败留下什么：部分输出与发布裁决)处理取消和改名。假如监管者在 `rename` 提交后、协调者得到结果前强杀进程，恢复时要把该 attempt 的专属路径和持久状态对照，查明需要接着提交还是清理。

## 内部截止时间与外部硬截止怎样分工？

回放中的 1 s 是从自然排空转向协作取消的时间。外部硬截止限制整个退出过程。

- 根据实测清理时长，把内部截止设在外部硬截止之前。两者之间留给查询结束、工作线程停下、文件关闭和资源池释放。
- 内部计时器依赖事件循环；同步代码长时间阻塞时，它也不能准时触发（见[事件循环一章](node-event-loop-and-microtasks.md#长同步回调对计时器做了什么？)）。
- supervisor 到硬截止后可以用 `SIGKILL` 等方式强停进程。若仍有未查明的写入结果，由持久作业的恢复流程接手。

在支持这些信号的 POSIX 系统上，注册 `SIGTERM` 或 `SIGINT` 监听器会移除 Node 对相应信号的默认退出行为，应用要自己走完关停流程。几条实现规则：

- 不要在清理之前直接调用 `process.exit()`；用 `process.exitCode` 记录失败，让已关闭的 handle 自然结束进程。
- 截止时间计时器保持引用（不调用 `unref()`），避免事件循环空闲时进程在它触发之前就退出。
- 不响应取消的请求仍持有数据库连接时，等待会继续；不能为了按时退出而提前关闭仍在使用的依赖，宁可交给外部硬截止。

PM2、Kubernetes、ECS 各自发什么信号、默认等多久，以及平台怎样先摘流量再停进程，见[服务该跑在哪种运行时上，平台怎样启动、探测和停止它？](../practice/production-runtime.md)。

## 本主线的产出：一个能被安全停止的进程

沿着 `job-demo-731`，已经能在一台机器上判断谁执行、谁在等、资源何时可以归还。当服务跑成多个副本，每个进程都要算上自己的连接和计算槽，进程内的协调者也各自只管自己的状态。主线三从多个进程共同修改的一份数据接手。比如两个请求争同一件库存，数据库怎样在写入时直接裁决，见[两个请求怎样只预留一次库存](../data/conditional-writes-and-idempotent-records.md)。

> [!info]- 来源
> - `server.close()` 停止接受新连接，并自 Node.js v19 起关闭调用时的空闲连接；`server.closeIdleConnections()`：[Node.js v26.13.1, HTTP, `server.close()`](https://nodejs.org/download/release/v26.13.1/docs/api/http.html#serverclosecallback)、[`server.closeIdleConnections()`](https://nodejs.org/download/release/v26.13.1/docs/api/http.html#servercloseidleconnections)，2026-11-12 核对。
> - `server.closeAllConnections()` 关闭现有 HTTP(S) 连接，应在 `server.close()` 之后调用；不负责 WebSocket 等其他协议，HTTP/2 由自己的 session 收尾：[Node.js v26.13.1, HTTP, `server.closeAllConnections()`](https://nodejs.org/download/release/v26.13.1/docs/api/http.html#servercloseallconnections)，2026-11-12 核对。
> - 注册 `SIGTERM` / `SIGINT` 监听器会移除默认处理：[Node.js v26.13.1, Process, Signal events](https://nodejs.org/download/release/v26.13.1/docs/api/process.html#signal-events)，2026-11-12 核对。
> - 活动的 `Timeout` 默认保持事件循环运行，`unref()` 后进程可能先退出：[Node.js v26.13.1, Timers, `timeout.unref()`](https://nodejs.org/download/release/v26.13.1/docs/api/timers.html#timeoutunref)，2026-11-12 核对。
> - 带 `AbortSignal` 的 `pipeline()` 销毁管线流并以 `AbortError` 结束，只有接收该 signal 的操作才会协作取消：[Node.js v26.13.1, Stream, Promises API](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#streams-promises-api)，2026-11-12 核对。
> - 2026-12-03 核对初次关闭空闲连接与响应完成后进入 keep-alive 的两条路径，并于 Node.js v26.13.1 重放默认、`--slow`、重复信号和去掉补扫的对照。[Node.js v26.13.1, `lib/_http_server.js` (`httpServerPreClose`、`resOnFinish`)](https://github.com/nodejs/node/blob/v26.13.1/lib/_http_server.js)
