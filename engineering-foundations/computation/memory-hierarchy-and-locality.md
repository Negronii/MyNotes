# 同样是 O(n)，为什么连续扫描往往比链表遍历快？

上一章倒着扫背包表，每次访问的下标一开始就能算出来。若把同样多的值存进链表，也能逐项访问，只是要先读出当前节点的链接，才知道下一项在哪。本章用同一次求和区分要搬多少数据、能不能提前发出读取，并据此判断顺序扫描和频繁改链各适合什么布局。

这里另选四个时长 `[4, 7, 1, 3]` 求和，方便逐个标出地址。两种布局都得到 15。处理器从下一级取数据时会成块填入 cache (缓存)，一个这样的块叫 cache line (缓存行)。教学模型里一行 64 B，时长和指针各 8 B，链表节点无填充、共 16 B。地址和传输量用于推算，具体耗时要在目标机器上测量。

## 复杂度数的是步数，不是搬运

两种写法都做 n 次访问和累加。要看每次访问需要什么数据，先在图里数这些数据各落在哪一行，再沿链接找下一次读取的地址。

![数组的四个时长共享一条 64 B 缓存行；链表的四个节点各在不同缓存行，前一节点的 next 给出后一节点地址](resources/memory-hierarchy-and-data-locality-access-layout.svg)

- **数组。** 从 `0x1000` 开始，每项偏移 i × 8 B，四项都在 `[0x1000, 0x1040)` 这条缓存行里。读完这一行，四个时长都已随行取得。
- **链表。** 节点 A 在 `0x2000`，读到 A 的 `next` 才知道 B 在 `0x5080`，取到 B 又才能知道 C 的地址。图里的箭头表示这个读取依赖。

> [!example] 同一缓存层的填充次数
> 假设图中涉及的缓存行起初都不在所观察的缓存层，也没有预取抢先填充：
> - 数组填充 1 次，传输 64 B，其中四个时长共占 32 B。
> - 链表的四个节点在不同的行，填充 4 次，传输 4 × 64 = 256 B，其中遍历要读的时长和链接共占 4 × 16 = 64 B。
>
> 若多个节点碰巧落在同一行，可以复用一次填充。数组跨越更多行时，也要再填充相应的行。两种布局下一次读取能否提前发出，还要看地址怎样得到。

## 延迟与带宽是两种约束

一次读取的 latency (延迟) 是从发出请求到数据可用的时间。bandwidth (带宽) 是单位时间能传送的数据量。所需的行如果已经在这一层缓存里，就能命中，否则要再去较远的缓存层或主存取。图里链表要等 A 的数据，才能发出 B 的请求，这首先是延迟问题。顺序扫描很大的数组时，即使多次读取能重叠，传输带宽也可能成为瓶颈。

两种约束对应两种瓶颈：

- **等得久**：一条依赖链上的每次读取都要等上一次的结果，延迟直接累加。
- **搬不动**：彼此独立的读取可以同时在途、重叠等待，但共享同一份带宽。流式循环若平均每项实际传输 s 字节、可用带宽 B 字节/秒，且已受带宽限制，吞吐上限约为 B/s 项/秒。这个估算不含计算时间，也预测不了一次依赖读取要等多久。

数组中读到第一个时长时就顺带取得邻近的值，之后读它们有机会命中，这叫 spatial locality (空间局部性)。短时间再次使用同一值，它可能还留在缓存里，这叫 temporal locality (时间局部性)。具体能留多久取决于缓存容量和这期间发生的其他访问。

> [!info] 历史：memory wall
> Wulf 与 McKee 在 1995 年指出，处理器速度与内存供数能力的差距在不断扩大，称之为 memory wall (内存墙)。程序在关键路径上等数据或已达带宽上限时，再提高算术吞吐也未必能加速；工作集已在缓存里、或计算量占主导时，内存供数就不一定是瓶颈。

## 数组：下一个地址可以提前算出

~~~c
#include <stddef.h>
#include <stdint.h>

uint64_t sum_array(void) {
    uint64_t durations[] = {4, 7, 1, 3};
    size_t count = sizeof durations / sizeof durations[0];
    uint64_t total = 0;
    for (size_t i = 0; i < count; i++) {
        total += durations[i];
    }
    return total;
}
~~~

