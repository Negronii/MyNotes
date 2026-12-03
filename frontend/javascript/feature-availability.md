# 用一个新 API 之前，怎样确认运行时真的支持？

报表模块拿到行数据后，要按状态分组。开发机上直接用 `Object.groupBy` 能得到正确结果，发布后某个 WebView 却可能在调用处报错。排查这类差异，要分开核对方法的契约、目标运行时的实现、构建产物里的语法和补丁，再运行实际产物验证分组结果。

这次用已经备好的三条行记录，专门验证 `Object.groupBy` 的可用性。网络数据怎样检查字段，留到[外部数据的三步验证](./typescript-guarantees-and-runtime-validation.md)。

## 规范版次能说明运行时支持吗？

不能。ECMAScript 的每一版（edition）规定语言和内建对象的标准行为，但它不是浏览器、Node.js 或 WebView 的发布计划。

`Object.groupBy` 被纳入 ECMAScript 2024。各浏览器却按自己的节奏实现：Chrome 117（2023-09）、Firefox 119（2023-10）和 Safari 17.4（2024-03）的发布说明分别记录了它，三者都**早于** ECMA-262 2024 在 2024-06-26 获批。所以“规范年份”和“运行时从哪个版本起可用”要分开核对，不能从版次推出引擎的最低版本。

| 运行环境 | 怎样核对 | 能得出的结论 |
| --- | --- | --- |
| Chrome | Chrome 117 发布说明列出该方法 | Chrome 117 起已实现；不能据此推断嵌入式 WebView 跟随同版 Chrome，或所有设备都能升级到该版 |
| Firefox | Firefox 119 发布说明 | Firefox 119 起已实现；项目仍要对照自己支持的版本 |
| Safari / WebKit | Safari 17.4 发布说明 | Safari 17.4 起已实现；不能从 Chrome 版本推断 Safari |
| Node.js | 在目标进程运行 `node -p 'process.version + " " + typeof Object.groupBy'` | 原稿实测 Node 20.15.1 返回 `undefined`，22.22.3 与 26.13.0 返回 `function`；这几个点不构成所有发行版的最低支持承诺 |

下表可用于查同一路线上其他方法的规范版次。实际部署仍要对照每个运行时的发布记录或做探测。

| 版次 | 代表 API 与要点 |
| --- | --- |
| ES5 | `Object.keys` |
| ES2015 | `Object.assign`、`Object.is`、`Array.from`、`Array.of`、`Promise.all`、`Promise.race` |
| ES2017 | `Object.values`、`Object.entries` |
| ES2020 | `Promise.allSettled`、`globalThis` |
| ES2021 | `Promise.any` |
| ES2022 | `Array.prototype.at`、`Object.hasOwn` |
| ES2024 | `Object.groupBy`、`Map.groupBy`；`Promise.withResolvers` 一次取得 `promise`、`resolve` 和 `reject` |
| ES2025 | `Set` 集合运算；`RegExp.escape` 转义要拼进正则的字面文本 |

