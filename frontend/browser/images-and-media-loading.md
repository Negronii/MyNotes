# 图片和音视频该怎样写语义、定地址、选文件和定加载时机？

[上一章](rendering-pipeline-and-forced-layout.md)算出了首屏摘要图 `/report-summary.png` 的盒子，即使文件尚未到达也能留位。现在在报表 42 的首屏下方加一张趋势图，对比四月和五月的合计。先决定怎样表达这张图和它在哪里，再决定取哪个文件、什么时候取。下例的趋势图用 640×360 的 `report-chart-640.webp` 表示，文件名和尺寸是教学用值。

## 图片在页面里承担什么角色？

趋势图要把“五月合计更高”传给读者。即使加载失败或读者用读屏，也要能得到这条信息。图像用 `<img>`，在它的 `alt` 属性里写 alternative text (替代文本)。每张图要替代的内容，取决于它在页面上的用途。

| 图片用途 | `alt` 怎样写 | 报表页里的例子 |
|---|---|---|
| 纯装饰，不增加信息 | `alt=""`，让辅助技术跳过它 | 标题旁的花纹 |
| 传达信息 | 用一句话说出页面需要的信息 | 趋势图：`四月与五月的报表合计对比，五月更高` |
| 是链接或按钮的唯一内容 | 写控件的用途，而不是图案 | 只有放大镜图标的按钮：`搜索报表` |
| 复杂图表 | 简短 `alt` 说内容和主要结论，完整数据交给旁边的正文或数据表 | 多月趋势图配一张数据表 |

如果图旁边的文字和数据表已经给出了相同结论和数据，图只作重复呈现时可以用 `alt=""`。提示性的 `title` 和替代文本有不同用途。表单控件则通过与它关联的可见 `<label>` 命名，见[表单控件怎样命名和提交](../html-css/accessible-forms-and-submission.md)。

