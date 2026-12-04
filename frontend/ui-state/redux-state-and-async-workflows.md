# Redux 怎样管理跨组件的客户端状态和异步请求？

报表行已经能按查询键从缓存里读取。现在用户勾了 May，要让工具栏和导出预览一起跟上。改勾选后，旧预览怎样立即作废，后台迟到的响应又怎样判断它还属于当前勾选？本章用 Redux 的 store (状态容器) 走一遍当场更新、发请求和接回执。

示例按 Redux Toolkit 2.14.0 与 React-Redux 9.3.1 核对（2026-11-12 时两者均为 npm latest）。

## 案例：勾选报表行，预览导出范围

沿用主线一的报表页 `/reports/42?sort=recent#summary`。排序归 URL，May、April 两行归服务器、由查询缓存保存副本（见[路由与 loader](routing-and-loaders.md) 和上一章）。本章新增的是一份纯客户端状态：用户勾选了哪些行，以及针对这组勾选的导出预览。两行的行 ID 沿用主线一：May 是 `r-104`，April 是 `r-103`。

每行的勾选框修改选择，上方工具栏读取选择并发起预览，另一侧的预览区读取结果。本例固定在报表 42，只切排序。合成接口 `POST /api/reports/42/export-preview` 接收行 ID，返回行数和预计字节数。真正创建导出作业是另一项操作。

## 哪些状态进 Redux

先按所有权把这页的状态分开：

- **排序** 由 URL 恢复，本例 Back 只改变排序，勾选仍指向同一批行。
- **报表行** 继续读上一章按查询键保存的副本。Redux 应用也可用 Redux Toolkit 的 RTK Query 管远端数据。[一份界面状态该由谁持有？](state-ownership-and-composition.md)
- **已选行 ID** 进 Redux：行、工具栏都读同一组稳定 ID，排序或列表位置变了也仍指向同一行。
- **预览状态与结果** 进同一个 slice (状态切片)：工具栏和预览区共用，而且勾选一变，预览就要在同一次更新里作废。
- **弹层开关** 这类只影响一个组件的值，留在组件本地。

选中项从一行变成两行时，预览的“1 行”要随这次更新一起清除。使用者都在附近时，把规则放到共同父层就能做到。这个案例将规则交给 Redux，让相距较远的组件直接订阅自己需要的值，也能追踪勾选和请求的先后。代价是多了 store、更新约定和订阅。预览只保留当前选择的一份结果，因此用一个预览槽。

store 默认只在本次运行期间保存勾选；本例没有把勾选写进 URL，也没有持久化，刷新后就清空。

## action 怎样经过 store 变成新状态

勾选框通过 `dispatch` 把这次操作交给 store。action (动作) 是描述操作的普通对象，`payload` (载荷) 携带变动的行 ID。reducer (归约函数) 用旧状态和这份 action 同步算出新状态，store 保存结果并通知订阅者。

从 `selectedIds=[]` 开始，勾选 May 时用下文创建的 `store` 派发这条 action。

~~~js
store.dispatch({ type: "rowSelection/rowToggled", payload: "r-104" });
~~~

reducer 算出 `selectedIds=["r-104"]`，同时把预览清空。store 通知组件后，selector (选择器) 从新状态取各自需要的值：May 行读到 `true`，工具栏读到新数组。表格若换序，两处仍按同一个业务 ID 识别 May。

手写 reducer 时，可以复制 `selectedIds`、建立新预览对象，再返回新 state。结构变深后，漏拷贝一层就会改到订阅者正在读的旧对象。`createSlice` 把初始状态和更新规则放在一处，并生成构造 action 的函数，例如 `rowToggled("r-104")`。它借助 Immer 让 reducer 可以在 draft (草稿副本) 上写 `push` 和 `splice`，再返回更新后的状态。reducer 仍只同步计算。

## 异步工作插在 dispatch 的路径上

reducer 只负责同步计算。预览要发送网络请求，可以把这段工作放在事件处理器里，手工派发开始和结束。若想让多个入口共用同一段异步逻辑，就让 middleware (中间件) 扩展 `dispatch` 的输入。执行 `dispatch(…)` 时，输入先经过这条中间件链，普通 action 最终才由根 reducer 处理。

thunk middleware 遇到函数时，就在 reducer 之外调用它。这个函数叫 thunk，可以用 `getState` 读状态，等待请求，再通过 `dispatch` 送回普通 action。每条普通 action 仍由 reducer 同步处理。`configureStore` 默认配置了 thunk、开发期检查和 Redux DevTools，追加中间件时可用 `getDefaultMiddleware().concat(...)` 保留默认项。

