# 发布新版本时，怎样让缓存和还开着的旧页面都不出错？

[上一章的 v41 产物](build-pipeline-and-bundling.md)已经部署。一个标签页打开了列表，入口脚本 `index-gRN8M4PG.js` 已加载，用户还没打开编辑抽屉。现在要上线 v42。新开的页面应当能取得 v42，已经打开的页面也应当能沿旧脚本的引用找到 v41 的编辑器。要同时做到这两件事，得分开决定每个 URL 怎样缓存，以及服务器何时可以删除旧文件。

## 发布 v42 时，谁还在用 v41？

沿用上一章 `/reports/` 下的合成报表项目。v41 和 v42 都用 Node.js 26.13.0 和 Vite 8.3.5 构建，源码只改了编辑器里的文字。

入口切换以后，浏览器仍可能通过三条路径拿到 v41 的引用。

- **已打开的 v41 标签页。** 它的入口脚本早已加载，里面写死了 v41 编辑器 chunk 的文件名；用户第一次打开编辑抽屉时，才会去请求这个文件。
- **仍在分发旧 HTML 的 CDN 边缘节点。** CDN (内容分发网络)会在源站之外缓存响应。边缘节点若仍返回 v41 的 HTML，新打开的页面也会从 v41 启动。
- **仍在控制页面的 Service Worker。** 它是能替页面处理请求的浏览器脚本，可以按自己的规则从缓存响应，仍可能给出 v41 的文件。

所以发布要同时解决两件事：每个 URL 的缓存规则，以及新旧文件在服务器上共存多久。先看缓存规则。

## 静态资源怎样借用 HTTP 缓存？

如果两个版本都叫 `editor.js`，把它覆盖为 v42 后，浏览器可能继续复用新鲜的 v41 缓存，已打开的 v41 页面也可能在缓存未命中时取到 v42 的代码。要求复用前验证可以让访问者拿到服务器当前提供的版本，却无法让同一个 URL 同时代表两份文件。

报表页有两类 URL。入口地址要让新访问找到当前版本，同一个地址的 HTML 可以更换，用 `no-cache` 让缓存复用前确认，有 `ETag` 时未变就可复用原正文。编辑器则按内容命名，`/reports/assets/editor-x2UHusWa.js` 一直对应 v41 那份文件。只要发布时遵守同一 URL 内容不变的规则，就可以给它长新鲜期并标上 `immutable`，包括普通刷新在内都能在新鲜期内复用。`no-cache`、`immutable` 和条件请求的具体行为见[一份 HTTP 响应什么时候可以直接复用，什么时候必须回源确认？](../../engineering-foundations/services/http-caching-and-conditional-requests.md)。

