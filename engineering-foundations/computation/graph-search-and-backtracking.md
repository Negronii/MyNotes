# 搜索状态图时，何时永久标记节点，何时必须回退？

扫描一条序列，每一步的下一个位置已知。在路网上，一站可以通向几个方向，沿不同方向还可能到同一个站。再次到达时，是直接跳过，还是要把这条新路线也算进去？本章在同一张小路网上比较最少跳数、枚举路线、依赖顺序和最低代价，看每个问题允许留下什么标记。

## 案例：一张有环、有会合点的路网

站点 S 要把包裹送到 Z。图中的箭头表示可以走的方向。沿 S→A 或 S→B 出发，都会到 T，此时会遇到“是否再处理一次 T”的问题。虚线的 T→S 是同样可走的边，单独标出来是因为它会让路线回到已经过的站。

~~~mermaid
flowchart LR
    S((S)) --> A((A))
    S --> B((B))
    A --> T((T))
    B --> T
    T -.->|回边| S
    T --> Z((Z))
~~~

先拿这张路网找路线，再把边改作依赖或加上耗时，依次回答四个问题。

1. 跳数最少的路线是哪条？（BFS）
2. 不重复经过站点的路线有哪些？（回溯枚举简单路径）
3. 把边读作依赖时，能否排出执行顺序？（拓扑排序）
4. 给路段加上非负耗时后，代价最低的路线是哪条？（Dijkstra）