DevTools 能看到所有派发过的 action 和 state，所以不要把凭证放进去，也不要把 `AbortController`、Promise 这类运行时对象存进 Redux state。

单个简单请求可以用手写 thunk，显式派发开始、成功和失败。多处都要处理生命周期和乱序时，每个 thunk 再分别生成请求 ID、带上各态信息，容易漏掉某条路径。`createAsyncThunk` 生成这些 action，正常启动先派发 `pending`，再调用 payload creator (载荷函数)执行请求，完成后派发 `fulfilled` 或 `rejected`。slice 仍要用 `extraReducers` 决定怎样更新和认领结果。自动生成的请求 ID 只给应用用来比较。若工作要响应**后续**的 action 或状态变化，再评估 listener middleware。

## 用 requestId 守住唯一的预览槽

用户先勾 May、点预览。把这次请求叫 `req-1`，发起时的 `rowIds` 是 `["r-104"]`。接着勾 April，reducer 清除旧预览。再点预览发 `req-2`，带 `["r-104","r-103"]`。两个请求分别保留自己发起时的 ID，可能先收到双行结果，再收到单行结果。

预览只留一份结果，所以 Redux 只需记住这个槽在等哪一次。`createAsyncThunk` 为每次调用生成 `requestId`，通过开始、成功和失败 action 的 `meta`（元数据）交给 reducer。HTTP 请求只带要计算的行 ID。

~~~mermaid
%%{init: {"flowchart": {"wrappingWidth": 400}}}%%
flowchart TD
    CLICK["工具栏派发预览 thunk"] --> PENDING["createAsyncThunk 先派发 pending"]
    PENDING --> SAVE["reducer 记录<br/>preview.currentRequestId = meta.requestId"]
    SAVE --> POST["payload creator 再发 POST<br/>body 只有 rowIds 快照"]
    POST --> DONE["fulfilled / rejected<br/>meta.requestId 随 action 回来"]
    DONE --> CHECK{"与 currentRequestId<br/>相等？"}
    CHECK -->|是| APPLY["fulfilled → ready<br/>rejected → error 或 idle"]
    CHECK -->|否| IGNORE["忽略过期结果"]
~~~

`pending` 把新 ID 写进 `currentRequestId`。图中没画中途改勾选：那个 action 会把预览连同 `currentRequestId` 一起清为 `null`。因此 `req-1` 无论在 `req-2` 发起前、等待中或完成后返回，都无法再写进这个槽。

> [!example] 两份预览按请求身份接收，不按返回先后接收
> `req-1`、`req-2` 是便于跟踪的标签，实际 ID 由 thunk 生成；`4096`、`1024` 字节是合成值。
>
> | 操作或返回 | `selectedIds` | 预览状态 |
> |---|---|---|
> | 初始 | `[]` | `idle`；`currentRequestId = null` |
> | 勾 May，启动 `req-1` | `["r-104"]` | `pending`；当前 ID `req-1`；请求体 `{"rowIds":["r-104"]}` |
> | 勾 April | `["r-104","r-103"]` | `idle`；旧预览与当前 ID 清为 `null` |
> | 启动 `req-2` | `["r-104","r-103"]` | `pending`；当前 ID `req-2`；请求体 `{"rowIds":["r-104","r-103"]}` |
> | `req-2` 先返回 `{rowCount: 2, estimatedBytes: 4096}` | `["r-104","r-103"]` | ID 匹配，转为 `ready`；当前 ID 清为 `null` |
> | `req-1` 后返回 `{rowCount: 1, estimatedBytes: 1024}` | `["r-104","r-103"]` | `req-1` ≠ `null`，忽略；预览仍是 `req-2` 的结果 |
>
> 按 Back 只恢复 `sort` 和对应的行查询；勾选不在 URL 里，`["r-104","r-103"]` 不随 Back 改变。

本例只有一个预览槽。若要同时保留多个并发预览或导出作业，就按请求 ID 或服务端作业 ID 分格存储，而不是共用一个槽。

服务器仍须按当前调用者和租户范围逐个授权这些行 ID，客户端勾选不能代替服务端资源权限检查，见[服务怎样逐次确认这个主体能对这份资源做这个动作？](../../engineering-foundations/services/per-request-authorization.md)。响应 JSON 先当作 `unknown`，在运行时校验 `rowCount`、`estimatedBytes` 是非负安全整数（见 [TypeScript 能保证什么](../javascript/typescript-guarantees-and-runtime-validation.md)）。

