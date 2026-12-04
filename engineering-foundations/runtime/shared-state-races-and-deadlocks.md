# 多个执行者共享状态时，怎样不丢更新、不互相卡死？

上一章把 `job-demo-731` 的计算和 I/O 放到了各自的执行位置。等文件写完时，完成回调想把 attempt 推向发布，取消回调可能也在等着把它转入清理。要避免两边都根据旧状态行动，先看一次更新是怎样被覆盖的。本章把问题缩小为两个线程同时加一个计数器。解决共同修改的问题后，再看怎样避免为保护状态而互相卡住。

## 读-改-写为什么会丢更新？

race condition (竞态) 指程序的正确性依赖并发操作恰好按某个顺序发生。单个线程反复执行 `count += 1`，读旧值、加一、写回就够了。换成两个线程，A 读出 10 后还没写回，B 也能读到 10。它们各自算出 11，再分别写回同一个位置，留下的是 11。顺序做两次应该是 12，这就是 lost update (丢失更新)。要保住两次增量，读、加、写这整步都要受保护。

下面用 Node.js 的两条工作线程复现。普通 JavaScript 对象各在线程自己的堆里，所以用 `SharedArrayBuffer` 专门共享一个 32 位整数的位置。各线程用自己的 `Int32Array` 视图访问同一格 `counter[0]`。每条线程加 100,000 次，主线程等两条线程都退出才读最终值，预期是 200,000。

~~~javascript
// 保存为 counter.cjs；node counter.cjs plain 或 node counter.cjs atomic
const { Worker, isMainThread, workerData } = require('node:worker_threads');

if (isMainThread) {
  const shared = new SharedArrayBuffer(Int32Array.BYTES_PER_ELEMENT);
  const mode = process.argv[2] ?? 'atomic';
  const workers = Array.from({ length: 2 }, () =>
    new Worker(__filename, { workerData: { shared, mode } }));
  Promise.all(workers.map(worker => new Promise((resolve, reject) => {
    worker.once('error', reject);
    worker.once('exit', code => code === 0 ? resolve() : reject(new Error(`exit ${code}`)));
  }))).then(() => console.log(Atomics.load(new Int32Array(shared), 0)));
} else {
  const counter = new Int32Array(workerData.shared);
  for (let i = 0; i < 100_000; i++) {
    if (workerData.mode === 'plain') counter[0]++;    // 读、加一、写回三步
    else Atomics.add(counter, 0, 1);                 // 一次不可分割的读-改-写
  }
}
~~~

`plain` 模式可能得到小于 200,000 的数，也可能碰巧正确。把 `counter[0]++` 换成 `Atomics.add` 后，两次读-改-写之间不能互相插入，`atomic` 模式每次都能得到 200,000。这里比较的是两种写法是否保住了所有增量。

## 共享不变量要选哪种所有权规则？

计数器要保住每次加一，导出协调者要保证同一次 attempt 只从“继续跑”转向发布或清理的一边。这种在并发修改下仍须成立的条件叫 invariant (不变量)。先找出哪些执行者能修改它，再为这些修改约定一种串行化规则。

| 所有权规则 | 怎样保住每次更新 | 适用范围与限制 |
| --- | --- | --- |
| mutex (互斥锁) | 同一时刻只有持锁者执行 critical section (临界区)，例如完整的读、改、写 | 修改者都得遵守同一套锁规则，持锁时间也计入其他执行者的等待 |
| atomic operation (原子操作) | 硬件或运行时保证一次读-改-写不可分割 | 适合能用单个原子操作表达的状态变化，例如加计数、设置标志位 |
| single writer (单写者) | 由一个协调者修改状态，其他执行者发消息请求它修改 | 修改都在协调者这里排队，它必须完整处理一次状态转移再处理下一次 |
| 数据库约束与条件写 | 数据库把检查条件和修改放在同一次操作里 | 适合跨进程、跨副本的持久状态，由数据库返回受影响的行数供调用者判断 |

以 Node 的协调者为例，同一个同步回调可以检查 attempt 还在运行并立即标记“正在发布”。如果先读状态、`await` 一次查询、回来再根据旧值决定，等待期间取消回调可能已经把状态改成“正在清理”。把检查和状态转移放在同一次同步处理里，或者异步返回后先重新检查，才能让回调逐个执行这件事保护住不变量。

这个协调者能裁决的是**本进程**要不要提交改名。多个进程能改同一个 job 时，要把检查移到它们共同访问的数据库里。`UPDATE ... WHERE` 返回 0 行，说明没有行满足条件，调用者再读持久状态确认原因。条件写的机制见[两个请求怎样只预留一次库存](../data/conditional-writes-and-idempotent-records.md)。即使旧进程还在运行，数据库也能按 attempt 编号挡住已被接管的执行者，见[领取与栅栏](../services/job-claims-leases-and-fencing.md)。

## 等待环何时才构成死锁？