代码的顶点 ID 用短字符串。邻接表以 `Map` 为索引，每个顶点都有一项，值是按给定顺序扫描的邻居数组，出边为空时用空数组。每个邻居也得在表中。下文 V 是顶点数，E 是有向边数，成本从邻接表已经建好开始计。`Map`/`Set` 操作沿用[首章的哈希模型](invariants-and-cost-models.md#规范保证与实现模型)。

## 先定状态键

搜索前先定 state key (状态键)，也就是用哪些信息判断“到过的是同一个状态”。若想把两次到达合起来，至少要确认下一步能做什么、会新增多少代价，都能由这个键确定。

- 在本例的 BFS 和 Dijkstra 里，站点 ID 就够了：从某站点出发能走哪些边、每条边多少代价，只取决于当前站点，与之前怎么走来无关。
- 假设 T→Z 必须持钥匙，先空手到 T 和后来拿着钥匙到 T 能走的边不同。只按站点去重就可能错过第二次到达。此时用 `(站点, 钥匙集合)` 才能区分状态。
- 枚举路线时，还要保留到达的先后顺序。两条路线即使到同一个 T 也要分别输出，所以本章让每条分支各自记录路线，并用 `onPath` 检查当前路线里的重复站点。

[动态规划章](dynamic-programming.md)的“状态”是同一个概念：状态只记后续转移需要的信息。

## 标记什么、何时标记：四类搜索对照

四个问题都沿着边扩展候选状态，区别如下。后文每一节展开一行。

| 要回答的问题 | 当前保留什么 | 何时更新 |
|---|---|---|
| BFS 求最少跳数 | 已发现的站点及其第一个前驱 | 首次**入队**时确定，全局有效 |
| 回溯枚举简单路径 | 正在尝试的路线中已有的站点 | 进入时标记，**返回时撤销** |
| Kahn 拓扑排序 | 每项任务还欠几个前驱 | 前驱出队时减一，归零入队 |
| Dijkstra 求非负权最短路 | 已找到的最短候选距离和已定型的顶点 | 发现更短路线时改候选，有效的最小项**出堆**时定型 |

## BFS：首次入队时全局标记

只要找一条能到 Z 的路线，沿一条分支深入、走不通再回头的 DFS 就够了。假如路网多一条 B→Z，先走 A 的 DFS 仍可能先返回三跳的 S→A→T→Z，错过两跳的 S→B→Z。要求最少跳数时，要把按分支深入改为按距离分层，代价是要保存一批等待扩展的顶点。

breadth-first search (BFS，广度优先搜索) 用先进先出的队列按跳数分层。处理队首的 d 层顶点时，新发现的邻居要再走一条边，排在所有已入队的 d 层顶点之后。若到这个邻居还有更短的路线，它的倒数第二站会在更早一层被处理，这个邻居也会更早入队。因此第一次发现就能记下最少跳数，后续再到这一站可直接跳过。

用 `parent` 同时记录“已发现”和首个父节点，并在入队时就写入。如果等出队时才标记，同一个顶点可能被不同前驱重复排进队列。

| 处理的顶点 | 新发现的邻居 | 队列（队首→队尾） | `parent` 新增 |
|---|---|---|---|
| S | A、B | A、B | A←S，B←S |
| A | T | B、T | T←A |
| B | T 已发现 | T | — |
| T | S 已发现，Z | Z | Z←T |
| Z | 到达目标 | — | — |

从 Z 沿父节点回溯得到 S→A→T→Z，共 3 条边。若邻接表把 B 放在 A 前，会返回 S→B→T→Z；两条都是最少边数路径，返回哪条由邻接顺序决定。

~~~javascript
const routes = new Map([
  ['S', ['A', 'B']],
  ['A', ['T']],
  ['B', ['T']],
  ['T', ['S', 'Z']],
  ['Z', []]
]);

function shortestUnweightedPath(graph, start, target) {
  if (!graph.has(start) || !graph.has(target)) return null;
  const parent = new Map([[start, null]]); // 同时是全局 visited；所以 null 不能作顶点 ID
  const queue = [start];
  for (let head = 0; head < queue.length; head++) {
    const vertex = queue[head];
    if (vertex === target) break;
    for (const next of graph.get(vertex)) {
      if (parent.has(next)) continue;
      parent.set(next, vertex); // 入队时标记
      queue.push(next);
    }
  }
  if (!parent.has(target)) return null;
  const path = [];
  for (let v = target; v !== null; v = parent.get(v)) path.push(v);
  return path.reverse();
}

shortestUnweightedPath(routes, 'S', 'Z'); // ['S', 'A', 'T', 'Z']
~~~

起点或目标不存在、目标不可达时返回 `null`；起点等于目标时返回 `[start]`。每个顶点入队一次，每条边检查一次，时间 O(V + E)，额外空间 O(V)。出队用递增的 `head` 下标而不是 `shift`，队首前进时不搬移剩余元素，原因见[队列和栈章](queues-stacks-and-empty-states.md)。

全局 visited 在这里成立，是因为每个顶点只需保留一条最短路线的父节点。这不意味着一个顶点只能出现在一条合法路线上，下一节就是反例。

## 回溯：标记只属于当前路径，返回时撤销

要列出所有不重复经过站点的路线（simple path (简单路径)），S→A→T→Z 和 S→B→T→Z 都应输出。BFS 的 `parent` 只记住了 T 的第一个父节点 A；如果把全局 visited 用于路径枚举，T 经 A 标记后，经 B 到达 T 的分支会被错误剪掉。

backtracking (回溯) 沿候选边选择下一站，把它加到 `path` 和 `onPath`，再递归扩展。到 Z 时把路径复制一份，后续弹栈才能只改工作中的 `path`。回到上一层时撤销刚加入的站点和对应标记。

图的两部分都走到 T。上半部分沿 A 到 T，S 已在 `onPath` 里，跳过 T→S，沿 T→Z 输出第一条路线。回到 S 时 `path` 只剩 [S]，`onPath` 也只剩 S。下半部分改选 B，此时可再次进入 T。

![两个分支中的 path 与 onPath 状态，以及返回时如何撤销标记](resources/graph-search-and-backtracking-backtrack.svg)

~~~javascript
function allSimplePaths(graph, start, target) {
  const results = [];
  if (!graph.has(start) || !graph.has(target)) return results;
  const path = [start];
  const onPath = new Set([start]);

  function visit(vertex) {
    if (vertex === target) {
      results.push(path.slice());
      return;
    }
    for (const next of graph.get(vertex)) {
      if (onPath.has(next)) continue; // 只有本路径内重复才构成环
      onPath.add(next);
      path.push(next);
      visit(next);
      path.pop();
      onPath.delete(next); // 撤销，让别的分支复用 next
    }
  }

  visit(start);
  return results;
}

allSimplePaths(routes, 'S', 'Z'); // [['S', 'A', 'T', 'Z'], ['S', 'B', 'T', 'Z']]
~~~

结果用顶点序列区分路线，所以邻接数组里不能有重复邻居，否则同一路线会输出两次；若平行边本身代表不同路线，结果里还要记下走的是哪条边。

在完全有向图里，只算刚好用上全部 V−2 个中间顶点的路线，每种排列都能走通，就有 (V−2)! 条。令 C 为检查过的候选边数，L 为复制出的路径总长度，时间是 O(1 + C + L)。即使输出很少，C 也可能很大，因为一些路线前缀最后到不了目标。递归栈、`path` 与 `onPath` 占 O(V)，输出另计。改用[显式栈](queues-stacks-and-empty-states.md#显式栈怎样代替递归？)处理深图时，弹出一层仍要撤销对应的 `onPath` 标记。

## 拓扑排序：入度归零才可执行

现在把同样的站点当作任务，边 u→v 表示“完成 u 才能开始 v”。topological sort (拓扑排序) 要找一个满足所有依赖的顺序。若 T→S 也是依赖，S 等 T、T 又等先经过 S 的任务，环里无法有第一个任务。下表演示可执行的情况，特意删掉 T→S，剩下的是 directed acyclic graph (DAG，有向无环图)。

可以反复扫描还未输出的任务，找前驱都已完成的一项。长链中每次只有一项新就绪，反复扫描最坏要检查 O(V²) 项。Kahn 算法为每项任务存一个 in-degree (入度) 计数，此处表示还剩几个前驱。取出一个就绪任务时，只沿它的出边给后继减一。T 起初需要等 A、B 两个任务，计数第二次减到 0 时才加入 `ready` 队列。

| 操作 | ready 队列 | 输出 | 入度变化 |
|---|---|---|---|
| 初始化 | S | — | S=0，A=1，B=1，T=2，Z=1 |
| 取出 S | A、B | S | A、B：1→0 |
| 取出 A | B | S、A | T：2→1 |
| 取出 B | T | S、A、B | T：1→0 |
| 取出 T | Z | S、A、B、T | Z：1→0 |
| 取出 Z | — | S、A、B、T、Z | — |

~~~javascript
function topologicalOrder(graph) {
  const indegree = new Map(Array.from(graph.keys(), v => [v, 0]));
  for (const neighbors of graph.values()) {
    for (const next of neighbors) indegree.set(next, indegree.get(next) + 1);
  }
  const ready = Array.from(graph.keys()).filter(v => indegree.get(v) === 0);
  const order = [];
  for (let head = 0; head < ready.length; head++) {
    const vertex = ready[head];
    order.push(vertex);
    for (const next of graph.get(vertex)) {
      indegree.set(next, indegree.get(next) - 1);
      if (indegree.get(next) === 0) ready.push(next);
    }
  }
  return order.length === graph.size ? order : null; // null：不存在完整顺序
}

const dependencies = new Map([
  ['S', ['A', 'B']], ['A', ['T']], ['B', ['T']], ['T', ['Z']], ['Z', []]
]);
topologicalOrder(dependencies); // ['S', 'A', 'B', 'T', 'Z']
topologicalOrder(routes);       // null：T→S 使依赖成环
~~~

如果队列耗尽时还有未输出的任务，它们各有至少一个未输出的前驱。沿这些前驱一直走，有限图中必然重复某个顶点，所以存在依赖环。保留 T→S 时，S、A、B、T、Z 的初始入度是 1、1、1、2、1，队列起初就为空。此时返回 `null` 只说明无法排出完整顺序，Z 也会被阻塞，尽管它没有出边。

每个顶点和每条边各处理常数次，时间 O(V + E)，额外空间 O(V)。本实现按键和邻居的遍历顺序挑选就绪任务，A、B 对调也能得到合法顺序。如需固定谁先出队，可以给 `ready` 加优先级。只求静态拓扑序时，带判环的 DFS 也能用逆后序得到结果。若把就绪队列用于实际执行，出队只代表开始，后继的计数应在执行完成时扣减。

## Dijkstra：出堆才定型，过期项跳过

回到原路网，T→S 仍可走。现在每条边有一段非负耗时。S→A 为 1，S→B 为 4，A→T 为 6，B→T 为 1，T→S 为 2，T→Z 为 1。BFS 得到的 S→A→T→Z 共三跳，耗时 1 + 6 + 1 = 8。S→B→T→Z 同样是三跳，耗时 4 + 1 + 1 = 6。要选更快的路线，就得把每条边的耗时加进去。

Dijkstra 算法每次处理暂定距离最小、尚未定型的顶点。可以每轮遍历距离表取最小值，O(V² + E) 的扫描版适合小图，边接近 V² 时也值得考虑。稀疏图上，找下一个顶点的扫描可能比检查边更贵，所以下面把取最小值交给堆，距离更新规则照旧。

距离表先记各站目前已知的最短距离，只有起点是 0。初始的 `Infinity` 表示暂时没找到路。沿一条边尝试改善后继的距离叫 relaxation (松弛)。若 `distances[v] + weight < distances[w]`，就把 w 的暂定距离和前驱换成新路线。

堆放的是“某站、某次找到的距离”这对记录。下面用惰性写法，找到更短的距离就新增一个堆项，旧项留到弹出时与距离表核对。只有有效的最小项才能进入 `settled`，从此确定最优距离，并检查它的出边。这里的堆只负责挑最小项，沿用[二叉堆实现](heaps-and-priority-queues.md#实现：一份二叉堆，三种用法)。

| 弹出 | 更新 | 堆中待处理（可能含过期项） | 说明 |
|---|---|---|---|
| S:0 | A=1，B=4 | A:1、B:4 | 从源点展开 |
| A:1 | T=7 | B:4、T:7 | 暂时经 A |
| B:4 | T 从 7 改为 5 | T:5、T:7 | 新项入堆，T:7 过期 |
| T:5 | Z=6；S 已定型，跳过 T→S | Z:6、T:7 | Z:6 只是暂定 |
| Z:6 | — | T:7 | Z 此刻才定型 |
| T:7 | — | — | 7 ≠ dist[T]=5，跳过 |

最终距离 `S=0, A=1, B=4, T=5, Z=6`，最短路线 S→B→T→Z。注意 Z 在处理 T 时就有了距离 6，但那时只是入堆；要等 Z:6 作为最小的未定型项出堆，才能确认它是最优值。

**为什么出堆即可定型？** 起点距离为 0，非负边无法把它变得更短。之后，假设堆取出的有效项 v 还有更短的路线。沿那条路线找到第一个未定型的顶点 x，记它的前驱为 u。u 已经定型，且当时沿 u→x 检查过候选距离，所以 x 的有效堆项至多是这条路线到 x 的长度。剩余边都是非负的，这个前缀就已经比 v 的暂定距离短了。这样堆本应先取 x，和刚才取出 v 矛盾。

负权边可以让较长的前缀后来变短。假设临时给路网加一条 B→A、权重 −5 的边。A 会先以 1 定型，处理 B:4 时才发现经 B 到 A 只要 4 − 5 = −1，此时已经来不及改 A。本例先扫一遍边来检查非负权。含负权时可用支持负边的算法，例如 Bellman–Ford 也能检测从源点可达的负权环。

> [!example]- 可运行：惰性 Dijkstra
> 依赖[堆章](heaps-and-priority-queues.md)的二叉堆 `BinaryHeap(higher)`：构造时传入“谁优先”的比较函数，提供 `size`、`push(item)` 和 `pop()`（返回最优先项）。这里传 `(a, b) => a.distance < b.distance`，即最小堆。
> 边权和计算出的候选路径长度均按 JavaScript 安全整数处理。候选距离超出安全范围时抛错，避免两个实际不同的距离因舍入变成同一个值。
>
> ~~~javascript
> function dijkstra(graph, source) {
>   for (const edges of graph.values()) {
>     for (const { to, weight } of edges) {
>       if (!Number.isSafeInteger(weight) || weight < 0) throw new RangeError('weights must be non-negative integers');
>       if (!graph.has(to)) throw new RangeError('every destination must be a graph vertex');
>     }
>   }
>   const distances = new Map(Array.from(graph.keys(), v => [v, Infinity]));
>   const previous = new Map();
>   const settled = new Set();
>   const heap = new BinaryHeap((a, b) => a.distance < b.distance);
>   if (!graph.has(source)) return { source, distances, previous };
>   distances.set(source, 0);
>   heap.push({ vertex: source, distance: 0 });
>
>   while (heap.size > 0) {
>     const { vertex, distance } = heap.pop();
>     if (distance !== distances.get(vertex) || settled.has(vertex)) continue; // 过期项
>     settled.add(vertex); // 出堆才定型
>     for (const { to, weight } of graph.get(vertex)) {
>       if (settled.has(to)) continue;
>       const candidate = distance + weight;
>       if (!Number.isSafeInteger(candidate)) throw new RangeError('path cost exceeds the safe integer range');
>       if (candidate < distances.get(to)) {
>         distances.set(to, candidate);
>         previous.set(to, vertex);
>         heap.push({ vertex: to, distance: candidate });
>       }
>     }
>   }
>   return { source, distances, previous };
> }
>
> function weightedPath({ source, distances, previous }, target) {
>   if (!(distances.get(target) < Infinity)) return null;
>   const path = [target];
>   while (path[path.length - 1] !== source) path.push(previous.get(path[path.length - 1]));
>   return path.reverse();
> }
>
> const weightedRoutes = new Map([
>   ['S', [{ to: 'A', weight: 1 }, { to: 'B', weight: 4 }]],
>   ['A', [{ to: 'T', weight: 6 }]],
>   ['B', [{ to: 'T', weight: 1 }]],
>   ['T', [{ to: 'S', weight: 2 }, { to: 'Z', weight: 1 }]],
>   ['Z', []]
> ]);
> const result = dijkstra(weightedRoutes, 'S');
> console.log(result.distances.get('Z'));         // 6
> console.log(weightedPath(result, 'Z'));          // ['S', 'B', 'T', 'Z']
> ~~~
>
> `dijkstra` 把源点和距离、前驱表一起返回，`weightedPath` 由 Z 往回走到这次的源点。若目标顶点不存在或距离仍为 `Infinity`，返回 `null`。

每个顶点最多定型一次并扫描一次出边，所以成功松弛至多 E 次。连起点在内，惰性堆一共插入至多 E + 1 项，每项最多弹出一次。时间为 O(V + E log(E + 1))，空间 O(V + E)。支持 decrease-key (原地降低键值) 的索引优先队列可以直接改原堆项，让每个顶点只占一项，时间为 O((V + E) log V)，堆空间为 O(V)。

## 状态和顺序都定下来之后

拓扑排序里，任务 T 等 A、B 都完成后才处理。如果把任务换成求一个子问题，“完成 A、B”就是先算出下游会读的两个值。多个状态都需要同一个结果时，可以只算一次，后面重复读取。下一章从这个关系出发说明[动态规划怎样定义状态并安排更新顺序](dynamic-programming.md)。

> [!info]- 来源
> - 邻接表遍历、BFS 按边数找最短路并在首次发现时记录父边：[Sedgewick 与 Wayne, *Algorithms*, 4th ed., §4.1 “Undirected Graphs”](https://algs4.cs.princeton.edu/41graph/)，作者实现 [BreadthFirstPaths.java](https://algs4.cs.princeton.edu/code/edu/princeton/cs/algs4/BreadthFirstPaths.java.html)；原理同样适用于本页的有向邻接表。
> - DAG 才有拓扑序，DFS 逆后序也能产生拓扑序：[*Algorithms*, 4th ed., §4.2 “Directed Graphs”](https://algs4.cs.princeton.edu/42digraph/)。本页采用 Kahn 入度实现，对照作者的 [TopologicalX.java](https://algs4.cs.princeton.edu/code/edu/princeton/cs/algs4/TopologicalX.java.html)。
> - Dijkstra 的非负权前提、松弛、索引优先队列复杂度和 Bellman–Ford 的负权环检测。惰性实现通过重复入堆保留更新过的候选距离。[*Algorithms*, 4th ed., §4.4 “Shortest Paths”](https://algs4.cs.princeton.edu/44sp/)、[DijkstraSP.java](https://algs4.cs.princeton.edu/code/edu/princeton/cs/algs4/DijkstraSP.java.html)、[LazyDijkstraSP.java](https://algs4.cs.princeton.edu/44sp/LazyDijkstraSP.java.html)
> - 用线性扫描取最小距离、稠密图与稀疏图上的不同成本：[MIT 6.006, Spring 2020, Lecture 13 “Dijkstra’s Algorithm”](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/d819e7f4568aced8d5b59e03db6c7b67_MIT6_006S20_lec13.pdf)，第 4 页，优先队列实现对照。
> - 四个问题的状态表、负权反例与输出均按本页代码复算。
