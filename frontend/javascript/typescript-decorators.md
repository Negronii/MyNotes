# TypeScript 的两种装饰器模式有什么不同？

只给一个报表方法加日志，可以直接在方法开头写，或用[普通函数包装](wrapping-functions.md)保留参数与返回值。多个类的方法都要记日志时，前一种写法会到处重复，后一种还要逐个把包装后的函数接回方法。decorator (装饰器)把接线放到类定义里：在成员上写 `@名称`，类定义时调用装饰器，由返回值决定是否替换原方法。调用方的用法不变，开发时要核对编译器采用哪种装饰器模式、产物能否在目标环境加载。本章只比较两种模式的方法装饰器。

两种模式都给报表服务的 `loadRows("42")` 加一条调用日志。为了只比较装饰器，这个方法从接收者读取区域前缀 `Sales`，用合成的 `r-104` 结果代替网络读取，再返回 `Promise<string[]>`。上一章的泛型和显式 `this` 参数用来保住这个调用约定。

## 两种模式由什么区分？

| 模式 | 何时生效 | 方法装饰器收到什么 | 能力边界 |
| --- | --- | --- | --- |
| 新版（TypeScript 5.0 起的默认） | 有效配置**没有**启用 `experimentalDecorators` | 原方法函数和一个上下文对象；可以返回替代方法 | 不能装饰参数，不能用 `emitDecoratorMetadata`；各类成员的调用约定不同，例如字段装饰器的第一个参数是 `undefined` |
| 旧版（legacy） | 有效配置设置 `experimentalDecorators: true` | 原型（静态方法则是构造函数）、属性键和属性描述符 | 可以用参数装饰器；框架要读 TypeScript 生成的设计期类型元数据时，按框架要求启用 `emitDecoratorMetadata` 并加载 `reflect-metadata` |

表里辨认两种模式的线索是类定义时提供给装饰器的参数。TypeScript 的新版按 TC39 提案的调用约定实现，这份提案在 2026-11-17 核对时为 Stage 2.7。编译器选择了新版模式以后，仍需检查输出的 JavaScript 能否被目标运行时解析。

## 新版方法装饰器怎样保留原方法的签名？

先在新版模式下接入日志。类定义时，装饰器拿到原函数和方法名，返回包装函数。之后每次调用方法，才由包装函数记录日志，并把这次调用的接收者、实参和返回值接回原方法。

```typescript
function loggedMethod<This, Args extends unknown[], Return>(
  original: (this: This, ...args: Args) => Return,
  context: ClassMethodDecoratorContext<
    This,
    (this: This, ...args: Args) => Return
  >
) {
  const name = String(context.name);

  return function (this: This, ...args: Args): Return {
    console.log("报表方法调用：", name);
    return Reflect.apply(original, this, args);
  };
}

class ReportService {
  prefix = "Sales";

  @loggedMethod
  async loadRows(reportId: string): Promise<string[]> {
    return [`${this.prefix}: 报表 ${reportId}：r-104`];
  }
}

const service = new ReportService();
void service.loadRows("42").then(rows => console.log(rows));
// 先输出“报表方法调用： loadRows”
// Promise 履行后输出 ["Sales: 报表 42：r-104"]
```

按时间顺序看发生了什么：

1. **执行 `class ReportService` 定义时**，`@loggedMethod` 被调用，收到当前的 `loadRows` 函数和方法上下文。它返回的包装函数被安装为 `ReportService.prototype.loadRows`。
2. **`new ReportService()` 时**什么都不打印，装饰器已经在第 1 步跑完了。
3. **调用 `service.loadRows("42")` 时**进入包装函数：先记日志，再用同一个 `this` 和参数调用原方法，把原方法的返回值（这里是 Promise）原样交回。

对这次装饰，`This` 是 `ReportService`，`Args` 是 `[reportId: string]`，`Return` 是 `Promise<string[]>`。包装函数用同一组类型，所以既能以实例为 `this` 读出 `Sales`，也能把原方法返回的 Promise 交给调用方。

## 旧版方法装饰器为什么不能沿用同一签名？

开启 `experimentalDecorators` 后，仍用相同的 `loadRows` 输入与返回契约。装饰器拿到的是原型 `target`、键 `loadRows` 和它的属性描述符。原方法在 `descriptor.value`，把包装后的函数写回这一格即可。以下代码用旧版配置单独编译。

