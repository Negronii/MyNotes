# 构建器怎样把源码变成可部署的文件？

直接把 `index.html` 和 JavaScript 模块放到服务器上，浏览器就能沿 URL 加载它们。报表页的入口却引用了 TypeScript 源码，源码里还可能用包名导入依赖。浏览器无法执行其中的类型语法，也不会去 `node_modules` 里找包。构建器接过这一步，从页面入口找出依赖，把源码转换、分组，最后写出一套能在目标地址加载的文件。

下文用 ECMAScript Modules (ESM，ECMAScript 模块)的两种导入来追踪依赖。静态 `import` 声明模块需要别的模块，动态 `import()` 在代码执行到那一处时才发起加载，并返回 Promise。语法和宿主的分工见[import 写下后，谁负责找到、链接和执行文件？](../javascript/modules-and-host-boundaries.md)。

## 报表页的源码要经过哪五个阶段？

沿用主线一的报表页。目标是在 `/reports/` 打开能显示列表的页面，并在用户需要时打开编辑抽屉。下面在 Node.js 26.13.0 下，用 Vite 8.3.5、Webpack 5.109.0 分别构建并实测同一份合成源码。Vite 的那份构建记为 v41，发布章会用上它。

- `index.html` 用 `<script type="module" src="./src/main.ts">` 引入入口脚本。
- `main.ts` 从 `rows.ts` 导入 `formatRow`，并静态导入 `report.css`。
- `report.css` 用 `url('./report.svg')` 引用一个图标；本例关闭小资源内联，图标会输出为独立文件。
- 用户点“编辑”打开编辑抽屉时，点击处理器才调用 `import("./editor.ts")`。

图中每条箭头都表示构建器要追踪的依赖。通往 `editor.ts` 的虚线标出运行时按需执行的导入，构建时也会沿这条边找到源文件。

![合成报表项目的模块依赖关系](resources/build-tools-module-dependencies.svg)

列表要调用 `formatRow`，所以输出的 JavaScript 需要保留它的实现。`rows.ts` 里的 `Column` 只用于类型标注，转换时擦除。`report.svg` 则要等构建器处理 `report.css` 时，才能从 `url()` 中发现。

构建器从入口出发扩展这张图，再把图变成文件：

1. **确定入口。** `package.json` 里的脚本启动构建工具，工具从 `index.html` 开始读取源码。Vite 默认用项目根目录的 HTML，本例给 Webpack 显式设置 `entry: "./index.html"`。
2. **递归发现依赖。** resolver (模块解析器)先按导入方和导入语句定位文件，例如从 `main.ts` 所在目录找 `./rows.ts`。工具读取并转换定位到的文件，再从转换结果找导入和资源引用，把新发现的文件加入待处理队列。于是扫到 `report.css` 时，队列里又多了 `report.svg`。
3. **优化并分块。** 依赖找齐后，tree shaking (摇树优化)尝试移除无用代码。code splitting (代码分割)把要一起交付的模块分成 chunk (代码分块)，本例把列表用的代码放在初始 chunk，把编辑器留在异步 chunk。实际分组还受 Webpack `optimization.splitChunks` 等规则影响。
4. **生成文件并改写引用。** 构建器给每个产物定下文件名，把源文件引用改成产物之间的引用。也可以额外写一份 manifest (构建清单)，供集成工具查询某个源码入口对应哪些生成文件。哈希文件名怎样支撑缓存见[发布新版本时，怎样让缓存和还开着的旧页面都不出错？](hashed-release-and-caching.md)。
5. **部署并运行。** 把产物放到页面实际请求的 public path (公开路径)下。浏览器按 HTML 请求初始 JS 和 CSS，再沿它们的引用取得图标和编辑器。

构建时发现的关系和浏览器运行时的请求是两件事：

| 源码或入口 | 构建时发现的关系 | 浏览器何时请求生成文件 |
|---|---|---|
| `index.html` | Vite 默认入口；Webpack 显式指定 | 取得页面 HTML 时 |
| `src/main.ts` | HTML 的 module script 引入 | 页面启动时加载生成的初始 JS |
| `src/rows.ts`、`src/report.css` | `main.ts` 静态导入 | 跟随初始 JS 与 CSS 加载 |
| `src/report.svg` | CSS 解析发现的 `url()` | 本例从 CSS 取得图标的 URL 后请求 |
| `src/editor.ts` | 点击处理器里的动态 `import()` | 本例第一次打开编辑抽屉时 |