## 取消与错误

**取消。** requestId 判断结果归属，取消尽量停止客户端的工作，两者不是一回事。`dispatch(thunk)` 返回的 Promise 带一个 `.abort()` 方法，调用它会触发 payload creator 收到的 `signal`；本例把 `signal` 传给了 `fetch`。当前请求被取消时，reducer 把预览恢复成 `idle`、保留勾选；若它早已被新选择或新请求取代，取消产生的旧 `rejected` 同样因 ID 不匹配而被忽略。本例的工具栏没有保存这个 Promise，要接入取消就得保存它并在合适时机调用 `.abort()`。客户端中止读取不保证服务器已停止处理，见[取消与超时停得住什么](../javascript/cancellation-timeouts-and-concurrency.md)。

**错误。** HTTP 错误状态、无效 JSON 和结构不符的响应都变成 `rejected`。payload creator 把它们统一转成固定文案“无法计算导出预览，请稍后重试”，不把解析器的原始 `SyntaxError` 或响应片段放进 action、state、界面或 DevTools；只有 `signal.aborted` 时原样抛出，让取消仍可识别（`meta.aborted`）。若服务器定义了结构化错误载荷，先按运行时 schema 校验，再用 `rejectWithValue` 只保存允许展示的字段。

`dispatch(thunk)` 返回的 Promise 总以 `fulfilled` 或 `rejected` action 结束，不会自己抛错。调用方需要在失败时进入 `catch`，就调用 `.unwrap()`。本例的预览区直接由 Redux state 驱动，工具栏不必等待这个 Promise。

**没有乐观更新，也不需要补偿。** 勾选 action 记录的是已经发生的本地操作，预览出错不会把 ID 回滚。预览接口没有远端写入，所以可以用同一组勾选直接重试。若按钮改成“创建导出作业”，情况就变了：网络超时不能证明服务器没有创建作业，那是有外部效果的命令，需要接口提供幂等键、作业 ID 或核对流程（见[写请求超时后，怎样查清结果并安全重试？](../../engineering-foundations/services/deadlines-retries-and-unknown-outcomes.md)），不能照搬只读预览的重试结论。

## 接进 React：类型化 Hook 与 selector 引用

把 reducer 映射传给 `configureStore`，它组合出根 reducer。根状态类型和 dispatch 类型再从 store 推导。可手写一对带类型的 Hook，避免每个 selector 单独标 `RootState`，或让默认 dispatch 的类型漏掉 thunk。React-Redux 自 9.1.0 起提供 `.withTypes()`，把这层类型绑定写在 Hook 上。运行时仍由 `<Provider store={store}>` 提供 store。旧版的手写类型化 Hook 也可继续使用。`hooks.ts` 只导入 store 的类型，避免运行时反向依赖：

~~~ts
// app/store.ts
import { configureStore } from "@reduxjs/toolkit";
import { rowSelectionReducer } from "../features/row-selection/rowSelectionSlice";

export const store = configureStore({ reducer: { rowSelection: rowSelectionReducer } });
export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;

// app/hooks.ts
import { useDispatch, useSelector } from "react-redux";
import type { AppDispatch, RootState } from "./store";

export const useAppDispatch = useDispatch.withTypes<AppDispatch>();
export const useAppSelector = useSelector.withTypes<RootState>();
~~~

组件接上同一个 store 后，还要选择订阅的粒度。若每一行都订阅整个 `selectedIds` 数组，勾 May 时 April 也会收到不同的数组引用。改为在 selector 里计算 `selectedIds.includes(row.id)`，April 得到的仍是 `false`。`useSelector` 在根 state 快照变化后重新检查结果，默认用 `===` 比较。April 这一行便可跳过这次由 store 触发的重渲染。

不要在 selector 里每次临时拼一个对象，例如 `state => ({ selected: …, status: … })`。字段值即使没变，新对象的引用每次都不同，任何一次 Redux 更新都会被判为“结果变了”。要合并多个值，可以分别调用 Hook、用记忆化 selector，或确认浅比较合适后传入 `shallowEqual`。selector 应是纯函数。以上只描述 store 通知引发的检查：组件仍可能因父组件更新而渲染，selector 也可能在渲染时或开发期检查中运行。是否值得继续优化，用测量决定，见 [React 渲染优化](../delivery/react-rendering-optimization.md)。

