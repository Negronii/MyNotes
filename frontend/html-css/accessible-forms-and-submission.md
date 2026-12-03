# 表单控件怎样命名、提交和校验，才对所有人可用？

用户在[上一章的报表页](./semantic-structure-and-accessibility.md)已经能查看每个月的订单数。现在他想只看 4 月以来某些地区和状态的订单，并把筛选结果分享给同事。要办到这件事，控件先要能被识别和操作，选择还要沿表单请求到达服务器。最后用同页的通知邮箱表单看校验失败时，怎样让用户发现问题并确认已改对。

筛选项用 `from` 表示起始月份，`region` 表示地区，`status` 表示订单处理状态（`open` 处理中、`closed` 已完成）。上一章表格里的 `Pending` 是另一件事，指该月的对账状态。控件沿用英文界面，筛选规则是本例的应用约定。

## 每个控件先要有名字

把文字放在输入框旁边，视觉上能看出两者是一组。浏览器还需要明确的关联，才能告诉屏幕阅读器这个输入框叫什么。字段的 accessible name (可访问名称) 通常来自关联的 `label`，按钮通常用自己的文字。

下面的 `label for="from"` 通过 `id="from"` 找到控件，`name="from"` 则告诉浏览器提交时用哪个字段名。开头的隐藏字段 `sort` 带上上一章已经选好的排序，以便提交筛选后仍按同一顺序显示。

~~~html
<form action="/reports/42" method="get">
  <input type="hidden" name="sort" value="recent">

  <label for="from">From month</label>
  <input id="from" name="from" type="month" value="2026-04" required>

  <label for="region">Region</label>
  <select id="region" name="region">
    <option value="" selected>All regions</option>
    <option value="north">North</option>
    <option value="south">South</option>
  </select>

  <fieldset>
    <legend>Order status</legend>
    <label><input type="checkbox" name="status" value="open"> Open</label>
    <label><input type="checkbox" name="status" value="closed"> Closed</label>
  </fieldset>

  <button type="submit">Filter reports</button>
</form>
~~~

- **关联标签的两种写法都有效**：用 `for` 指向控件的 `id`（`From month`、`Region`），或把控件直接包在 `label` 里（两个复选框）。关联后，点击标签文字也会作用到控件，例如点 `Open` 这个词就能勾选复选框，点击区域因此变大。
- **`fieldset` 与 `legend` 给一组控件起组名**：两个复选框回答的是同一个问题 `Order status`。辅助技术可能按平台习惯在每个选项前重复读组名，所以组名要短；各选项自己的标签仍要能单独辨认。
- **按钮用文字命名**：`Filter reports` 既是可见文字，也是可访问名称。

## 原生控件自带键盘操作

可见标签解决的是“这是什么字段”。用户接下来还要知道眼前是下拉框还是复选框、当前选了什么，并能用键盘修改。用原生控件时，角色、状态和键盘操作都由浏览器提供。跟一位只用键盘的用户走一遍筛选表单。