报表 API 这类按用户变化的响应要用 `private` 或 `no-store` 挡住共享缓存，新鲜期还决定撤权最晚多久生效，见缓存章的[用户范围的响应怎样写缓存字段](../../engineering-foundations/services/http-caching-and-conditional-requests.md#用户范围的响应怎样写缓存字段)。本章只处理公开的静态资源。

## 编辑器改了一行字，为什么入口脚本的文件名也变了？

先看新构建中的引用怎样跟着变。编辑器内容变了，生成了新的哈希文件名。入口脚本里的 `import()` 换成这个新名字，即使 `main.ts` 没动，生成的入口 JS 也得换名。最后 HTML 在原入口 URL 上换成引用新 JS 的正文。这个从被引用文件一路往入口传的变化叫哈希级联。CSS 和 SVG 内容没变，也不引用那两个文件，所以保留原名。

| 浏览器请求（`base` 为 `/reports/`） | v41 | v42 |
|---|---|---|
| 新页面从 HTML 取得的入口 JS | `/reports/assets/index-gRN8M4PG.js` | `/reports/assets/index-ClYpL0PO.js` |
| 首次打开编辑抽屉时的编辑器 chunk | `/reports/assets/editor-x2UHusWa.js` | `/reports/assets/editor-BLsXx8VX.js` |
| 初始 CSS | `/reports/assets/index-QsJV6IX7.css` | 相同 |
| CSS 图标 | `/reports/assets/report-D2wE4vR2.svg` | 相同 |

哈希还受图中引用关系和其他构建输入影响，不能只凭某个源文件或最终 JS 的字节自行推算。取得 v42 HTML 的页面会请求新的入口 JS，首次打开抽屉时才需要新的编辑器。如果 CSS 和图标仍有新鲜的缓存，就可以复用。两个版本现在有了不同的编辑器 URL，服务器可以同时提供它们。

## 发布时先上传什么、后切换什么，旧文件留多久？

先更新 HTML，新页面可能请求还没上传的 v42 chunk。先清空旧目录，已经打开的 v41 页面会在第一次打开编辑抽屉时找不到自己的 chunk。即使在磁盘上保留了旧版本，浏览器也必须能沿原来的 URL 访问那份文件。

先上传 v42 引用的全部文件，按浏览器实际使用的公开 URL 核对能否读取。再一次性切换源站的 HTML，或更新决定当前入口属于哪个版本的 release 指针。入口切换只改变随后从源站拿到的版本，不能同步替换 CDN 缓存、还开着的标签页或控制页面的 Service Worker。因此同一哈希 URL 保持内容不变，旧文件要保留到这些引用失效之后。

下图的两列分别从旧标签页和取得新 HTML 的标签页出发，沿入口里的导入追踪到各自的编辑器 URL。左列比较了保留与提前删除旧文件的两种发布结果。

![v41 旧标签与 v42 新标签分别请求对应编辑器 chunk](resources/build-tools-release-v41-v42.svg)

图中的 200 和 404 来自实际浏览器测试。要复现这个差别，v41 标签页要在切换之后才第一次打开抽屉，并且事先没有可用的编辑器副本。已经加载过编辑器的页面会复用模块，浏览器或 Service Worker 缓存里有副本时也可能避开网络。因此已经打开过抽屉的标签页通过测试，不能证明还能从服务器取到旧文件。

## 缺失的 chunk 为什么会“返回 200 却加载失败”？

单页应用常让服务器在直接打开 `/reports/42` 时交出入口 HTML，再由页面识别报表路由。若服务器对 `/reports/assets/` 下找不到的脚本也返回这份 HTML，动态导入得到的就是状态码 200 的文档。它需要的是 JavaScript，仍会失败。先在网络面板核对失败请求的 URL、响应类型和正文。让页面路径可以回退到入口，让资源路径上缺少的文件直接返回 404，才能区分这两类请求。

动态 chunk 加载失败时，应用要先判断是不是可恢复的新旧版本错配，再决定怎样处理：

- 例如轨迹里有 v41 的编辑器 URL，服务器已经切到 v42，又确认缺失的是 v41 文件，这些证据才指向版本错配。若文件能正常下载，还要区分模块执行错误等其他原因。
- 确认切换到新入口有望恢复时，先保留用户未保存的草稿，再提示用户选择刷新。草稿怎样保存见[编辑表单怎样在别人同时修改时安全保存？](../ui-state/editing-sessions-and-conditional-writes.md)。
- 如果刷新仍拿到旧 HTML，重载会重复走到旧 URL。检查入口缓存和文件是否可读，再继续处理。

> [!info] 实例：Vite 的 `vite:preloadError`（核对 Vite 8.3 文档，2026-11-26）
> 只有一个按需入口时，可以在调用 `import()` 的地方处理失败。报表编辑器和多个路由都按需加载时，可以通过 Vite 的事件共用上面的版本判断和提示逻辑。
>
> Vite 在动态导入加载失败时派发 `vite:preloadError`，`event.payload` 是原始导入错误。监听器若用 `event.preventDefault()` 阻止默认抛错，就要自行提示失败。需要刷新时，入口 HTML 的 `Cache-Control: no-cache` 让浏览器先验证再复用，避免直接拿到新鲜期内的旧入口。暂时的网络或 HTTP 错误能否重试同一个导入，取决于浏览器是否在模块映射中保留失败记录。

## 每类文件该设什么缓存，Service Worker 为什么要另算？

先为入口和带哈希的文件设 HTTP 缓存规则，再看请求是否会被 Service Worker 从 Cache Storage (缓存存储)直接响应。它可以交出自行保存的副本，那次请求就不会走入口 HTML 的 HTTP 验证。

| 资源 | 缓存边界 |
|---|---|
| 可变 HTML 或通过 HTTP 读取的当前 release 指针 | `Cache-Control: no-cache` 配合 `ETag`，或接受短时间复用旧版时使用较短的 `max-age` |
| 公开且内容固定的哈希脚本、CSS 与图片 | 例如 `Cache-Control: public, max-age=31536000, immutable`，新鲜期为 365 天 |
| 构建清单 | 供服务端或集成工具读。按版本保存，或随入口一同验证，使入口和清单指向同一组文件 |
| Service Worker Cache Storage | 独立于 HTTP 缓存，不读 `Cache-Control`；按版本保留旧页面仍需要的文件 |

## 回滚为什么也要成套进行？

回滚是把指针指回 v41，同样要成套：入口 HTML 和服务端会读取的 manifest 一起指回去。已经打开的 v42 页面仍可能需要 v42 的文件，所以回滚后也不能立即删除 v42。

清理文件时，要同时考虑旧 HTML 还会被提供多久、旧标签页会继续运行多久，以及 Service Worker 何时不再使用那一版。即便确认 CDN 已经不提供 v41 HTML，原来打开的标签页仍可能在次日请求 v41 编辑器。仅凭入口缓存过期的时间，无法定出旧资源的删除时间。后端 API 能否兼容这段时间里的新旧页面也要单独验证。更多发布条件见[已验证的产物怎样原样晋级到生产？](../../engineering-foundations/practice/build-once-promote-by-digest.md)和[新版本怎样逐步放量，出问题时能撤回什么？](../../engineering-foundations/practice/canary-rollout-and-rollback.md)。

## 例子：图集和独立图标，缓存粒度差在哪里？

哈希 URL 让缓存以“文件”为单位失效，所以把几个资源合进一个文件，就把它们的失效绑在了一起。CSS sprite (雪碧图)是现成的例子：多个小图标排进一张图集，用 `background-position` 露出其中一格。图集怎样裁切、图标形式怎样选，见[图标该用行内 SVG、外部图片、雪碧图还是图标字体？](icon-delivery.md)；这里只看缓存。

v41 的构建例子只有一个 SVG，比较不了合并粒度。这里换用一组 8 个合成状态图标。报表详情页 `/reports/42` 用整组，报表列表页只用第 1 个，模拟发布只改第 7 个图标。

- **图集按内容摘要命名。** 改一格就得到新的整张图集 URL，即使先打开只露出一格的列表页，也要下载完整图集。同一浏览器缓存上下文中，之后打开详情页可以复用这份新鲜响应。
- **每个图标是独立的哈希文件。** 列表页继续用原来的第 1 个 URL。详情页只需取改名的第 7 个，其余 7 个只要还在缓存且新鲜，都可以继续复用。

是否命中还取决于缓存分区、响应新鲜度和缓存是否仍保留该对象。图集减少的是“多个图标一起用”时的请求数；它不能把一张图拆成可单独缓存的格子。

上面推演的是更新后的 URL。接下来的本地实验固定图标内容，测两种页面在空缓存和已有缓存时分别请求多少文件、传输大小如何变化。使用 Chromium 157.0.8103.51、本机 Node HTTP/1.1 服务和 `Cache-Control: public, max-age=86400, immutable`。冷缓存每次新建浏览器上下文，有缓存时在原上下文重新加载。

| 页面及加载的图标资源 | 冷缓存请求数 | `encodedBodySize` 合计（字节） | `transferSize` 合计（字节） | 同一上下文再次加载 |
|---|---:|---:|---:|---|
| 详情页，8 个独立 `16 × 16` SVG | 8 | 1,780 | 4,180 | 0 个新请求，`transferSize` 为 0 |
| 详情页，含 8 个图形的单张 SVG 图集 | 1 | 1,383 | 1,683 | 0 个新请求，`transferSize` 为 0 |
| 列表页，只取 1 个独立 SVG | 1 | 210 | 510 | 0 个新请求，`transferSize` 为 0 |
| 列表页，只用图集中的 1 格 | 1 | 1,383 | 1,683 | 0 个新请求，`transferSize` 为 0 |

字节来自 PerformanceResourceTiming (资源计时 API)。`encodedBodySize` 是按内容编码后的响应正文大小。对网络响应，`transferSize` 把实际响应头大小替换为固定的 300 字节，因此 8 个独立文件是 `1,780 + 8 × 300 = 4,180`，图集是 `1,383 + 300 = 1,683`。本地命中缓存且无需网络验证时为 0，经网络验证后复用则记 300。表只统计图标这一层的资源计时数据。

空缓存时，详情页用图集少 7 个请求；只用一格的列表页用独立 SVG，`transferSize` 比使用图集少 `1,683 − 510 = 1,173` 字节。

## HTTP/2 与 HTTP/3 下，“少一个请求”还值多少？

实验测得详情页少了 7 个请求。把站点换到 HTTP/2 或 HTTP/3，多个请求可以在同一条连接内并行推进，要用目标部署的协议和实际请求时序判断减少这些请求能省多少等待。连接复用与丢包时各请求怎样受影响，见[三个 HTTP 版本怎样承载同一请求](../../engineering-foundations/services/http-semantics-and-transport.md#三个%20HTTP%20版本怎样承载同一请求)。

所以不能只凭“文件更少”断言合并更快。独立资源仍有各自的请求处理和响应头；合并则把未用部分的字节、变更频率和缓存失效绑在一起。若一组资源在多数页面一起出现、且一起更新，可以测合并；若路由只取其中少数、或它们经常独立更新，独立资源只请求当前需要的 URL，未变部分继续命中缓存。

## 发布之前，怎样证明这些文件真的能用？

发布方案留下了一个现场可复现的检查：在 v41 页面打开列表但先别打开抽屉，切到 v42 后，再用原标签页打开抽屉。要测这条检查，以及新入口上的排序流程，见[前端测试该在哪一层证明什么？](frontend-testing-strategy.md)。接着读的[图标支线](icon-delivery.md)先把资源粒度的取舍用到报表控件上，说明什么时候值得把图标合为一个文件。

> [!info]- 来源
> - **缓存三问、`no-cache` 与 `immutable` 的回顾：** 权威推导与来源（RFC 9111、RFC 8246）在[工程基础的 HTTP 缓存章](../../engineering-foundations/services/http-caching-and-conditional-requests.md)；本章不重复。
> - **哈希 URL 更新策略：** [MDN HTTP Caching，Cache busting](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching#cache_busting)，访问于 2026-11-12。
> - **Service Worker Cache Storage 独立于 HTTP 缓存：** [W3C Service Workers](https://www.w3.org/TR/service-workers/)，Cache 对象节。
> - **哈希级联、v41/v42 文件名、200/404 与缺失 chunk 回退 HTML：** Node.js 26.13.0 + Vite 8.3.5 合成 fixture 的本地静态服务与无界面 Chromium 实测；文件名是版本与配置结果，不是稳定 API。生产动态导入改写：[Vite 8.3.5 importAnalysisBuild.ts](https://github.com/vitejs/vite/blob/v8.3.5/packages/vite/src/node/plugins/importAnalysisBuild.ts#L314-L344)。
> - **`vite:preloadError`、HTML 需 `no-cache`、可重试模块加载与旧浏览器缓存失败：** [Vite Building for Production，Load Error Handling](https://vite.dev/guide/build#load-error-handling)，文档版本 v8.3.7，核对于 2026-11-26。
> - **图集与独立图的缓存粒度对照：** Chromium 157.0.8103.51 本地实测，条件见正文。`transferSize`、`encodedBodySize`、300 字节估值与无网络缓存命中为 0：[W3C Resource Timing，2026-11-02 CRD，§3.3](https://www.w3.org/TR/2026/CRD-resource-timing-20261102/#dom-performanceresourcetiming-transfersize)。
> - **HTTP/2 多路复用与 TCP 队头阻塞：** [IETF RFC 9113](https://www.rfc-editor.org/rfc/rfc9113.html)，§§1.2、5，2022-06；**HTTP/3 的 QUIC 流与连接级拥塞控制：** [IETF RFC 9114](https://www.rfc-editor.org/rfc/rfc9114.html)，§§1.2、2，2022-06；**QUIC 流级与连接级流量控制：** [IETF RFC 9000](https://www.rfc-editor.org/rfc/rfc9000.html)，§4，2021-05。核对于 2026-11-12。
