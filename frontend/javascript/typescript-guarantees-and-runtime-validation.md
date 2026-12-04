# TypeScript 能保证什么，外部数据又该怎样验证？

报表页开始渲染前，要知道拿到的金额是数字。前面 `loadReport` 把解码后的数据交给运行时校验器，因为 TypeScript 能检查页面代码怎样使用已知类型，实际响应却必须到运行时才有。下面沿用这个入口，把查看者信息和已获准读取的行作为一份合成数据，分别处理读取到的文本、解码后的值和交给业务代码的对象。

报表 42 的示例响应包括 `viewer` 和 `rows`。`r-104` 取重试后的金额 `120`，这里用接口字段 `title: "May"` 和 `month: "2026-05"` 表示此前行标题和日期所用的信息，另带状态 `open`。负责人 Ada 在这份表示中以 `ownerEmail` 给出，示例里的 `viewer.id` 也填了她的 ID `u-17`。同一份 JSON 可以来自响应正文，也可以从浏览器存储读取。

## 编译后，类型还剩下什么？

TypeScript 的类型注解、接口和类型别名在输出 JavaScript 时会被擦除，实际检查要由留下的 JavaScript 代码完成。拿 `amount: 120` 和 `amount: "120"` 比较，两份 JSON 都能从网络传过来，下面这些静态写法不会让第二份自动变成数字。

- **声明类型不会检查数据。** `const data: ReportData = await response.json()` 能通过编译，但运行时 `data` 就是服务器发来的任何东西。标准库把 `response.json()` 和 `JSON.parse` 的返回类型声明为 `any`，赋给什么类型都不报错。
- **`as` 是断言，不是转换。** `value as ReportRow` 只是告诉编译器“相信我”，运行时没有任何检查，值原样保留。
- **类型谓词是函数对编译器的承诺。** 返回类型写成 `value is X` 的函数，编译器在它返回 `true` 后把值当作 `X`，但不会验证函数体真的检查到位。
- **类型不检查授权。** 即使结构完全正确，也证明不了 `viewer.id` 是当前登录用户，或该用户有权看这份报表。这些判断只能由可信的服务端完成。

所以外部数据的可信度不能靠类型声明获得，只能靠运行时代码建立。

## 外部数据进入应用的三步

外部输入先按它的表示格式解码，再验证内容。存储里拿到 JSON 文本时从 `JSON.parse` 开始，`response.json()` 已把正文变成 JavaScript 值，就从检查开始。`postMessage` 已交付的值或 URL 参数也按各自的格式处理。

1. **解析。** 按数据格式把文本变成 JavaScript 值，例如 `JSON.parse`。语法错误在这一步失败。
2. **检查。** 在运行时逐项检查结构和取值：类型对不对、枚举值在不在允许范围、格式规则是否满足。结构错误在这一步失败。
3. **重建。** 把已检查的字段交给应用。本例构造新的对象，顺便让 `note` 之类的额外字段留在输入一侧。

```mermaid
flowchart TB
  A["接口或存储<br/>中的文本"] --> B{"第 1 步 解析<br/>JSON.parse"}
  B -- 语法错误 --> E[返回 syntax]
  B -- 成功 --> C["JavaScript 值<br/>在代码中标为 unknown"]
  A2["response.json()<br/>已交付的值"] --> C
  C --> D{"第 2 步 检查<br/>逐项判断字段和值"}
  D -- 不符 --> F[返回 shape]
  D -- 通过 --> G["第 3 步 重建<br/>只取已检查字段"]
  G --> H["业务代码使用<br/>ReportData"]
```

图里的 `syntax` 表示文本读不成 JSON，`shape` 表示它是合法 JSON，但字段不合约定。浏览器存储的 `getItem` 如果返回 `null`，表示当前没有这条记录，在进入流程之前就返回 `missing`。

三步都是运行时代码。第 1 步之后把值标成 `unknown`，只改变编译器看到的类型，不对应任何运行时转换；到第 3 步构造出新对象，静态类型才有了运行时依据。