如果点缩略图是要打开完整图片，就用带 `href` 的链接，文案说明去向。若是切换当前页面中的图表，则用按钮。`href="#"` 本身就是一个片段导航地址，具体怎么定位和记历史见[只改片段时发生什么](navigation-history-and-url-state.md#只改片段时发生什么)。

如果要在另一个标签页打开大图并保留报表，可以写 `target="_blank"`。按当前 HTML 标准，只要没写 `rel="opener"`，它默认具有 `noopener` 效果，新页面无法通过 `opener` 引用报表页。显式写 `rel="noopener"` 可以把意图留在标记上，也照顾较旧的浏览器。

## 资源地址相对哪个基准解析？

替代文本解决了图表达什么，`<img src>` 接着告诉浏览器从哪里取文件。`<a href>` 也用同一套规则把相对地址补全。这里用报表地址说明计算过程，URL 的分量与用途见[导航一章](navigation-history-and-url-state.md)。

| 写法 | 示例 | 解析方式 |
|---|---|---|
| 绝对 URL（带 `https:` 这类 scheme 前缀） | `https://example.com/a.png` | 直接使用自身的 scheme 和地址；`mailto:team@example.com` 也是绝对 URL，只是没有主机 |
| 根相对路径 | `/assets/report-chart-640.webp` | 沿用基准 URL 的 scheme、主机和端口，从路径开头解析 |
| 文档相对路径 | `../assets/report-chart-640.webp` | 从基准 URL 所在目录开始，按路径段解析 |

文档基准 URL 默认就是报表页地址 `https://reports.example/reports/42?sort=recent#summary`。路径末尾是 `42` 且没有斜杠，换算相对路径时会用它所在的 `/reports/` 作为起点。给出新的路径时，原来的查询串和片段不会附过去。

- `assets/report-chart-640.webp` 拼到 `/reports/` 后面，请求 `https://reports.example/reports/assets/report-chart-640.webp`。
- `../assets/report-chart-640.webp` 先从 `/reports/` 上退一级，请求 `https://reports.example/assets/report-chart-640.webp`。
- `/assets/report-chart-640.webp` 从路径根开始，在本例也得到 `https://reports.example/assets/report-chart-640.webp`。

`<base href>` 可以指定另一个解析基准。换成 `https://cdn.example.net/reports/42/` 后，根相对地址请求的是 `https://cdn.example.net/assets/report-chart-640.webp`。新的基准以斜杠结尾，`../assets/report-chart-640.webp` 从 `/reports/42/` 上退一级，所以得到 `https://cdn.example.net/reports/assets/report-chart-640.webp`。这里变的是资源 URL，文档自身的 origin (源)仍由该文档的导航决定。

把本机文件路径 `/project/site/image.png` 写进这份 HTTPS 页面，它也会被当成根相对 URL。浏览器向报表服务器请求 `https://reports.example/project/site/image.png`，因此文件必须由服务器在那个路径上提供。

## 从多个候选里下载哪个文件？

一个 `src` 就能显示趋势图。若所有设备都下载同一份大图，窄屏可能拿到用不上的像素。为同一画面准备 640×360 和 1280×720 两个文件，浏览器就可以结合盒子展示宽度与 device pixel ratio (设备像素比，DPR)选一个。

- `srcset` 列出候选文件。`640w`、`1280w` 是各文件本身的像素宽度。
- `sizes` 告诉浏览器布局会给图片留多宽（CSS 像素）。浏览器往往在能测到盒子之前就要选文件，因此这里把布局条件提前写到标记里。

趋势图沿用报表主栏左右各 24px 的内边距，最多展示到 640px 宽。这个例子假设滚动条不占布局空间。视口宽不超过 `640 + 48 = 688px` 时，图片宽度取视口减去 48px，否则取 640px。`sizes` 与 CSS 表达的是同一个宽度。

~~~html
<img class="report-responsive"
     src="/assets/report-chart-640.webp"
     srcset="/assets/report-chart-640.webp 640w,
             /assets/report-chart-1280.webp 1280w"
     sizes="(max-width: 688px) calc(100vw - 48px), 640px"
     width="640" height="360"
     alt="四月与五月的报表合计对比，五月更高">
~~~

~~~css
.report-responsive {
  display: block;
  width: min(calc(100vw - 48px), 640px);
  height: auto;
}
~~~

> [!example] 理想文件宽度
> DPR 是一个 CSS 像素对应的设备像素数。理想文件宽度 = 展示宽度 × DPR。
>
> - 视口宽 `368px`，留出内边距后可用 `368 − 48 = 320px`。DPR 为 2 时，目标是 `320 × 2 = 640` 像素，通常选 `640w`。
> - 视口宽 `1024px`，内边距之后还有 `1024 − 48 = 976px`，按上限展示 640px。DPR 为 2 时，目标是 `640 × 2 = 1280` 像素，通常选 `1280w`。
>
> 这个乘法只说明目标。浏览器还会综合可用候选、缩放、缓存和自身策略来选，不保证一定选中某个候选。

两个常见错误：

- **宽度描述符没写 `sizes`。** 浏览器默认按 `100vw` 估算。图片实际只占半屏时，可能下载用不上的像素。
- **只改 CSS。** 若图搬到 320px 宽的侧栏而漏改 `sizes`，上例在宽屏仍按 640px 选图。对下一节会用到的 `loading="lazy"`，可以在 `sizes` 列表开头加 `auto,`，让支持的浏览器按布局后的实际宽度选择，后续尺寸仍留给不支持的浏览器。

上面的两个文件保留同一画面，只改变像素多少。若手机上还需要放大关键趋势、裁掉两侧，用 `<picture>` 和带 `media` 条件的 `<source>` 选构图。示例在视口不宽于 640px 时用 800×600（4:3）的裁切，其他时候用 `<img>` 的 640×360（16:9）文件。两种构图各自声明宽高，共用 `<img>` 的替代文本。

~~~html
<picture>
  <source media="(max-width: 640px)"
          srcset="/assets/report-narrow-crop.webp"
          width="800" height="600">
  <img class="report-responsive"
       src="/assets/report-wide-crop.webp"
       width="640" height="360"
       alt="四月与五月的报表合计对比，五月更高">
</picture>
~~~

## 什么时候开始请求？

文件选好后，还要决定什么时候取。首屏摘要图要尽快出现，沿用默认的立即加载。首屏下方的趋势图若也立即请求，慢网上可能占用摘要图的带宽，用户也未必会滚到那里。只需推迟普通图片时，保留真实地址，把 `loading="lazy"` 加到上一节的 `<img>` 上。下面沿用它的展示样式，固定用 640 像素宽的候选，单独看这个属性的作用。用户快速滚到图的位置时，仍可能等一会儿。

~~~html
<img
  class="report-responsive"
  src="/assets/report-chart-640.webp"
  alt="四月与五月的报表合计对比，五月更高"
  width="640"
  height="360"
  loading="lazy">
~~~

几条规则决定这个属性能不能按预期工作：

- **真实地址要写在 `src` 或 `srcset` 里。** 浏览器只认标准属性；只写 `data-src` 时根本不会发起请求。
- **“接近视口”的距离由浏览器决定。** 它不是可依赖的固定值。
- **脚本被禁用时不延迟。** HTML 标准规定此时 `loading="lazy"` 按立即加载处理，否则网站可以在不运行脚本的情况下，从图片请求的时间推测用户滚动到了哪里。因为真实地址留在 HTML 里，脚本被禁用的用户照样能看到图片；这一点与后文用 JavaScript 改写 `src` 的自定义做法不同。

### 宽高属性怎样防止布局跳动？

浏览器可能在文件到达前就要布局。比如 CSS 把趋势图缩到 320px 宽，又用 `height: auto` 保持比例，浏览器还缺一个比例才能算高度。先用 HTML 的 `width` 和 `height` 提供比例，下载后再用图片的自然比例。

> [!example] 预留高度的演算
> 上例 `width="640" height="360"`，宽高比是 `640 : 360 = 16 : 9`。CSS 让图片宽 `320px`、`height: auto` 时，文件到达前预留高度为 `320 × 9 ÷ 16 = 180px`。
>
> 如果实际文件是 `800 × 600`，比例是 `4 : 3`。浏览器拿到自然尺寸后把高度改成 `320 × 3 ÷ 4 = 240px`，下方内容被推下 `240 − 180 = 60px`。

使用自然比例时，宽高属性应与所选文件的比例一致。若设计要求不同裁切的图都占同样的盒子，可以固定盒子的 `aspect-ratio`，再用 `object-fit` 决定图像怎样放进去。在 DevTools 模拟慢网，用[上一章的 `getBoundingClientRect()`](rendering-pipeline-and-forced-layout.md)比较自然尺寸可用前后的盒高，就能核对留位是否正确。

### 首屏主图为什么不能延迟？

Largest Contentful Paint (最大内容绘制，LCP)衡量视口中最大的那块主要内容何时画出。如果首屏摘要图是这块内容，浏览器晚发现它就晚一些才能开始下载，最早能画出的时间也跟着推迟。把图的地址写进初始 HTML，沿用默认的立即加载，让浏览器边解析边发现这张图。

请求已被发现，但性能录制显示它仍被其他资源拖住时，可以给少数关键图加 `fetchpriority="high"`。这是给浏览器的优先级提示，实际调度还要看资源竞争和浏览器实现。

LCP 怎样测、慢在哪一段，见[用户觉得慢时，怎样从指标走到证据？](../delivery/performance-metrics-and-diagnosis.md)。

## CSS 隐藏的图片会被请求吗？

会。CSS 只决定元素显示与否，不推迟普通 `<img src>` 的请求。按 HTML 标准，图片默认立即获取；只要 `<img>` 带着 URL 进入文档，即使它处在 `display: none` 的祖先里，浏览器也可以去取。

横幅轮播一次通常只展示一张。比如归档截图中只能看到当前的中秋活动图。若想知道那些还没显示的图会不会请求，得看初始 HTML 有没有交出地址。

![归档电商横幅：中秋活动图，两侧有左右切换箭头，左侧列出商品分类](../../archive/front-end/0-1_Learning_Notes/HTML/banner.png)

下面用独立的月报和季报横幅复现这个条件。两项都在 HTML 里，样式只展示带 `.current` 的月报。

~~~html
<ul class="report-banner">
  <li class="current">
    <a href="/reports/monthly">
      <img src="/assets/monthly-banner.jpg" alt="查看月度订单报表">
    </a>
  </li>
  <li>
    <a href="/reports/quarterly">
      <img src="/assets/quarterly-banner.jpg" alt="查看季度订单报表">
    </a>
  </li>
</ul>
~~~

~~~css
.report-banner {
  position: relative;
  overflow: hidden;
  aspect-ratio: 16 / 5;
  margin: 0;
  padding: 0;
  list-style: none;
}
.report-banner li { position: absolute; inset: 0; display: none; }
.report-banner li.current { display: block; }
.report-banner img { display: block; width: 100%; height: 100%; object-fit: cover; }
~~~

两个 URL 在 HTML 创建时就已给出，季度项虽然 `display: none`，浏览器仍可以请求它。若要由应用决定请求时机，初始状态不写真实 `src`，选中该项时再设置。

> [!info] 实测：隐藏图片被请求并解码
> Chromium `157.0.8103.51` 的本地小复现中，上例隐藏的季度图片被请求并解码。

这段代码只决定哪项显示，没有自动轮换、前后按钮、键盘操作或暂停控制，因此不是完整的轮播。真正的自动轮播要提供这些操作并照顾焦点、悬停和减少动态效果的偏好；暂停义务见[过渡和关键帧动画怎样选，怎样不伤性能和可访问性？](../html-css/transitions-and-animations.md)。

## 需要自己控制时机时，怎样用 IntersectionObserver？

`loading="lazy"` 由浏览器挑选时机。如果报表要求图一进入距视口 200px 的范围就开始加载，可以监听滚动并逐张读取 `getBoundingClientRect()`。图一多，每次滚动都得读一批坐标，若刚改过 DOM 还可能[同步更新布局](rendering-pipeline-and-forced-layout.md#为什么读几何值会让脚本停下来？)。`IntersectionObserver` (相交观察器)让浏览器异步报告相交状态，应用在收到通知时设置真实地址。下面这些需求适合自己接管。

- 观察范围是某个滚动容器，而不是视口；
- 要指定提前多远开始加载，或可见到什么比例才触发；
- 目标进入范围时，除了加载图片还要做别的事。

下例先显示占位图。真实趋势图的地址先放在 `data-src` 中，等它进入视口附近的预加载区才交给 `src`。查询和观察都限在这个组件的一批图上。

在这个顶层页面里，假定没有中间容器裁剪图片。`root: null` 使用顶层视口，`rootMargin: "200px 0px"` 把它的上下边各扩 200px。图片上边离视口下缘还有 260px 时，初始通知里的 `isIntersecting` 为 `false`。向下滚动 100px 后只差 160px，图片就进入了扩展区。`threshold: 0` 让这次相交变化产生通知。

~~~html
<div id="report-images">
  <img src="/assets/chart-placeholder.svg"
       data-src="/assets/report-chart-640.webp"
       alt="四月与五月的报表合计对比，五月更高"
       width="640" height="360">
</div>
~~~

~~~javascript
const observer = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;

    const image = entry.target;
    const src = image.dataset.src;
    if (!src) continue;

    image.src = src;
    image.removeAttribute("data-src");
    observer.unobserve(image);
  }
}, { root: null, rootMargin: "200px 0px", threshold: 0 });