1. 按 Tab，焦点按源码顺序依次经过起始月份、地区、两个复选框和提交按钮。隐藏字段 `sort` 不可见也不可聚焦。焦点为什么跟随源码顺序，见[焦点顺序跟随源码](./semantic-structure-and-accessibility.md#焦点顺序跟随源码)。
2. 起始月份保留预设值 `2026-04`。月份控件内部可能有年、月等多个键盘停靠点；用户继续按 Tab 离开它。
3. 到达 `Region` 下拉框，保留当前选项 `All regions`，按 Tab 离开。这个单选下拉框向辅助技术报告的角色是 combobox (组合框)。
4. 到达名为 `Open` 的复选框。它初始未选中，按空格键选中。再按 Tab 到 `Closed`，同样按空格键选中。
5. 按 Tab 到 `Filter reports` 按钮，按空格键或 Enter 激活，提交表单。

最终选择是：2026 年 4 月起、全部地区、处理中和已完成两种状态。各浏览器和屏幕阅读器的播报措辞不一定相同，但名称、角色、状态和键盘操作都由原生控件提供。

## 浏览器怎样把选择变成 GET 查询串

筛选只读取数据，适合用 GET 把结果条件写进可收藏、分享和后退的 URL。查询串会出现在地址栏、浏览历史和服务器日志里，密码、令牌等敏感值应留在查询串之外。

按下 `Filter reports` 后，这份表单先检查 `required` 等约束。校验通过，浏览器按 `name` 收集控件的当前值，得到一份 entry list (表单项列表)。控件缺少 `name`、被禁用或属于未勾选的复选框或单选按钮，都跳过。提交按钮只有具名且确实触发了这次提交，才会产生表单项。

| 控件（文档顺序） | 是否产生项 | 项 |
| --- | --- | --- |
| 隐藏字段 `sort` | 是 | `sort=recent` |
| 起始月份 | 是 | `from=2026-04` |
| 地区（选中 `All regions`，值为空串） | 是，值为空 | `region=` |
| `Open`（已选中） | 是 | `status=open` |
| `Closed`（已选中） | 是 | `status=closed` |
| 提交按钮（无 `name`） | 否 | — |

表单项按文档次序收集。源码中的两个复选框都没写 `checked`，提交时看用户实际勾了哪些。即使先勾 `Closed` 再勾 `Open`，仍是 `status=open` 在前。两个都不勾时两项都省略，选择 `All regions` 则提交一项，值是空串。

接着按 `application/x-www-form-urlencoded` 编码，每项写成 `name=value`，项之间用 `&` 连接。为了让分隔符与值里的字符可区分，值里的空格写成 `+`，原有 `+` 写作 `%2B`，例如 `a&b` 成为 `a%26b`。ASCII 字母、数字和 `*`、`-`、`.`、`_` 保留，其余字符（包括中文和 `=`）按编码后的字节写成 `%XX`，本页使用 UTF-8。

编码结果替换 `action` 地址的整个查询部分，再导航到新地址。哪怕把 `?sort=recent` 写进 `action`，它也会被替换掉，所以把 `sort` 放进隐藏字段才会随新的条件一起发出。

~~~text
/reports/42?sort=recent&from=2026-04&region=&status=open&status=closed
~~~

如果用户先点“最早优先”，切换排序的代码也要把隐藏字段更新为 `oldest`，否则上面的流程仍会收集旧值 `recent`。URL 里每段该放什么，见[地址变了，浏览器什么时候加载新文档？](../browser/navigation-history-and-url-state.md)。

### 月份字段的值长什么样

浏览器支持 `type="month"` 时，非空值是 `2026-04` 这样的年月字符串：至少四位且大于零的年份，一个连字符，再加 `01`–`12` 的两位月份。不支持这一类型的浏览器会把它当普通文本框，用户可以输入任意字符串，也没有月份选择器和格式校验。`required` 只能阻止正常途径下的空值提交；有人直接改 URL 或绕过浏览器发请求时，它不起作用。

## 查询串的含义由应用约定

HTML 和 URL 只规定怎样把选择编码成 `name=value`，不规定 `region=` 是“全部地区”还是“地区为空”，也不规定两个 `status` 是“都要满足”还是“满足其一”。这些含义由应用自己约定，服务器必须按约定校验收到的每个值。

本章的合成报表应用这样约定：

- 省略 `from` 时，按入口地址 `/reports/42?sort=recent#summary` 的用法显示全部已有月份。用户主动提交筛选时，表单要求选择起始月份。服务端收到显式的 `from` 则校验它是有效年月，空值或格式错误时提示重新选择。筛选后只保留不早于这个月的汇总行，没有可列出的月份时显示空结果和说明。
- `region=` 和省略 `region` 都表示全部地区；`north`、`south` 分别表示北区、南区；其他非空值返回错误。
- 省略全部 `status` 表示不限制状态；多个 `status` 组成列表，订单命中其中任一个就计入；未知状态值返回错误。

| 用户选择 | GET 请求 | 服务器按约定怎样筛选 |
| --- | --- | --- |
| 4 月起、全部地区、未选状态 | `/reports/42?sort=recent&from=2026-04&region=` | May、April 两行，统计所有地区和状态的订单 |
| 4 月起、全部地区、处理中与已完成 | `/reports/42?sort=recent&from=2026-04&region=&status=open&status=closed` | 同样两行，只统计这两种状态的订单；就是上面键盘用户发出的请求 |
| 4 月起、北区、只选处理中 | `/reports/42?sort=recent&from=2026-04&region=north&status=open` | 两行，只统计北区处理中的订单 |
| 5 月起、北区、未选状态 | `/reports/42?sort=recent&from=2026-05&region=north` | 只剩 May 一行，统计北区全部状态的订单 |

本例的汇总行按月份保留，地区和订单状态改变的是每行统计的订单数，可以为零。当前只有两种状态，所以全选和不选得到同一份结果。若以后新增“已取消”，不选仍是“不限”，只选旧的两项就会排除新状态。

## 常被误解的控件行为

排查请求时可以顺着刚才的路径查，先看谁触发提交，再看每个控件此刻提供什么值，最后看服务端接受哪些值。

- **`type="password"` 只遮住屏幕显示**，不会加密传输，也不替代服务端的安全存储。
- **文件选择器的 `accept` 只是类型提示**，用户仍可能选到别的文件，服务器必须校验收到的内容。
- **一个字段提交多个值有两种写法**：多个同名复选框，或 `<select multiple>`。同名的单选按钮则构成一组，组内只能选中一个。
- **表单里不写 `type` 的 `<button>` 默认是提交按钮。** 表单里放一个“清空筛选”（`Clear filters`）按钮却忘了写类型，点它就会提交表单。所以每个按钮都写明 `type="submit"`、`type="reset"` 或 `type="button"`。要跳转页面则用带真实 `href` 的链接，见[图片和音视频该怎样写语义、定地址？](../browser/images-and-media-loading.md)中 `<a>` 与 `<button>` 的区分。
- **级联选项要清掉失效的旧值。** 假设地区下面还有一级门店，用户先选北区的某家门店，再把地区改成南区：应用更新门店选项时，必须同时清除已经不属于南区的旧门店值，否则旧值会被一并提交。选项暂时加载不出来时，要明确告诉用户，而不是留一个空下拉框。

## 自定义校验错误：一份完整配方

换到独立的通知邮箱表单，专看同一个输入框怎样从出错走到修正。靠 `required` 和 `type="email"`，浏览器已经能拦下空值或格式不符的提交。若希望提示留在字段旁，用户修改时也能看到反馈，可以接管浏览器的提示。`invalid` 事件报告哪个控件没通过约束，取消这个事件会关掉浏览器自己的提示，拦截仍然生效。

一次空值提交应该显示“请输入通知邮箱”，把焦点带回输入框。用户进一步输入时，反馈从“缺值”变成“格式不符”，随后变成“格式有效”。若用户是在邮箱框里按 Enter 提交，焦点可能一直在输入框，此时也需要报告更新。

~~~html
<form action="/notification-settings" method="post">
  <label for="email">Notification email</label>
  <input id="email" name="email" type="email" required
         placeholder="name@example.com" aria-describedby="email-help email-feedback">
  <p id="email-help">We email you when a filtered report is ready.</p>
  <p id="email-feedback" aria-live="polite"></p>
  <button type="submit">Save notification settings</button>
</form>
~~~

`aria-describedby` 把帮助和当前反馈都关联为字段的描述，用户回到字段时可以一起读到。`aria-live="polite"` 把反馈段落标成 live region (实时区域)，可以在不移走焦点的情况下向读屏报告文字更新。段落从一开始就存在，初始内容为空。修正后要替换掉旧错误文字，即使换成 `hidden`，被 `aria-describedby` 直接引用的文字仍可能计入描述。

脚本要在表单节点存在之后运行：放在表单标记之后，或作为外部脚本加 `defer`。脚本调度的细节见[打开一个 URL 后，页面怎样变得可见又可交互？](../browser/from-url-to-interactive-page.md)。

~~~js
const email = document.querySelector("#email");
const feedback = document.querySelector("#email-feedback");
let showFeedbackOnInput = false;

function updateEmailFeedback() {
  const validity = email.validity;
  let message = email.validationMessage;

  if (validity.valid) {
    message = "Email format looks valid.";
    email.removeAttribute("aria-invalid");
  } else {
    email.setAttribute("aria-invalid", "true");
    if (validity.valueMissing) message = "Enter your notification email.";
    if (validity.typeMismatch) message = "Enter a valid email address.";
  }

  if (feedback.textContent !== message) feedback.textContent = message;
}

email.addEventListener("invalid", (event) => {
  event.preventDefault();
  showFeedbackOnInput = true;
  updateEmailFeedback();
  email.focus();
});

email.addEventListener("input", () => {
  if (showFeedbackOnInput) updateEmailFeedback();
});
~~~

`validity` 提供错因，`aria-invalid` 报告字段是否出错，实时区域提供可读的反馈文字。首次提交失败后，后续输入才会更新反馈。多字段表单可以把焦点移到第一个无效字段，或者移到列有全部错误的摘要。

| 时刻 | 字段值 | 可见与程序化状态 | 焦点 |
| --- | --- | --- | --- |
| 初始 | 空 | 显示帮助文字和占位样例，反馈为空，尚无 `aria-invalid` | 由用户决定 |
| 提交空值后 | 空 | `valueMissing` 为真，显示 `Enter your notification email.`，设置 `aria-invalid="true"` | 回到邮箱字段 |
| 输入 `person@` | `person@` | `typeMismatch` 为真，更新为 `Enter a valid email address.`，保留 `aria-invalid="true"` | 留在字段 |
| 改成 `team@example.com` | `team@example.com` | `validity.valid` 为真，更新为 `Email format looks valid.`，移除 `aria-invalid` | 留在字段，可继续 Tab |

修正后再次提交，字段满足浏览器约束，表单按默认行为 POST 到服务器。`Email format looks valid.` 确认的是输入格式，通知设置要等服务器校验和保存成功后才能确认。

### placeholder 只是样例，不是名字

在邮箱框没有值时，`placeholder` (占位提示) 会显示 `name@example.com` 这个样例。一输入就会消失，空值提交时也不会代替实际输入。因此 `Notification email` 用持续可见的 `label` 命名，填写目的用字段下方的帮助文字说明。

`::placeholder` 只选中提示文字，`:placeholder-shown` 匹配正在显示提示的整个控件。比如单独把白底上的样例改成灰色，可以写下面这条规则，输入文字的颜色仍由控件的样式决定。

~~~css
#email::placeholder {
  color: #595959;
  opacity: 1;
}
~~~