## unknown 和类型谓词怎样配合检查？

`unknown` (未知类型)可以接收任何值，但在缩窄到更具体的类型之前，编译器不允许读取它的属性。这正好逼着我们在第 2 步先检查再读取。

把检查封装成函数时，用 type predicate (类型谓词)把运行时的检查结果告诉编译器：

```typescript
function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
```

`typeof`、`!== null`、`Array.isArray` 在运行时执行。`value is Record<string, unknown>` 告诉编译器，可以按字符串键尝试取字段，取得的值仍是 `unknown`。例如通过这一步之后可以读 `input.viewer`，还要再检查它是否为对象。下面的手写实现以 JSON 解码出的数据为输入，谓词这一关只负责排除 `null`、数组和其他非对象。

还有一个陷阱：标准库里 `Array.isArray` 的谓词会把值缩窄成 `any[]`。如果直接遍历，每个元素都是 `any`，检查就形同虚设。下面的解析器因此先把数组赋给 `unknown[]`，让每个元素仍要先检查再读取。

## 手写解析器怎样实现三步？

报表 42 的成功结果需要包含一个 `viewer` 和一组已校验的行。discriminated union (可辨识联合) `ParseResult` 用 `ok` 标记两条路径，调用方先读 `ok`，然后才读成功的 `value` 或失败的 `reason`。

```typescript
type Role = "admin" | "reader";
type ReportStatus = "open" | "published" | "archived";

type ReportRow = {
  id: string;
  title: string;
  month: string;
  status: ReportStatus;
  amount: number;
  ownerEmail: string;
};

type ReportData = {
  viewer: { id: string; role: Role };
  rows: ReportRow[];
};

type ParseResult<T> =
  | { ok: true; value: T }
  | { ok: false; reason: "syntax" | "shape" | "missing" };
```

按图走代码：`parseReportData` 把文本解码成 `unknown`，`validateReportData` 检查外层的 `viewer` 和 `rows`，再把每个元素交给 `parseRow`。一行检查通过就构造成新对象，全部通过才交出新的 `ReportData`。若上一层已经用 `response.json()` 解码，可以直接用同一份 `validateReportData`，由请求层根据 `ok` 决定返回数据还是抛出错误。

```typescript
const MONTH = /^\d{4}-(0[1-9]|1[0-2])$/;

function parseRow(candidate: unknown): ReportRow | undefined {
  if (
    !isRecord(candidate) ||
    typeof candidate.id !== "string" ||
    typeof candidate.title !== "string" ||
    typeof candidate.month !== "string" ||
    !MONTH.test(candidate.month) ||
    (candidate.status !== "open" &&
      candidate.status !== "published" &&
      candidate.status !== "archived") ||
    typeof candidate.amount !== "number" ||
    !Number.isFinite(candidate.amount) ||
    typeof candidate.ownerEmail !== "string"
  ) {
    return undefined;
  }
  // 重建：只取已检查的字段
  return {
    id: candidate.id,
    title: candidate.title,
    month: candidate.month,
    status: candidate.status,
    amount: candidate.amount,
    ownerEmail: candidate.ownerEmail,
  };
}

function validateReportData(input: unknown): ParseResult<ReportData> {
  if ( // 2. 检查外层
    !isRecord(input) ||
    !isRecord(input.viewer) ||
    typeof input.viewer.id !== "string" ||
    (input.viewer.role !== "admin" && input.viewer.role !== "reader") ||
    !Array.isArray(input.rows)
  ) {
    return { ok: false, reason: "shape" };
  }

  const rows: unknown[] = input.rows; // 避开 Array.isArray 的 any[]
  const checkedRows: ReportRow[] = [];
  for (const candidate of rows) {
    const row = parseRow(candidate);
    if (row === undefined) return { ok: false, reason: "shape" };
    checkedRows.push(row);
  }

  return { // 3. 重建
    ok: true,
    value: {
      viewer: { id: input.viewer.id, role: input.viewer.role },
      rows: checkedRows,
    },
  };
}

function parseReportData(text: string): ParseResult<ReportData> {
  let input: unknown;
  try {
    input = JSON.parse(text); // 1. 解析
  } catch {
    return { ok: false, reason: "syntax" };
  }
  return validateReportData(input);
}

function readStoredReport(storage: Storage): ParseResult<ReportData> {
  const text = storage.getItem("report-42");
  if (text === null) return { ok: false, reason: "missing" };
  return parseReportData(text);
}
```