`&durations[i]` 的字节地址是基址加 i 乘元素大小，比如 i = 2 时是 `0x1000 + 16 = 0x1010`。在 C 代码里用 `durations + i` 即可，指针加法已经按元素大小前进。

本例四项只占一条行，体现的是同一次填充内的空间复用。数组跨越多条行时，处理器不必等当前行返回就能算出后续地址：许多 hardware prefetcher (硬件预取器) 能识别这种规律并提前取数，处理器也可能让多个独立读取同时在途，这种能力常称为 memory-level parallelism (内存级并行，MLP)。

读取地址独立，累加本身仍有先后。`total` 的下一次更新要等上一次相加完成。编译器若展开循环并用多个累加器，可能把部分加法也重叠起来。实际能并行多少次读取或加法，取决于编译结果和目标处理器。

## 链表：先拿到 next 才知道下一站

~~~c
#include <stddef.h>
#include <stdint.h>

struct event_node {
    uint64_t duration;
    struct event_node *next;
};

uint64_t sum_events(struct event_node *head) {   /* 假设无环、尾节点 next 为 NULL */
    uint64_t total = 0;
    for (struct event_node *node = head; node != NULL; node = node->next) {
        total += node->duration;
    }
    return total;
}
~~~

每轮从当前节点读 `next`；只有这个值可用后，程序才知道下一个节点的地址。这种 pointer chasing (指针追逐) 让整条链形成地址依赖：节点分散且各行都未命中时，demand load (按需读取) 只能一个接一个地发出，每个依赖都可能暴露一次完整的等待。

等待 B 的行返回时，乱序执行的处理器还可以做链外的独立工作，另一条独立的链也可能同时发读取请求。只有这一条链可做时，无法重叠的等待才落到总耗时上。预取最容易利用规律地址；节点任意散布时，常见的顺序流预取器很难预知下一站。对受控的节点布局或 software prefetch (软件预取)，收益要在目标负载上测量。

## 选数组还是链表：看操作、布局和分配

| 操作 | 布局如何改变实际工作 |
|---|---|
| 逐项扫描 | 连续数组可以复用行内字节、提前读取后续地址。分散的节点布局要沿链接逐个取得地址 |
| 中间增删 | 数组要移动连续的一段，有机会用批量复制。已持有节点的链表只改附近链接，先按值找节点则仍要遍历 |
| 分配 | 连续数组扩容时要整块搬移。链表可以逐个分配节点，也可以从对象池取节点；实际遍历顺序由链接决定 |

所以，主要工作是按顺序扫描时，连续数组常是更好的起点；系统频繁改动已知节点、要求节点地址稳定，或同一对象要参加多个关系时，链表才可能更合适。节点大小、未命中次数、锁竞争和访问顺序都会改变实际成本，结论要用代表性的数据规模和访问模式测量。Linux 内核文档也提醒，能满足需求的简单数组通常有更好的数据局部性。

LRU 就属于频繁改动已知节点的场景。按键拿到节点后，只改动它和邻近节点的链接，工作量与链表长度无关，每次访存的代价仍取决于节点布局。详见[LRU 怎样维护最近使用的顺序](lru-cache.md)及[各数据结构的操作界](data-structures-by-access-pattern.md)。

## 实例：各语言的“数组”保证什么布局

地址算式 `base + i × 8 B` 用的是 C 数组的布局。同样写 `values[i]`，此前 JavaScript 示例的复杂度只按下标访问次数计。要再用这一章的缓存行模型，先查实际类型的布局保证。下表据各语言标准或实现文档整理（2026-11-11）。

| 语言或类型 | 布局保证 |
|---|---|
| C 数组 | 元素连续；多维数组按行优先排列 |
| C++ `std::vector<T>`（`T` 非 `bool`） | 连续存储 |
| C++ `std::vector<bool>` | 专门化，不属于上面的连续保证 |
| C++ `std::list<T>` | 标准只规定操作、迭代器与复杂度，不规定节点布局 |
| JavaScript `Array` | 规范只定义索引属性、长度和操作行为，不承诺连续存储；V8 用 packed、holey 等元素种类优化常见数组，这是实现状态，不是语言承诺 |
| JavaScript `TypedArray` | 以固定数值类型查看 `ArrayBuffer` 的一段字节；程序仍无法据此推断物理地址或缓存行 |

