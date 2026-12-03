# 文本算法应按码元、码点还是字素簇处理？

事件 ID 固定写作 `e03` 这样的 ASCII 字符串。现在换成一个输入框，最多允许三个用户可见字符。用户输入 A、😀、é，却可能因 `.length` 得到 5 而被拒绝。本章用 `'A😀e\u0301'` 看这个 5 是怎么来的，再追踪计数的单位如何影响截取、比较和前缀匹配。末尾的 `\u0301` 是写在 e 后面的组合重音。

## 一个“字符”有三种数法

- **UTF-16 code unit (UTF-16 码元)** 是 16 位值。JavaScript 字符串的下标以它为单位。😀 用高低两个 surrogate (代理码元) 表示，因此占两个下标。
- **Unicode code point (Unicode 码点)** 是 Unicode 编号空间里的一个位置，例如 😀 是 U+1F600。它虽然用了两个码元表示，仍只对应一个码点。组合重音 U+0301 有自己的编号。
- **extended grapheme cluster (扩展字素簇)** 用分段规则近似用户感知的字符。e 与紧跟的组合重音在本例合成一段，占两个码点。

下图把 `'A😀e\u0301'` 按三种单位划分。方框的横向边界对齐 UTF-16 位置，不代表屏幕显示宽度；`◌́` 里的虚线圆只是为了让组合重音看得清。

![A、emoji 与组合重音在码元、码点、字素簇三种粒度下的分组](resources/text-string-units.svg)

| 部分 | 码元 | 码点 | 字素簇 |
|---|---:|---:|---:|
| `A` | 1 | 1 | 1 |
| `😀`（U+1F600，代理对 `D83D DE00`） | 2 | 1 | 1 |
| `e` + U+0301 | 2 | 2 | 1 |
| 合计 | 5 | 4 | 3 |

三种计数都不等于存储大小。限制请求或字段的字节数，要按明确的编码（如 UTF-8）另算字节。

图里从上往下合并方框，正好对应三种计数。JavaScript 的 `.length` 数顶行的五个码元。按码点迭代会合并 😀 的两个码元，得到四项。按字素簇分段再把 e 和组合重音合起来，输入框得到所需的三项。

~~~javascript
const sample = 'A😀e\u0301';
sample.length;                                   // 5：UTF-16 码元数
Array.from(sample).length;                       // 4：按码点迭代
const segmenter = new Intl.Segmenter('en', { granularity: 'grapheme' });
Array.from(segmenter.segment(sample), p => p.segment); // ['A', '😀', 'e\u0301']
~~~

`Array.from` 使用字符串迭代器，把有效的代理对合成一个元素，孤立的代理码元则独占一项。`Intl.Segmenter` 的 `grapheme` 模式负责字素分段。Unicode Standard Annex #29（UAX #29）定义了默认边界，也允许按语言或应用定制。需要稳定复现具体边界时，要记下 locale (语言环境) 和运行时的数据版本。

> [!info] 实例版本
> 本章示例输出在 Node.js v26.13.1（ICU 79.1、Unicode 18.0、CLDR 49.0）上复算；其他运行时的国际化数据版本可能不同。

## 位置也按单位计：跨单位用下标会切坏文本

若想高亮最后一段 é，要拿到它在原字符串里的起点。它在字素簇数组中的下标是 2，开头的 e 在码点数组中的下标也是 2。沿图中的竖线回到顶行，e 在原字符串里的码元下标是 3。下面对照各 API 返回的位置。

| 表达式 | 返回值 | 位置单位 |
|---|---:|---|
| `sample.indexOf('e\u0301')` | 3 | 原字符串的码元偏移 |
| `Array.from(sample).indexOf('e')` | 2 | 码点数组下标 |
| Segmenter 分段记录的 `.index`（最后一段） | 3 | 原字符串的码元偏移 |
| 字素簇数组里 `'e\u0301'` 的下标 | 2 | 字素簇数组下标 |

`slice`、`substring` 按码元解释参数，所以码点数组或字素簇数组的下标不能直接传给它们。本例 `sample.slice(2)` 从 😀 的低代理 U+DE00 开始截取，切坏了 emoji；`slice(3)` 才从 `e\u0301` 开始。要在原文里高亮或替换某个元素，应保留原字符串偏移（例如 Segmenter 的 `.index`），或显式建立“数组下标 → 原偏移”的映射。

## 先决定是否规范化，并在明确的边界做