## 完整实现

> [!example]- Slice、异步预览请求与组件接线
>
> ~~~ts
> // features/row-selection/rowSelectionSlice.ts
> import { createAsyncThunk, createSlice, type PayloadAction } from "@reduxjs/toolkit";
>
> type Preview = { rowCount: number; estimatedBytes: number };
> type PreviewState = {
>   status: "idle" | "pending" | "ready" | "error";
>   currentRequestId: string | null;
>   result: Preview | null;
>   error: string | null;
> };
> type RowSelectionState = { selectedIds: string[]; preview: PreviewState };
>
> const isRecord = (v: unknown): v is Record<string, unknown> =>
>   typeof v === "object" && v !== null && !Array.isArray(v);
> const isCount = (v: unknown): v is number =>
>   typeof v === "number" && Number.isSafeInteger(v) && v >= 0;
>
> function parsePreview(value: unknown): Preview {
>   if (!isRecord(value) || !isCount(value.rowCount) || !isCount(value.estimatedBytes)) {
>     throw new Error("报表服务返回了无效的导出预览");
>   }
>   return { rowCount: value.rowCount, estimatedBytes: value.estimatedBytes };
> }
>
> const previewFailedMessage = "无法计算导出预览，请稍后重试";
>
> export const loadExportPreview = createAsyncThunk<
>   Preview,
>   { reportId: string; rowIds: string[] },
>   { rejectValue: string }
> >("rowSelection/loadExportPreview", async ({ reportId, rowIds }, { signal, rejectWithValue }) => {
>   try {
>     const response = await fetch(`/api/reports/${encodeURIComponent(reportId)}/export-preview`, {
>       method: "POST",
>       headers: { "Content-Type": "application/json" },
>       body: JSON.stringify({ rowIds }),
>       signal,
>     });
>     if (!response.ok) return rejectWithValue(previewFailedMessage);
>     const payload: unknown = await response.json();
>     return parsePreview(payload);
>   } catch (error) {
>     if (signal.aborted) throw error;          // 保留可识别的取消
>     return rejectWithValue(previewFailedMessage); // 其他错误统一成固定文案
>   }
> });
>
> const emptyPreview = (): PreviewState =>
>   ({ status: "idle", currentRequestId: null, result: null, error: null });
>
> const rowSelectionSlice = createSlice({
>   name: "rowSelection",
>   initialState: { selectedIds: [], preview: emptyPreview() } as RowSelectionState,
>   reducers: {
>     rowToggled(state, action: PayloadAction<string>) {
>       const index = state.selectedIds.indexOf(action.payload);
>       if (index === -1) state.selectedIds.push(action.payload);
>       else state.selectedIds.splice(index, 1);
>       state.preview = emptyPreview();       // 旧结果不再代表当前集合
>     },
>     selectionCleared(state) {
>       state.selectedIds = [];
>       state.preview = emptyPreview();
>     },
>   },
>   extraReducers: builder => {
>     builder
>       .addCase(loadExportPreview.pending, (state, action) => {
>         state.preview = {
>           status: "pending", currentRequestId: action.meta.requestId, result: null, error: null,
>         };
>       })
>       .addCase(loadExportPreview.fulfilled, (state, action) => {
>         if (state.preview.currentRequestId !== action.meta.requestId) return;
>         state.preview = { status: "ready", currentRequestId: null, result: action.payload, error: null };
>       })
>       .addCase(loadExportPreview.rejected, (state, action) => {
>         if (state.preview.currentRequestId !== action.meta.requestId) return;
>         const aborted = action.meta.aborted;
>         state.preview = {
>           status: aborted ? "idle" : "error",
>           currentRequestId: null,
>           result: null,
>           error: aborted ? null : action.payload ?? previewFailedMessage,
>         };
>       });
>   },
> });
>
> export const { rowToggled, selectionCleared } = rowSelectionSlice.actions;
> export const rowSelectionReducer = rowSelectionSlice.reducer;
> ~~~
>
> ~~~tsx
> // features/row-selection/components.tsx
> import { useAppDispatch, useAppSelector } from "../../app/hooks";
> import { loadExportPreview, rowToggled } from "./rowSelectionSlice";
>
> type Row = { id: string; period: string; title: string };
>
> export function ReportRow({ row }: { row: Row }) {
>   const selected = useAppSelector(s => s.rowSelection.selectedIds.includes(row.id));
>   const dispatch = useAppDispatch();
>   return (
>     <li>
>       <label>
>         <input type="checkbox" checked={selected} onChange={() => dispatch(rowToggled(row.id))} />
>         {row.period} — {row.title}
>       </label>
>     </li>
>   );
> }
>
> export function ExportPreviewToolbar({ reportId }: { reportId: string }) {
>   const selectedIds = useAppSelector(s => s.rowSelection.selectedIds);
>   const status = useAppSelector(s => s.rowSelection.preview.status);
>   const dispatch = useAppDispatch();
>   return (
>     <button
>       type="button"
>       disabled={selectedIds.length === 0 || status === "pending"}
>       onClick={() => void dispatch(loadExportPreview({ reportId, rowIds: [...selectedIds] }))}
>     >
>       预览导出范围
>     </button>
>   );
> }
>
> export function ExportPreviewPanel() {
>   const preview = useAppSelector(s => s.rowSelection.preview);
>   if (preview.status === "pending") return <p role="status">正在计算导出范围…</p>;
>   if (preview.status === "error") return <p role="alert">{preview.error}</p>;
>   if (preview.status === "ready" && preview.result) {
>     return <p role="status">{preview.result.rowCount} 行，约 {preview.result.estimatedBytes} 字节</p>;
>   }
>   return <p>尚无当前选择的预览</p>;
> }
> ~~~

