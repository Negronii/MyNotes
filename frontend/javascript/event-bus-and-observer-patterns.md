# 同步事件总线在分发途中增删监听器会怎样？

报表 42 更新后，若只需刷新摘要，可以直接调摘要模块。当旧版界面和恢复模块也会随各自的挂载状态加入或退出，更新方就得替它们维护订阅清单。例子改为同步发布 `report:updated`，模块各自订阅，发布方只传事件名和更新信息。调用监听器时，监听器可能尚未返回便再次发布，这叫 reentrancy (重入)。本章追踪嵌套分发时，哪一次发布会看到改过的名单。

这里的 event bus (事件总线)是应用层的 publish–subscribe (发布订阅)实现，与浏览器 DOM 的事件分发无关；DOM 事件的传播与取消见[一次点击怎样传播到处理器，处理器该怎样注册和清理？](../browser/dom-events.md)。

## 一个用 Map 和 Set 实现的总线

总线用 Map (映射)按事件名找到一个 Set (集合)，按加入顺序登记各函数。同一个函数对同一个事件重复 `on` 只占一个位置。假设先登记刷新摘要的 `summary`，再登记更新旧版界面的 `legacy`。若直接遍历 Set，`summary` 删掉尚未轮到的 `legacy` 后，本轮会跳过它；这时新加入的 `recovery` 则可能跟进本轮。这适合希望订阅变更当场生效的约定。本例要让一轮发布从固定名单开始，便在 `emit` 开头复制出一个数组，再逐个调用其中的监听器。集合规则见 [Map 和 Set 的迭代](./arrays-maps-and-sets.md)。

一次性监听器若在用户回调运行之后才注销，回调内的同步 `emit` 可能再次进入它。本例在调用前就标记并注销，用标记挡住仍含该监听器的旧快照。

~~~javascript
class EventBus {
  events = new Map();

  on(type, listener) {
    let listeners = this.events.get(type);
    if (!listeners) this.events.set(type, listeners = new Set());
    listeners.add(listener);
    return () => this.off(type, listener);
  }

  once(type, listener) {
    let fired = false;
    const wrapper = (...args) => {
      if (fired) return;
      fired = true;
      this.off(type, wrapper); // 在用户代码运行前注销
      listener(...args);
    };
    return this.on(type, wrapper);
  }

  off(type, listener) {
    const listeners = this.events.get(type);
    if (!listeners) return;
    listeners.delete(listener);
    if (listeners.size === 0) this.events.delete(type);
  }

  emit(type, ...args) {
    for (const listener of [...(this.events.get(type) ?? [])]) {
      listener(...args);
    }
  }
}
~~~

`once` 每次注册都新建一个包装函数和独立的 `fired` 标记，所以对同一事件调用两次 `once`，Set 里有两个包装器，各自最多调用一次原回调。

## 当前分发只走自己的快照

`emit` 开始时，`[...(this.events.get(type) ?? [])]` 立即复制出数组快照，本次循环只沿这个数组走：

- 从 Set 删除监听器，数组里仍保留原来排好的位置。只要分发走到该位置，就会调用这里保存的函数。
- 新加的监听器不进入已建立的快照；下一次 `emit`（包括同步嵌套的 `emit`）从更新后的 Set 复制新快照。
- 删的若是最后一个监听器，`off` 还会从 Map 删掉这个事件名；已有的数组快照不受影响。

`once` 特别需要区分这两个容器。注销从 Set 去掉包装器，仍握着旧快照的分发则要调用包装器，由它判断用户函数是否已经执行过。

## 跟踪一次三层嵌套分发

初始注册顺序是 `summary`（摘要）、用 `once` 注册的一次性监听器（下称 `once`）、`legacy`（旧版界面）。处理 `v10` 时，`summary` 移除 `legacy`、加入 `recovery`（恢复模块），然后同步发布 `v11`。处理 `v11` 时，`once` 的包装器先注销自己，再运行用户回调，回调又同步发布 `v12`。

`v10`、`v11`、`v12` 只是区分三次本地发布的合成标签，取自载荷里的 `version`，不是服务端的事件序列。总线不会按版本排序或丢弃旧事件；消费者要拒绝过时状态，得自己比较版本。

~~~javascript
const bus = new EventBus();
const trace = [];
const legacy = e => trace.push(`legacy v${e.version}`);
const recovery = e => trace.push(`recovery v${e.version}`);

bus.on("report:updated", e => {
  trace.push(`summary v${e.version}`);
  if (e.version === 10) {
    bus.off("report:updated", legacy);
    bus.on("report:updated", recovery);
    bus.emit("report:updated", { reportId: 42, version: 11 });
  }
});
bus.once("report:updated", e => {
  trace.push(`once v${e.version}`);
  bus.emit("report:updated", { reportId: 42, version: 12 });
});
bus.on("report:updated", legacy);
bus.emit("report:updated", { reportId: 42, version: 10 });
trace.join(" → ");
// "summary v10 → summary v11 → once v11 → summary v12 → recovery v12 → recovery v11 → legacy v10"
~~~

读图时，把左列当作此刻的订阅名单，右边三列各看自己开始时复制的快照。`v10` 在 `summary` 里进入 `v11` 后暂停原来的循环，等 `v11` 返回才从它自己的下一个位置继续。

