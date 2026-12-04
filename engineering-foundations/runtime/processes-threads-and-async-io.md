# 一份工作该交给进程、线程还是异步 I/O？

一个报表导出正在等数据库，还没读到的数据做不了压缩，但同一服务还有别的工作要推进。把导出从头到尾写成同步脚本很简单。放进长时间运行的服务后，就得看每一步是在等数据还是在用 CPU，以及它占住的执行资源是否还要服务别的工作。选好位置之后，还要知道取消时等到哪个信号才能收回资源。

## 案例：一次导出要等什么、算什么

账户报表服务的 worker process (工作进程) 已经领到导出作业 `job-demo-731` 的 attempt (执行尝试) 1，要把账户 `acct-17` 的报表 42 导出成压缩 CSV。以下用“导出进程”指运行整个作业的进程，用“工作线程”指进程里可分担计算的执行者。任务先由 API [持久受理](../services/durable-job-acceptance-and-outbox.md#202%20之前必须提交什么？)，再由 worker [条件领取](../services/job-claims-leases-and-fencing.md#条件领取：先占执行槽，再改状态)。这里从领取成功后的执行开始。

| 阶段 | 做什么 | 主要开销 |
| --- | --- | --- |
| 读取 | 用数据库游标记住读到哪里，每次取一页，每页最多 100 行，最多读 12 页 | 等数据库经网络返回 |
| 格式化 | 把一行转成一条 CSV 文本 | 很短的 CPU 工作 |
| 压缩 | 默认用 Node 内置的 zlib gzip，对照方案用自建的同步增量压缩器 | CPU |
| 写出 | 把压缩字节写到本 attempt 专属目录里的临时文件 | 文件 I/O |
| 产物就位 | 关闭临时文件，再 `rename` 到同一文件系统上按 job 和 attempt 区分的路径 | 文件系统元数据操作 |

这些是教学参数。改名后的文件仍属于这次 attempt，服务完成[发布裁决](stream-backpressure-and-partial-output.md#中途失败留下什么：部分输出与发布裁决)后才将结果交给用户。同一服务的 API 进程也可以在当前 HTTP 请求里直接流出 CSV，[FastAPI](python-asyncio-and-fastapi.md) 和[停机](graceful-shutdown.md)两章会追踪这种响应在请求结束时怎样收尾。

## 进程和线程各划出什么边界？

把压缩搬出当前执行路径前，先问要隔开的是什么。常见操作系统中，process (进程) 拥有自己的虚拟地址空间，是资源与保护边界。thread (线程) 是进程内的一条执行路径。同一进程的线程可以访问同一片进程内存和打开的文件等资源，各自保有寄存器状态和栈。

进程之间通常通过管道、套接字或消息交接数据，也可以显式共享内存，例如用 Linux 的 `mmap(MAP_SHARED)` 让两个进程看到同一片字节。把压缩放到独立进程，报表数据就需要经过这样的交接。

如果还要隔离权限，需要单独配置访问策略。以 Linux 为例，`fork()` 创建的子进程会继承用户身份和打开的文件描述符。运行不可信代码时，可以用 Landlock 等操作系统策略缩减它能访问的文件和网络。

## 并发和并行有什么区别？

concurrency (并发) 指多个任务在重叠的时间段内都有进展。只有一个处理单元时，调度器也可以让不同任务交替运行。parallelism (并行) 指多个处理单元在同一时刻各自执行指令。

在单线程 event loop (事件循环) 上，导出可以发出一次数据库读取，把等待留到以后，线程先处理别的回调。这是并发。一段同步压缩一旦开始运行，同一条线程上的其他回调就得等它返回。要让压缩和回调在多个核心上同时运行，还要看运行时能否并行执行这类代码，拆分和交接数据的成本值不值得付。

## 阻塞、非阻塞和异步 I/O 各指什么？

依次读完一份小文件的脚本，可以直接阻塞等待。服务里若在负责调度回调的线程上同步读报表下一页，等数据库的这段时间也占住了线程。要看线程何时能去做别的事，先区分调用方看到的三种契约。

- blocking I/O (阻塞 I/O) 会占住调用线程，直到操作完成或可以继续，例如对阻塞式套接字调用 `read()`。
- non-blocking I/O (非阻塞 I/O) 在操作暂时不能继续时立即返回。例如读到 `EAGAIN`，调用方可以通过 `poll()` 等待套接字就绪，再试读一次。
- asynchronous I/O (异步 I/O) 把操作的结果留到以后交付。以读取为例，收到的是实际读到的数据或错误。运行时可以用底层的就绪通知加试读，向上提供完成通知。

调用方能继续工作之后，还要问谁在等待或执行。网络可以由操作系统的就绪通知驱动，多个连接由同一条线程处理通知。Node.js 的异步文件 API 则可能由池里的线程代为做文件操作，调用方先去处理别的工作。具体路径见 [Node 的执行位置一章](node-threads-processes-and-workers.md#各类%20API%20实际在哪里执行？)。

以 JavaScript 为例，`await` 前的调用先在当前线程执行。等待未完成的 Promise 时，`async` 函数暂停，把控制权交还事件循环。Promise 成功或失败后，原线程再运行后续代码。底层操作去哪里，由被调用的 API 决定。

只有同步 API 时，可以用有界的阻塞线程池，把等待转给池里的一条线程。下图从报表的读页、写文件这类 I/O 阶段出发，最后要找出两条路径都得限制的资源。

~~~mermaid
flowchart TD
    IOWait[I/O 阶段] --> HasAsync{运行时有合适的<br/>异步 API？}
    HasAsync -->|有| AsyncAPI[用异步 API<br/>等待期间事件循环<br/>处理其他工作]
    HasAsync -->|没有| BlockingPool[放进有界线程池<br/>每个等待<br/>占一个池线程]
    AsyncAPI --> Limit[限制在途操作<br/>连接、缓冲和队列]
    BlockingPool --> Limit
~~~

对数据库读页来说，主线程让出来以后，查询仍占着连接和缓冲区。若同步操作放进池里，还要给那一边的线程和队列设上限。

## 三种执行资源各要你负责什么？

把工作交出去时，先记下谁拥有它的状态、用掉哪些额度。异步 I/O 要记在途操作、连接和缓冲区。线程池还要限制执行槽和队列，并为共享的可变状态定规则。独立进程要计入启动、额外内存和消息序列化，并为子进程管理退出。带着这些成本，再决定 CPU 计算是否值得搬走。

## CPU 工作该放在哪里？

报表的单行格式化很短，可以随读页回调一起做。压缩若让同一线程上的其他回调等太久，就要确定希望改变哪项结果。一个方案可能同时需要满足表中的多项目标。

| 目标 | 可选路径 | 必须验证的条件 |
| --- | --- | --- |
| 独立的故障或地址空间边界 | 独立进程 | 进程边界能否隔开所需的故障或内存；不可信代码的权限要另外限制；跨进程交接数据的成本 |
| 让其他回调及时运行 | 能拆短就分片并在片段间让出。单片仍太长时把计算交给另一条线程或进程 | 分片的最长耗时或移交后的响应延迟，在目标负载下能否满足预算 |
| 必须跨核并行 | 能真正并行执行这类工作的线程；否则用多进程 | 运行时是否真的并行执行；机器有没有可用的处理单元和 CPU 配额；数据交接成本；若同时有响应预算，两项都要满足 |

工作线程有自己的调度机会。即使两条线程只能交替运行，事件循环也有机会处理就绪回调。要知道能否满足延迟预算，仍要用目标负载验证。

回到 `job-demo-731`，事件循环发起异步读页，并在页返回后推进导出。压缩有两条可选路径。

- 默认调用 Node 内置的异步 zlib gzip，计算已由 libuv 线程池承担。调用者要关注同一池里还排了哪些工作。
- 对照方案用自建的同步增量压缩器。同一份报表的前后页要共用压缩状态。假设即使拆成最短可用的片段也超出主线程响应预算，就把各页按顺序交给同一条 `worker_threads` 工作线程，让主线程还能处理其他回调。

这个对照方案的完整协议（每页确认、收尾、归还 worker 槽）在 [Node 的执行位置一章](node-threads-processes-and-workers.md)；默认方案的流水线与背压在[流一章](stream-backpressure-and-partial-output.md)。

## 取消能证明什么？

用户取消作业、等待超时或进程要停机时，**请求停止**、**执行者停止使用资源**和**确认已提交的写入结果**各有信号。执行者观察到取消后，停止提交新工作，再按各 API 的约定等在途工作结束或确认取消。最后由资源的所有者在 `finally` 或等价的清理路径里释放资源。

POSIX 线程把“请求”和“结束”分得很清楚，可以作为参照：

- 新线程默认启用 deferred cancellation (延迟取消)，取消请求只在取消点处理；线程可以改成异步取消（可能在任意时刻处理），也可以暂时禁用取消。
- `pthread_cancel()` 返回成功，只说明取消请求已经排入，不说明线程已经终止。
- 线程处于 joinable 状态时，另一个线程可以调用 `pthread_join()` 等它结束。返回 `0` 表示等待成功，退出值为 `PTHREAD_CANCELED` 才表明它因取消而结束。

应用层更常遇到的是等待方先退出，底层操作继续运行。计时器到期只让取消代码获得调度资格，真实操作要通过支持取消的 API 才能提早结束。Node 的工作线程和 Python 的协程、线程分别怎样响应，见 [Node 的停止消息](node-threads-processes-and-workers.md#worker%20为什么收不到取消消息？)和 [Python 的线程取消](python-asyncio-and-fastapi.md#取消等待%20to_thread%20的%20Task，线程会怎样？)。浏览器端的对应契约见[取消、超时与并发](../../frontend/javascript/cancellation-timeouts-and-concurrency.md)。

在 `job-demo-731` 中，导出进程先停止发出下一页的读取，等本次查询返回或驱动确认取消后才能释放游标。临时文件要等写入停止、文件关闭后才能删除。已经交给文件系统的字节可能留下，[流一章](stream-backpressure-and-partial-output.md#中途失败留下什么：部分输出与发布裁决)会用它们解释为什么要有临时路径。一次业务写入是否生效，要查权威的持久状态，见[持久作业的取消和清理](../services/job-retries-cancellation-and-cleanup.md)。

## 下一步：多个执行者共享状态时

现在可以把取消和压缩、写入的完成看成分别到达的事件。假如文件刚关好，取消也恰好来了，谁能决定提交改名还是只清理临时文件？把这个问题交给[共享状态一章](shared-state-races-and-deadlocks.md)，先从一次更新怎样被覆盖讲起。

> [!info]- 来源
> - 进程与线程的边界：`fork()` 后父子进程内存空间分离，`mmap()` 的 `MAP_SHARED` 建立显式共享映射：[Linux man-pages 6.19, fork(2)](https://man7.org/linux/man-pages/man2/fork.2.html)，Description；[mmap(2)](https://man7.org/linux/man-pages/man2/mmap.2.html)，`MAP_SHARED` / `MAP_PRIVATE`；2026-11-11 核对。
> - 同一进程的 POSIX 线程共享全局数据与堆、各有栈与线程状态：[Linux man-pages 6.19, pthreads(7)](https://man7.org/linux/man-pages/man7/pthreads.7.html)，2026-11-11 核对。
> - 子进程继承凭据和打开的文件描述符；用 OS 策略限制文件与网络访问：[fork(2)](https://man7.org/linux/man-pages/man2/fork.2.html)，Description；[Linux kernel, Landlock](https://docs.kernel.org/userspace-api/landlock.html)，2026-11-11 核对。
> - 阻塞 `read`、非阻塞时返回 `EAGAIN`、`poll` 等待就绪、提交后收到完成通知：[read(2)](https://man7.org/linux/man-pages/man2/read.2.html)、[poll(2)](https://man7.org/linux/man-pages/man2/poll.2.html)、[aio(7)](https://man7.org/linux/man-pages/man7/aio.7.html)，2026-11-11 核对。
> - Node 回调式与 Promise 式文件 API（`fs.FSWatcher` 除外）使用 libuv 线程池：[Node.js v26.13.0, File system, Threadpool usage](https://nodejs.org/download/release/v26.13.0/docs/api/fs.html#threadpool-usage)，2026-11-11 核对。
> - Node 异步 zlib API 在内部线程池执行，同步 API 除外：[Node.js v26.13.0, Zlib, Threadpool usage](https://nodejs.org/download/release/v26.13.0/docs/api/zlib.html#threadpool-usage-and-performance-considerations)，2026-11-12 核对。
> - `worker_threads` 面向 CPU 密集型 JavaScript，I/O 优先使用内置异步 API：[Node.js v26.13.0, Worker threads](https://nodejs.org/download/release/v26.13.0/docs/api/worker_threads.html)，2026-11-12 核对。
> - 延迟与异步线程取消、取消请求不等于终止：[Linux man-pages 6.19, pthread_cancel(3)](https://man7.org/linux/man-pages/man3/pthread_cancel.3.html)，2026-11-11 核对。
> - joinable 线程的终止状态与 `PTHREAD_CANCELED`：[Linux man-pages 6.19, pthread_join(3)](https://man7.org/linux/man-pages/man3/pthread_join.3.html)，2026-11-11 核对。