用 r-104 这一行走一遍。输入里故意多带一个未声明的字段 `note`：

```typescript
const reportText = `{
  "viewer": { "id": "u-17", "role": "reader" },
  "rows": [
    {
      "id": "r-104", "title": "May", "month": "2026-05",
      "status": "open", "amount": 120,
      "ownerEmail": "ada@example.com", "note": "extra"
    }
  ]
}`;

const manualResult = parseReportData(reportText);
// { ok: true, value: { viewer: {...}, rows: [ { id: "r-104", ..., amount: 120, ... } ] } }
// 结果里没有 note。

parseReportData(reportText.replace("120", '"120"')); // { ok: false, reason: "shape" }
parseReportData("{");                                  // { ok: false, reason: "syntax" }
```

沿 `r-104` 走一遍，`viewer` 和 `rows` 的检查先通过，月份、状态和金额等字段再逐项过关。`parseRow` 把 `120` 和邮箱写到新的行对象，`note` 留在原始 JSON 里。把 `amount` 换成 `"120"` 后，JSON 仍能解码，但 `parseRow` 会在数字检查处停止，调用方收到 `shape`。

## 手写解析器保证到哪里？

这个解析器的保证范围要说清楚：

- **格式规则只在运行时生效。** 它检查了月份符合 `YYYY-MM`、`amount` 是有限数值，但返回类型里两者仍是普通的 `string` 和 `number`。业务若还要求金额非负、状态来自配置清单，应把规则加进运行时检查，只改 TypeScript 类型没有用。
- **未声明的字段被丢弃。** 重建时只取已检查的字段，上例的 `note` 不会出现在结果里。
- **它不做授权判断。** 解析成功不能证明 `viewer.id` 是当前用户。
- **它不处理存储故障。** `readStoredReport` 只把缺失项变成 `missing`，不捕获访问存储时的异常：读取 `localStorage` 属性本身就可能因来源或浏览器策略抛出 `SecurityError`，`getItem` 的其他异常也会向上抛。调用方应按自己的降级策略处理，不要把存储故障误报成 JSON 语法错误。浏览器存储怎样选、读出的值怎样按本章的三步校验，见[浏览器能把状态存在哪里，标签页和窗口之间怎样互相通知？](../ui-state/browser-storage-and-cross-context-messaging.md)。

## 实例：用 Zod 一次声明检查和类型

少数固定字段可以手写检查。字段多起来时，手写解析器和类型声明要同步改，例如更新 `amount` 的声明后也得找到解析器里的检查。下面用 Zod 4.6.7 定义一份 schema (结构模式)，运行时用 `safeParse` 检查，编译期用 `z.infer` 推出结果类型。为了比较可选的接口政策，这次明确拒绝 `note` 等额外字段，邮箱也要符合格式要求。因此刚才手写版接受的 `reportText` 会先因 `note` 被拒绝。

```typescript
import * as z from "zod"; // zod@4.6.7

const ReportRowSchema = z.strictObject({
  id: z.string(),
  title: z.string(),
  month: z.string().regex(/^\d{4}-(0[1-9]|1[0-2])$/),
  status: z.enum(["open", "published", "archived"]),
  amount: z.number(), // Zod 4 的 number 只接受有限数值
  ownerEmail: z.email(),
});

const ReportDataSchema = z.strictObject({
  viewer: z.strictObject({
    id: z.string(),
    role: z.enum(["admin", "reader"]),
  }),
  rows: z.array(ReportRowSchema),
});

type ReportDataFromSchema = z.infer<typeof ReportDataSchema>;

function parseReportDataWithZod(text: string): ParseResult<ReportDataFromSchema> {
  let input: unknown;
  try {
    input = JSON.parse(text);
  } catch {
    return { ok: false, reason: "syntax" };
  }

  const parsed = ReportDataSchema.safeParse(input);
  if (!parsed.success) {
    const firstIssue = parsed.error.issues[0];
    console.log(firstIssue?.path, firstIssue?.message);
    return { ok: false, reason: "shape" };
  }
  return { ok: true, value: parsed.data };
}
```