## 动态 import() 为什么在构建期就是一条异步边？

静态导入编辑器，浏览器在启动阶段就会取得它。这适合大多数用户马上要编辑的页面，但只查看报表的用户也要下载编辑器及其依赖。按需导入保留同一份编辑器实现，把下载和执行移到首次打开时。代价是那次点击要等文件，加载失败也要由页面处理。

`import("./editor.ts")` 写在点击处理器里，但构建器读源码时就看见了这个语法。它会提前找到并转换 `editor.ts`，把它放进单独的异步 chunk，再把这处调用改写成对生成文件的请求。点击处理器只决定运行时何时调用它。

没有预加载或可用副本时，第一次调用才会发出网络请求。模块加载成功后，同一页面再次调用会复用它。两种工具都在构建时确定目标，运行时拿到这个 URL 的方式各有不同。

- Vite 产物保留 ESM 的 `import()`，把参数改成编辑器生成文件的路径，相对入口脚本自己的 URL 解析。
- Webpack 产物在调用处保留 chunk ID (分块编号)。运行时按编号找到文件名，再用 `output.publicPath` 拼出 URL。

入口脚本在整个标签页会话里都使用构建时确定的目标。旧页面还能否打开编辑抽屉，取决于这个旧 URL 到那时是否仍能加载。

## tree shaking 能删掉什么，barrel 和 sideEffects 怎样影响它？

列表只调用 `rows.ts` 的 `formatRow`。如果把这份文件原样转译成一个模块供浏览器加载，同一文件里的 `unusedChart` 也会一起下载。生产构建可以沿依赖图找出哪些导出真的有人用，让浏览器少下载无用代码。

tree shaking 是 bundler (打包器)删除未使用导出或整个模块的优化，不是 ESM 在运行时提供的保证。静态 `import`、`export` 让工具能分析依赖关系和被引用的名字；但一个模块即使导出没人用，执行它也可能有 side effect (副作用)，例如注册事件监听器、修改全局对象、注入 CSS。工具必须证明删掉它不会改变行为，才能删。

本例在 `rows.ts` 里另放了一个从未被导入的导出 `unusedChart`，里面特意留下一段好搜索的字符串。构建完成后可以检查这段标记有没有进入产物，本例的生产输出中找不到它。

Webpack 文档把这件事拆成两种优化：

- **按导出删（`usedExports`）。** 标记哪些导出没被使用，再由代码压缩器删除对应语句。压缩器要逐条语句判断有没有副作用，这很难做准；而且按规范，模块里的副作用必须求值，所以这一层跳不过整个模块及其依赖。
- **按模块跳过（`sideEffects`）。** 包在 `package.json` 里声明哪些文件没有副作用。当一个无副作用的模块没有导出被用到时，可以跳过整个模块，连带跳过只经它引入的依赖。

barrel (聚合导出模块)是只用 `export ... from` 转发其他模块接口的文件，用来把一个目录要公开的名字集中到一个入口：

~~~javascript
// reports/index.mjs（barrel）
export { ReportTable } from "./ReportTable.mjs";
export { ReportToolbar } from "./ReportToolbar.mjs";

// reports/ReportTable.mjs
export class ReportTable {}

// reports/ReportToolbar.mjs
export class ReportToolbar {}

// ReportsPage.mjs 只使用表格
import { ReportTable } from "./reports/index.mjs";
console.log(ReportTable.name);
~~~

barrel 只转发名字，不改变模块的加载方式。静态重导出让 barrel 依赖它转发的所有模块：页面只用 `ReportTable` 时，`ReportToolbar.mjs` 仍在待分析的图里。它能不能被删，取决于打包器能否确认那个模块没有副作用；包里有正确的 `sideEffects` 声明时，未被使用的转发目标可以整体跳过，否则它可能留在产物里。所以 barrel 本身不保证减包。另外三点要注意：

- 导出列表要有意挑选，避免把内部模块意外公开。
- 目录内的模块若又经 barrel 互相导入，依赖图可能成环；同目录实现通常直接导入具体文件。
- 多个 `export *` 导出同名、但指向不同绑定时，这个名字有歧义；指向同一绑定则没有歧义。显式重导出或改名能让接口意图更清楚。