~~~mermaid
sequenceDiagram
  participant Set as 总线 Set
  participant E10 as emit v10
  participant E11 as emit v11
  participant E12 as emit v12
  Note over Set: {summary, once, legacy}
  activate E10
  Note over E10: 快照 [summary, once, legacy]
  Note over E10: 记录 summary v10
  E10->>Set: summary：off(legacy)，on(recovery)
  Note over Set: {summary, once, recovery}
  E10->>E11: summary 同步调用 emit v11
  activate E11
  Note over E11: 快照 [summary, once, recovery]
  Note over E11: 记录 summary v11
  E11->>Set: once 包装器：fired = true，off(包装器)
  Note over Set: {summary, recovery}
  Note over E11: 记录 once v11（用户回调）
  E11->>E12: 用户回调同步调用 emit v12
  activate E12
  Note over E12: 快照 [summary, recovery]
  Note over E12: 记录 summary v12、recovery v12
  E12-->>E11: v12 分发结束，返回
  deactivate E12
  Note over E11: 记录 recovery v11
  E11-->>E10: v11 分发结束，返回
  deactivate E11
  Note over E10: once 包装器：fired 已为 true，直接返回
  Note over E10: 记录 legacy v10（仍在 v10 的快照里）
  deactivate E10
~~~

> [!example] 按嵌套深度缩进的日志
>
> ```text
> summary v10
>   summary v11
>   once v11
>     summary v12
>     recovery v12
>   recovery v11
> legacy v10
> ```

`legacy` 在 `v10` 中途就被删了，却仍记录了 `legacy v10`，因为删除时它已在 `v10` 的快照里；`recovery` 在 `v10` 中途才加入，只出现在之后建立的快照里。

`once` 靠两道保护才真正只运行一次，各管一处：

- **先注销包装器**，让之后建立的快照（`v12`）不再包含它；
- **`fired` 标记**拦住仍持有包装器的旧快照（`v10`），不让它再次进入用户函数。

设 `fired` 和注销都发生在调用用户代码之前，所以用户回调抛错时，这次 `once` 仍算已消费——和[包装函数一章的 `once`](./wrapping-functions.md#once：最多执行一次，失败也算一次) 是同一种“最多尝试一次”的策略。

## 这份实现的行为边界

Set 的插入顺序由 ECMAScript 定义。总线何时复制名单、怎么通知和怎么传递异常，则由 API 自己定。上面的实现有以下行为。

- **分发是同步的。** 嵌套 `emit` 先完成，再回到外层监听器。
- **同步异常向外传播。** 某个监听器抛错，异常沿调用栈传给 `emit` 的调用者，本次快照里排在后面的监听器不再执行。
- **不等待 Promise。** 返回 Promise 的监听器不会被等待，它的拒绝也不由 `emit` 收集或处理。
- **增删不影响已建立的快照。** 若实现改为直接遍历实时集合、改用异步队列或隔离监听器异常，调用顺序和错误约定都会不同。

## 事件总线还是观察者模式

另一种常见做法是 Observer pattern (观察者模式)：拥有状态的对象自己保存观察者列表，直接通知它们。事件总线则让发布者和订阅者只通过事件名和中间的总线通信。

| | 观察者模式 | 事件总线 |
| --- | --- | --- |
| 订阅关系在哪 | 在拥有状态的对象上，顺着对象就能找到 | 在总线上，按事件名查 |
| 模块间引用 | 订阅者要拿到被观察对象 | 只共享总线和事件名 |
| 主要代价 | 耦合到具体对象 | 依赖清楚的事件名、载荷约定和调试追踪 |

在同一标签页的内存实现里，两种做法都要决定何时取订阅名单以及怎样处理重入。订阅关系应离状态多近、发布者应知道多少消费者，见[观察者与发布订阅的协作场景](../../engineering-foundations/practice/design-patterns-in-practice.md#观察者、发布订阅、回调还是%20EventTarget？)。

## 跨出一个标签页之后

跨标签页通知需要浏览器通道传递消息，接收者再回到数据来源核实状态。见[标签页和窗口之间怎样互相通知](../ui-state/browser-storage-and-cross-context-messaging.md)。

回到主线，如果监听器返回了 Promise，这份同步总线调用完就会继续走自己的快照。监听器启动的异步工作要由它自己处理失败，或交给另一个约定会观察返回值的调用方。下一章从[怎样接住异步的值和失败](./promises-and-async-functions.md)开始。

> [!info]- 来源
> - Set 对每个值至多保存一次、`add` 不重复加入、按插入顺序遍历，支持快照的初始顺序（“一个用 Map 和 Set 实现的总线”“这份实现的行为边界”）：[ECMAScript 2026 Set Objects](https://tc39.es/ecma262/2026/multipage/keyed-collections.html#sec-set-objects)（§24.2、§24.2.4.1、§24.2.4.7、§24.2.4.17），核验于 2026-11-12。快照复制、`once` 包装器与异常传播是本章代码的可观察结果，不是规范规定的事件总线语义；三层嵌套日志在 Node.js 26.13.1 上复跑核对。
> - 浏览器 `EventTarget` 的分发、传播路径、监听器移除与取消属平台事件系统，与本章自建总线分开：[WHATWG DOM Living Standard §2.9–2.11 Events](https://dom.spec.whatwg.org/#events)，核验于 2026-11-12。
