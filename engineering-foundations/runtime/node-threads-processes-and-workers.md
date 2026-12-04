# Node.js 的工作实际在哪个线程或进程上执行？

[上一章](node-event-loop-and-microtasks.md)追到读页完成后的 JavaScript 回调。`job-demo-731` 的下一步要压缩、写文件，这些工作会占用哪条线程？先看默认方案里的 Node.js 异步 gzip 和文件 API，再看自建的同步压缩器放进工作线程后，由谁保管压缩状态、什么时候能接下一页。

## await 之后的代码在哪里继续？

主线程和 `node:worker_threads` 创建的每条工作线程都各自拥有一个 JavaScript isolate (隔离环境)，运行自己的 JavaScript 代码和事件循环。报表协调者在主线程上调用 `await cursor.next()`，读到这一页后就在主线程恢复。如果驱动的 Promise 失败，也在那里抛出异常，应用可以按驱动契约决定是否重试和怎样释放连接。这是[首章的异步调用规则](processes-threads-and-async-io.md#阻塞、非阻塞和异步%20I/O%20各指什么？)在 Node 的具体路径。要知道等待期间谁在工作，还得看调用的 API。

## 各类 API 实际在哪里执行？

同样是异步调用，网络等字节和 gzip 算压缩结果用的资源不同。以下是 Node.js v26.13.0 的常见路径。把“等待或计算”和“JavaScript 下一步继续”分开看，就能判断两个 API 会不会争用同一份资源。

| 工作或 API | 等待或计算发生在哪里 | 回调在哪里继续 | 占用什么、要注意什么 |
| --- | --- | --- | --- |
| 网络 socket (套接字)、本例的异步数据库驱动 | 操作系统的 socket 机制，按平台报告就绪或完成 | 发起操作的事件循环 | 多连接共用事件循环处理通知，每个在途请求仍占连接和缓冲区 |
| `node:fs` 回调式与 Promise 式 API（`fs.FSWatcher` 除外）、`dns.lookup()`、`crypto.pbkdf2()` / `scrypt()` / 回调式 `randomBytes()` 等、异步 `node:zlib` | libuv thread pool (线程池) | 提交任务的事件循环 | 从开始执行到结束占着一个池线程，包含阻塞在系统调用里的时间。池满后新任务排队 |
| 普通同步 JavaScript | 当前 isolate 的线程 | 当前调用栈继续运行 | 长计算直接推迟同一线程的其他回调和计时器 |
| `node:worker_threads` | 应用创建的工作线程，运行 JavaScript，可与主线程并行 | 结果作为消息，在接收方的事件循环里处理 | 每个 worker 有自己的 isolate 和堆。线程数、排队任务和输入字节都要有上限 |
| `child_process.fork()` | 新的 Node.js 进程 | 父进程收到进程间消息 | 启动、独立内存和序列化成本 |
| `node:cluster` | 多个 Node.js 进程共同对外提供服务 | 各进程的事件循环 | 每个进程有自己的堆、缓存和连接池，共用入口按连接分配 |

Node.js v26.13.0 自带 libuv 1.52.1，其线程池由同一进程内的所有事件循环共享，接收特定 Node API 和原生扩展提交的工作。假如一批慢 `dns.lookup()` 占满这个池，gzip 或写文件也得排队，哪怕主线程空闲。`lookup()` 适合需要沿用系统名字解析规则的场合，例如需要读取 `/etc/hosts`。只需查询 DNS 记录时，可以选用发出异步 DNS 网络请求的 `dns.resolve()`，省下这部分池容量。

沿默认方案走一页。操作系统报告 socket 就绪，主线程运行驱动代码，把收到的字节解析成报表行。应用在主线程把行格式化成 CSV，交给内置 gzip，压缩和随后写临时文件的工作由 libuv 池承担，完成回调回到主线程。

## 该把计算放在哪种执行资源上？

按[首章的 CPU 选择条件](processes-threads-and-async-io.md#CPU%20工作该放在哪里？)核对响应预算。对照方案的同步压缩器在主线程直接跑会让其他回调等太久，又没有内置异步 gzip 那样的执行入口。将它放进 `worker_threads` 后，应用能在另一条 JavaScript 线程上运行自己的压缩代码。下面说的 worker 就是这条工作线程。

偶尔运行一次计算时，按需新建 worker 容易管理。多个导出同时到达时，逐个新建会反复付线程和 isolate 的启动成本，也无法靠这套做法限制执行槽数。固定大小的 worker pool (工作线程池) 让线程轮流接任务。应用负责清理每次压缩的状态，给等待队列设上限，满了就拒绝或让上游减速。适合的[队列实现](../computation/queues-stacks-and-empty-states.md)也可以避免取走队首时搬动整个队列。

## 主线程和 worker 之间怎样传数据？

工作线程可以访问同一进程的资源，普通 JavaScript 对象则各在自己的堆里。协调者读到一页报表行，工作线程需要从这些行得到压缩输入，所以先决定过边界后还有谁要读写这份数据。

- `postMessage()` 默认用 structured clone (结构化克隆) 复制普通可克隆值，发送方和接收方各拿一份。发送 `Buffer` 时，接收方拿到 `Uint8Array`，需要 Buffer API 时在接收侧再转换。
- 数据是大块字节、发送方也用完了，可以把独立分配的 `ArrayBuffer` 放进 transfer list (转移列表)。接收方取得这块内存，发送方的原视图随即失效。Node 从内部池里切出来的小 `Buffer` 往往用的是不可转移的内存，克隆时还可能复制整个池。要移交所有权时，选用如 `new ArrayBuffer(n)` 这样单独分配的内存。
- 两边要反复看同一块字节时，可以用 `SharedArrayBuffer` 显式共享，再用 `Atomics` 同步或约定访问权交接，沿用[共享状态一章的规则](shared-state-races-and-deadlocks.md#共享不变量要选哪种所有权规则？)。

![顺着主线程和工作线程之间的箭头，看复制、转移和共享后哪边还能访问原数据](resources/node-js-fundamentals-thread-ownership.svg)

`job-demo-731` 的对照方案选择复制一页报表行。每页最多 100 行只限制了条数。安排内存预算时还要限制每页实际字节数，以及压缩产出和等待写入的块所占的空间。

## 有状态的压缩怎样逐页交给 worker？

如果主线程读到一页就立即发出下一页，慢压缩或慢写入都会让未处理的数据越积越多。对照方案只让一页输入在途，并把同一个 job 固定到一个 worker，保住前后页共享的压缩状态。协调者要确认这一页**已经没有新块要返回**，已有的块也**都写完了**，才能推进。

1. **占槽。** 从有界队列取出 job，分给一个空闲的 worker 槽。该槽从这里起归这次作业，即使工作线程此刻在等下一页或等写盘，也保留压缩状态。
2. **处理一页。** 协调者读到一页后发给 worker，由它按顺序格式化并压缩。worker 通过同一条消息通道先发零个或多个压缩块，再发 `batchDone`，告诉协调者本页已无后续块。
3. **确认后再读。** 协调者按序写收到的块。收到 `batchDone` 且本页的文件写入都完成后，才请求下一页。若本页没有产出，收到 `batchDone` 就能继续。这个协议等的是写入完成，默认方案的[流式背压](stream-backpressure-and-partial-output.md#write%28%29%20返回%20false%20意味着什么？)则按队列是否有余量决定还能不能提交。
4. **读尽后分别收尾。** 游标报告读尽（图中标为 EOF）后，请同一个 worker flush (冲刷) 压缩器，产出剩余字节。它发完尾块、清除压缩状态后发 `streamFinished`，协调者可以归还工作线程槽。文件一侧仍要确认收到的尾块全部写完，然后关闭临时文件。

下图沿一页的正常路径画出一次可能的交错。看第 4 步如何把到达的字节变成报表行，再并排看第 6 步的处理确认和第 9 步的写入完成。主线程在等待任一侧时仍可以处理别的回调。关闭后的文件由[流一章的发布裁决](stream-backpressure-and-partial-output.md#中途失败留下什么：部分输出与发布裁决)接手。

![对照方案中，协调者等本页处理和写入都结束才开始下一页](resources/node-js-fundamentals-acct17-runtime-sequence.svg)

## worker 为什么收不到取消消息？

协调者想停止压缩时，可以向 worker 发一条 `stop`。问题是工作线程也有自己的事件循环。若它在一个同步回调里连做许多片段，消息会一直排着。它即使每做完一片都检查由消息回调设置的变量，也只能读到旧值。

让取消生效有两种办法：

- 在片段之间把控制权交还事件循环，例如 `await setImmediate()`（来自 `node:timers/promises`），让消息回调有机会运行。
- 协调者对一块 `SharedArrayBuffer` 执行 `Atomics.store()` 设置停止标志，worker 在片段之间用 `Atomics.load()` 检查。这种方式不需要让出事件循环。

> [!example]- 可运行的对照：三种 worker 停止方式
> 用约 20 ms 的忙循环代替一次压缩，最多做 20 段。主线程收到“已开始”通知后启动 50 ms 计时器，到点发出 `stop` 并设置共享标志。三种模式比较的是在同步循环做完前有没有机会观察到它。
>
> ~~~javascript
> // 保存为 worker-stop.cjs，分别运行下面三条命令。
> // node worker-stop.cjs none
> // node worker-stop.cjs yield
> // node worker-stop.cjs atomics
> const { Worker, isMainThread, parentPort, workerData } = require('node:worker_threads');
> const { setImmediate: yieldToLoop } = require('node:timers/promises');
>
> function compressSegment() {
>   const end = Date.now() + 20;
>   while (Date.now() < end) {}
> }
>
> if (isMainThread) {
>   const stop = new Int32Array(new SharedArrayBuffer(Int32Array.BYTES_PER_ELEMENT));
>   const worker = new Worker(__filename, { workerData: { mode: process.argv[2], stop } });
>   let timer;
>   worker.on('message', message => {
>     if (message === 'started') {
>       timer = setTimeout(() => {
>         worker.postMessage('stop');
>         Atomics.store(stop, 0, 1);
>       }, 50);
>       return;
>     }
>     clearTimeout(timer);
>     console.log(message);
>   });
> } else {
>   const { mode, stop } = workerData;
>   let stopRequested = false;
>   parentPort.on('message', message => { if (message === 'stop') stopRequested = true; });
>   async function runSegments() {
>     for (let segment = 1; segment <= 20; segment++) {
>       compressSegment();
>       if (mode === 'atomics' && Atomics.load(stop, 0) === 1) {
>         return `stopped after segment ${segment} (Atomics)`;
>       }
>       if (mode === 'yield') await yieldToLoop();
>       if (stopRequested) return `stopped after segment ${segment} (message)`;
>     }
>     return 'finished all 20 segments';
>   }
>   parentPort.postMessage('started');
>   runSegments().then(outcome => {
>     parentPort.postMessage(outcome);
>     parentPort.close();
>   });
> }
> ~~~
>
> 在 Node.js v26.13.1 上，`none` 跑完全部 20 段。另两种模式在片段边界停下，具体段数取决于主线程计时器和工作线程的调度。

回到报表协议，worker 在片段结束后才检查停止，并在清除压缩状态后发出停止确认。协调者凭确认归还仍占用的工作线程槽，文件一侧另等已提交的写入收尾。

如果 worker 抛出未捕获的 JavaScript 异常，协调者用 `Worker` 的 `error` 识别失败，等 `exit` 确认线程已结束后再补空出的工作线程槽，并让文件走失败清理。退出时尚未收到本次处理的必要确认，也按失败处理。原生压缩库若拖垮整个进程，同进程的工作线程都在故障范围内。

## 子进程给了哪些隔离？

希望原生库崩溃后父进程仍能处理别的工作时，可以把压缩放进子进程。`child_process.fork()` 启动一个全新的 Node.js 实例，并建立 inter-process communication (进程间通信，IPC) 通道。`send()` 消息默认用 JSON 序列化，较大的数据批次要付出编码和复制成本。也可以显式传递受支持的 socket 等 handle (句柄)。

子进程有独立的地址空间。访问权限要按[首章的进程边界](processes-threads-and-async-io.md#进程和线程各划出什么边界？)单独配置，磁盘、网络、CPU 配额和数据库连接也仍需核算。

> [!example]- 可运行的最小示例：父子进程交换一条计算请求
> 用很小的斐波那契数计算代替压缩，方便只看请求参数和计算结果怎样过进程边界。父进程拿到结果后断开 IPC。
>
> ~~~javascript
> // 保存为 report-child.cjs；node report-child.cjs
> const { fork } = require('node:child_process');
>
> function fib(n) {
>   let a = 0;
>   let b = 1;
>   for (let i = 0; i < n; i++) [a, b] = [b, a + b];
>   return a;
> }
>
> if (process.argv[2] === 'worker') {
>   process.on('message', ({ n }) => process.send({ result: fib(n) }));
> } else {
>   const child = fork(__filename, ['worker']);
>   child.once('error', error => { console.error(error); process.exitCode = 1; });
>   child.once('message', ({ result }) => { console.log(result); child.disconnect(); });
>   child.send({ n: 10 });
> }
> ~~~
>
> 父进程发送 `{ n: 10 }`，子进程回传 `{ result: 55 }`，父进程打印 `55`。

## cluster 怎样分配连接，容量怎样按进程相乘？

把一项压缩交给子进程，和让多个进程共同处理 API 连接，是两个问题。一个 Node 进程已经能照看许多等待中的连接。如果大量 JavaScript 解析和响应组装占满了主线程，可以让多个进程分别运行完整的请求处理路径。cluster 保留同一个监听入口，将连接分给子进程。部署平台已经能按副本分流时，也可以由外部路由把连接送给不同容器的 Node 进程。

除 Windows 外，cluster 默认采用 round-robin (轮询)：primary (主进程) 在监听端口上接收新的 TCP 连接，再依次交给一个 worker；Windows 默认由各 worker 自行接受连接。分配单位是连接，不是 HTTP 请求：同一条持久连接上的多个请求都落到同一个进程。登录会话和缓存不会在 worker 之间共享，需要共享时用进程外存储或明确的通信协议。

图的上半部传递的是一次计算的请求和结果，下半部传递的是到达监听端口的新 TCP 连接。下半部的 RR 指轮询。选中一个进程后，该连接上的后续请求也由同一进程处理。

![子进程间的计算消息，与 cluster 分配新连接的对照](resources/node-js-fundamentals-process-cluster.svg)

~~~javascript
// 保存为 cluster-report.cjs；node cluster-report.cjs
const cluster = require('node:cluster');
const http = require('node:http');
const { availableParallelism } = require('node:os');

const configuredLimit = 2;    // 教学配置
const workerCount = Math.min(availableParallelism(), configuredLimit);

if (cluster.isPrimary) {
  for (let i = 0; i < workerCount; i++) cluster.fork();
  cluster.on('exit', (worker, code, signal) => {
    console.error('worker exited', worker.id, code, signal);
  });
} else {
  http.createServer((request, response) => {
    response.end(`report API served by process ${process.pid}`);
  }).listen(8000);
}
~~~

示例中 worker 退出时只记日志：Node 不会自动补起退出的进程，也不替你决定重启退避策略。Node 文档建议用 `os.availableParallelism()` 而不是 `os.cpus().length` 估算可用并行度；实际进程数还要按容器 CPU 配额、请求时延和每个进程的连接池等总资源决定。每个进程有独立的 JavaScript 堆、缓存和池，进程越多内存需求通常越高，不过操作系统可能让进程共享只读内存页，所以不一定严格成倍增长。

假设 `availableParallelism()` 至少为 2，示例会启动 2 个 cluster worker 进程。如果还给每进程配置 2 个 CPU 工作线程槽和最多 5 个数据库连接，则服务上限为 2 × 2 = 4 个计算槽，2 × 5 = 10 个数据库连接。实际能同时运行多少计算，要看共享的 CPU 配额。数据库连接也要按[整套部署的连接预算](../data/orm-sessions-and-connection-pools.md#整套部署最多会开多少数据库连接？)核对。进程管理器发出的停止信号见[平台怎样启动、探测和停止服务](../practice/production-runtime.md)。

## 下一步：同样的问题在 Python 里

在 Node 的导出进程里，一个 API 返回得快，仍要追踪真正占用的线程和连接，直到收到对应的收尾确认。[下一章](python-asyncio-and-fastapi.md)用同一服务的 Python API 对照。路由在当前请求里读数据时，什么时候能让别的请求运行？取消后又该由谁释放会话？

> [!info]- 来源
> - `worker_threads` 的 CPU 用途、`postMessage` 的结构化克隆、转移列表与 `SharedArrayBuffer`：[Node.js v26.13.0, Worker threads](https://nodejs.org/download/release/v26.13.0/docs/api/worker_threads.html)、[`worker.postMessage()`](https://nodejs.org/download/release/v26.13.0/docs/api/worker_threads.html#workerpostmessagevalue-transferlist)，2026-11-12 核对。
> - 转移后发送方视图失效、池化 Buffer 不能直接转移、Buffer 接收为 Uint8Array：[Node.js v26.13.0, Worker threads, Considerations when transferring TypedArrays and Buffers](https://nodejs.org/download/release/v26.13.0/docs/api/worker_threads.html#considerations-when-transferring-typedarrays-and-buffers)，2026-11-12 核对。
> - 多线程共享字节区的同步：[ECMAScript Shared Memory Guidelines](https://tc39.es/ecma262/multipage/memory-model.html#sec-shared-memory-guidelines)，2026-11-12 核对。
> - 异步文件 API、`dns.lookup()` 与 `dns.resolve()` 的不同实现、`crypto.pbkdf2()` / `scrypt()` 等与异步 zlib 使用 libuv 线程池：[Node.js v26.13.0, File system](https://nodejs.org/download/release/v26.13.0/docs/api/fs.html#threadpool-usage)、[DNS, Implementation considerations](https://nodejs.org/download/release/v26.13.0/docs/api/dns.html#implementation-considerations)、[Crypto](https://nodejs.org/download/release/v26.13.0/docs/api/crypto.html)、[Zlib](https://nodejs.org/download/release/v26.13.0/docs/api/zlib.html#threadpool-usage-and-performance-considerations)，2026-11-12 核对。
> - libuv 线程池由进程内所有事件循环共享，完成回调回到事件循环：[libuv 1.x, Thread pool work scheduling](https://docs.libuv.org/en/v1.x/threadpool.html)；Node.js v26.13.0 自带 libuv 1.52.1：[`deps/uv/include/uv/version.h`](https://github.com/nodejs/node/blob/v26.13.0/deps/uv/include/uv/version.h)、[Node.js 发布索引](https://nodejs.org/dist/index.json)，2026-11-16 核对。
> - `Writable.write()` 的 `true` / `false` 与 `drain`：[Node.js v26.13.0, Stream, `writable.write()`](https://nodejs.org/download/release/v26.13.0/docs/api/stream.html#writablewritechunk-encoding-callback)，2026-11-12 核对。
> - 让出事件循环的 Promise 版 `setImmediate()`：[Node.js v26.13.0, Timers](https://nodejs.org/download/release/v26.13.0/docs/api/timers.html#timerspromisessetimmediatevalue-options)，2026-11-12 核对。停止脚本用到的消息端口关闭、未捕获异常与退出事件：[Node.js v26.13.1, Worker threads](https://nodejs.org/download/release/v26.13.1/docs/api/worker_threads.html#class-worker)，2026-12-03 核对，脚本在该版本重放。
> - `child_process.fork()` 启动新 Node 实例、IPC 序列化与默认 JSON：[Node.js v26.13.0, Child processes, `fork()`](https://nodejs.org/download/release/v26.13.0/docs/api/child_process.html#child_processforkmodulepath-args-options)，示例于该版本重放输出 `55`。
> - cluster 共享端口、连接调度方式与进程内状态不共享：[Node.js v26.13.0, Cluster, How it works](https://nodejs.org/download/release/v26.13.0/docs/api/cluster.html#how-it-works)，2026-11-12 核对。
> - `availableParallelism()` 与 `os.cpus().length` 的区别：[Node.js v26.13.0, OS](https://nodejs.org/download/release/v26.13.0/docs/api/os.html#osavailableparallelism)，2026-11-12 核对。