const imageBatch = document.querySelector("#report-images");
for (const image of imageBatch.querySelectorAll("img[data-src]")) {
  observer.observe(image);
}
// 组件卸载时，由拥有该观察器的组件调用 observer.disconnect()。
~~~

一次回调带来多个条目时，逐个处理。

1. `isIntersecting` 为 `false` 时继续观察。已经设置过真实地址的图片没有 `data-src`，也可跳过。
2. 进入范围且仍有 `data-src` 时，给 `src` 赋真实地址。浏览器从这一步开始加载，命中缓存时可以直接拿到文件。
3. 移除 `data-src` 并调用 `unobserve`，这张图便退出观察。

图中虚线框表示原视口，蓝框表示扩展区。看趋势图仍在视口外、刚进入蓝框的那一刻，以及下面哪一步真正触发了加载。

![false 继续观察；true 时赋值 src 触发浏览器加载真实图片，另行移除 data-src 并停止观察](./resources/image-lazy-observer-lifecycle.svg)

若改为观察某个滚动容器，用它作为容器内目标的 `root`。根边距扩大的是根矩形，中间祖先的裁剪仍然生效。页面嵌在 iframe 时，`root: null` 仍使用隐式的顶层根。

这套做法还有几处边界：

- **`isIntersecting` 不等于“至少一像素可见”。** 目标与（扩展后的）根矩形边缘刚好接触时，它也可能为 `true`，此时交集面积为零。它也不能证明图片没被其他元素遮挡。
- **回调仍在主线程上运行。** 通知是异步发送的，但回调在页面的事件循环中执行，里面做重活照样占用主线程。
- **观察结束时只代表地址已设置。** 图片是否成功由 `load` / `error` 通知。如果需要重试，由应用另做有上限的重试。
- **脚本未运行时会留在占位图。** 需要在这种情况下也显示趋势图，可以在 `<noscript>` 里另放真实的 `<img>`。