## 表单可用之后，下一步看样式怎样生效

现在控件的名字、提交值和反馈都有明确来源。同一套标记也会遇到多套样式，例如报表的普通单元格有默认文字颜色，`Pending` 单元格还有状态样式。哪条 `color` 生效，没写 `font-family` 时字体又来自哪里？见[多条 CSS 声明冲突时谁赢？](./css-cascade-and-inheritance.md)。

> [!info]- 来源
> - 表单标签、分组、输入类型、按钮默认类型、当前控件状态、月份字符串：WHATWG HTML Living Standard §4.10，[Forms](https://html.spec.whatwg.org/multipage/forms.html)、[The input element](https://html.spec.whatwg.org/multipage/input.html)、[Months](https://html.spec.whatwg.org/multipage/common-microsyntaxes.html#months)，更新时间 2026-11-11，检查于 2026-11-11。
> - placeholder 与标签的边界：[WHATWG HTML — placeholder](https://html.spec.whatwg.org/multipage/input.html#the-placeholder-attribute)；`::placeholder` 与 `:placeholder-shown`：[CSS Pseudo-Elements Level 4 — placeholder](https://www.w3.org/TR/css-pseudo-4/#placeholder-pseudo)、[Selectors Level 4 — placeholder-shown](https://www.w3.org/TR/selectors/#placeholder)，检查于 2026-11-13。
> - 单选 `<select>` 映射为 combobox：W3C HTML Accessibility API Mappings 1.0 §3.5.116，Working Draft（2026-10-12），[HTML AAM](https://www.w3.org/TR/2026/WD-html-aam-1.0-20261012/)，检查于 2026-11-11。
> - 复选框空格键、按钮空格键与 Enter：WAI-ARIA Authoring Practices Guide，[Checkbox keyboard interaction](https://www.w3.org/WAI/ARIA/apg/patterns/checkbox/#keyboardinteraction)、[Button keyboard interaction](https://www.w3.org/WAI/ARIA/apg/patterns/button/#keyboardinteraction)，检查于 2026-11-11。
> - 表单项按 tree order 收集、跳过规则（禁用、非提交者按钮、未选中复选框与单选）、重复名称：WHATWG HTML Living Standard §4.10.22.4，[Constructing the entry list](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#constructing-form-data-set)，检查于 2026-11-26。
> - GET 提交用编码结果替换 action URL 的查询部分（Mutate action URL）：WHATWG HTML Living Standard §4.10.22.3，[Form submission algorithm](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#form-submission-algorithm)，检查于 2026-11-26。
> - URL 表单编码（空格变 `+`、保留字符百分号编码）：WHATWG URL Standard，[application/x-www-form-urlencoded serializer](https://url.spec.whatwg.org/#concept-urlencoded-serializer)，检查于 2026-11-11。
> - 约束验证、可取消的 `invalid` 事件、`validity`，以及服务器不能依赖客户端校验：WHATWG HTML Living Standard §4.10.21，[Constraints](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#constraints)（含 §4.10.21.4 Security），检查于 2026-11-26。
> - 标签、分组与提交后的错误处理：W3C WAI Forms Tutorial，[Labeling Controls](https://www.w3.org/WAI/tutorials/forms/labels/)、[Grouping Controls](https://www.w3.org/WAI/tutorials/forms/grouping/)、[User Notification](https://www.w3.org/WAI/tutorials/forms/notifications/#after-submit)，检查于 2026-11-11。保留实时区域并更新 `aria-live="polite"` 的反馈见 [User Notification — During typing](https://www.w3.org/WAI/tutorials/forms/notifications/#during-typing)，检查于 2026-12-03。
> - 被 `aria-describedby` 直接引用的隐藏节点仍计入描述：W3C Accessible Name and Description Computation 1.2 §4.3.2 步骤 2A（Hidden Not Referenced），Working Draft（2026-11-04），[computation steps](https://www.w3.org/TR/accname-1.2/#computation-steps)，检查于 2026-11-26。