`sideEffects` 的声明参与判断哪些文件可以跳过，写错会删掉必要行为。本例的 `import "./report.css"` 本来就是为了让样式生效，没有使用任何导出。若项目声明 `"sideEffects": false`，生产构建可能删掉样式，或跳过执行时注册快捷键的模块。Webpack 指南给出的写法是列出有副作用的文件，其中不含 `/` 的 `*.css` 按 `**/*.css` 匹配。

~~~json
{
  "name": "reports-app",
  "sideEffects": ["./src/register-shortcuts.js", "*.css"]
}
~~~

这里的 `register-shortcuts.js` 是为说明而假设的文件。这些分析规则来自 Webpack，其他打包器按各自的规则分析导出和副作用。打包输出可能是 ESM、浏览器经典脚本或 CommonJS (CJS)，最终由对应宿主加载。

## 哪些输入决定一次构建能否复现？

若同一份源码在本地能打开，持续集成 (CI) 生成的页面却在 `/reports/` 找不到脚本，光核对源码提交还不够。先核对两边用了同一版 Node.js、包管理器和构建器，也按同一份锁文件解析了依赖，再核对构建配置和环境输入。例如只改报表的公开路径，就能让产物写出不同的资源 URL。`packageManager` 记录包管理器及版本，Node.js 仍需由版本文件、CI 镜像或运行环境固定。锁文件管依赖解析，构建器读取的操作系统、环境变量和系统工具还要分别考虑。

Node.js 25 起，发行包不再附带 Corepack。如果项目靠 Corepack 按 `packageManager` 字段代理 `pnpm`、`yarn` 等命令，需要按当前 Corepack 文档单独安装它，或按所选包管理器的官方方式固定版本。例如 `build` 脚本写成 `vite build`，本地和 CI 都用同一版本的 pnpm 执行 `pnpm build`。相同的工具和锁文件减少依赖解析差异，但仍要检查实际生成的路径和部署结果。

## 生成文件的 URL 怎样解析，为什么 HTML 不能随便挪位置？

产物出现在磁盘上之后，还要确认浏览器沿引用能走到它。HTML 的相对 `src`、`href` 默认从文档 URL 解析，设了 `<base href>` 就用指定的基准。CSS 的相对 `url()` 从样式表 URL 解析，ESM 的相对 `import()` 从模块脚本 URL 解析。本例以 `/reports/` 开头的路径从当前站点根目录解析。还有些 URL 要等脚本运行才拼出来，例如 Webpack 用 `output.publicPath` 加文件名。先看用的是哪种引用，再查服务器是否在算出的地址提供文件。

> [!example] Webpack 5.109 fixture：HTML 位置决定请求落点
> 同一份源码换用 Webpack 的这组输出配置，HTML 也进了 `assets/`，从 `/reports/assets/index-5248e5cf.html` 打开。以脚本引用 `../assets/__html_68cecd12_0-7cc84df8.js` 为例，浏览器从 `/reports/assets/` 出发，遇到 `..` 回到 `/reports/`，接上 `assets/…`，最后请求 `/reports/assets/__html_68cecd12_0-7cc84df8.js`。样式 `../assets/__html_68cecd12_0-efdbfebc.css` 同样落在 `/reports/assets/` 下，随后引用 `/reports/assets/report-b1d5801f.svg`。
>
> 把同一份 HTML 原样放到 `/reports/index.html`，所在目录变成 `/reports/`，`..` 回到 `/`，两个引用解析成 `/assets/…`，本例请求返回 404。
>
> 编辑器 chunk 走另一条路：运行时使用 `output.publicPath: "/reports/"`，点击后才请求 `/reports/assets/354-b92eb80e.js`。构建统计（stats）还列出一个 `assets/main-fa829d06.js`，但生成的 HTML 没有引用它，浏览器也没有请求它。检查页面加载时，要沿 HTML、CSS 和脚本里的实际引用追踪，不要把构建输出的每个文件都当成一定会被请求。

后文换回 Vite 的 v41 产物，观察同一份源码怎样用 `base: "/reports/"` 给 HTML 中的静态资源引用加上公开路径。

## Webpack 的 loader 怎样逐个转换模块？

定位了一个文件后，Webpack 还要拿到能继续分析的内容。例如 CSS 处理器能识别 `url()`，用 Sass 写的样式要先编译成 CSS。Webpack 的 loader (加载器)就在此时接收单个文件并返回转换结果。最小的转换可以是替换报表标题占位符。下面的函数按字符串替换，若要识别并改写 JavaScript 的语法结构，就要用 abstract syntax tree (AST，抽象语法树)。