组件卸载时调用 `disconnect()`，停止其余还在观察的目标。

只有必须兼容不支持 IntersectionObserver 的浏览器时，才用 `scroll` / `resize` 事件加几何检查作回退：挂载时先检查一次，之后的检查要节流（见[怎样包装一个函数而不弄丢参数、this 和结果？](../javascript/wrapping-functions.md)）；卸载时移除监听器，并取消尚未执行的定时检查，避免回调继续引用已移除的 DOM 节点。

## 音频和视频还要写什么？

如果趋势图后面还要放一段报表解说或操作演示，使用 `<audio>` 和 `<video>`。选文件时先考虑设备能播放哪种格式。安排下载时要区分播放器、封面、媒体数据和字幕，用户能看见封面时，视频本身还可以没有开始下载。

语义上：

- 写 `controls`，用户才能用浏览器自带的控件开始、暂停和调节播放。不要用视觉样式冒充媒体控件。
- 各浏览器和平台支持的格式与编解码器不同，可以按目标环境提供多个 `<source>`，浏览器选第一个能播的。
- 字幕用 `<track>` 提供。
- 给视频写宽高或比例，降低播放器加入布局时的跳动。

加载时机上：

- `preload` 提示浏览器怎样预加载媒体数据。示例的 `metadata` 表示先取时长等元数据即可。即使写 `preload="none"`，播放器的 `poster` 封面图仍可能立即下载。
- 在支持媒体懒加载的浏览器里，`loading="lazy"` 把封面和媒体加载推迟到接近视口。恢复加载后，`preload` 仍是给浏览器的提示。首屏需要尽快显示的封面可以沿用默认加载时机。
- `autoplay` 只是自动播放请求，可能被浏览器的自动播放策略拒绝。

