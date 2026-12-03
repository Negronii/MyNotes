# 怎样同时按键查找并维护最近使用顺序？

页面缓存满了，还要放进一页。淘汰最早放进来的那页，可能刚好赶走用户刚回看过的内容。Least Recently Used (LRU，最近最少使用) 策略按上次使用时间决定淘汰对象，命中时也要更新顺序。本章比较两种实现。可以借用 JavaScript `Map` 的插入顺序，也可以单独维护双向链表，让每次移动节点和取最旧项的成本都能从代码上看出来。链表的前提是持有节点，怎样按键取到节点见[数据结构章](data-structures-by-access-pattern.md#链表的%20O%281%29%20只在已经拿到节点时成立)。

## 案例：容量为 2 的页面缓存

一个报表界面在前端缓存用户最近看过的页面。为便于手算，容量设为 2，涉及三个页面：

| 键 | 页面 |
|---|---|
| A | 账户 `acct-17` 报表 42 的某一游标页 |
| B | 同一账户报表 41 的页面 |
| C | 该账户首页 |

先用 `put(A, 页面42)`、`put(B, 页面41)` 放满缓存。用户回到 A（`get(A)`），界面检查 B 是否还在（`has(B)`），最后打开 C（`put(C, 首页)`）。代码里的 `get` 接受页面键，`put` 还要接收要缓存的页面值。

按插入先后淘汰时，最早进来的 A 会在刚被访问后出局，适合很少回看的页面。这里希望保留刚使用的 A。LRU 沿用按键读写，让命中的读取也更新顺序，于是淘汰 B，保留 A 和 C。

动手之前先约定哪些操作算一次“使用”，因为它决定了淘汰谁：

- 命中的 `get` 算使用，把该项移到最近端；
- `put` 算使用：新键插到最近端，已有键更新值并移到最近端；
- 未命中的 `get` 不改变任何顺序；
- `has` 只检查存在，不算使用。若把 `has(B)` 也算使用，B 就成了最近项，`put(C)` 会淘汰 A。

容量须为非负整数。容量为 0 时，`put` 直接返回。

## 最短的实现：`Map` 的插入顺序

`Map` 按插入顺序迭代，可以直接当作一条“最旧 → 最新”的队列：

- **刷新**：命中时先 `delete` 再 `set`，键就移到最新一端。只对已有键调用 `set` 会原位更新值，**不**改变位置，所以必须先删。
- **淘汰**：满容量插入新键时，`keys().next()` 给出最旧的键，删掉它。

```javascript
class LRUCache {
  constructor(capacity) {
    if (!Number.isInteger(capacity) || capacity < 0) {
      throw new RangeError('capacity must be a non-negative integer');
    }
    this.capacity = capacity;
    this.cache = new Map();
  }
  has(key) { return this.cache.has(key); }
  get(key) {
    if (!this.cache.has(key)) return undefined;
    const value = this.cache.get(key);
    this.cache.delete(key);
    this.cache.set(key, value);
    return value;
  }
  put(key, value) {
    if (this.capacity === 0) return;
    if (this.cache.has(key)) this.cache.delete(key);
    else if (this.cache.size === this.capacity) {
      this.cache.delete(this.cache.keys().next().value);
    }
    this.cache.set(key, value);
  }
}
```

> [!example] 容量为 2 的淘汰过程
> | 操作 | 最新 → 最旧 | 返回或淘汰 |
> |---|---|---|
> | `put(A, 页面42)` | A | — |
> | `put(B, 页面41)` | B, A | — |
> | `get(A)` | A, B | 页面 42 |
> | `has(B)` | A, B | `true`，顺序不变 |
> | `put(C, 首页)` | C, A | 淘汰 B |
>
> 表按使用时间从新到旧列，`Map` 实际从最旧键开始迭代。

**键与“未命中”。** 键的相等沿用 `Map` 的 SameValueZero，`NaN` 与自身匹配，`+0` 与 `-0` 是同一个键。对象按引用比较，若每次都会新建描述同一页的对象，就要把报表号、游标等字段按同一约定编码成页面键。`get` 未命中和存入 `undefined` 时都返回 `undefined`，需要区分时先查 `has`。也可以采用[队列与栈一章介绍的空状态接口](queues-stacks-and-empty-states.md#“空”怎样表示，才不会和存入的值混淆)。

## 为什么 `Map` 版的 O(1) 证明不了

假设按键查找、插入、删除已经采用[首章的哈希模型](invariants-and-cost-models.md#规范保证与实现模型)，满容量时还要回答两个问题。一个是读 `.size` 要做多少工作。规范描述的是统计未删除的条目，引擎可以另维护计数。另一个是 `keys().next()` 多快能取到最旧的键。规范按插入顺序迭代并跳过删除项，若实现保留了被删除的槽，反复刷新后可能跳过多个槽。实际代价取决于引擎怎样维护这些信息。

小容量或实测延迟已满足要求时，可以保留只用 `Map` 的实现。需要直接给判满和取最旧项的操作计数时，可以自己维护条目数和最近使用顺序。

## 哈希表 + 双向链表：各管一件事

用 `Map` 从键找到节点，双向链表用 `prev` 和 `next` 把节点排成最近到最久，`count` 保存当前条目数。命中时，`Map` 给出要移动的节点，链表上的 `prev` 直接给出前驱。淘汰时，从链表末端拿到最旧节点，再用它携带的 `key` 删掉 `Map` 里的条目。

**不变量。** 每次操作结束后：

- `head` 与 `tail` 是不进 `Map` 的 sentinel (哨兵) 节点。非空时 `head.next` 是最近使用的节点，`tail.prev` 是最久未使用的节点；空时 `head.next === tail` 且 `tail.prev === head`。
- 每个真实节点在链上恰好出现一次，`Map` 里每个键恰好指向它的节点，`count` 等于两处的条目数。更新已有键和满时换一项都保持 `count`，还有空位时插入新键才把它加一。

哨兵让“在头部插入”和“摘除任一节点”都只有一种写法：真实节点的前后总有一个节点（可能是哨兵），不必为空表、首节点、尾节点分别写分支。

图和上表都从最近项读到最久项。第一行是刚放满时的 B、A。第二行的 `get(A)` 先把 A 的邻居 B 和 `tail` 接起来，再把 A 插到 `head` 后。此后 `tail.prev` 给出的就是 B。最后一行用 C 换掉 B，计数仍为 2，索引里是 A 和 C。

![容量为 2 的 LRU 双向链表在 put(A)、put(B) 之后，经 get(A) 和 put(C) 的三种状态](resources/practical-data-structure-implementations-lru-linked-order.svg)

```javascript
class ListNode {
  constructor(key, value) { this.key = key; this.value = value; this.prev = null; this.next = null; }
}

class LinkedLRUCache {
  constructor(capacity) {
    if (!Number.isInteger(capacity) || capacity < 0) {
      throw new RangeError('capacity must be a non-negative integer');
    }
    this.capacity = capacity;
    this.nodes = new Map();
    this.count = 0;
    this.head = new ListNode(null, null);
    this.tail = new ListNode(null, null);
    this.head.next = this.tail;
    this.tail.prev = this.head;
  }
  has(key) { return this.nodes.has(key); }
  get(key) {
    const node = this.nodes.get(key);
    if (!node) return undefined;
    this.#unlink(node);
    this.#insertAfterHead(node);
    return node.value;
  }
  put(key, value) {
    if (this.capacity === 0) return;
    const existing = this.nodes.get(key);
    if (existing) {
      existing.value = value;
      this.#unlink(existing);
      this.#insertAfterHead(existing);
      return;
    }
    if (this.count === this.capacity) {
      const oldest = this.tail.prev;
      this.#unlink(oldest);
      this.nodes.delete(oldest.key);
    } else {
      this.count++;
    }
    const node = new ListNode(key, value);
    this.nodes.set(key, node);
    this.#insertAfterHead(node);
  }
  #insertAfterHead(node) {
    node.prev = this.head;
    node.next = this.head.next;
    this.head.next.prev = node;
    this.head.next = node;
  }
  #unlink(node) {
    node.prev.next = node.next;
    node.next.prev = node.prev;
  }
}
```

**成本。** 摘除改两条链接，插到表头改四条链接。取最旧项和用 `count` 判满各读一个字段，这些步骤都是 O(1)。`get` 还要按键做一次查找，`put` 还可能插入和删除索引条目。因此在可扩容哈希表模型下，`get` 是期望 O(1)，`put` 是期望均摊 O(1)。缓存 c 项时用 O(c + 1) 空间，每项有一个节点和两条链接。这个计数只涵盖容器操作，分配和垃圾回收要另测。

| | 只用 `Map` | `Map` + 双向链表 |
|---|---|---|
| 刷新命中项 | 删除再重设，顺序由 `Map` 内部维护 | `Map` 定位节点，再改固定几个指针 |
| 满容量淘汰 | 从 `.size` 读项数，建迭代器取最旧键 | 用 `count` 判满，`tail.prev` 直接给出最旧节点 |
| 完整操作成本 | 另依赖引擎的计数和迭代实现 | 哈希模型下，`get` 期望 O(1)，`put` 期望均摊 O(1) |
| 代价 | 代码短、状态少 | 多一组指针和每项一次节点分配 |

**链表在这里为什么不慢。** 链表遍历慢，是因为每一步都要等上一个节点的 `next` 读出来，见[同样是 O(n)，为什么连续扫描往往比链表遍历快？](memory-hierarchy-and-locality.md)。LRU 从不遍历链表：`Map` 直接给出节点，每次操作只碰这个节点和它的两个邻居。若去掉 `Map` 改为沿链表找键，查找就回到 O(n)，指针追逐也回来了。

## 练习写法里的常见隐患

算法练习里常见一种只用数字键、不用 `Map` 的写法，有几处会改变结果的边界：

- **用 −1 表示未命中，却允许存 −1。** `get` 返回 −1 时分不清是“存的就是 −1”还是“没有这个键”。要么拒绝存哨兵值，要么返回带状态的结果，理由同[队列与栈一章](queues-stacks-and-empty-states.md)对“空”的讨论。
- **用普通对象当索引。** 数字键经 ToPropertyKey 转成字符串，所以数字 `1` 和字符串 `"1"` 会指向同一个属性。`+0`/`-0`、多个 `NaN` 也各自归入同一个属性。直接在普通对象上读 `"constructor"` 还可能读到继承来的值，用 `Object.create(null)` 可建立无原型的索引。
- **把文本 ID 转成 Number。** 超出安全整数后不同的 ID 会舍入成同一个值：`Number("9007199254740993")` 得到 `9007199254740992`，与 `9007199254740992` 撞键。ID 应保持字符串。
- **不用哨兵。** 空表时 `head`、`tail` 都是 `null`，只有一个节点时二者指向同一节点；摘除和插入都要为这两种情况写分支，漏一处就会断链。

## 放进真实缓存前：键要包含授权范围

报表、账户或授权范围、过滤器和游标都可能改变返回内容，页面键要按实际会影响结果的字段编码。例如 A 是 `acct-17` 的报表 42，若只存成 `report-42`，同一浏览器切换账户后就可能命中上一账户的页面。本次请求的授权仍要单独检查。页面键与写后失效的设计见[加了缓存之后，读到的数据最多会旧多久？](../data/caching-and-staleness.md)。

## 本章产出与回到主线

被淘汰的页面下次读取时会未命中，再回源获取。LRU 在命中时可能移动中间项。若只关心最早或最晚放进来的工作，取出时只要访问指定的一端。见[待处理的工作该用队列还是栈，各怎样实现？](queues-stacks-and-empty-states.md)。

> [!info]- 来源
> - `Map` 的 SameValueZero 键相等、按插入顺序迭代、已有键 `set` 原位更新而删除后重设会追加到末尾、平均次线性访问要求、`.size` 按列表统计、逐项列表只是可观察语义模型（“最短的实现”“为什么 `Map` 版的 O(1) 证明不了”）：[ECMAScript 2026, §24.1、§24.1.3.3、§24.1.3.11–24.1.3.12、§24.1.5.1](https://tc39.es/ecma262/2026/multipage/keyed-collections.html)。
> - 对象属性名经 ToPropertyKey 转换、安全整数上界（“练习写法里的常见隐患”）：[ECMAScript 2026, §7.1.19 ToPropertyKey](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-topropertykey)、[§21.1.2.6 `Number.MAX_SAFE_INTEGER`](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-number.max_safe_integer)。
> - 容量 2 的状态表、两种实现的淘汰结果、`has` 不刷新、`Number("9007199254740993")` 的舍入：本页代码在 Node.js v26.13.1 上运行复算。