```typescript
function legacyLog(
  target: object,
  key: string | symbol,
  descriptor: PropertyDescriptor
) {
  const original = descriptor.value;
  descriptor.value = function (this: unknown, ...args: unknown[]) {
    console.log("旧版报表方法调用：", key);
    return Reflect.apply(original, this, args);
  };
}

class LegacyReportService {
  prefix = "Sales";

  @legacyLog
  async loadRows(reportId: string): Promise<string[]> {
    return [`${this.prefix}: 报表 ${reportId}：r-104`];
  }
}

void new LegacyReportService().loadRows("42").then(rows => console.log(rows));
// 先输出“旧版报表方法调用： loadRows”
// Promise 履行后输出 ["Sales: 报表 42：r-104"]
```

装饰器原地修改描述符，TypeScript 生成的旧版辅助代码会用它重新定义原型上的方法。调用时仍然先记一条日志，再调用原方法，得到和新版示例相同的结果。

两种签名的参数个数和含义完全不同：把 `loggedMethod` 放进旧版项目，它会把原型当成原方法；反过来，`legacyLog` 在新版项目里收不到描述符。许多已有框架依赖旧版约定，还可能用到参数装饰器或 `emitDecoratorMetadata`，迁移前要先确认框架支持哪种模式。

## 怎样判断项目用的是哪种模式？

看**实际编译这个文件的项目配置**，而不是随手打开的某个 `tsconfig.json`：

- 用 `tsc` 时，运行 `tsc -p path/to/tsconfig.json --showConfig`，查看合并 `extends` 之后的有效值。TypeScript 5.0 起，有效配置里 `experimentalDecorators: true` 表示旧版，否则是新版。
- 多配置仓库要选实际参与构建的那份配置。
- 如果另一个构建器（而不是 `tsc`）负责转换装饰器，还要检查它的配置。

最终要以构建产物为准。源码里的 `@` 不一定原样出现在输出的 JavaScript 里：编译器可能把它改写成运行时辅助代码，也可能保留语法。保留时，目标运行时必须支持装饰器语法及其语义。

> [!example] 实测：TypeScript 5.7.2 的输出与 Node.js v26.13.1
> 用 TypeScript 5.7.2 按新版模式编译上面的 `ReportService`：
> - `target: ES2022` 的输出没有 `@`，改写成 `__esDecorate` 等辅助代码，在 Node.js v26.13.1 上按正文顺序输出。
> - `target: ESNext` 的输出原样保留 `@loggedMethod`，Node.js v26.13.1 加载时报 `SyntaxError: Invalid or unexpected token`。
>
> 同一份源码能否运行，取决于输出目标和运行时，而不是源码本身。

> [!info] 版本说明
> 示例以 TypeScript 5.7.2 分别在无 `experimentalDecorators` 的新版模式和 `experimentalDecorators: true` 的旧版模式下严格编译。截至 2026-11-17，npm 上 TypeScript 的最新版本是 7.0.2（Go 原生实现的编译器）；本章示例未在 7.x 上运行，升级时应重新核对装饰器配置和输出产物。

## 装饰器之外还要核对什么

日志由包装后的方法在运行时写出，`This`、`Args` 和 `Return` 只在编译时维护签名。真实的 `loadRows` 仍要交付经过[运行时检查的报表数据](./typescript-guarantees-and-runtime-validation.md)。若同一产物还要给不同环境加载，沿用前面的[语法与运行时支持检查](./feature-availability.md)。至此可以把数据交回界面，接着看[一次用户操作怎样变成 React 更新](../ui-state/react-update-model.md)。

> [!info]- 来源
> - **两种模式的差异、默认与配置**（“两种模式由什么区分”“新版方法装饰器”“旧版方法装饰器”）：[TypeScript 5.0 发布说明：Decorators](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-0.html#decorators)（新版装饰器、与 `experimentalDecorators` 的差异、不支持参数装饰器与 `emitDecoratorMetadata`）；TSConfig [`experimentalDecorators`](https://www.typescriptlang.org/tsconfig/experimentalDecorators.html)、[`emitDecoratorMetadata`](https://www.typescriptlang.org/tsconfig/emitDecoratorMetadata.html)。
> - **提案阶段**（“两种模式由什么区分”）：[TC39 装饰器提案](https://github.com/tc39/proposal-decorators)、[TC39 提案阶段列表](https://github.com/tc39/proposals)，按 2026-11-17 核对为 Stage 2.7。
> - **编译与运行核对**（“怎样判断项目用的是哪种模式”的实测 callout）：原稿以 TypeScript 5.7.2 严格编译两种模式，`target: ES2022` 产物在 Node v26.13.0 运行；本章改用 `loadRows` 示例后以 TypeScript 5.7.2、Node v26.13.1 重新运行，并实测 `target: ESNext` 保留 `@` 且在该 Node 版本上报语法错误。TypeScript 最新版本 7.0.2 按 2026-11-17 的 npm 记录。
