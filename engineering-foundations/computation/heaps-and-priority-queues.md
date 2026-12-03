# 不断加入任务时，怎样持续取出最高优先级？

普通队列让最早到的任务先执行。现在新增的任务可能更紧急，调度器每次有空位都要取当前优先级最高的一项。这是 priority queue (优先队列) 提供的操作。binary heap (二叉堆) 把极值放在已知的位置，插入和取出后只需沿一条路径修复顺序。本章用同一批任务说明怎样修复、怎样安排同级先后，再用一个小堆筛出前 K 名。这份堆实现稍后也用来[选择最短距离的顶点](graph-search-and-backtracking.md#Dijkstra：出堆才定型，过期项跳过)。

## 何时用优先队列，而不是排序

一个后台调度器不断收到任务，每当有执行资源空出来，就取当前最紧急的一项。可以把任务放在无序数组里，每次扫描找最大值，积压 n 项就要检查 n 项。也可以让数组始终有序，取最大值只需访问末项，但插入时可能搬动近 n 项。二叉堆保留数组存储，只维护足以找出极值的父子顺序，插入和取出都要修复局部顺序。这样省下完整的排序，代价是不能直接按下标读第几优先的任务。积压始终很少时，扫描更容易实现。

判断用哪一种：

- **元素持续到达，每次只要当前极值。** 用堆实现优先队列，插入和取出各做 O(log n) 次比较。
- **元素一开始全部已知，最终要完整排序**：直接排序一次更简单。
- **n 很大，只要前 K 名**：用容量为 K 的堆，只保留 K 个候选，见下文 Top K。

## 堆序：数组上的完全二叉树

本节用 max heap (最大堆)，优先级数值越大，任务越紧急。堆的形状是一棵 complete binary tree (完全二叉树)，前几层填满，最后一层靠左填。把节点一层一层、每层从左到右写进数组，后续节点就紧挨在已写节点后面。下标从 0 起算，父子位置由下标决定。

- 下标 `i` 的两个孩子是 `2i + 1` 和 `2i + 2`；
- `i > 0` 的父节点是 `floor((i − 1) / 2)`。

完全二叉树没有空洞，所以不需要指针，下标算术就能找到父子。

heap order (堆序) 只要求一件事：每个父项的优先级不低于它的孩子。比较关系可以传递，沿任何一条路径往上都不会变低，所以根就是全体的最高项。除此之外没有别的顺序：兄弟之间、不同子树之间都没有约定，数组整体也不是排好序的。

调度器依次收到 A(5)、B(5)、C(8)、D(2)。同级时照上一章的 FIFO，先到的任务先出。图中 `seq` 就是从 0 开始的到达序号，只在优先级相同时参与比较。先看前三个任务入堆后的布局。

![插入 C 后最大堆的树节点、数组下标和层序数组对应](resources/heaps-and-priority-queues-array-tree.svg)

图中箭头连接父子，下面三格把这棵树按层写成数组。C(8) 在根，B(5) 在下标 1，A(5) 在下标 2。同级的 A、B 此时各自在一侧，下面从两个孩子中选更优项时，才用序号选出先到的 A。

## 插入上浮，取出下沉

插入和取出都先保持完全二叉树的形状，再修复受影响的父子关系。交换发生在一条向上或向下的路径上，其余子树仍保持堆序。

- **插入（上浮）**：新项放在数组末尾，与父项比较；比父项高就交换，继续向上，直到父项不低于它或到达根。
- **取出（下沉）**。记下要返回的根，把末项移到根填空缺。子树内部原有的顺序仍在，只需检查这个新父项。若有孩子更优，交换时挑更优的那个，让新父项同时胜过两侧。若挑较差的孩子，另一侧仍可能比新父项更优。然后沿被换下去的位置继续。

完整走一遍。同优先级时到达较早者优先（规则见下一节）：

| 操作 | 堆数组（层序） | 发生的修复 |
|---|---|---|
| 插入 A(5) | [A(5)] | 只有根，无需调整 |
| 插入 B(5) | [A(5), B(5)] | B 与父项 A 同为 5，A 先到，不交换 |
| 插入 C(8) | [C(8), B(5), A(5)] | C 放在下标 2，高于父项 A，上浮到根 |
| 插入 D(2) | [C(8), B(5), A(5), D(2)] | D 放在下标 3，低于父项 B，留在原处 |
| 取出 | [A(5), B(5), D(2)] | 返回 C；末项 D 移到根，孩子 B、A 都高于 D，二者同为 5 而 A 先到，D 与右孩子 A 交换 |

n ≥ 1 时，完全二叉树第 H 层开始出现要有至少 2ᴴ 个节点，所以树高是 `H = floor(log₂ n)`。上浮和下沉最多走 H 层，比较和交换次数都是 O(log n)。`peek` 只读根，堆用 n 个槽。若把动态数组扩容也计入，`push` 的总成本是均摊 O(log n)，触发扩容的单次追加还可能复制 O(n) 项。参见[首章的均摊口径](invariants-and-cost-models.md#三种界各承诺什么)。

## 一次建堆为什么是 O(n)

如果元素一开始就全部已知，逐个 `push` 最坏累计 O(n log n)。也可以直接把数组当成一棵形状正确的树，再自底向上做 heapify (建堆)。节点 i 有孩子的条件是 `2i + 1 < n`，最后一个这样的下标是 `floor(n/2) − 1`。从这里向前逐个下沉。处理到某个父节点时，两个孩子的子树都已成为堆，下沉只需修复这个父节点，于是整棵子树也成为堆。

总成本按每个节点**能够下沉几层**算。每走一层只需常数次比较或交换。能下沉至少一层的节点最多 n/2 个，能下沉至少两层的最多 n/4 个。一般地，沿节点 i 的左孩子连续走 h 层，到达这一层最左的后代，下标是 `2^h(i + 1) − 1`。完全二叉树从左填充，只要这一层还有后代，这个下标就必须小于 n。因此能下沉至少 h 层的节点至多有 `floor(n / 2^h)` 个。

一个能下沉三层的节点在前三项各计一次。把有限层的上界 n/2、n/4、n/8、… 相加，和小于 n。加上逐个检查父节点，建堆总时间是 O(n)。这要求一开始就拿到整批元素。如果任务陆续到来且随时需要取出，就继续逐项 `push`。

## 同优先级谁先出：次级键与严格弱序

要看为什么需要序号，可以单独设三个同为 5 的任务 P、Q、R。若平级时从不交换，依次入堆后 P 在根。取出 P 时，末项 R 会搬到根；它和 Q 同级，留在原位，结果按 P、R、Q 取出。要让同级也按 FIFO，就给每项存一个递增的 `sequence`。优先级决定主顺序，同级时用序号小的项优先。

堆用局部父子关系推出根是最高项，依赖比较结果一路传递。比较函数 `higher(a, b)` 表示 a 应排在 b 前，必须构成 strict weak ordering (严格弱序)。

- 没有元素比自身优先；
- 优先关系可传递：a 先于 b、b 先于 c，则 a 先于 c；
- 两项互不优先时视为同档，同档关系也可传递。

此外，元素留在堆中期间，它参与比较的字段不能改变。改了某个任务的优先级而不调整堆，堆序就可能在那一处被破坏，根不再一定是最高项；要么把它删掉重新插入，要么重建整个堆。

`sequence` 在实现里用 BigInt，使长期递增的序号仍能精确比较。上述堆复杂度数的是比较次数。每次比较大整数的位数成本可按[首章的数值口径](invariants-and-cost-models.md#数值表示：安全整数与位数成本)另计。

## Top K：根是淘汰线

调度时要取当前最优，筛选时要持续保留前 K 名。如果一百万项陆续到来而只要前十，可以全部保留，结束后排序。也可以只留最有希望的十项。用 min heap (最小堆) 把保留集合里最差的一项放在根，即分数最低且同分时到得最晚。新候选只需与这条淘汰线比较，越过它才挤掉根。

- 堆未满 K 项时，直接插入候选；
- 堆满后，只有候选分数严格高于根时，才取出根、插入候选；与根同分的新候选直接丢弃，因为根比它先到。

这里换成独立的评分样例，便于同时检查同分和跨过淘汰线的情形。依次读入 A(8)、B(5)、C(5)、D(7)、E(1)，取 K = 3。

| 读入 | 保留集合 | 根（淘汰线） | 动作 |
|---|---|---|---|
| A(8) | A | A(8) | 未满，插入 |
| B(5) | A、B | B(5) | 未满，插入 |
| C(5) | A、B、C | C(5) | 插入后已满；B、C 同分，较晚的 C 是淘汰线 |
| D(7) | A、D、B | B(5) | 7 高于根 5，取出 C、插入 D |
| E(1) | 不变 | B(5) | 1 不高于根，丢弃 |

最后把保留的三项按分数降序、同分按先后排序，得到 A、D、B。

当 K > 0 且 n > 0 时，实际最多保留 `k' = min(K, n)` 项。每项候选至多触发一次取出和一次插入，共 O(n log(k' + 1)) 次比较。加 1 让单项堆也按常数工作计。若结果还要有序，再对 k' 项排序，按比较排序模型需 O(k' log(k' + 1))。额外空间是 O(k')，输入数组另计。K = 0 时直接得到空结果，下面的批处理示例仍先校验输入。如果 K 接近 n 且最终要全部排序，可以直接走[排序](partitioning-and-sorting-costs.md)。

## 实现：一份二叉堆，三种用法

实现分两层，各自的接口边界如下：

- **`BinaryHeap(higher)` 只管结构。** 比较规则由调用者注入，`higher` 不是函数时抛 `TypeError`。最大堆、最小堆、带次级键的稳定堆，都只是换一个 `higher`。
- **空堆返回 `null`。** 直接使用 `BinaryHeap` 时，把 `null` 留给空结果。`StableMaxPriorityQueue` 存冻结的记录 `{ priority, sequence, value }`，可以把 `null` 作为记录里的任务值。冻结也使拿到记录的调用方无法修改比较字段。接口设计见[队列怎样表示空](queues-stacks-and-empty-states.md#“空”怎样表示，才不会和存入的值混淆)。
- **`toArray()` 返回堆布局的浅拷贝，不是排序结果。** `topK` 拿到它之后还要再排序一次。
- **输入校验。** 优先级和分数必须是有限的 Number，`K` 必须是非负安全整数；`topK` 先校验整批输入再开始筛选，返回原对象的引用，不改写输入数组。`topK` 的序号是数组下标，不会越过安全整数，所以用普通 Number。

> [!example]- 可运行：二叉堆、稳定最大优先队列与 Top K
> ```javascript
> class BinaryHeap {
>   constructor(higher) {
>     if (typeof higher !== 'function') throw new TypeError('higher must be a function');
>     this.higher = higher;
>     this.items = [];
>   }
>   get size() { return this.items.length; }
>   peek() { return this.items.length === 0 ? null : this.items[0]; }
>   push(value) {
>     const items = this.items;
>     items.push(value);
>     let i = items.length - 1;
>     while (i > 0) {
>       const parent = Math.floor((i - 1) / 2);
>       if (!this.higher(items[i], items[parent])) break;
>       [items[i], items[parent]] = [items[parent], items[i]];
>       i = parent;
>     }
>   }
>   pop() {
>     const items = this.items;
>     if (items.length === 0) return null;
>     const root = items[0];
>     const last = items.pop();
>     if (items.length > 0) {
>       items[0] = last;
>       let i = 0;
>       while (true) {
>         const left = 2 * i + 1;
>         const right = left + 1;
>         let best = i;
>         if (left < items.length && this.higher(items[left], items[best])) best = left;
>         if (right < items.length && this.higher(items[right], items[best])) best = right;
>         if (best === i) break;
>         [items[i], items[best]] = [items[best], items[i]];
>         i = best;
>       }
>     }
>     return root;
>   }
>   toArray() { return this.items.slice(); }
> }
>
> class StableMaxPriorityQueue {
>   constructor() {
>     this.sequence = 0n;
>     this.heap = new BinaryHeap((a, b) =>
>       a.priority > b.priority ||
>       (a.priority === b.priority && a.sequence < b.sequence)
>     );
>   }
>   get size() { return this.heap.size; }
>   peek() { return this.heap.peek(); }
>   push(priority, value) {
>     if (!Number.isFinite(priority)) throw new TypeError('priority must be finite');
>     this.heap.push(Object.freeze({ priority, sequence: this.sequence, value }));
>     this.sequence += 1n;
>   }
>   pop() { return this.heap.pop(); }
> }
>
> function topK(values, k) {
>   if (!Array.isArray(values)) throw new TypeError('values must be an array');
>   if (!Number.isSafeInteger(k) || k < 0) throw new RangeError('k must be a non-negative safe integer');
>   for (const item of values) {
>     if (!item || !Number.isFinite(item.score)) {
>       throw new TypeError('values must contain items with finite scores');
>     }
>   }
>   if (k === 0 || values.length === 0) return [];
>   const worstFirst = (a, b) =>
>     a.score < b.score || (a.score === b.score && a.sequence > b.sequence);
>   const heap = new BinaryHeap(worstFirst);
>   for (let i = 0; i < values.length; i++) {
>     const candidate = { score: values[i].score, sequence: i, value: values[i] };
>     if (heap.size < k) {
>       heap.push(candidate);
>     } else if (candidate.score > heap.peek().score) {
>       heap.pop();
>       heap.push(candidate);
>     }
>   }
>   return heap.toArray()
>     .sort((a, b) => b.score - a.score || a.sequence - b.sequence)
>     .map(item => item.value);
> }
>
> const tasks = new StableMaxPriorityQueue();
> tasks.push(5, 'A');
> tasks.push(5, 'B');
> tasks.push(8, 'C');
> tasks.push(2, 'D');
> console.log(tasks.pop().value); // C
> console.log(tasks.pop().value); // A
> console.log(tasks.pop().value); // B
> console.log(tasks.pop().value); // D
> console.log(tasks.pop());       // null
>
> const scored = [
>   { id: 'A', score: 8 }, { id: 'B', score: 5 }, { id: 'C', score: 5 },
>   { id: 'D', score: 7 }, { id: 'E', score: 1 },
> ];
> console.log(topK(scored, 3).map(t => t.id)); // [ 'A', 'D', 'B' ]
> console.log(topK(scored, 0));                // []
> ```

## 本章产出与下一步

堆能迅速交出当前极值。若已知的是整页数据的顺序，还能回答某个键该插入哪里，因为一次比较能排除相邻的一整批位置。下一章回到报表 42 的事件页，沿这个区别看[二分查找和双指针](ordered-search-and-two-pointers.md)。

> [!info]- 来源
> - 完全二叉树用数组表示，上浮和下沉修复堆序，自底向上 heapify 的比较次数为线性。书中用 1 起始下标，本页用 0 起始下标，按能下沉至少 h 层的节点数求和。[Sedgewick & Wayne, *Algorithms*, 4th ed., §2.4 Priority Queues](https://algs4.cs.princeton.edu/24pq/)
> - 用到达序号作次级键实现稳定优先队列（“同优先级谁先出”）：[*Algorithms*, 4th ed., §2.5 的 StableMinPQ.java](https://algs4.cs.princeton.edu/25applications/StableMinPQ.java.html)。
> - `Array.prototype.sort` 的比较器一致性与稳定性（“Top K”最终排序）：[ECMAScript 2026, §23.1.3.30](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.prototype.sort)；复杂度按比较排序模型计，口径见首章。
> - 操作表、Top K 表与代码输出由本页在 Node.js v26.13.1 上运行复算。