分段能告诉我们 é 占几段，接下来还要决定两个段怎样算相等。比如标签存的是预组字符 é（U+00E9），用户输入的是 e 加组合重音，分段都得到一项，但 `'é' === 'e\u0301'` 仍为 false。Unicode 把这两个表示称为 canonical equivalence (规范等价)。需要按这层关系匹配时，可以对两侧都做 Normalization Form C (NFC，规范组合)，再比较得到的字符串。

这是独立于单位的一项决定，按下面几条执行：

1. **决定比较是否按规范等价**。需要时，在明确的处理边界（例如写入键之前、比较之前）调用 `normalize('NFC')`，存入的键和查询走同一条处理链。
2. **不要无意改写原始输入**。要保留用户原文时，规范化的是副本。
3. **偏移只属于产生它的那份字符串**。`'e\u0301'.length` 是 2，`'é'.length` 是 1；规范化副本上的偏移不能直接套回原文。
4. **选对形式**。NFC/NFD 只处理规范等价；NFKC/NFKD 还合并兼容形式（如全角与半角字母），是否适用取决于任务，不能当作显示文本的通用清理。

> [!info] 大小写：转换、语言规则和折叠是三件事
> - ASCII 大小写互换只适用于 A–Z、a–z，不是跨语言的大小写转换。
> - `toLowerCase()` 用 Unicode 默认小写映射，`toLocaleLowerCase(locale)` 按语言规则映射，两者都可能改变长度：`'İ'.toLowerCase()` 得到 `i` + U+0307 两个码点；`'I'.toLocaleLowerCase('tr')` 得到土耳其语无点 `ı`。
> - case folding (大小写折叠) 专为不区分大小写的比较设计，与转小写不同：`'ß'.toLowerCase()` 仍是 `ß`，Unicode 18 完整默认折叠却把它映射为 `ss`；`ﬃ` 折叠为 `ffi`，`ſ` 折叠为 `s`。ECMAScript 没有通用的 `caseFold()`。
> - 不区分大小写的匹配要先定用默认折叠还是特定语言规则，存储键与查询走同一条链，并规定折叠与规范化的先后和 Unicode 版本。折叠不保证保持规范化形式，契约要求 NFC 时折叠后还要再规范化一次。NFC 本身既不折叠大小写，也不去重音。

## 同一算法换单位，结论会反过来

回文判断从两端向内，每次比较一对对称元素。换成独立输入 `'e\u0301x\u0301e'`，让码点恰好左右对称，但组合重音仍分别依附在前面的 e 和 x 上。以下函数共享同一个双指针循环，把不同的分段结果交给它。

~~~javascript
function isPalindrome(units) {
  for (let left = 0, right = units.length - 1; left < right; left++, right--) {
    if (units[left] !== units[right]) return false;
  }
  return true;
}

const byCodePoint = text => isPalindrome(Array.from(text));
const byGrapheme = (text, locale = 'en') => isPalindrome(
  Array.from(new Intl.Segmenter(locale, { granularity: 'grapheme' }).segment(text), p => p.segment)
);

const text = 'e\u0301x\u0301e';
byCodePoint(text); // true：码点序列 e, U+0301, x, U+0301, e 首尾对称
byGrapheme(text);  // false：字素簇 'e\u0301', 'x\u0301', 'e' 首尾不同
~~~

要单独验证规范化的影响，可以固定用字素簇，换成 `'éxe\u0301'`。首尾各占一段，但首段是 U+00E9，尾段是 `e\u0301`。直接传入得到 false，先 NFC 得到 `'éxé'` 再传入就得到 true。

设 m 为码点数、g 为字素簇数、u 为码元数。码点版生成 m 项数组，至多比较 ⌊m/2⌋ 次，时间和空间 O(m)。字素簇版先由 `Intl.Segmenter` 分段，耗时取决于实现。分段后收集 g 项，逐码元比较时每段最多参与一次，所以这部分共 O(u + g)。

## 连续重复：按码点遍历，用结束哨兵结算最后一段

求连续出现最多次的同一码点，需要记住当前段的长度，并在遇到段尾时更新最好结果。例如 `'😀😀A'` 的最长一段是 😀、长度 2。若直接逐个读取 UTF-16 下标，会看到两个交替出现的代理码元，最长一段就只剩 1。

只在碰到不同字符时结算，最后一段就没有触发者，例如 `ABBB` 中的 B 段会被漏掉。可以在循环后单独结算，流式读取时也可以在输入结束时调用同一个结算函数。下面已把码点收集到数组里，为了复用循环内的分支，多跑一轮到 `i === characters.length` 作为结束哨兵。比较用严格大于，长度并列时保留先出现的那段：