三步仍然一样：`JSON.parse` 负责语法；`safeParse` 在运行时检查字段和值；成功分支的 `parsed.data` 是 Zod 按 schema 构造的结果，类型是推导出的 `ReportDataFromSchema`。

失败时，`ZodError.issues` 是结构化的问题列表，每个问题的 `path` 用字段名和数组下标定位，而不是 JSON 文本的行列号。用前面的输入实际运行：

| 输入（在 r-104 一行上改动） | 第一个问题 | 结果 |
| --- | --- | --- |
| 去掉 `note`，其余不变 | 无 | `ok: true` |
| 去掉 `note`，`amount` 改成 `"120"` | path `["rows", 0, "amount"]`，期望 number、收到 string | `shape` |
| 保留 `note` | path `["rows", 0]`，未声明的键 `"note"` | `shape` |
| 去掉 `note`，`ownerEmail` 改成 `"ada"` | path `["rows", 0, "ownerEmail"]`，邮箱格式无效 | `shape` |

未声明键的问题只指到包含它的对象，具体键名写在消息里。包装函数只打印第一个问题，返回给调用方的只有 `reason: "shape"`。

两种实现接受的输入并不完全相同：

| 情况 | 手写解析器 | `z.strictObject` | `z.object`（默认） |
| --- | --- | --- | --- |
| 有未声明的键 | 重建时丢弃，通过 | 拒绝 | 去掉未知键，通过 |
| `ownerEmail` 不是邮箱格式 | 只要是字符串就通过 | 拒绝（因为用了 `z.email()`） | 同左 |
| 解码后 `amount` 为 `NaN` 或无穷 | 拒绝（`Number.isFinite`） | 拒绝（Zod 4 的 `z.number()` 本身就拒绝） | 同左 |

最后一行描述的是运行时的数值检查。JSON 里直接写 `NaN` 或 `Infinity` 会在文本解析阶段失败；例如合法的数值文本 `1e309` 解析成 `Infinity` 后，才会被归为 `shape`。

拒不拒绝额外键、邮箱校验多严格，应按接口契约决定，而不是按库的默认值决定。