方法的使用细节见[相等规则](./values-types-and-equality.md)、[属性枚举](./objects-properties-and-prototypes.md)、[全局入口](./scope-closures-and-this.md#各宿主的“顶层”不同)、[Set 运算](./arrays-maps-and-sets.md#Set：成员语义与%20ES2025%20集合运算)和 [Promise 组合器](./promises-and-async-functions.md#组合器各在什么时候结束)。

表里没有 `structuredClone`，因为它是浏览器、Node.js 等宿主提供的 API，不属于任何 ECMAScript 版次，要按宿主自身的版本核对；它复制什么、拒绝什么，见[复制一个对象到底复制了什么？](./copying-and-object-graphs.md)。

## 先弄清 Object.groupBy 做什么

按状态分组时，可以用循环建组，再把各行追加进去。若用普通对象作字典，状态名 `"toString"` 可能撞到继承属性，见[无原型字典](objects-properties-and-prototypes.md#没有原型的字典与对象形状)。`Object.groupBy` 负责遍历并建组，调用方只提供分组规则。旧运行时仍可保留手写版本。

取分页例子里的三条记录，按 May、April、March 的顺序分别给出 `open`、`published`、`open`。先预期两个组，`open` 中是 May 和 March，`published` 中是 April。下例还记录回调收到的序号，并在分组后修改 May 的标题，以检查组内放的是哪一份行对象。

```typescript
type ReportRow = {
  id: string;
  month: string;
  status: "open" | "published";
  title: string;
};

const mayRow: ReportRow = { id: "r-104", month: "2026-05", status: "open", title: "May" };
const rows: ReportRow[] = [
  mayRow,
  { id: "r-103", month: "2026-04", status: "published", title: "April" },
  { id: "r-102", month: "2026-03", status: "open", title: "March" },
];

const callbackVisits: Array<[string, number]> = [];
const groups = Object.groupBy(rows, (row, index) => {
  callbackVisits.push([row.id, index]);
  return row.status;
});
mayRow.title = "May corrected";

console.log(JSON.stringify({
  openIds: (groups.open ?? []).map(row => row.id),
  publishedIds: (groups.published ?? []).map(row => row.id),
  callbackVisits,
  hasOpenGroup: Object.hasOwn(groups, "open"),
  sameRowReference: groups.open?.[0] === mayRow,
  titleThroughGroup: groups.open?.[0]?.title,
  nullPrototype: Object.getPrototypeOf(groups) === null,
}, null, 2));
```

输出：

```json
{
  "openIds": ["r-104", "r-102"],
  "publishedIds": ["r-103"],
  "callbackVisits": [["r-104", 0], ["r-103", 1], ["r-102", 2]],
  "hasOpenGroup": true,
  "sameRowReference": true,
  "titleThroughGroup": "May corrected",
  "nullPrototype": true
}
```

从输出读出五条行为：

- **同步逐项调用。** 方法同步遍历可迭代对象，对每一项调用回调，第二个参数是从 0 开始的序号。本例依次访问 `open`、`published`、`open`。
- **组名是属性键。** 回调的返回值被转换成属性键。
- **不复制行对象。** 方法新建了分组对象和各组数组，数组里放的是原始行的引用。改掉 `mayRow.title` 后，从 `groups.open[0]` 读到的也是新值。
- **结果没有原型。** 分组对象不继承 `Object.prototype`，不能调用 `groups.hasOwnProperty(...)`，要用 `Object.hasOwn(groups, "open")`。注意 `Object.hasOwn` 本身来自 ES2022，同样需要核对目标运行时。
- **某组可能不存在。** 若本次没有 `open` 行，就没有对应的键。TypeScript 的 `Partial<Record<K, T[]>>` 表示每个候选组的值应为行数组，但键可以缺省，所以读取时用 `?? []` 提供空数组。`callbackVisits` 的元组类型则限定每次记录的第一项是行 ID，第二项是访问序号。

如果组名本身是对象、需要按对象身份区分，用 `Map.groupBy`：它返回 `Map`，组名不经过属性键转换，用 `map.get(key)` 取组。两种方法都同步遍历，都放原始引用。

### 异步输入和异步回调

两个方法都是同步的，遇到异步来源要先处理：

- 上游给的是 `Promise<ReportRow[]>` 时，先 `await` 得到数组，再分组。直接把 Promise 传进去会抛 `TypeError`，因为 Promise 不可迭代。
- 只支持异步迭代的来源（例如异步生成器）没有同步迭代接口，同样抛 `TypeError`。应先用 `for await...of` 收集，或边取边分组；异步迭代见[迭代器和生成器怎样按需产出值，提前退出时怎样清理？](./iterators-and-generators.md)。
- 如果把回调写成 `async row => row.status`，TypeScript 会拦下这个返回 Promise 的回调。在纯 JavaScript 里运行同样的写法，`Object.groupBy` 会照常转属性键。这里的普通 Promise 都转成 `"[object Promise]"`，本来属于两组的三行就进了同一组。

## 转译、polyfill 和运行时探测各补什么？

知道目标运行时可能缺少 `Object.groupBy` 后，要分清三种手段各补哪一块：

| 手段 | 补什么 | 补不了什么 |
| --- | --- | --- |
| transpiler (转译器) | 旧引擎读不懂的**语法**，例如把箭头函数改写成普通函数 | 通常不会往运行时里补上缺失的内建 API |
| polyfill (兼容补丁) | 缺失的**内建 API**，在运行时把实现装上 | 新语法；解析失败时补丁代码根本执行不到 |
| 运行时探测，如 `typeof Object.groupBy === "function"` | 在代码成功解析后，为缺失的 API 走另一条分支 | 同上，文件里有旧引擎解析不了的语法时，整个文件在解析阶段就失败 |

所以顺序是：先用转译保证每个文件在目标引擎上能解析，再用 polyfill 或探测处理缺失的 API。

下面的 fallback (回退)只处理本例的行数组和字符串状态。试验时复用前文的 `ReportRow`、`mayRow` 和 `rows`，从这里的函数开始分组。它先探测原生方法，缺失时手动建立无原型分组对象，继续存入原始行的引用。

```typescript
function groupRowsByStatus(rows: ReportRow[]) {
  if (typeof Object.groupBy === "function") {
    return Object.groupBy(rows, row => row.status);
  }

  const groups: Partial<Record<ReportRow["status"], ReportRow[]>> =
    Object.create(null);
  for (const row of rows) {
    let bucket = groups[row.status];
    if (bucket === undefined) {
      bucket = [];
      groups[row.status] = bucket;
    }
    bucket.push(row);
  }
  return groups;
}

const fallbackGroups = groupRowsByStatus(rows);
console.log(JSON.stringify({
  open: (fallbackGroups.open ?? []).map(row => row.id),
  published: (fallbackGroups.published ?? []).map(row => row.id),
}));
// {"open":["r-104","r-102"],"published":["r-103"]}
```

两条分支都应交出 `open: ["r-104", "r-102"]` 和 `published: ["r-103"]`。验证时应检查这两组的内容和原始行引用，函数能调用只是第一步。

这段回退不是完整的规范 polyfill：原生方法还接受其他同步可迭代值，回调键也可以是 `Symbol`。应用依赖这些行为时，应选用经过测试、实现完整契约的补丁，而不是把小回退扩展后就当它等价。

## tsconfig 的 target 和 lib 管什么？

TypeScript 配置里有两个选项和“目标环境”有关，它们都只作用于编译期：

- `target` 决定 `tsc` 输出 JavaScript 时把哪些**语法**降级。
- `lib` 决定类型检查器认为哪些标准库 **API 存在**。

下面保留 ES2022 的语法目标，用 ES2024 的标准库声明让类型检查器认识 `Object.groupBy`。`noEmit: true` 让这次 `tsc` 只检查代码，实际产物由后面的构建步骤生成。

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2024", "DOM", "DOM.Iterable"],
    "strict": true,
    "noEmit": true
  }
}
```

用这份配置运行 `tsc --noEmit`，类型检查能通过，但旧浏览器里仍然没有这个方法。同样，往 `lib` 里加 `"DOM"` 或更高的 ES 版本，也不会让 Node.js 凭空拥有浏览器对象或新 API。`lib` 是对运行时的**声明**，不是**保证**。

可用的 `target` / `lib` 名称取决于安装的 TypeScript 版本。`ESNext` 的含义随 TypeScript 版本变化，需要固定部署目标时不应使用。

> [!info] 版本说明：es2026
> 截至 2026-11-17，`es2026` 这个 target / lib 名称由 2026-10-20 发布的 TypeScript 7.1 Beta 加入，Beta 仍是预发布版。

## 实例：Vite 的构建目标与 legacy 插件

> [!info] 版本范围
> 本节按 Vite 8.3 与 `@vitejs/plugin-legacy` 8.2.4 的文档整理，核对日期 2026-11-13。开发服务器和生产构建的整体差异、构建五阶段见[构建器怎样把源码变成可部署的文件？](../delivery/build-pipeline-and-bundling.md)，这里只看与 API 可用性有关的部分。

Vite 8 的开发服务器用 Oxc 转译源文件，`oxc.target` 默认为 `esnext`。`vite build` 则按生产目标打包。排查用户端的 `Object.groupBy` 时，先确定用户拿到的是哪份产物，再看这份产物里有没有补丁。

Vite 8 生产默认语法目标是 `baseline-widely-available`，按 2026-01-01 这一日期对应 Chrome / Edge 111、Firefox 114、Safari / iOS 16.4。以 Chrome 为例，111 已满足该语法目标，`Object.groupBy` 却从 117 才实现。语法版本达标以后，还要单独判断 API。

加上 legacy 插件后，浏览器先通过一组能力探测选择现代或旧版分块。插件 8.2.4 检测 ESM、动态导入、async generator 和 `import.meta.resolve` 等能力。`Object.groupBy` 还要单独补齐，否则支持这些语法、因而进入现代路径的浏览器仍可能报错。下面的选项表分别说明两条路径由谁生成、在哪里补 API。

| 选项 | 处理哪条路径 | 决定什么 |
| --- | --- | --- |
| Vite `build.target` | 未启用 legacy 插件时的主生产 bundle | 语法转换目标；不补齐缺少的内建 API。构建时优先于 `oxc.target`，也不读 `tsconfig.json` 的 `target` |
| 插件的 `targets` | 插件生成的 legacy 分块 | 这些旧语法分块的转换目标；不会给现代分块加入同一组 API 补丁 |
| 插件的 `modernPolyfills` | 现代 JavaScript 路径 | 另生成现代补丁分块；默认 `false`，显式写数组可选择需要的补丁 |
| 插件的 `modernTargets` | 现代分块的语法目标，以及自动收集现代补丁时的检测目标 | 插件 8.2.4 会在客户端构建中覆盖 `build.target`，未设置时用插件自己的现代默认值；`modernPolyfills: true` 才按目标自动探测，显式列表直接选模块 |

`modernPolyfills` 默认为 `false`。本例要在现代路径上补齐 `Object.groupBy`，因此显式选择对应的 core-js 模块。

```javascript
import legacy from "@vitejs/plugin-legacy";