~~~javascript
function longestConsecutive(value) {
  const characters = Array.from(value);
  if (characters.length === 0) return { char: '', len: 0 };
  let bestChar = characters[0];
  let bestLength = 1;
  let currentLength = 1;
  for (let i = 1; i <= characters.length; i++) {
    if (i < characters.length && characters[i] === characters[i - 1]) currentLength++;
    else {
      if (currentLength > bestLength) {
        bestLength = currentLength;
        bestChar = characters[i - 1];
      }
      currentLength = 1;
    }
  }
  return { char: bestChar, len: bestLength };
}
~~~

再用 `'AABB'` 检查最后一段结算时遇到并列的情况。这里 i = 4 只是让代码再走一次结算分支，字符串里没有第五项。

| i | 当前项 | 动作 | 当前段 | 最佳段 |
|---:|---|---|---|---|
| 初始 | A | 初始化 | A/1 | A/1 |
| 1 | A | 与前项相同，延长 | A/2 | A/1 |
| 2 | B | 结算 A，从 B 重新开始 | B/1 | A/2 |
| 3 | B | 延长 | B/2 | A/2 |
| 4 | 结束哨兵 | 结算 B；长度相同不覆盖 | — | A/2 |

时间与辅助空间都是 O(m)。

## Trie：按码点共享前缀，匹配契约决定结果