同样的思路也用于服务端：Python 服务可以用 Pydantic 模型检查请求，FastAPI 还能根据路由和模型生成 OpenAPI 契约，但实际响应是否符合契约仍要另外核验，见[OpenAPI 描述与运行时是否一致](../../engineering-foundations/services/api-contracts-errors-and-evolution.md#OpenAPI%20描述与运行时是否一致)。

## as 和 z.infer 为什么都不算验证？

`safeParse` 的成功分支实际检查过输入，拿到的是 `parsed.data`。`z.infer<typeof ReportDataSchema>` 供编译器描述这份结果。若把这个类型直接断言给 `JSON.parse` 的值，两种写法都会跳过真正的检查。

```typescript
const a = JSON.parse(reportText) as ReportData;
const b = JSON.parse(reportText) as z.infer<typeof ReportDataSchema>;
```

只有走过 `safeParse`（或手写检查）的成功分支，值才真正符合类型。

## 数据进入应用后，怎样让新增分支不被漏掉？

通过检查的数据进入应用后，角色仍可能随接口升级而增加。如果 `default` 一律显示“只读用户”，新版 editor 会悄悄显示错标签。业务确实允许未知角色统一显示时，保留明确的默认行为即可。要求每个已知角色都有专门标签时，在 `default` 分支把值赋给 `never` (不可能出现的类型)，让漏处理的已知值在编译时暴露。这叫 exhaustiveness checking (穷尽性检查)：

```typescript
function roleLabel(role: Role): string {
  switch (role) {
    case "admin":
      return "管理员";
    case "reader":
      return "只读用户";
    default: {
      const unhandled: never = role;
      throw new Error(`未处理的角色：${unhandled}`);
    }
  }
}

if (manualResult.ok) {
  console.log(roleLabel(manualResult.value.viewer.role)); // 只读用户
}
```

前两个分支处理完后，`role` 在 `default` 里被缩窄成 `never`，赋值合法。以后若把 `"editor"` 加进 `Role` 却忘了补分支，`role` 在这里就是 `"editor"`，赋给 `never` 会编译报错。这里的标签只用于显示，不是授权判断。

这道检查和运行时解析器守的是不同边界。只扩充 `Role` 和显示分支并不够：外部数据真的会出现 `editor` 时，还必须同步修改解析器（手写版的角色判断、Zod 版的 `z.enum`），否则 `editor` 会在第 2 步被拒绝。

## 已验证的数据交给界面之后

拿到已验证的 `ReportData` 后，界面可以为列表选一组预览字段、为编辑动作定义补丁类型。紧接着的支线看[怎样从 `ReportRow` 推出这些类型](./typescript-generics-and-utility-types.md)，再用同样的泛型关系给[报表方法加装饰器](./typescript-decorators.md)。回到主线，数据和用户动作交给组件后，接下来是[React 怎样把一次操作变成界面更新](../ui-state/react-update-model.md)。

> [!info]- 来源
> - **类型擦除**（“编译后，类型还剩下什么”）：TypeScript Handbook [Erased Types](https://www.typescriptlang.org/docs/handbook/2/basic-types.html#erased-types)；`as` 断言与类型兼容：[Type Assertions](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html#type-assertions)、[A Note on Soundness](https://www.typescriptlang.org/docs/handbook/type-compatibility.html#a-note-on-soundness)。
> - **unknown、缩窄与类型谓词**（“unknown 和类型谓词怎样配合检查”）：TypeScript Handbook [Narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html)。
> - **解析输入与数值范围**（手写解析器、Zod 对照表）：[Fetch Standard `json()`](https://fetch.spec.whatwg.org/#dom-body-json)、[ECMAScript 2026 `JSON.parse`](https://tc39.es/ecma262/2026/multipage/structured-data.html#sec-json.parse)、[RFC 8259 §6 Numbers](https://www.rfc-editor.org/rfc/rfc8259#section-6)（数值语法与 `1E400` 这类超范围数值）。
> - **穷尽性检查**（“数据进入应用后，怎样让新增分支不被漏掉”）：TypeScript Handbook [Exhaustiveness checking](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#exhaustiveness-checking)。
> - **存储访问异常**（“手写解析器保证到哪里”）：HTML Standard [localStorage](https://html.spec.whatwg.org/multipage/webstorage.html#dom-localstorage)（属性访问可能抛 `SecurityError`）。核对日期 2026-11-12。
> - **Zod 4.6.7**（实例节、接受面对照）：[v4.6.7 发布记录](https://github.com/colinhacks/zod/releases/tag/v4.6.7)、[4.6.7 文档与源码](https://github.com/colinhacks/zod/tree/v4.6.7/packages/docs/content)、[对象 schema 与 strict keys](https://zod.dev/api?id=objects)、[`safeParse` 与 `z.infer`](https://zod.dev/basics)、[issue 路径](https://zod.dev/packages/core#issues)、[Zod 4 的格式 API 与 number 变化](https://zod.dev/v4)。原稿在隔离目录安装此版本、TypeScript 编译后于 Node v26.13.0 运行核对（2026-11-12）；本章改用 r-104 数据后，以 zod 4.6.7、TypeScript 5.7.2（`strict`、`noUncheckedIndexedAccess`）、Node v26.13.1 重新运行，对照表四行均为实测输出。