## 访问模式还影响哪些选择

同一视角能解释许多看似无关的选择。它们是定位瓶颈的线索，不是脱离负载的通用结论：

| 选择 | 访问模式上的差别 |
|---|---|
| 行遍历与列遍历 | C 二维数组按行连续。大矩阵按列扫描要跨行跳，若回到某行时它的缓存行已经被替换，同一行会被反复载入 |
| false sharing (伪共享) | 两个核心访问不同字段，但字段落在同一缓存行，只要一方写就可能引起 cache coherence (缓存一致性) 流量，因为硬件按行协调各核心的副本。Linux 的 `perf c2c` 可定位被争用的行 |
| 外存索引 | 外存索引把一页里的多个分隔键一起读入，减少沿索引走过的页数。PostgreSQL 18 的 B-tree 还能沿叶页链接读键范围。见[外存的按页成本](data-structures-by-access-pattern.md#数据在磁盘上时，为什么按页计成本？) |
| 扁平与节点式哈希表 | 节点式表把值放在独立节点，访问元素时要多读一次指针。当查找是瓶颈且调用方无需稳定的元素地址时，Abseil 的扁平 Swiss Table 将元素存入槽位，并用密集元数据成组筛选候选。节点式 Swiss Table 也能成组筛选，仍用间接访问保留地址稳定性。扩容时扁平表的元素地址会变 |
| 无分支代码与可预测分支 | 去掉分支可能增加无效工作或数据依赖；分支预测稳定时，保留分支也可能更快 |

## 侵入式链表：把节点嵌进对象之后，生命周期由谁管？

前面的链表用独立节点串起值。若同一个工作项既要在待处理队列里排队，又要保留在审计队列里，可以为每个队列各分配一个指回工作项的包装节点。经常入链、摘链时，包装节点也反复分配和回收。intrusive list (侵入式链表) 把两组前后链接直接嵌进工作项，两条链各走自己的链接。这样省下单独分配包装节点的工作，代价是对象要一直为两个链接字段预留空间，并在挂链期间保持地址有效。

Linux 用 `struct list_head` 表示一组 `next`、`prev`，嵌入对象后也称为钩子。每条链的表头同样是一个 `list_head`，充当环形双向链表的哨兵。空表时两个指针都指向表头自己。下面的工作项为两个关系各留一个钩子。

~~~c
struct work_item {
    u64 id;
    struct list_head ready_link;  /* 待处理队列的钩子 */
    struct list_head audit_link;  /* 审计队列的钩子 */
};
~~~

链表代码拿到的是钩子的地址。若要读工作项的 `id`，就要从成员的地址还原外层对象的起点。下图右侧用工作项 A 算这两个偏移。模型中 `u64` 和指针均为 8 B，无填充，所以 8 B 的 ID 后面是两个各占 16 B 的钩子。

![64 位无填充教学模型中 work_item A 的字段地址、成员偏移与 container_of 地址还原](resources/intrusive-lists-in-linux-object-layout.svg)

**从钩子回到对象。** `offsetof(type, member)` 给出该成员离对象起点多少字节。Linux 的 `container_of(ptr, type, member)` 用成员地址减这个偏移，从 `ready_link` 得到 `0x1008 − 8 = 0x1000`，从 `audit_link` 得到 `0x1018 − 24 = 0x1000`。调用者要传对成员名，例如拿到的是 `audit_link`，就必须减 24。内核的 `list_entry()` 和 `list_for_each_entry()` 用这个计算拿到外层对象。需要保留 `const` 时可用 `container_of_const()`。

**一条链上的操作只改它自己的钩子。** 下图接着看工作项 A、B。先把两项尾插 ready 队列，同时把 A 放进 audit。看第二行摘下 A 的 ready 钩子，注意哪个环发生变化，哪个环仍留着 A。

![A 与 B 入队后 ready 和 audit 两个双向环，以及依次摘除 A.ready、B.ready 后的中间与最终状态](resources/intrusive-lists-in-linux-ring-transitions.svg)

`list_add_tail` 和 `list_del_init` 在已知钩子时都只更新固定几条链接，查找节点和取锁另计。图中 `list_del_init` 把 `A.ready_link` 摘下，再把它的两个指针都设为自己。此时 audit 还持有 `A.audit_link`，所以 A 必须继续存活。两个 ready 钩子都摘下后，ready 表头也回到自指的空表状态。

**调用方负责对象的地址和存活时间。** 释放 A 前，要先从 ready 和 audit 等所有仍所属的链上摘下相关钩子，还要保证持有 A 的调用者和读者都已结束。锁负责保护链接的读写。传给操作的工作项在等待锁时仍要由调用方的所有权或引用计数保活。

对象挂链时，邻居保存的是这个对象内成员的地址，所以它必须留在原处。以图的第一行为例，浅拷贝 A 会把指向 B 钩子 `0x2008` 和表头 `0x8000` 的链接抄到副本。原链依旧指向 A 的钩子。要让副本独立入链，先用 `INIT_LIST_HEAD` 初始化它的每个钩子。

**同步要覆盖改变链接的地方。** `list_empty(&item->ready_link)` 在钩子已初始化、摘除使用 `list_del_init` 的约定下，可以检查钩子是否自指。存在并发时，检查和插入要在保护该链的同一把锁下完成。普通遍历和修改也需要相应同步。名字带 `safe` 的 `list_for_each_entry_safe` 提前记好下一项，解决的是循环体删除当前项后还能继续遍历的问题。若另一个执行者可以同时释放下一项，仍要有同步与生命周期保证。锁还须适合调用上下文，例如可睡眠的 mutex 应用在允许睡眠的上下文。

**让已经在遍历的读者走完。** 读写都持同一把锁最直接，长遍历也可能让其他操作等锁。若业务允许在途读者短暂看到刚删除的项，可用 read-copy-update (RCU，读-复制-更新)。读者在 `rcu_read_lock()` 与 `rcu_read_unlock()` 之间用 `list_for_each_entry_rcu()` 遍历，写者之间仍保持串行。

假设一个读者已读到 `A.ready_link`，这时写者用 `list_del_rcu()` 把 A 从 ready 摘下。读者还靠 A 的 `next` 找 B，所以摘除要保留 `next`，内核只把 `prev` 标记为不可用。等旧读者走完，即等宽限期结束（`synchronize_rcu()` 返回或 `call_rcu()` 回调执行），才可以重新初始化或重新插入这个钩子。需要尾插时用 `list_add_tail_rcu()`，`list_add_rcu()` 插在表头后。要释放 A，还须先解除 audit 等其他关系，并满足各自的读者和所有权约束。

侵入式链表适合对象地址稳定、频繁进出多个关系的场景。它省的是包装节点的分配。若相邻工作项照旧分散在内存中，遍历仍需要逐个读 `next` 来找下一项。主要操作是顺序扫描时，连续数组可以更直接地复用缓存行。

另外，非侵入式链表也不一定“每个元素分配两次”：C++ 标准只规定 `std::list` 的语义与复杂度，以 GCC 15.2 的 libstdc++ 为例，元素直接存放在节点自带的对齐存储里。这是一个实现样本，不是所有实现的保证。

## 主线一的产出：一份带成本模型的选型

回到事件页，先由访问方式决定用有序数组、哈希索引还是搜索树，再由成本模型说明总共要做几次操作，最后看布局会搬多少行或存储页。数据库的复合索引直接复用键序和按页访问这两个判断，见[约束与索引](../data/constraints-and-indexes.md)。

判断完单次工作的计算和访存成本，还要决定一台机器上几份工作怎样同时执行、等待时如何交出执行机会。见[一份工作该交给进程、线程还是异步 I/O？](../runtime/processes-threads-and-async-io.md)。

> [!info]- 来源
> - 内存墙：[Wulf 与 McKee, “Hitting the Memory Wall: Implications of the Obvious” (1995)](https://doi.org/10.1145/216585.216588)。
> - C 数组连续存储、下标语义与指针加减按元素前进：[WG14 N3220, ISO/IEC 9899:2024 工作草案](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf)，§6.2.5、§6.5.3.2、§6.5.7。
> - 缓存层级、规则访问预取、指针追逐与独立读取重叠（含固定步幅指针追逐示例）：[Intel 64 and IA-32 Architectures Optimization Reference Manual, 248966-050US](https://cdrdv2-public.intel.com/821612/248966-Optimization-Reference-Manual-V1-050.pdf)，§9.5.2–9.5.4；属于该微架构的说明，不是所有 CPU 的固定行为。
> - 简单数组与链表的数据局部性权衡、内嵌 `list_head`、`container_of()`、尾插、遍历、摘除与并发注意事项：[Linux 内核 “Linked Lists in Linux”](https://docs.kernel.org/core-api/list.html)，2026-11-11 核对。
> - `list_head` 结构、自指初始化、`list_add_tail`、`list_del_init`、`list_for_each_entry_safe`：[Linux mainline `include/linux/types.h`](https://github.com/torvalds/linux/blob/master/include/linux/types.h)、[`include/linux/list.h`](https://github.com/torvalds/linux/blob/master/include/linux/list.h)；`container_of()` 与 `container_of_const()`：[`include/linux/container_of.h`](https://github.com/torvalds/linux/blob/master/include/linux/container_of.h)；均为 2026-11-11 的 mainline。
> - mutex 可睡眠、不能用于中断上下文：[Linux 内核 “Generic Mutex Subsystem”](https://docs.kernel.org/locking/mutex-design.html)，2026-11-11 核对。
> - RCU 读者可能看到并发增删的项、写者串行化、宽限期后回收：[Linux 内核 “Using RCU to Protect Read-Mostly Linked Lists”](https://docs.kernel.org/RCU/listRCU.html)，Examples 1、2、4；`list_add_rcu`/`list_add_tail_rcu` 插入位置、`list_del_rcu` 保留 `next` 并标记 `prev`：[Linux mainline `include/linux/rculist.h`](https://github.com/torvalds/linux/blob/master/include/linux/rculist.h)；2026-11-11 核对。
> - 伪共享的并发读写条件与 `perf c2c` 的用途：[Linux 内核 “False Sharing”](https://docs.kernel.org/kernel-hacking/false-sharing.html)，2026-11-11 核对。
> - `std::vector`（非 `bool`）连续保证与 `std::list` 操作契约：[C++ 工作草案 vector.overview](https://eel.is/c++draft/vector.overview)、[list.overview](https://eel.is/c++draft/list.overview)，2026-11-11 核对；GCC 15.2.0 的 list 节点用对齐存储保存 T：[libstdc++ `stl_list.h`](https://github.com/gcc-mirror/gcc/blob/releases/gcc-15.2.0/libstdc%2B%2B-v3/include/bits/stl_list.h)。
> - JavaScript `Array` 的语言级索引语义与 `TypedArray` 对 `ArrayBuffer` 的视图：[ECMAScript 2026 Indexed Collections §23.1–23.2](https://tc39.es/ecma262/2026/multipage/indexed-collections.html)、[Structured Data §25.1](https://tc39.es/ecma262/2026/multipage/structured-data.html)；V8 元素种类：[V8 “Elements kinds”](https://v8.dev/blog/elements-kinds)，2025-02-28 更新。
> - PostgreSQL 18 B-tree 的索引页、叶页与有序范围扫描：[B-Tree Indexes §65.1.4.1](https://www.postgresql.org/docs/18/btree.html)、[nbtree README（REL_18_STABLE）](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/access/nbtree/README)；只适用于 PostgreSQL。
> - 扁平与节点式哈希表的元数据、分组匹配、元素位置与地址稳定性：[Abseil Swiss Tables Design Notes](https://abseil.io/about/design/swisstables)、[Abseil Container Guide, Hash Tables](https://abseil.io/docs/cpp/guides/container#hash-tables)。