~~~javascript
export default function replaceReportTitle(source) {
  return source.replaceAll("__REPORT_TITLE__", "Monthly Reports");
}
~~~

需要连做几种转换时，normal (常规)阶段从右向左串联 `use`，每步的输出交给左边的 loader。所以下面的规则先由 `sass-loader` 把 Sass 编成 CSS，再交给 `postcss-loader`。

~~~javascript
module: {
  rules: [
    {
      test: /\.s[ac]ss$/i,
      type: "css/auto",
      use: ["postcss-loader", "sass-loader"]
    }
  ]
}
~~~

`type: "css/auto"` 再把编译出的 CSS 交给 Webpack 的原生处理器，继续找 `@import`、`url()` 等引用。普通 CSS 可直接交给原生处理器，Sass、Less、Stylus 和 PostCSS 的转换仍交给各自的 loader。图片、字体、媒体与文本可以交给 Asset Modules (资源模块)，取代旧的 `file-loader`、`url-loader` 和 `raw-loader`。例如图标能发成独立文件，也能按配置嵌成 data URL (数据 URL)。

> [!info]- Webpack loader 的 pitch 阶段
> Webpack 还允许 loader 在常规转换之前提供 `pitch` 钩子。以 `use: [a, b, c]` 为例，先从左往右调用 `a.pitch → b.pitch → c.pitch`，再反向执行 `c → b → a`。如果 `b.pitch` 已经给出返回值，就从那里掉头，把结果直接交给 `a`，不再执行 `c.pitch` 或 `b`、`c` 的常规转换。

让 TypeScript 源码变成能运行的 JavaScript，与检查类型是否正确，是两步工作。Webpack 的原生处理擦除类型，`ts-loader` 在 `transpileOnly: true` 下做转译，Vite 用 Oxc 转译；这三种做法都需要另设 `tsc --noEmit` 之类的类型检查。`ts-loader@9.6.2` 默认会在处理时检查类型。

> [!info]- 实例：Webpack 5.109 原生 CSS、HTML 与 TypeScript 的 `auto`
> 旧配置通常用 `css-loader` 解析 `@import`、`url()`，用 `HtmlWebpackPlugin` 把构建产物的引用写进 HTML。只用这些基础能力时，可以交给 Webpack 的原生处理，少维护几项依赖。若用了 Sass 或模板插件的专用钩子，迁移时仍要保留相应的处理步骤。
>
> Webpack 5.109.0 中，原生 CSS 和原生 HTML 的开关默认都是 `auto`。`auto` 不是逐个文件在原生处理和旧 loader 之间自由切换：配置里只要有接管这类文件的旧规则，原生处理可能在整个编译中关闭。迁移时要同时构建一个应由原生能力处理的文件和一个应走旧规则的文件，确认两者的实际行为。没有冲突配置时，原生 CSS 能处理常见 CSS、`@import`、`url()` 和 CSS Modules；原生 HTML 能按入口和模块图生成页面引用，依赖模板功能的旧页面要逐项迁移。
>
> 原生 TypeScript 类型擦除在 5.107.0 加入，5.109.0 默认 `experiments.typescript: "auto"`。它只删除类型标注，不处理 TSX、enum 这类需要额外代码转换的语法。它依赖 Node 的 `module.stripTypeScriptTypes` API：22 系列从 22.13.0 起提供，23 系列从 23.2.0 起提供；Node 22.6.0 加入的只是命令行选项 `--experimental-strip-types`，没有这个 API。`auto` 会检测这个 API 是否存在，以及配置里是否已有处理 TypeScript 的 loader 规则。

> [!info]- Webpack 5.109 `auto` 的判定细节
> CSS 和 HTML 的 `auto` 在配置层先用 `/file.css`、`/file.module.css`、`/file.html` 等合成路径探测。`test`、`resource` 或 `include` 任一条件都可能计入；`exclude` 不参与这项宽松探测。正则中明确引用扩展名的模式也会计入：例如 `/source\.css$/` 即使不匹配 `/file.css`，仍可关闭这一编译的原生 CSS。只有显式 `type` 或未设 `enforce` 的普通 `loader`/`use` 才算接管；`pre`、`post` loader 不触发关闭。若 `auto` 保持启用，真实模块只有在默认原生类型仍被选中、已应用 loader、且没有 `matchResource` 显式重定类型时，才沿旧路径退让给 loader 产物。
>
> 使用默认 `resolve.extensions` 时，显式 `experiments.html: true` 会把 `.html` 排在 JavaScript 扩展名前，目录入口可优先解析为 `index.html`；`auto` 则把 `.html` 放在 JavaScript 后。自定义扩展名顺序时按实际配置判断。

