# 怎样渲染并验收图

写作规范的[图的验收清单](../../../../maintenance/writing-guide.md#acceptance-checklist)规定图要达到什么标准；这里记录怎样在本机把图渲染出来亲眼检查，以及已知的坑。

## 渲染

- SVG：`rsvg-convert -w 740 图.svg -o /tmp/图.png`，再查看 PNG；改完用 `xmllint --noout 图.svg` 确认仍是合法 XML。需要核对字体回退或下标时，另用无头 Chromium 渲染一次。
- Mermaid：把块内容存成 `.mmd`，用 `npx -y @mermaid-js/mermaid-cli -i 图.mmd -o /tmp/图.png` 渲染。
- PNG 只放在仓库外。740px 约等于 Obsidian 正常阅读宽度；原图更宽时按缩放比例换算字号，正文文字缩放后应不小于约 11px。

## 已知的坑

- 仓库里的 Mermaid 块有的用 ```` ```mermaid ````，有的用 `~~~mermaid`，搜索时两种都要找。
- Mermaid 时序图里 `#` 之后的文字会被截掉，要写成 `#35;`。
- 宽流程图的节点文字会在词中间断行：手动用 `<br/>` 断行，或在块首加 `%%{init: {"flowchart": {"wrappingWidth": 360}}}%%`；时序图过宽时调小 `actorMargin`、关掉 `mirrorActors`。
- SVG 箭头的 marker 若随线宽缩放，箭头会变形、压住文字，用固定尺寸的 marker；多条路径共用一个 marker 时可能只显示一个箭头。
- Unicode 下标在部分中文字体回退下极小，字体栈把 PingFang 放在前面，或改用 `<tspan>` 下标。
- CSS class 可能覆盖内联的颜色或边框，关键的语义色写成内联 style。
- 复制图到新目录时，旧目录的同名副本常被遗忘。验收前用文件名在正文里反查引用，删除没有被引用的副本。