给更新加锁以后，执行者可能一边持锁，一边等待另一个执行者释放资源。发现两个线程都停住时，先画出谁持有什么、各自要拿什么，再判断有没有哪个持有者可以先完成。

**每类资源只有一个实例时，看 wait-for graph (等待图)。** 节点是线程，边 A→B 表示 A 在等 B 持有的资源。下面 A 持有 R1、等 R2，B 持有 R2、等 R1，形成环 A→B→A：

~~~mermaid
flowchart LR
    A[线程 A<br/>持有 R1] -->|等待 R2| B[线程 B<br/>持有 R2]
    B -->|等待 R1| A
~~~

如果等待不会超时、不会被取消，线程也不会在等待中放弃已持有的资源，而且每类资源只有一个互斥实例，那么等待图中出现环就**证明**发生了 deadlock (死锁)。

**资源有多个可互换实例时，看 resource-allocation graph (资源分配图)。** 保留 A 持有 R1 的设定，把 R2 改成两个都能满足 A 的实例 R2a、R2b。A 请求的是资源类型 R2。从 R2 指向线程的边记录每个实例分给了谁。

~~~mermaid
flowchart LR
    A[线程 A] -->|请求任一 R2| R2[(R2：R2a、R2b)]
    R2 -->|R2a 分配给| B[线程 B]
    R2 -->|R2b 分配给| C[线程 C<br/>不等待任何资源]
    B -->|请求| R1[(R1)]
    R1 -->|分配给| A
~~~

请求边和分配边连成环 `A → R2 → B → R1 → A`。再看 R2 到 C 的分配边。C 能独立完成并归还 R2b，A 拿到任一个 R2 实例就能继续，做完释放 R1 后 B 也能继续。因此可以按 `C → A → B` 的顺序解开这个环。

经典资源模型（Coffman 等，1971）列出死锁的四个必要条件：

1. mutual exclusion (互斥)：资源一次只能由一个执行者持有。
2. hold and wait (持有并等待)：执行者持有资源的同时等待别的资源。
3. no preemption (不可抢占)：资源不会被系统强行收回，只能由持有者主动释放。这里说的是资源，不是“操作系统调度器不能抢占线程”。
4. circular wait (循环等待)：存在一个等待环。

破坏其中任意一个条件，就能预防这类死锁；但在多实例资源下，四个条件同时出现仍不保证已经死锁，上面的 R2 例子就是如此。

## 等待 Promise 为什么不是资源环，怎样预防死锁？

看到一个 Promise 一直未完成，先问什么才能让它完成。一个 `fetch` 可以等网络返回，同一事件循环还能运行别的回调。如果 A、B 都要等对方的结果才能交出自己的结果，就要查任务依赖环。若请求各持有一条数据库连接、又要求借第二条，可以像上图那样把现有连接和排队请求都画出来。池已经借满且没有持有者能先归还时，请求只能等其中一个放弃或超时。怎样找到持有者，见[池超时之后，怎样找到占着连接的人？](../data/orm-sessions-and-connection-pools.md#池超时之后，怎样找到占着连接的人？)。

共享状态很小时，可以用一把锁保护所有修改，代价是互不相干的修改也要排队。需要多把锁时，先消除等待环，再优化等待时长。

- 约定同时需要 R1、R2 时都先取 R1。这样 B 即使在等 A 的 R1，也还没持有 R2，A 可以做完并释放，两者就围不成环。
- 缩短临界区可以减少等待时长。把耗时不确定的网络调用移出去时，回来要重新检查准备修改的状态，避免拿等待前的旧值覆盖别人。

## 下一步：单写者循环怎样排队

导出进程选定了唯一的本地协调者。文件关闭回调和取消回调来到同一条事件循环时，它们分别什么时候能运行？[下一章](node-event-loop-and-microtasks.md)先从数据库一页数据就绪时的回调讲起。

> [!info]- 来源
> - `SharedArrayBuffer` 共享内存、`Atomics` 原子操作与 worker 间结构化克隆：[Node.js v26.13.0, Worker threads](https://nodejs.org/download/release/v26.13.0/docs/api/worker_threads.html)，2026-11-12 核对；计数程序 `atomic` 模式于 v26.13.0 与 v26.13.1 输出 200000，`plain` 模式于 Node.js v26.13.1 多次运行，多数小于 200000。
> - 共享字节区须用原子操作或明确交接访问权：[ECMAScript Shared Memory Guidelines](https://tc39.es/ecma262/multipage/memory-model.html#sec-shared-memory-guidelines)，2026-11-12 核对。
> - 死锁的互斥、持有并等待、不可抢占、循环等待四条件，单实例与多实例资源图中环的含义：[Coffman, Elphick, and Shoshani (1971), “System Deadlocks,” pp. 70–73](https://uobdv.github.io/Design-Verification/Supplementary/System_Deadlocks-Four_necessary_and_sufficient_conditions_for_deadlock.pdf)，2026-11-11 核对。
