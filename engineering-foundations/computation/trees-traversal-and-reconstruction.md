# 怎样遍历一棵树，又怎样把扁平记录安全地还原成树？

上一章用二叉搜索树按键定位，只需沿着一条路径走。本章要处理整棵树，比如按层展示分类，或先处理叶子再汇总到父节点。访问顺序取决于什么时候处理当前节点、把哪些孩子留待处理。后半章反过来，从一张父子记录表构造分类树，并检查有没有行接不到根。按键定位的前提见[数据结构章的搜索树](data-structures-by-access-pattern.md#搜索树的成本按树高计)。

为演示层级关系，例子从事件页换成四个分类。根 `1` 下有 `2`（收入）和 `3`（支出），收入下还有 `4`（工资）。编号只用来标识分类。后文用 `Map`/`Set` 定位节点，按[首章的哈希模型](invariants-and-cost-models.md#规范保证与实现模型)计成本。

## 深度优先的三种访问时机

depth-first search (DFS，深度优先搜索) 沿一个分支走到底再回头。走到一个节点后，可以立即输出它，也可以等子树处理完再输出。对二叉树，常用的三种顺序由输出发生在左、右子树之前、之间还是之后来区分。

| 顺序 | 访问次序 | 典型用途 |
|---|---|---|
| preorder (前序) | 节点、左、右 | 先输出父再输出子。配合空子树标记可以序列化一棵树 |
| inorder (中序) | 左、节点、右 | 对 binary search tree (BST，二叉搜索树) 按键的非降序输出 |
| postorder (后序) | 左、右、节点 | 先处理完子树再汇总大小，或先释放子节点 |

一般树的孩子数目可变，通常用前序和后序表达父与所有孩子的先后。分类树的前序是 1、2、4、3，先列出收入再列出工资；后序是 4、2、3、1，可以先拿到工资这一支的结果，再汇总到收入。

中序非降序是 BST 次序的必要条件，但不能证明实现自己的重复键约定成立。例如约定“相等的键只放右侧”时，根 2、左子 2、右子 3 的中序是 2、2、3，确实非降序，却把相等的键放在了左侧。要校验这种约定，得在递归时传下每个子树允许的键范围（含开闭），而不是只看中序结果。

## 用显式栈取 BST 中第 k 小

BST 的中序就是从小到大。需要完整列表时，可以收集每个节点再取第 k 项。只取一个靠前的名次时，可以边遍历边计数。沿左链走时，把还没输出的祖先压栈。走到空孩子时，栈顶节点左边的部分已经处理完，栈顶就是下一个该输出的节点。每弹出一个节点，k 减一。k 归零就返回，否则转到刚弹出的节点的右子树继续。

```javascript
function kthSmallest(root, k) {
  if (!Number.isInteger(k) || k <= 0) return null;
  const stack = [];
  let node = root;
  while (node || stack.length) {
    while (node) {            // 压入整条左链
      stack.push(node);
      node = node.left;
    }
    node = stack.pop();       // 中序的下一个节点
    if (--k === 0) return node.val;
    node = node.right;
  }
  return null;                // 节点不足 k 个
}
```

前提：节点值是有限数字、比较规则一致，树满足 BST 次序。重复值按节点分别计数；若实现把同值合并成一个节点并记录次数，选第 k 项时要把次数算进去。

> [!example] 栈怎样找出中序第 3 项
> 这里换成一棵合成的数值树，便于看序号：根 3，左子 1（1 的右子为 2），右子 4；取 k = 3。
>
> | 步骤 | 动作 | 栈（底 → 顶） | 还需弹出 k 项 |
> |---|---|---|---|
> | 1 | 压入左链 3、1 | 3, 1 | 3 |
> | 2 | 弹出 1，转到右子 2 | 3 | 2 |
> | 3 | 压入 2 后弹出，右子为空 | 3 | 1 |
> | 4 | 弹出 3，k 归零，返回 3 | — | 0 |
>
> 中序是 1、2、3、4，第三项确实是 3；k = 5 时遍历完全部节点仍未归零，返回 `null`。

成本：至多弹出 k 个节点；结束时栈里最多还有 h 个祖先（h 为树高），所以 push 至多 k + h 次，总时间 O(h + k)，最坏 O(n)；栈空间 O(h)。平衡树 h = O(log n)，退化成链时 h = O(n)。

## 遍历一般树：递归、显式栈与 head 下标 BFS

一般树的节点可以有任意多个孩子。以分类树为例，输出 1 后，2 和 3 都等待处理。若要先走完整个收入分支，挑最近放进待处理列表的节点，访问顺序是 1、2、4、3。显式栈里先放 3 再放 2，弹出 2 后再把 4 放到栈顶。若要先显示同一层的分类，就按先入先出的队列取节点。处理 2 时把 4 放到 3 的后面，得到 1、2、3、4，这就是 breadth-first search (BFS，广度优先搜索)。栈和队列的实现见[待处理的工作该用队列还是栈，各怎样实现？](queues-stacks-and-empty-states.md)。

三个函数都先调用 `visit(node)`，再用 `childrenOf(node)` 取一份孩子列表。列表快照固定这批孩子的引用及顺序。比如访问 1 后已经取到 [2, 3]，访问 2 时即使从 1 的孩子列表删掉 3，3 仍在本轮待处理的列表里。分类树可传 `n => [...n.children]`。

在 Document Object Model (DOM，文档对象模型) 中，`childNodes` 会随文档更新。若直接遍历它，删掉当前访问的子节点时，下一项会移到当前下标，继续往前一步就可能跳过它。需要固定这批孩子时，传 `n => Array.from(n.childNodes)`。只读遍历时可以直接返回原列表。

```javascript
function dfs(root, visit, childrenOf) {
  if (!root) return;
  visit(root);
  for (const child of childrenOf(root)) dfs(child, visit, childrenOf);
}

function dfsIterative(root, visit, childrenOf) {
  if (!root) return;
  const stack = [root];
  while (stack.length) {
    const node = stack.pop();
    visit(node);
    const children = childrenOf(node);
    for (let i = children.length - 1; i >= 0; i--) stack.push(children[i]); // 逆序压栈，保持前序
  }
}

function bfs(root, visit, childrenOf) {
  if (!root) return;
  const queue = [root];
  for (let head = 0; head < queue.length; head++) { // head 下标出队，不用 shift
    const node = queue[head];
    visit(node);
    for (const child of childrenOf(node)) queue.push(child);
  }
}
```

BFS 的 `head` 指向下一项。上面的例子处理完 2 后，数组是 [1, 2, 3, 4]，`head` 下一步读下标 2 的节点 3。移动下标就能取下一项，代价见[队列与栈一章](queues-stacks-and-empty-states.md)。树上每个节点从根出发只有一条路径，在会合的图上还要决定何时标记已访问，见[图搜索的 BFS](graph-search-and-backtracking.md#BFS：首次入队时全局标记)。

**成本。** 对遍历时不变的非空树，每个节点调用一次 `visit`，所有孩子列表合起来包含 n − 1 个引用。若 `visit` 的成本为常数，取快照和遍历合起来是 O(n)。空间取决于一次保留多少待处理的工作。

- 递归 DFS 的调用栈深度是 O(h)，但每个尚未返回的帧还持有一份孩子数组，合计最坏 O(n)，例如根有 n − 1 个孩子时。
- 显式栈 DFS 的栈、BFS 的队列最坏也是 O(n)：前者在宽节点处一次压入全部孩子，后者的数组保留全部已入队节点。
- 递归深度可能先碰到运行时的调用栈限制。树的深度由外部输入决定时，可以用显式栈。

回调会改树时，按实际访问的节点数和回调成本另算。

## 扁平 parentId 记录：两趟还原成树

后端返回的分类通常是扁平的行，每行用 `parentId` 指向父分类，根的 `parentId` 是约定的标记值 0。行的顺序没有保证，子行可能先于父行出现。

本例的输入契约：每行是普通数据记录；`id` 是互不重复的正安全整数（0 留作根标记）；恰好一行 `parentId = 0`；其余行的父 ID 都必须存在。

若保证父行先到，一趟就可以边建索引边挂接。这里收入行先于根出现，当场挂接会找不到父节点。每接一个孩子就回原表扫描找父节点，可以支持乱序，但 n 行可能扫出 O(n²) 的总成本。下面保留输入的父 ID 和同父兄弟顺序，额外存一张索引，把转换分成两趟：

1. **建索引。** 为每行建一个浅拷贝节点，带空的 `children`，按 `id` 放进 `Map`；遇到重复 ID 就报错。
2. **接父子。** 再按行序读一遍。`parentId = 0` 的是根，其余用 `Map.get(parentId)` 找到父节点，把节点引用追加到父的 `children`。找不到父节点或找不到唯一的根都会报错。

![四行分类记录先按 id 建 Map，再按 parentId 把节点接到父节点下，得到以 1 为根的树](resources/core-data-structures-array-to-tree.svg)

图中的输入故意打乱：`收入` 在根之前，`工资` 在 `支出` 之前。第二趟读到 ①时，根还没轮到，但它的节点已在 `Map` 里，所以 2 照样接到 1 下。

**顺序保留到哪一步。** 每个父节点的 `children` 按输入行序追加，所以同一父节点下的子项保持输入中的相对顺序：1 的孩子是 [2, 3]。不同父节点的行原先怎样交错，转换后不再记录。

**最后还要从根遍历一次。** 每行只有一个 `parentId` 字段，“单父”由表示本身保证；但父指针可能绕成环，例如 6 的父是 7、7 的父是 6。这两行各自的父都存在，前两趟查不出来。从根做一次 DFS 并比较到达的节点数即可：在单父、父都存在、根唯一的前提下，一个节点到不了根，当且仅当它在环上或挂在环下面。原因是沿父指针从任一节点往上走，要么到达根，要么永远走不出某个环；若环上某节点能从根到达，进入环的那一步会给它第二个父节点，与单父矛盾。

```javascript
function arrayToTree(rows) {
  if (!Array.isArray(rows)) throw new TypeError('rows must be an array');
  const nodes = new Map();
  for (const row of rows) {
    if (!row || !Number.isSafeInteger(row.id) || row.id <= 0) {
      throw new RangeError('id must be a positive safe integer');
    }
    if (nodes.has(row.id)) throw new RangeError(`duplicate id ${row.id}`);
    nodes.set(row.id, { ...row, id: row.id, parentId: row.parentId, children: [] });
  }

  let root = null;
  for (const row of rows) {
    const node = nodes.get(row.id);
    if (row.parentId === 0) {
      if (root) throw new RangeError(`second root ${row.id}`);
      root = node;
    } else {
      const parent = nodes.get(row.parentId);
      if (!parent) throw new RangeError(`parent ${row.parentId} of ${row.id} does not exist`);
      parent.children.push(node);
    }
  }
  if (!root) throw new RangeError('no root');

  const seen = new Set();
  const stack = [root];
  while (stack.length) {
    const node = stack.pop();
    seen.add(node.id);
    for (const child of node.children) stack.push(child);
  }
  for (const id of nodes.keys()) {
    if (!seen.has(id)) throw new RangeError(`node ${id} is on or under a cycle`);
  }
  return root;
}
```

对图中的四行，`arrayToTree` 返回以 1 为根的树，`seen` 与 `Map` 都是 4 项。追加 `{id:6,parentId:7}`、`{id:7,parentId:6}` 后，前两趟都通过，可达性检查报告 `node 6 is on or under a cycle`。

> [!info]- 浅拷贝保留哪些字段
> 对象展开 `{ ...row }` 逐个检查记录的自有属性，复制其中可枚举的属性。属性值若是对象，只复制引用。代码另外写入 `id` 和 `parentId`，保证索引和接边所需字段都在新节点上。

**成本。** 设 Q 为所有行的自有键总数，P 为其中可枚举的键数。三段处理各用 O(n) 次 `Map`/`Set` 操作，浅拷贝另检查 Q 个键并复制 P 个属性。总时间期望 O(n + Q)，输出空间 O(n + P)，索引及可达性检查另占 O(n)。

**反向转换按前序输出。** 把树写回扁平行时，用显式栈按前序输出，先父后子：

```javascript
function treeToArray(root) {
  if (!root) return [];
  const rows = [];
  const stack = [{ node: root, parentId: 0 }];
  while (stack.length) {
    const { node, parentId } = stack.pop();
    rows.push({ id: node.id, parentId, name: node.name });
    for (let i = node.children.length - 1; i >= 0; i--) {
      stack.push({ node: node.children[i], parentId: node.id });
    }
  }
  return rows;
}
```

对分类树输出 1、2、4、3 四行，而原始输入的行序是 2、1、4、3：父子关系和同父兄弟的次序都恢复了，原始的跨父交错顺序恢复不了。示例只输出 `id`、`parentId`、`name`，其他字段要显式复制；协议的根标记若不是 0，换成协议规定的值。

## 森林不变量：子节点列表表示要多查什么

用 `parentId` 行能还原归属。要把支出移到收入前面，还得调整行序或另存顺序字段。编辑器可以直接把孩子的次序写在父节点上，重排时只改这一组。`rootIds` 记录根及其顺序，`nodes` 按 ID 索引，每个节点的 `children` 存孩子的 ID。这里用 JSON 数据来表示同一棵分类树，节点索引和引用统一用字符串 ID，所以根 `1` 写成 `'1'`。这种布局怎样服务编辑见[页面编辑器的数据模型](../practice/page-editor-data-model.md)。

```javascript
const doc = {
  rootIds: ['1'],
  nodes: {
    '1': { id: '1', name: '根',   children: ['2', '3'] },
    '2': { id: '2', name: '收入', children: ['4'] },
    '3': { id: '3', name: '支出', children: [] },
    '4': { id: '4', name: '工资', children: [] },
  },
};
```

它的好处是重排兄弟只改一个数组，按 ID 能直接定位节点；代价是“单父”不再由表示保证：任何节点的 `children` 都可以列出任何 ID。一份合法的 forest (森林)，即若干棵互不相交的树，要同时满足：

1. **引用有效。** 节点的键与它的 `id` 一致；`rootIds` 和 `children` 里只有字符串 ID，且都指向 `nodes` 的自有键。
2. **根不重复，且不作别人的孩子。**
3. **每条父子边只出现一次，每个非根节点恰有一个父节点。**
4. **全部节点都能从某个根到达。**
5. **没有环。**

只查“ID 唯一、引用存在、无环”不够：`3` 也列出 `4` 时，图里没有环，但 `4` 有两个父节点，编辑或渲染时会被处理两次；多出一个谁也不引用的 `5`，它也不在环上，却是从根到不了的孤儿。

### 三步检查

在 ID、引用和边的基本检查之后，父计数和根可达性足以判断结构是否合法。三色 DFS 把诊断做细，直接指出环上的节点。

- **父计数。** 先收集有效边，每遇到一个新父子关系就给孩子的父计数加一，同一父节点重复列出的边单独报告。最后，根应当有 0 个父节点，其余节点各有 1 个。
- **三色 DFS 判环。** 白色表示还没进入，灰色表示正在当前调用路径上，黑色表示所有孩子已经检查完。若让 4 的孩子指回 2，走到 4 时 2 还在栈上，是灰色，回边闭合了一个环。若只是 3 和 2 都列出 4，检查 3 时遇到的是先前处理完的黑色 4，错误由父计数报告。两种标记的分工也见[图搜索的标记规则](graph-search-and-backtracking.md#标记什么、何时标记：四类搜索对照)。
- **从根可达。** 从全部根出发遍历，再逐个报告到不了的节点。三色 DFS 会从每个未检查的节点开始，因此即使环与所有根断开，也能指出环上的一个节点。

父计数和可达性足以拒绝环。环若经过某个根，就给这个根多出一个父节点。环若与根相连，进入环的第一条边会给环上节点多出一个父节点。剩下的情况是整个环从根到不了。下面的代码尽量报告能定位的 ID，例如无效的孩子引用定位到持有这份列表的父节点。

```javascript
const GRAY = 1, BLACK = 2;

function validateForest(doc) {
  const errors = [];
  const report = (code, nodeId) => errors.push({ code, nodeId });
  const nodes = doc?.nodes;
  if (!Array.isArray(doc?.rootIds) || !nodes || typeof nodes !== 'object' || Array.isArray(nodes)) {
    return [{ code: 'bad-shape', nodeId: null }];
  }
  const ids = Object.keys(nodes);
  const isNode = id => typeof id === 'string' && Object.hasOwn(nodes, id); // 挡住非字符串和 'constructor' 等原型键

  const roots = new Set();
  for (const id of doc.rootIds) {
    if (!isNode(id)) { report('unknown-root', typeof id === 'string' ? id : null); continue; }
    if (roots.has(id)) report('duplicate-root', id);
    roots.add(id);
  }

  const parentCount = new Map(ids.map(id => [id, 0]));
  const childrenOf = new Map();
  for (const id of ids) {
    const node = nodes[id];
    if (!node || node.id !== id || !Array.isArray(node.children)) {
      report('bad-node', id);
      childrenOf.set(id, []);
      continue;
    }
    const listed = new Set();
    for (const child of node.children) {
      if (!isNode(child)) { report('unknown-child', id); continue; }
      if (listed.has(child)) { report('duplicate-edge', id); continue; }
      listed.add(child);
      parentCount.set(child, parentCount.get(child) + 1);
    }
    childrenOf.set(id, [...listed]);
  }

  for (const id of ids) {                       // 父计数
    const count = parentCount.get(id);
    if (count > 1) report('multiple-parents', id);
    if (roots.has(id) && count > 0) report('root-is-child', id);
    if (!roots.has(id) && count === 0) report('neither-root-nor-child', id);
  }

  const color = new Map();                      // 三色 DFS，显式栈：栈帧记住下一个要看的孩子
  for (const start of ids) {
    if (color.has(start)) continue;
    color.set(start, GRAY);
    const stack = [{ id: start, next: 0 }];
    while (stack.length) {
      const frame = stack[stack.length - 1];
      const kids = childrenOf.get(frame.id);
      if (frame.next < kids.length) {
        const child = kids[frame.next++];
        if (color.get(child) === GRAY) report('cycle', child);
        else if (!color.has(child)) { color.set(child, GRAY); stack.push({ id: child, next: 0 }); }
      } else {
        color.set(frame.id, BLACK);
        stack.pop();
      }
    }
  }

  const reached = new Set(roots);               // 从根可达
  const pending = [...roots];
  while (pending.length) {
    for (const child of childrenOf.get(pending.pop())) {
      if (!reached.has(child)) { reached.add(child); pending.push(child); }
    }
  }
  for (const id of ids) if (!reached.has(id)) report('unreachable', id);
  return errors;
}
```

两处 DFS 都用显式栈，以便处理深度由输入决定的文档。三色 DFS 的栈项还记下一个要看的孩子下标。刚检查完一个孩子回到父节点时，可以从这个下标继续，直到孩子全处理完才把父节点染黑。设 n 为节点数、e 为输入中列出的孩子引用总数、r 为 `rootIds` 的长度，时间期望 O(n + e + r)。除错误列表外，额外空间 O(n + e)。

> [!example] 对分类树逐一改坏，各得到什么错误
> 每行都从上面合法的 `doc` 出发，只做一处改动（本页用 Node.js v26.13.1 运行上面的代码得到）：
>
> | 改动 | 返回的错误 |
> |---|---|
> | 不改 | `[]` |
> | `3.children` 加 `'4'`（共享孩子） | `multiple-parents 4` |
> | 新增 `5`，无人引用（孤儿） | `neither-root-nor-child 5`、`unreachable 5` |
> | `4.children` 加 `'2'`（回边） | `multiple-parents 2`、`cycle 2` |
> | `4.children` 加 `'1'`（环经过根） | `root-is-child 1`、`cycle 1` |
> | 新增 `6 → 7 → 6`（与根断开的环） | `cycle 6`、`unreachable 6`、`unreachable 7` |
> | `rootIds` 再加 `'1'` | `duplicate-root 1` |
> | `1.children` 再加 `'3'` | `duplicate-edge 1` |
> | `1.children` 加 `'9'`、`'constructor'` 或对象 | `unknown-child 1` |
>
> 每个带环的改动都同时触发了多父、根也是孩子或不可达中的一种，印证了上面“三色 DFS 用于诊断”的论证。

两种表示的分工可以对照着看：

| 不变量 | parentId 行 | 子节点列表 |
|---|---|---|
| 单父 | 表示保证（每行一个字段） | 要父计数 |
| 根不作孩子 | 表示保证（根的字段就是 0） | 要父计数 |
| 重复边 | 不可能出现 | 要查 |
| 引用存在 | 查父 ID | 查每个孩子 ID 与每个根 ID |
| 无环、全部可达 | 一次根遍历同时查出 | 父计数 + 根遍历拒绝，三色 DFS 诊断 |
| 兄弟顺序 | 只能取输入行序，或另存排序字段 | 由 `children` 数组显式记录 |

JSON Schema 可以检查 `rootIds` 和 `children` 是否为字符串数组。任意 ID 是否在节点表里、从根能否到达，则要遍历实际记录。页面编辑器提交命令和发布时要检查的是后面这类整图约束。

> [!info] 实例：React Fiber 为什么把树节点链接起来（2026-11-11 核对）
> 三色 DFS 的栈帧在离开父节点时要记住下一个孩子，才能回来接着检查。界面更新中也可能需要保存遍历进度。若一次同步递归太长，点击或输入会等它返回。以 React 19.2.0 为例，reconciler (协调器) 把渲染拆成工作单元，Fiber 节点用 `child` 指向第一个孩子、`sibling` 指向下一个兄弟、`return` 指向父节点。显式保存下一个工作单元后，协调器可以让出执行，在之后继续，也可以放弃一部分工作再重做。
>
> 能暂停的只有 render 阶段，而且自 React 18 起只在使用 transition 等并发特性时才会让位给更紧急的更新；DOM 变更在 render 完成后的 commit 阶段一次性应用。Fiber 的字段布局是 React 的内部实现，应用代码应依赖公共 API。一次更新怎样走过 render 与 commit，见[React 怎样把一次用户操作变成界面更新？](../../frontend/ui-state/react-update-model.md)。

## 本章产出与回到主线

扁平记录接成树后，遍历既能发现到不了的节点，也能生成按层展示或按前序输出的结果。这里用 ID 索引定位节点，用链接保存顺序。下一篇支线沿用这两样东西，每次命中缓存键后就把找到的节点移动到最近端。见[怎样同时按键查找并维护最近使用顺序？](lru-cache.md)。

> [!info]- 来源
> - DOM 子节点快照（“遍历一般树”）：[WHATWG DOM Standard, Interface NodeList](https://dom.spec.whatwg.org/#old-style-collections-nodelist)，`childNodes` 返回 live `NodeList`；[ECMAScript 2026, §23.1.2.1 `Array.from`](https://tc39.es/ecma262/2026/multipage/indexed-collections.html#sec-array.from) 把调用时的迭代结果放进新数组。
> - 对象展开的复制范围（“扁平 parentId 记录”）：[ECMAScript 2026, §7.3.25 CopyDataProperties](https://tc39.es/ecma262/2026/multipage/abstract-operations.html#sec-copydataproperties)，先取全部自有键并检查描述符，只复制可枚举属性，不递归复制值。
> - `Map`/`Set` 只要求平均次线性访问（各节成本）：[ECMAScript 2026, §24.1、§24.2](https://tc39.es/ecma262/2026/multipage/keyed-collections.html)；本章按首章的期望 O(1) 模型计。
> - 防原型键（“三步检查”）：[ECMAScript 2026, `Object.hasOwn`](https://tc39.es/ecma262/2026/multipage/fundamental-objects.html#sec-object.hasown) 只判断自有属性。
> - JSON Schema 的关键字作用于单个实例的结构（“两种表示的分工”）：[JSON Schema Draft 2020-12 Validation, §6](https://json-schema.org/draft/2020-12/json-schema-validation)，2026-11-12 核对。
> - React 阶段与并发（“实例：React Fiber”）：[Render and Commit](https://react.dev/learn/render-and-commit)；[React v18.0](https://react.dev/blog/2022/03/29/react-v18)，见 “What is Concurrent React?”；React 19.2.0 的 Fiber 字段与可让出的工作循环见 [ReactInternalTypes.js](https://github.com/facebook/react/blob/v19.2.0/packages/react-reconciler/src/ReactInternalTypes.js)、[ReactFiberWorkLoop.js](https://github.com/facebook/react/blob/v19.2.0/packages/react-reconciler/src/ReactFiberWorkLoop.js)。
> - 中序取第 3 项、分类树的三种遍历次序、回调删除兄弟节点时的快照、四行还原与反向输出、断开环和森林改坏表均用本页代码在 Node.js v26.13.1 上复算。