做自动补全时，少量标签可以逐个匹配。查询频繁时，可沿共用前缀定位一棵子树，再只看里面的标签。这里要决定每条边表示什么、键和查询做什么转换、何时算找到了完整键。共享路径的机制见[数据结构章的 trie (前缀树)](data-structures-by-access-pattern.md#按前缀查找：Trie)。

每条边用一个码点，😀 只走一条边。本例把存入的键和查询前缀分别做 NFC，再比较码点序列。于是 `café` 与 `cafe\u0301` 会写入同一个键，枚举给出规范化后的形式。这项规则也会改变前缀命中。查询 `cafe` 做 NFC 后仍以 e 结尾，存入的 `cafe\u0301` 变成以 U+00E9 结尾的 `café`，所以匹配结果是空列表。本例还区分大小写与重音。要改变匹配规则，应在插入和查找两侧一起改。

每个节点有一张“码点 → 子节点”的 Map 和一个 terminal (键结束) 标记。依次插入下列键后的路径：

| 插入键 | NFC 后的码点路径 | 完整键标记 |
|---|---|---|
| `re` | r → e | e 节点 |
| `report` | 共享 r → e，再接 p → o → r → t | t 节点 |
| `reporter` | 共享 `report`，再接 e → r | 最后的 r |
| `review` | 共享 r → e，再接 v → i → e → w | w 节点 |
| `café`，再 `cafe\u0301` | NFC 后都走 c → a → f → é | 第二次写入覆盖第一次的值 |
| `😀report` | 😀 → r → e → p → o → r → t | t 节点 |

只有 terminal 为 true 才是完整键；“路径存在”不等于“这段前缀本身是键”。所以 `re` 既是完整键，又有通向 `report` 和 `review` 的分支。

枚举从前缀节点做前序 DFS。先看当前节点是否为完整键，再按 `Map` 的插入顺序沿子边走下去，因此输出顺序跟插入子边的先后有关。栈里的每一帧保存下一个待处理的子边，`path` 只记前缀之后走过的码点。走一条边就追加一个码点，返回上一节点时删掉它。按上表顺序，`keysWithPrefix('re', 3)` 先输出 `re`，沿 p 分支输出 `report`、`reporter`，在进入 v 分支的 `review` 前就达到上限。栈帧怎样恢复遍历见[显式栈](queues-stacks-and-empty-states.md#显式栈怎样代替递归？)。

> [!example]- 可运行：码点 Trie
> ~~~javascript
> class TrieNode {
>   constructor() {
>     this.children = new Map();
>     this.terminal = false;
>     this.value = undefined;
>   }
> }
>
> class CodePointTrie {
>   constructor() { this.root = new TrieNode(); }
>
>   normalizeKey(key) {
>     if (typeof key !== 'string') throw new TypeError('key must be a string');
>     return key.normalize('NFC');
>   }
>
>   nodeFor(normalized) {
>     let node = this.root;
>     for (const codePoint of Array.from(normalized)) {
>       node = node.children.get(codePoint);
>       if (!node) return null;
>     }
>     return node;
>   }
>
>   insert(key, value) {
>     let node = this.root;
>     for (const codePoint of Array.from(this.normalizeKey(key))) {
>       if (!node.children.has(codePoint)) node.children.set(codePoint, new TrieNode());
>       node = node.children.get(codePoint);
>     }
>     node.terminal = true;
>     node.value = value;
>   }
>
>   lookup(key) {
>     const node = this.nodeFor(this.normalizeKey(key));
>     return node !== null && node.terminal ? { found: true, value: node.value } : { found: false };
>   }
>
>   keysWithPrefix(prefix, limit = 20) {
>     if (!Number.isSafeInteger(limit) || limit < 0) throw new RangeError('limit must be a non-negative safe integer');
>     const normalizedPrefix = this.normalizeKey(prefix);
>     const start = this.nodeFor(normalizedPrefix);
>     if (start === null || limit === 0) return [];
>
>     const results = [];
>     const path = [];
>     const stack = [{ node: start, entered: false, children: null }];
>     while (stack.length > 0 && results.length < limit) {
>       const frame = stack[stack.length - 1];
>       if (!frame.entered) {
>         frame.entered = true;
>         if (frame.node.terminal) {
>           results.push(normalizedPrefix + path.join(''));
>           if (results.length === limit) break;
>         }
>         frame.children = frame.node.children.entries();
>       }
>       const next = frame.children.next();
>       if (next.done) {
>         stack.pop();
>         if (stack.length > 0) path.pop();
>       } else {
>         const [codePoint, child] = next.value;
>         path.push(codePoint);
>         stack.push({ node: child, entered: false, children: null });
>       }
>     }
>     return results;
>   }
> }
>
> const trie = new CodePointTrie();
> trie.insert('re', 'prefix is also a complete key');
> trie.insert('report', 'report label');
> trie.insert('reporter', 'reporter label');
> trie.insert('review', 'review label');
> trie.insert('café', 'precomposed spelling');
> trie.insert('cafe\u0301', 'decomposed spelling replaces the same normalized key');
> trie.insert('😀report', 'emoji-prefixed key');
>
> console.log(trie.lookup('café'));             // { found: true, value: 'decomposed spelling replaces the same normalized key' }
> console.log('cafe\u0301'.startsWith('cafe')); // true：原始字符串前缀
> console.log(trie.keysWithPrefix('cafe'));     // []：NFC 后的码点前缀不匹配
> console.log(trie.keysWithPrefix('re', 3));    // ['re', 'report', 'reporter']
> console.log(trie.keysWithPrefix('rep', 10));  // ['report', 'reporter']
> console.log(trie.keysWithPrefix('', 2));      // ['re', 'report']：遍历顺序，不是字典序
> ~~~

## Trie 的成本：规范化单列，limit 不限制访问量

设 NFC 后的键有 m 个码点。插入和精确查找沿 m 条边各做一次 Map 操作，按哈希表期望 O(1) 的模型是期望 O(m)（Map 的规范保证与这个模型的差别见[首章](invariants-and-cost-models.md)）；插入最多新建 m 个节点。

规范化成本单列为 `T_NFC`，不默认算进 O(m)：ECMAScript 只规定 `normalize` 的结果，不保证线性时间。

设前缀有 p 个码点，DFS 实际访问 S 个节点，返回键共 U 个码元。p 对应定位前缀，S 对应走过的节点，U 对应拼接出的字符串。不计规范化，期望时间 O(p + S + U)。`limit` 约束的是输出件数。即使只取一个键，DFS 也可能要先走完一条很长的路径才能遇到 terminal 标记。

## 前缀查询：哈希表、有序数组还是 Trie

| 方案 | 能做什么 | 代价 |
|---|---|---|
| 哈希表 | 完整键的精确查找 | 无法直接定位一组前缀候选 |
| 按规范化后码点序列的字典序排列的数组 | 同前缀的键连续，用 `lower_bound(前缀)` 找起点，顺序输出到不再匹配为止 | 插入要维持有序，比较与前缀检查要用同一份规范化序列 |
| Trie | 沿前缀直接定位，共享前缀只存一次 | 每个节点和子边 Map 都占内存；只有前缀查询足够频繁才值得 |

例如只看表中的四个 re 键，`lower_bound('rep')` 落在 `report`，读完 `reporter` 后遇到 `review` 就停。这个连续区间依赖逐码点字典序。界面若需要按语言习惯排列，可以在取出匹配项后再按所选 collation (排序规则) 排。如何找区间起点见[边界查找](ordered-search-and-two-pointers.md#边界查找：lower_bound%20与%20upper_bound)。

> [!info]- 数字显示：从精确数值生成界面文本
> 这里的任务是把数值转换成给人看的字符串。用 `Intl.NumberFormat` 指定 locale，`1234.5` 在 `en-US` 显示为 `1,234.5`，在 `de-DE` 显示为 `1.234,5`。机器交换数值应另用约定的格式。
>
> `9007199254740993` 已超出安全整数范围。直接传数字字符串或 BigInt 会显示 `9,007,199,254,740,993`；先转成 Number，再格式化就只能显示舍入后的 `…992`。精度取决于输入格式化器之前保存的值。
>
> 手写千分位正则 `/\B(?=(\d{3})+(?!\d))/g` 只适用于 ASCII 整数字符串。按逐位置重试的执行方式，前瞻可能反复读同一个后缀。需要按线性步骤处理时，可以从右向左每三位分组再拼接。

## 单位定下来之后

文本也可以交给双指针。比如要在一段连续文本中维持计数，先确定窗口中的一项是码元、码点还是字素簇。需要回到原字符串标位置时，还要保留原偏移。下一章用事件和预约说明怎样复用前一个范围的统计。见[滑动窗口与扫描线](sliding-windows-and-sweep-lines.md)。

> [!info]- 来源
> - String 的 `length` 是 UTF-16 码元数，字符串迭代按码点，`indexOf`/`slice` 使用码元偏移：[ECMAScript 2026, §22.1.3.9、§22.1.3.22、§22.1.3.36、§22.1.4.1](https://tc39.es/ecma262/2026/multipage/text-processing.html)。
> - Segmenter 的位置是原字符串码元下标，分段记录 `.index` 返回 `startIndex`：[ECMA-402 2026, §§19.6–19.7](https://tc39.es/ecma402/2026/#segmenter-objects)，特别是 §19.7.1 `CreateSegmentDataObject`。字素簇默认边界与可定制性：[UAX #29, Unicode 18.0.0, Revision 49](https://www.unicode.org/reports/tr29/tr29-49.html)，2026-09-01。
> - NFC 规范化 API：[ECMAScript 2026, §22.1.3.15 `String.prototype.normalize`](https://tc39.es/ecma262/2026/multipage/text-processing.html#sec-string.prototype.normalize)；规范等价、NFC/NFD 与 NFKC/NFKD：[UAX #15, Unicode 18.0.0, Revision 58, §§1.1–1.2](https://www.unicode.org/reports/tr15/tr15-58.html)，2026-08-12。
> - 大小写：`toLowerCase` 的默认映射与码点数可能变化：[ECMAScript 2026, §22.1.3.28](https://tc39.es/ecma262/2026/multipage/text-processing.html#sec-string.prototype.tolowercase)；`toLocaleLowerCase` 依语言环境：[ECMA-402 2026, §20.1.2](https://tc39.es/ecma402/2026/#sec-string.prototype.tolocalelowercase)；完整默认折叠（C+F 映射，U+00DF→`ss`、U+FB03→`ffi`、U+017F→`s`），以及折叠不保留规范化形式：[CaseFolding-18.0.0.txt](https://www.unicode.org/Public/18.0.0/ucd/CaseFolding.txt)、[UAX #44, Unicode 18.0.0, Revision 38](https://www.unicode.org/reports/tr44/tr44-38.html)。
> - 数字格式化：[ECMA-402 2026 §16 NumberFormat Objects](https://tc39.es/ecma402/2026/#numberformat-objects)，§16.5.16 `ToIntlMathematicalValue` 说明数值字符串与 BigInt 不先转成 Number；安全整数上限：[ECMAScript 2026 `Number.MAX_SAFE_INTEGER`](https://tc39.es/ecma262/2026/multipage/numbers-and-dates.html#sec-number.max_safe_integer)。
> - 运行复算环境：Node.js v26.13.1，ICU 79.1，Unicode 18.0，CLDR 49.0；只代表该运行时的输出。
> - Trie 的前缀路径、完整键标记和前缀枚举：[Sedgewick 与 Wayne, *Algorithms*, 4th ed., §5.2 “Tries”](https://algs4.cs.princeton.edu/52trie/)；作者的 `TrieST.java` 用 256 路扩展 ASCII，本页改用 Map 子边与码点。Map 迭代按插入顺序、访问只要求平均次线性：[ECMAScript 2026, §24.1 Map Objects](https://tc39.es/ecma262/2026/multipage/keyed-collections.html#sec-map-objects)。