export default {
  plugins: [
    legacy({
      modernPolyfills: ["es.object.group-by"],
    }),
  ],
};
```

DOM 和其他宿主 API 需要另选对应的补丁。

> [!example] 故障注入：哪份产物能在缺少 API 的浏览器里跑通
> 原稿在 Chrome 157 中加载真实的 Vite 8.3.8 生产产物，在模块执行前删除 `Object.groupBy`，人为制造“支持 ESM、但缺少该 API”的浏览器：
>
> | 生产产物 | 删除 API 后执行的路径 | 结果 |
> | --- | --- | --- |
> | 普通 `vite build` | 主现代模块分块 | 报 `Object.groupBy is not a function` |
> | 加 legacy 插件 8.2.4，`modernPolyfills` 保持 `false` | 仍是主现代模块分块 | 同样报错；旧语法分块没有修复这条路径 |
> | 再设 `modernPolyfills: ["es.object.group-by"]` | 先加载现代补丁分块，再加载应用分块 | 得到 `open` 与 `published` 两组 |
>
> 这项实验只模拟了“支持 ESM、缺少该内建 API”这一个条件，没有在 Chrome 111、Safari 16.4 或任何厂商的 WebView 上运行，不能替代目标设备上的验收。

所以浏览器端有两种选择：提高最低支持版本；或继续支持旧环境，提供与业务需求相符的局部回退或兼容补丁。两种做法都要在实际运行时检查分组结果。

## Node.js 端怎样确认？

服务端按服务实际启动的 Node 版本核对，浏览器的 `build.target` 与服务器内建 API 无关。

`package.json` 的 `engines.node` 可以声明兼容范围，但 npm 默认只把它当提示（除非启用 `engine-strict`）；它不会替部署平台选择 Node 版本，也不能证明进程里有某个 API。CI 应该用部署所选的 Node 版本实际启动代码，并运行同一个探针。

## 把检查串成一条链

对一个新 API，按这个顺序确认：

1. 查规范，确认要用的行为（同步还是异步、是否复制、结果有没有原型）。
2. 查每个目标运行时的发行记录，或在目标进程里运行探针；不从规范年份推断。
3. 分别确认语法输出、类型声明与 API 补丁。Vite 的 TypeScript 转译会去掉类型，类型诊断可另跑 `tsc --noEmit`。
4. 缺失的 API 用局部回退或完整 polyfill 补上，并确认补丁真的进了会执行的那份产物。
5. 用声明支持的浏览器 / WebView 运行前端发布产物，用部署所选的 Node.js 版本启动服务入口，检查实际结果。

分组成功之后，`groups.open` 仍持有 `r-104` 的原始对象。如果模块把这个分组留在长期缓存里，页面关掉后它还可能留在内存中。下一章接着查[哪些引用让对象继续存活](./memory-reachability-and-weak-references.md)。产物生成和发布验证的完整过程见[构建器一章](../delivery/build-pipeline-and-bundling.md)。

> [!info]- 来源
> - 用内建方法表达按键分组的动机与两种键的选择见 [TC39 Array Grouping Proposal](https://github.com/tc39/proposal-array-grouping#motivation)。
> - **规范版次与 `groupBy` 行为**（“规范版次能说明运行时支持吗”“先弄清 Object.groupBy 做什么”）：[ECMA-262 2024 §20.1.2.13 `Object.groupBy`](https://tc39.es/ecma262/2024/multipage/fundamental-objects.html#sec-object.groupby)（逐项调用回调、迭代索引、属性键转换、无原型结果）；[§24.1.2.1 `Map.groupBy`](https://tc39.es/ecma262/2024/multipage/keyed-collections.html#sec-map.groupby)（结果为 Map，回调值作 Map 键）。ECMA-262 2024 于 2024-06-26 获批：[Ecma International 公告](https://ecma-international.org/news/ecma-international-approves-new-standards-9/)；[ECMA-262 2026](https://tc39.es/ecma262/2026/) 于 2026-06-30 获批，为最新版次。
> - **`globalThis`**（版次表 ES2020 行）：[ECMA-262 2026 §19.1.1](https://tc39.es/ecma262/2026/multipage/global-object.html#sec-globalthis)；HTML Standard [Window 对象](https://html.spec.whatwg.org/multipage/nav-history-apis.html#the-window-object)（指向 `WindowProxy`）；Node.js [`globalThis`](https://nodejs.org/api/globals.html#global)。
> - **浏览器发行版**（运行环境表）：[New in Chrome 117](https://developer.chrome.com/blog/new-in-chrome-117)；[Firefox 119 for developers](https://developer.mozilla.org/en-US/docs/Mozilla/Firefox/Releases/119)；[WebKit Features in Safari 17.4](https://webkit.org/blog/15063/webkit-features-in-safari-17-4/)（`Object.groupBy` 与 `Map.groupBy`）。
> - **TypeScript `target` / `lib`**（“tsconfig 的 target 和 lib 管什么”、`Partial<Record<K, T[]>>` 与回调键约束）：TSConfig [target](https://www.typescriptlang.org/tsconfig/target.html)、[lib](https://www.typescriptlang.org/tsconfig/lib.html)；[`lib.es2024.object.d.ts`（v5.7.2）](https://github.com/microsoft/TypeScript/blob/v5.7.2/src/lib/es2024.object.d.ts)；[Announcing TypeScript 7.1 Beta](https://devblogs.microsoft.com/typescript/announcing-typescript-7-1-beta/)（2026-10-20，加入 `es2026`）。
> - **Vite 8.3 与 legacy 插件 8.2.4**（实例节与故障注入）：[Vite TypeScript 转译](https://vite.dev/guide/features.html#typescript)、[生产浏览器兼容目标](https://vite.dev/guide/build.html#browser-compatibility)、[`build.target`](https://vite.dev/config/build-options#build-target)；[plugin-legacy 8.2.4 README](https://www.npmjs.com/package/@vitejs/plugin-legacy/v/8.2.4)（`targets`、`modernTargets`、`modernPolyfills`）、[polyfill specifiers](https://github.com/vitejs/vite/blob/main/packages/plugin-legacy/README.md#polyfill-specifiers)。故障注入为原稿以 Vite 8.3.8 / 插件 8.2.4 构建、Chrome 157 实跑。
> - **`engines` 字段**（“Node.js 端怎样确认”）：npm 11 [package.json `engines`](https://docs.npmjs.com/cli/v11/configuring-npm/package-json/#engines)。
> - **`structuredClone` 属于宿主**：[HTML Standard: structured cloning](https://html.spec.whatwg.org/multipage/structured-data.html#structured-cloning)；[Node.js structuredClone](https://nodejs.org/api/globals.html#structuredclonevalue-options)。
>
> 浏览器发行说明、ECMAScript 版次、TypeScript 类型、Vite 与插件选项按 2026-11-13 核验。Node 20.15.1、22.22.3 与 26.13.0 的探针是原稿实跑记录。本章改用 r-104 / r-103 / r-102 数据后，`groupBy` 输出、异步输入与异步回调的三条行为在 Node.js v26.13.1 上重新运行确认。