## plugin 怎样处理整次构建，DefinePlugin 为什么不能放密钥？

想核对构建最终生成了哪些文件，要等所有模块处理完再汇总。plugin (插件)可以订阅编译器在指定时点触发的 hook (钩子)，拿到整次构建的结果。下面的插件在 `done` 钩子中把统计写到命令的当前目录，这份 JSON 供排查使用，未进入 Webpack 管理的产物。若要新增一个随 `dist/` 部署的 asset (产物)，才在 `compilation.hooks.processAssets` 中选合适的阶段。

~~~javascript
import { writeFileSync } from "node:fs";

class BuildStatsPlugin {
  apply(compiler) {
    compiler.hooks.done.tap("BuildStatsPlugin", stats => {
      const json = stats.toJson({ assets: true, modules: false });
      writeFileSync("build-stats.json", JSON.stringify(json, null, 2));
    });
  }
}
~~~

`DefinePlugin` 在构建时把代码里的指定名字替换成配置中的表达式。替换结果写进客户端 bundle (打包文件)，拿到脚本的人就能读到。密钥应留在服务端。若把某个环境的 API 地址编进产物，那份文件就带着该环境的配置。需要把同一产物原样晋级时，可以把公开配置改为运行时读取。见[配置与密钥随版本记录](../../engineering-foundations/practice/build-once-promote-by-digest.md#配置与密钥随版本记录)。

> [!info]- 实例：Webpack 5.109 的 processAssets、emit 与旧插件迁移
> `processAssets` 的 stage 决定生成或读取资源的时点。`ADDITIONAL` 位于代码压缩、source map 和传输压缩之前，适合新增自有文件。到 `SUMMARIZE` 才新增文件时，`OPTIMIZE_SIZE` 已经过去，Webpack 不会重跑整个阶段；但订阅了 `additionalAssets` 的处理器仍可单独处理后续新增资源。5.109 的默认 JavaScript minimizer 就使用这种订阅，所以不能只凭新增阶段断言文件不会被压缩，还要看处理器的匹配条件。
>
> 全部 `processAssets` 阶段完成并封存资源后，Webpack 才调用 `emit`，随后写入配置的 output filesystem。后注册的 emit tap 能看到较早 tap 的改动，但它新增的文件已错过先前的 stage；`afterEmit` 已在输出之后，修改不会回写刚才的文件。5.109 默认 `backCompat: true`，此时写封存的 `Compilation.assets` 会警告；关闭兼容模式后该对象被冻结。
>
> `HtmlWebpackPlugin` 当前 README 标记为弃用；原生 HTML 可覆盖常见页面产物，模板插件的定制行为要逐项核对。CSS、HTML 的内置压缩从 5.110.0 开始。`CompressionWebpackPlugin` 已弃用，压缩 generator 迁入 `minimizer-webpack-plugin`，迁移选项从 `minimizer-webpack-plugin@5.11.0` 起提供；生成 `.gz`、`.br` 文件不代表服务器已按内容协商返回相应的 `Content-Encoding`。5.109 默认 JavaScript 压缩仍用 Terser，`terser-webpack-plugin` 从自身 5.6.0 起更名为 `minimizer-webpack-plugin`。覆盖 `optimization.minimizer` 时，要保留默认项就写上 `"..."`。更多历史选项见[归档的 Webpack 插件对照表](../../archive/front-end/Deprecated_Interview_Notes/webpack-plugin-history.md)。

## Vite 的开发服务器为什么不能代替生产构建检查？

若开发服务器启动时先打包整张依赖图，打开报表也得等未访问的路由编译完成。按需开发服务器先让浏览器打开页面，有模块被请求了才转换它。这个过程能验证当前页面的代码，也绕过了生产构建里最要紧的检查：HTML 中的生成引用能否在部署路径下命中相应文件。

Vite 8.3.5 的开发服务器默认用原生 ESM 提供按需转换的应用模块，由 Rolldown 预打包第三方依赖，避免单个依赖拆成许多小请求。应用的模块图很大时，逐个请求模块也有成本，已有的增量打包可能足够快。

开发时，改一点样式就整页刷新会丢掉报表里的临时输入。HMR (Hot Module Replacement，热模块替换)让浏览器取回变更的模块，由接收更新的模块或框架处理替换。更新无法被接收时，Vite 会退回到整页刷新。

Vite 7 默认用 esbuild 预打包依赖，生产构建用 Rollup，两边的转换和解析可能有差异。Vite 8 统一用 Rolldown，但 `vite build` 仍预先生成静态 HTML、JS、CSS 和资源文件。分块、浏览器目标和公开路径要检查实际产物。下面的报表实测核对文件和请求关系，没有比较构建耗时。

本例把页面挂在 `/reports/`，并打开 manifest、关闭小 SVG 内联：

~~~javascript
import { defineConfig } from "vite";

export default defineConfig({
  base: "/reports/",
  build: { manifest: true, assetsInlineLimit: 0 }
});
~~~

`base` 让生成的 HTML 和 CSS 中的静态资源引用指向 `/reports/`。先看浏览器从 HTML 取得初始脚本和样式的地址，再看 CSS 给出的 SVG 地址。

~~~html
<script type="module" src="/reports/assets/index-gRN8M4PG.js"></script>
<link rel="stylesheet" href="/reports/assets/index-QsJV6IX7.css">
~~~

~~~css
background: url(/reports/assets/report-D2wE4vR2.svg);
~~~

入口脚本里的动态导入改写成 `await import("./editor-x2UHusWa.js")`。脚本自身从 `/reports/assets/` 加载，所以点击时要取的是 `/reports/assets/editor-x2UHusWa.js`。用无界面 Chromium 验证时，首次打开页面没有请求编辑器，点击后该 URL 返回 200。

Vite 默认不生成 manifest。本例打开它来核对映射：`"index.html"` 一项记录了 `dynamicImports: ["src/editor.ts"]`，`"src/editor.ts"` 一项的 `file` 是 `"assets/editor-x2UHusWa.js"`。`file` 值相对输出目录，不带 `/reports/` 前缀。浏览器只按 HTML、CSS 和 JS 里的引用请求文件，不读 manifest；需要它的是服务端渲染或后端集成工具。

另外几点也不能靠“构建成功”证明：

- 恢复默认内联阈值后，本例的小 SVG 会变成 CSS 里的 data URL，不再单独请求。
- `base` 必须与静态站点的挂载路径一致。`vite preview` 只用于本地预览生产构建，不是生产服务器；上线前要在实际部署 URL 下检查 HTML、初始脚本和样式、异步 chunk、图像、缓存头、压缩和路由回退。
- Vite 8.3.5 的 `build.target` 默认面向固定日期（2026-01-01）的 Baseline Widely Available 浏览器范围：Chrome/Edge 111、Firefox 114、Safari 16.4。它只决定语法转换到什么程度，不补运行时 API，`tsconfig.json` 的 `target` 也不能代替它。支持更早的浏览器要另配 polyfill (兼容补丁)并在目标环境验证，见[用一个新 API 之前，怎样确认运行时真的支持？](../javascript/feature-availability.md)。

## source map 怎样把报错映回源码，又会暴露什么？

假设 v41 的线上报错只给出压缩后入口脚本的一处行列号。按这个位置只能找到生成代码，要定位 `main.ts` 的对应语句，需要拿同一份构建的 source map (源映射)查表。调试器会用生成位置查到源文件及其位置，若映射还附带 `sourcesContent`，它也能显示源码文本。选配置时分别看三件事：需要行级还是列级定位，要不要穿过 loader 的转换映射回最初的源码，映射和所附源码应该放在哪里。

| Webpack `devtool` 例子 | 主要含义 | 适用边界 |
|---|---|---|
| `eval-source-map` | 逐模块用 `eval` 关联完整映射 | 开发定位精度高；官方把初次构建速度列为 slowest |
| `cheap-source-map` | 行级映射，忽略 loader 提供的映射 | 不支持列级断点；可能停在转换后的行 |
| `cheap-module-source-map` | 使用 loader 映射后简化到行级 | 能映回更早的源码，但没有列位置 |
| `source-map` | 外置完整映射，bundle 写引用 | 可恢复行列；要检查 `.map` 是否可公开请求 |
| `hidden-source-map` | 外置映射，bundle 不写 `sourceMappingURL` | 可把 `.map` 单独上传到私有错误工具；隐藏引用不等于访问控制 |
| `nosources-source-map` | 不内嵌 `sourcesContent` | 仍可能泄露文件名和映射关系 |

`cheap-` 只保留行级位置。`module-` 只在 cheap 组合里表示使用 loader 映射；完整的 `source-map` 本身就会使用可用的 loader 映射。Webpack 5.105 起 `devtool` 也可以写成数组，每项用 `type` 指定作用对象：`"javascript"`、`"css"` 或 `"all"`；`all` 只指 JavaScript 与 CSS，不含图像、字体等资源。当前完整语法还有 `-debugids`，5.112.0 加入 `-scopes`；组合顺序与可用性按锁定版本核对。旧预设的详细映射见[Webpack source map 预设对照](../../archive/front-end/Deprecated_Interview_Notes/webpack-source-map-presets.md)。

source map 不是权限边界。`.map` URL 只要仍由服务器公开提供，去掉 bundle 里的引用也挡不住知道路径的人；`nosources` 只去掉源码文本，目录和文件名仍可能暴露。发布时要分别检查输出文件、服务器静态资源规则和错误收集工具的访问权限。

## 这套文件上线后，旧页面还会请求什么？

把 v41 产物交给发布流程时，入口 HTML、初始 JS 和 CSS、图标和编辑器 chunk 已经按 URL 连在一起。还开着的 v41 标签页一直持有 `index-gRN8M4PG.js` 指定的编辑器路径。下一章只改编辑器的一行字来构建 v42，再看切换入口之后，这个旧标签页怎样仍然取得 `editor-x2UHusWa.js`。见[发布新版本时，怎样让缓存和还开着的旧页面都不出错？](hashed-release-and-caching.md)。

> [!info]- 来源
> - **五个阶段、依赖发现与异步边（Webpack）：** [NormalModule.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/NormalModule.js#L1576-L1650)、[Compilation.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/Compilation.js#L1766-L1810)、[ImportParserPlugin.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/dependencies/ImportParserPlugin.js#L580-L620)：转换后解析依赖、`import()` 形成异步边；[JsonpChunkLoadingRuntimeModule.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/web/JsonpChunkLoadingRuntimeModule.js#L135-L196)：运行时组合 public path 与文件名。均为 Webpack v5.109.0 源码。
> - **tree shaking、`usedExports` 与 `sideEffects`、barrel 跳过子树、`*.css` 模式与 CSS 误删：** [Webpack Guides: Tree Shaking](https://webpack.js.org/guides/tree-shaking)，“Mark the file as side-effect-free”与“Clarifying tree shaking and sideEffects”节，核对于 2026-11-26。barrel 的转发语义与 `export *` 歧义：[ECMAScript 2026 §16 Scripts and Modules](https://tc39.es/ecma262/2026/multipage/ecmascript-language-scripts-and-modules.html)，§16.2.1.7 导出解析。
> - **可复现构建：** [Node.js 25.0.0 发布说明](https://nodejs.org/en/blog/release/v25.0.0) 与 [Corepack 文档](https://nodejs.org/download/release/v25.8.0/docs/api/corepack.html)：Corepack 从 Node 25 起不随发行包提供；[Corepack `packageManager` 字段](https://github.com/nodejs/corepack#when-authoring-packages)。核对于 2026-11-12。
> - **HTML 相对引用与发布路径：** [WHATWG HTML，Document base URLs](https://html.spec.whatwg.org/multipage/urls-and-fetching.html#document-base-urls)；Webpack [原生 HTML](https://webpack.js.org/guides/native-html/)、[输出管理](https://webpack.js.org/guides/output-management/)。例中的 HTML 路径与 chunk 文件名为 Node.js 26.13.0 + Webpack 5.109.0 实测。
> - **loader 顺序与 pitch、Asset Modules、ts-loader：** [Loaders](https://webpack.js.org/concepts/loaders/)（pitch/normal 次序）；[Asset Modules](https://webpack.js.org/guides/asset-modules/)；[ts-loader `transpileOnly`](https://github.com/TypeStrong/ts-loader#transpileonly)。
> - **Webpack 5.109 原生 CSS/HTML/TypeScript 的 `auto`：** [defaults.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/config/defaults.js#L649-L686)（合成路径探测与 TypeScript 默认）；[RuleSetCompiler.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/rules/RuleSetCompiler.js#L473-L578)（宽松规则探测与扩展名正则）；[implicitTypeLoaderFallback.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/util/implicitTypeLoaderFallback.js#L13-L51)（逐模块退让条件）；[TypeScriptPlugin.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/typescript/TypeScriptPlugin.js#L119-L134)（Node API 探测）；[experiments.typescript](https://webpack.js.org/configuration/experiments/#experimentstypescript)、[HTML 作为默认入口](https://webpack.js.org/configuration/experiments/#html-as-the-default-entry)（扩展名顺序）。Node API 版本边界：[Node.js 22.6.0 发布说明](https://nodejs.org/en/blog/release/v22.6.0)、[`module.stripTypeScriptTypes()`](https://nodejs.org/download/release/v22.13.0/docs/api/module.html#modulestriptypescripttypescode-options)、[22.13.0](https://nodejs.org/en/blog/release/v22.13.0)、[23.2.0](https://nodejs.org/en/blog/release/v23.2.0) 发布说明。
> - **plugin、processAssets、emit 与压缩插件迁移：** [processAssets 与 additionalAssets](https://webpack.js.org/api/compilation-hooks/#processassets)；[minimizer-webpack-plugin v5.6.1 源码](https://github.com/webpack/minimizer-webpack-plugin/blob/v5.6.1/src/index.js)（`OPTIMIZE_SIZE` 订阅 `additionalAssets: true`）；[Compiler.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/Compiler.js#L1081-L1106)、[Compilation.js](https://github.com/webpack/webpack/blob/v5.109.0/lib/Compilation.js#L3806-L3834)、[defaults.js backCompat](https://github.com/webpack/webpack/blob/v5.109.0/lib/config/defaults.js#L622-L623)（emit、资源封存与兼容模式）；[HtmlWebpackPlugin README](https://github.com/jantimon/html-webpack-plugin#readme)、[CompressionWebpackPlugin README 与迁移](https://github.com/webpack/compression-webpack-plugin#migrating)（弃用标记、`minimizer-webpack-plugin@5.11.0`）；[Terser minimizer 5.6.0 发布](https://github.com/webpack/minimizer-webpack-plugin/releases/tag/v5.6.0)（包名变更）。
> - **构建时替换表达式：** [Webpack DefinePlugin](https://webpack.js.org/plugins/define-plugin/)。
> - **Vite 开发与构建、base、manifest、内联、target：** Vite 8.3.5 固定版本文档 [build](https://github.com/vitejs/vite/blob/v8.3.5/docs/guide/build.md)、[assets](https://github.com/vitejs/vite/blob/v8.3.5/docs/guide/assets.md)、[features](https://github.com/vitejs/vite/blob/v8.3.5/docs/guide/features.md)（Oxc 只转译）、[HMR API](https://github.com/vitejs/vite/blob/v8.3.5/docs/guide/api-hmr.md)、[build options](https://github.com/vitejs/vite/blob/v8.3.5/docs/config/build-options.md)、[backend integration（manifest）](https://github.com/vitejs/vite/blob/v8.3.5/docs/guide/backend-integration.md)、[生产动态导入辅助逻辑](https://github.com/vitejs/vite/blob/v8.3.5/packages/vite/src/node/plugins/importAnalysisBuild.ts#L314-L344)。v41 文件名与请求为 Node.js 26.13.0 + Vite 8.3.5 fixture 实测。
> - 整图打包与按需开发服务的取舍，以及 Vite 8 更换打包器的范围见 [Why Vite](https://vite.dev/guide/why)、[Vite 8.0 发布说明](https://vite.dev/blog/announcing-vite8)（2026-03-12）、[Migrating from v7](https://vite.dev/guide/migration)。原生 Webpack 处理器与旧工具的迁移范围见 [Native CSS](https://webpack.js.org/guides/native-css/) 和 [Native HTML](https://webpack.js.org/guides/native-html/)。
> - **source map：** [ECMA-426: Source Map Format](https://tc39.es/ecma426/)，生成位置、原始位置与 `sourcesContent` 字段；[Webpack devtool](https://webpack.js.org/configuration/devtool/)（预设表）；[Webpack 5.105 数组配置](https://webpack.js.org/blog/2026-02-03-webpack-5-105/)；[Webpack 5.112 `-scopes`](https://webpack.js.org/blog/2026-10-13-webpack-5-112/)。