~~~html
<audio controls loading="lazy" preload="metadata">
  <source src="/media/summary.ogg" type="audio/ogg">
  <source src="/media/summary.mp3" type="audio/mpeg">
</audio>

<video controls loading="lazy" preload="metadata"
       width="640" height="360" poster="/media/preview.jpg">
  <source src="/media/demo.webm" type="video/webm">
  <source src="/media/demo.mp4" type="video/mp4">
  <track kind="captions" src="/media/demo.zh.vtt" srclang="zh" label="中文字幕">
</video>
~~~

> [!info] 媒体元素 `loading` 的支持情况（核对于 2026-11-12）
> HTML 标准已为 `<audio>`、`<video>` 定义 `loading`。Chrome 148（2026-05 发布）起支持；其他浏览器需按目标环境核验。不支持的浏览器忽略这个属性，按 `preload` 行事。

## 这些选择交给谁检验？

首屏用摘要图尽快显示主要内容，首屏以下的趋势图可以晚些下载。先在网络记录里找选中的候选和开始请求的时刻，再读文件到达前后的盒高，分别核对下载和留位。

对首屏体验的影响见[LCP 的测量和诊断](../delivery/performance-metrics-and-diagnosis.md)。同一张图再次访问时能否用缓存，见[发布新版本时怎样保护缓存和旧页面](../delivery/hashed-release-and-caching.md)。若处理的是按钮上的小图标，可以另看[图标载体怎样选](../delivery/icon-delivery.md)。

图片地址决定浏览器要取哪份资源。回到报表页自身的地址，下一章看[点击改变排序后，怎样让地址和前进、后退也恢复正确的界面](navigation-history-and-url-state.md)。