## 从报表内选行到报表列表选记录

这里选择的是报表 42 内的明细行 `r-104`、`r-103`。下一章把同一套“按 ID 保存选择”的机制用到报表列表，勾选的是整个报表 `42`。翻到下一页后，工具栏仍能按这个 ID 打开抽屉。届时要先确认哪些已选 ID 仍可操作，再为这次打开建立新的编辑会话。[编辑表单怎样在别人同时修改时安全保存？](editing-sessions-and-conditional-writes.md)

> [!info]- 来源
> 版本按 npm 包登记与官方文档核对，2026-11-12。
> - store 默认项与 reducer 合并（“异步工作插在 dispatch 的路径上”）：[Redux Toolkit `configureStore` — Purpose and Behavior](https://redux-toolkit.js.org/api/configureStore#purpose-and-behavior)；[npm Redux Toolkit 版本列表](https://www.npmjs.com/package/@reduxjs/toolkit?activeTab=versions) 将 2.14.0 标为 latest。
> - slice 与 Immer 不可变更新（“action 怎样经过 store 变成新状态”）：[`createSlice`](https://redux-toolkit.js.org/api/createSlice)、[Writing Reducers with Immer](https://redux-toolkit.js.org/usage/immer-reducers)。
> - 生命周期 action、`requestId`、`signal`、`.abort()`、`meta.aborted`、`rejectWithValue`、`.unwrap()`（“用 requestId 守住唯一的预览槽”“取消与错误”）：[`createAsyncThunk`](https://redux-toolkit.js.org/api/createAsyncThunk)。“只接收仍匹配当前请求 ID 的结果”是应用层的归属选择。
> - thunk、RTK Query、listener middleware 的选用（“哪些状态进 Redux”“异步工作插在 dispatch 的路径上”）：[Asynchronous Logic and Data Fetching](https://redux-toolkit.js.org/usage/usage-guide#asynchronous-logic-and-data-fetching)。
> - 中间件处在调用 `dispatch` 和 action 到达 reducer 之间：[Redux Middleware](https://redux.js.org/understanding/history-and-design/middleware)。
> - 类型化 Hook（“接进 React”）：[Usage with TypeScript](https://redux-toolkit.js.org/usage/usage-with-typescript#getting-the-dispatch-type)、[React-Redux TypeScript 使用说明](https://react-redux.js.org/using-react-redux/usage-with-typescript)；[npm React-Redux 版本列表](https://www.npmjs.com/package/react-redux?activeTab=versions) 将 9.3.1 标为 latest。
> - selector 默认 `===` 比较、新对象触发更新及三种处理方式：[React-Redux Hooks — Equality Comparisons and Updates](https://react-redux.js.org/api/hooks#equality-comparisons-and-updates)；同快照复用的 `Object.is` 检查：[React 19.3.1 `useSyncExternalStoreWithSelector`](https://github.com/react/react/blob/v19.3.1/packages/use-sync-external-store/src/useSyncExternalStoreWithSelector.js)、[React-Redux 9.3.1 `useSelector`](https://github.com/reduxjs/react-redux/blob/v9.3.1/src/hooks/useSelector.ts)。