> [!info]- 来源
> - 替代文本按用途写，邻近正文已重复呈现同一信息时可以使用空 `alt`：W3C WAI [Images Tutorial](https://www.w3.org/WAI/tutorials/images/) 与 [Alt Decision Tree](https://www.w3.org/WAI/tutorials/images/decision-tree/)。表单控件的名称见 [Labeling Controls](https://www.w3.org/WAI/tutorials/forms/labels/)。
> - `target="_blank"` 默认 `noopener`：WHATWG HTML Living Standard，[Links / `noopener`](https://html.spec.whatwg.org/multipage/links.html#link-type-noopener)，最后更新于 2026-11-11，核验于 2026-11-12。
> - 文档基准 URL、`<base>` 与相对 URL 解析：WHATWG HTML Living Standard，[Document base URLs](https://html.spec.whatwg.org/multipage/urls-and-fetching.html#document-base-urls) 和 [Determining the origin](https://html.spec.whatwg.org/multipage/document-sequences.html#determining-the-origin)，以及 URL Standard 的 [Basic URL parser](https://url.spec.whatwg.org/#concept-basic-url-parser)。
> - 图片与媒体 `loading` 的延迟条件（含脚本禁用时不延迟）、`preload` 优先级与 poster 延迟：WHATWG HTML Living Standard，[Lazy loading attributes](https://html.spec.whatwg.org/multipage/urls-and-fetching.html#lazy-loading-attributes)（最后更新于 2026-11-11）与 [Media elements](https://html.spec.whatwg.org/multipage/media.html#attr-media-loading)（最后更新于 2026-11-12）；`fetchpriority`：[Fetch priority attributes](https://html.spec.whatwg.org/multipage/urls-and-fetching.html#fetch-priority-attributes)，最后更新于 2026-11-11，核验于 2026-11-12。
> - `picture`、`source`、`img`、宽高属性、`srcset`、`sizes`（含仅用于懒加载图片的 `sizes="auto"`）、图片默认立即获取与媒体元素：WHATWG HTML Living Standard，[Embedded content](https://html.spec.whatwg.org/multipage/embedded-content.html)、[Images / parsing a sizes attribute](https://html.spec.whatwg.org/multipage/images.html#parsing-a-sizes-attribute)、[Media elements](https://html.spec.whatwg.org/multipage/media.html)，均最后更新于 2026-11-12，核验于 2026-11-12。
> - LCP 图片不宜延迟加载，高优先级提示只给少数关键资源：web.dev，[Optimize Largest Contentful Paint](https://web.dev/articles/optimize-lcp)，最后更新于 2025-03-31，访问于 2026-11-12。
> - 图片按需请求如何替代手写脚本见 [Browser-level image lazy loading](https://web.dev/articles/browser-level-image-lazy-loading)。一张大图与多种分辨率的传输取舍见 [Serve responsive images](https://web.dev/articles/serve-responsive-images)。
> - Chrome 媒体懒加载的版本与使用条件：[New in Chrome 148](https://developer.chrome.com/blog/new-in-chrome-148#lazy_loading_for_video_and_audio_elements)（发布于 2026-05-05）与 [Lazy-load video and audio](https://developer.chrome.com/docs/modern-web-guidance/guides/performance/lazy-load-video-and-audio)，访问于 2026-11-12。
> - `root`、`rootMargin`、初始通知、阈值、异步通知与边缘相接时的 `isIntersecting`：W3C [Intersection Observer](https://www.w3.org/TR/intersection-observer/)，Working Draft 2023-10-18，§2.2–2.4、§3.2.2–3.2.5、§3.2.7–3.2.8；W3C 页面列为最新发布稿，核验于 2026-11-12。
> - `aspect-ratio`：[CSS Box Sizing Module Level 4](https://www.w3.org/TR/css-sizing-4/#aspect-ratio)，Working Draft 2026-09-04；`object-fit`：[CSS Images Module Level 3](https://www.w3.org/TR/css-images-3/#the-object-fit)，Candidate Recommendation Draft 2023-12-18；`getBoundingClientRect`：[CSSOM View Module](https://www.w3.org/TR/cssom-view-1/)，Working Draft 2025-09-16。
> - 轮播需要的操作控制：W3C [WAI-ARIA APG Carousel Pattern](https://www.w3.org/WAI/ARIA/apg/patterns/carousel/)，核验于 2026-11-12。隐藏横幅图片被请求并解码：Chromium `157.0.8103.51` 本地复现（原稿记录），仅说明该版本行为与标准一致。
