# 异步 FastAPI 接口为什么仍会阻塞，取消和资源又怎样收尾？

同一报表服务还有一个 Python API，为 `acct-17` 在**当前请求内**读三页数据并返回 JSON，后半章再看流式响应。前几章的 `job-demo-731` 由独立的导出进程处理，产物供稍后下载。

先看正在读报表时，另一条 `/health` 请求能不能运行。旧的同步读取函数调用后会等数据库返回，放在 `async def` 路由里也会占住事件循环。下面分别用每页 40 ms 的异步等待和每页 60 ms 的同步阻塞代替读库，比较调用位置和何时让出。示例使用 CPython 3.11.13、FastAPI 0.128.0、Starlette 0.47.2 和 AnyIO 4.12.1。

## 协程什么时候让出事件循环？

调用 `async def` 函数先得到一个 coroutine (协程) 对象，记录待执行的函数。处理请求的 Task (任务) 由 event loop (事件循环) 调度，在这条线程上推进协程。以 asyncio 的异步读取为例，遇到未完成的 Future (异步结果对象) 时，Task 暂停，循环就可以处理已经就绪的 `/health`，随后等读页完成再恢复 Task。若等待的结果已经就绪，`await` 可以直接继续。

对照图的两条路径，先看第 1 页在等什么。异步版本的任务把事件循环让出来，`/health` 有机会在第 1 页到达前返回。同步版本在同一条线程内用 `time.sleep()` 模拟阻塞驱动，三次调用之间也没有让出点。若 `/health` 在这期间就绪，它得等三页都返回。长时间的同步计算也会这样占住事件循环。

![同一个事件循环上，读页在等待时能否推进健康检查](resources/python-async-await-scheduling.svg)

## FastAPI 里各种写法在哪里执行？

| 写法 | 执行位置 | 要注意什么 |
| --- | --- | --- |
| 在 `async def` 里 `await` 原生异步数据库或 HTTP API | 调用和恢复都在事件循环线程，等待未完成 I/O 时 Task 可挂起 | 这是报表分页的主路径 |
| 在 `async def` 里直接调用同步辅助函数 | 事件循环线程 | FastAPI 不会拦截你自己调用的普通函数，整个循环被占住 |
| 把由框架调用的路由或依赖声明为 `def` | FastAPI/Starlette 通过 AnyIO 的工作线程执行 | 线程容量有限，超出的调用排队等待 |
| 在异步路由里用 `asyncio.to_thread()` 运行短时阻塞 I/O | asyncio 默认 executor (执行器) 的线程 | 容量与 AnyIO 的限额分开配置 |
| 把纯 Python 的 CPU 密集工作交给有界进程池或独立 worker 进程 | 其他进程 | 能多核并行；要承担进程调度、序列化和内存成本 |

示例中，`/reports/acct-17` 的三页顺序读取共有 3 × 40 = 120 ms 的合成等待，分三次让出。`/blocking/acct-17` 直接调用同步函数，约 3 × 60 = 180 ms 连续占住事件循环。保留同一个同步函数时，`/offloaded/acct-17` 会把它交给 asyncio 默认 executor，`/sync-route/acct-17` 则由框架交给 AnyIO。判断同步函数走哪边，先看是谁调用。比如 `/reports/acct-17` 中的 `load_settings` 交给 `Depends`，所以由框架在线程里调用。

> [!example]- 可运行示例：四种写法
> 在同一个服务器进程里发起两条请求，先请求报表，再在它读取期间请求 `/health`，就能比较何时有机会处理健康检查。
>
> ~~~python
> import asyncio
> import time
>
> from fastapi import Depends, FastAPI
>
> app = FastAPI()
>
> async def fetch_page(account: str, page: int) -> dict[str, object]:
>     await asyncio.sleep(0.04)  # 合成的异步 I/O 等待
>     return {"account": account, "page": page}
>
> def fetch_page_sync(account: str, page: int) -> dict[str, object]:
>     time.sleep(0.06)  # 合成的同步阻塞
>     return {"account": account, "page": page}
>
> async def read_pages_async(account: str) -> list[dict[str, object]]:
>     rows = []
>     for page in range(1, 4):
>         rows.append(await fetch_page(account, page))
>     return rows
>
> def read_pages_sync(account: str) -> list[dict[str, object]]:
>     return [fetch_page_sync(account, page) for page in range(1, 4)]
>
> def load_settings() -> dict[str, str]:
>     return {"region": "demo"}
>
> @app.get("/reports/{account}")
> async def report(account: str, settings: dict[str, str] = Depends(load_settings)):
>     return {"region": settings["region"], "rows": await read_pages_async(account)}
>
> @app.get("/blocking/{account}")
> async def blocking_report(account: str):
>     return {"rows": read_pages_sync(account)}
>
> @app.get("/offloaded/{account}")
> async def offloaded_report(account: str):
>     return {"rows": await asyncio.to_thread(read_pages_sync, account)}
>
> @app.get("/sync-route/{account}")
> def sync_route(account: str):
>     return {"rows": read_pages_sync(account)}
>
> @app.get("/health")
> async def health():
>     return {"status": "ok"}
> ~~~

## 交给线程的同步代码，容量有多大？

把阻塞移出事件循环后，等待仍要占工作线程和下游连接。Starlette 的同步路由、同步依赖和部分内部操作共用 AnyIO 的 capacity limiter (容量限制器)。在示例版本的默认配置中，一次调用先借一个 token (令牌)，完成时归还，40 个令牌都借出时，下一次调用要等。调高它意味着允许更多同步调用同时使用线程和下游资源。

若同时使用 `asyncio.to_thread()`，还要另算默认 executor 的线程容量。线程数只回答有几个调用能执行，等待它们的请求仍要由入口约束。怎样分配执行与排队预算，见[异步管线的准入与背压](../services/capacity-admission-and-backpressure.md)。

## 线程能让 CPU 工作并行吗？

同步读页在线程里大部分时间在等 I/O。若改成计算报表，线程能让调用不直接占住事件循环，但默认 CPython 的 Global Interpreter Lock (全局解释器锁，GIL) 使同一进程中的普通线程通常只能轮流执行 Python 字节码。需要让纯 Python 计算用上多个核心时，可以划分任务送进有界进程池，同时把数据序列化和传输计入预算。

> [!info] 版本说明：free-threaded 构建
> CPython 3.13 起提供可选的 free-threaded (自由线程) 构建，3.14 起进入正式支持阶段（PEP 779）。它允许同一进程中的线程同时执行 Python 代码。某些扩展可能重新启用 GIL，使用前要核对依赖、共享可变状态，并用目标负载验证。本章用的是默认构建的 CPython 3.11。

## 怎样显式并发，会话怎样隔离？

健康检查可以和读页交替运行，报表请求自身仍按页等待。若下一页必须拿到上一页的游标，就保留这个顺序。若报表可以拆成互不依赖的范围，且连接预算留有余量，才值得同时发出多个查询。

把独立查询交给 `create_task()` 或 `asyncio.gather()`，事件循环才有多项查询可推进。若其中任一范围失败就无法组装报表，需要安排其他查询也收尾。默认 `gather()` 会立即传播第一处异常，其他查询此时仍可能在使用连接。Python 3.11 的 TaskGroup (任务组) 在子任务抛出非取消异常时会请求取消其余任务，并等组内任务全部退出。若各范围的成败可以分别交付，则可用 `gather(return_exceptions=True)` 等各项结算后分别处理。

在 SQLAlchemy 2.0 中，`AsyncSession` 维护一次事务的可变状态，所以上面的并发查询各用自己的会话。谁打开会话、谁结束使用，可以在各个 Task 的作用域内决定。一个完整的请求或后台 attempt 则各自借用自己的会话。连接占用如何计入容量，见[ORM 会话和连接池](../data/orm-sessions-and-connection-pools.md)。

## 吞掉 CancelledError 会怎样？

超时或停机可以调用 `Task.cancel()`。事件循环在协程接下来有机会运行时向它抛入 `CancelledError`。Task 可以在 `finally` 里清理自己已用完的资源，再让异常传播。文件或连接若还有在线程里继续使用的人，那一侧有自己的收尾条件。

`asyncio.timeout()` 要等它发起的取消以 `CancelledError` 传出作用域，才会向外报告 `TimeoutError`。如果协程捕获后正常返回，等待方看到的就是一个正常结果。在 TaskGroup 中，吞掉取消并返回的子任务也会按正常完成处理。

~~~python
import asyncio

async def swallow():
    try:
        await asyncio.sleep(1)
    except asyncio.CancelledError:
        return "cleanup done, cancellation swallowed"

async def propagate():
    try:
        await asyncio.sleep(1)
    finally:
        print("cleanup done")

async def main():
    async with asyncio.timeout(0.01):
        print(await swallow())
    print("timeout scope exited normally")

    try:
        async with asyncio.timeout(0.01):
            await propagate()
    except TimeoutError:
        print("TimeoutError")

asyncio.run(main())
~~~

CPython 3.11.13 输出 `cleanup done, cancellation swallowed`、`timeout scope exited normally`、`cleanup done`、`TimeoutError`：吞掉取消的版本让超时“消失”了；在 `finally` 里清理后让取消传播的版本，超时照常报告。

## asyncio.timeout 为什么打不断同步阻塞？

`asyncio.timeout(0.01)` 把取消回调的触发时间设在约 10 ms 后。如果作用域内直接调用 `time.sleep(0.05)`，这一条线程先被占住约 50 ms。回调到期后仍要等事件循环恢复调度。

重放时，在前一个脚本中加上 `import time`，把第二个超时块里的 `await propagate()` 换成 `time.sleep(0.05)`。阻塞结束后，直接退出 `async with` 块，或在块内执行图中的 `await` 再退出。下图对照 CPython 3.11.13 默认事件循环中 Task 与超时回调的执行顺序。

~~~mermaid
---
config:
  theme: neutral
  sequence:
    width: 132
    actorMargin: 58
    actorFontSize: 16
    messageFontSize: 16
    noteFontSize: 16
    mirrorActors: false
---
sequenceDiagram
    accTitle: 同步阻塞结束后的超时回调顺序
    accDescr: 在 CPython 3.11.13 默认事件循环中，同步阻塞结束后直接退出或执行 sleep(0)，都能先离开超时块。执行 sleep(0.001) 时，已到期的回调先运行，取消传出后抛出 TimeoutError。
    participant T as 当前 Task
    participant L as 事件循环
    Note over T,L: 约 10 ms 时超时回调到期<br/>Task 同步阻塞约 50 ms，循环还未执行回调
    alt 直接离开作用域
        T->>L: 退出时取消已到期的超时回调
        Note over T: 正常退出
    else await asyncio.sleep(0)
        T->>L: 把 Task 的恢复回调加入就绪队列
        L->>L: 到期的超时回调排到它后面
        L-->>T: 先恢复 Task
        T->>L: 退出时取消后面的超时回调
        Note over T: 正常退出
    else await asyncio.sleep(0.001)
        T->>L: 登记新计时器后挂起
        L->>L: 先执行已到期的超时回调
        L-->>T: 请求取消，恢复后抛入 CancelledError
        Note over T: 作用域外收到 TimeoutError
    end
~~~

这个对照区分了让出线程和让超时回调先运行。阻塞调用要靠它自己的截止时间或取消机制约束，和 [Node 的同步回调挡住计时器](node-event-loop-and-microtasks.md#长同步回调对计时器做了什么？)是同一个问题。

## 取消等待 to_thread 的 Task，线程会怎样？

取消一个正在等待 `asyncio.to_thread(blocking_call)` 的 Task，只是异步调用方不再等待。函数若已在线程里运行，Python 不会强行杀掉这个线程；只有还在 executor 队列里、尚未开始的工作，才可能在执行前被取消。

如果异步调用方可以先返回，就把线程使用的文件或连接交给线程内的函数打开和清理，关闭共享池的一方仍要等待线程工作收尾。需要协作停止时，可以给 `to_thread()` 的函数传一个 `threading.Event`，让它在有限的工作步骤之间检查。在 AnyIO 工作线程中也可用 `from_thread.check_cancelled()` 检查取消。

本地 Task 被取消时，远端请求也要按自己的协议确认结果。一次写入可能还没到服务端，也可能已经提交、只是响应丢失。怎样用同一幂等键重新取得权威结果，见[写请求超时后怎样查清结果](../services/deadlines-retries-and-unknown-outcomes.md)。

## yield 依赖应该何时释放资源？

直接返回 JSON 时，可以在路由函数里读完数据，关掉会话再返回。换成流式 CSV，路由返回一个 `StreamingResponse` 对象，真正读下一行的是之后运行的正文生成器。沿用原先的清理位置，会让生成器拿到已经关闭的资源。

FastAPI 把带 `yield` 的依赖用作上下文管理器。执行到 `yield` 时把打开的资源交给路由，退出依赖作用域时恢复它以执行清理。选择哪种作用域，取决于资源最后一次被使用的时刻。

- function scope (函数作用域) 通过 `Depends(scope="function")` 选择，在路由返回后、发送响应前清理。JSON 路由已经读完并组装好数据时，可以在这里归还资源。FastAPI 自 0.121.0 支持这项选择。
- 默认 request scope (请求作用域) 覆盖响应生成和发送，适合发正文时仍要读游标的流。正常完成时，应用先发最后一个 ASGI (异步服务器网关接口) `http.response.body` 事件（`more_body=False`），随后退出依赖。断开连接被框架检测并结束流时，或流抛出异常时，也沿退出路径清理。这个时点描述的是应用向服务器交付正文的进度，客户端是否收齐由网络和客户端确认。FastAPI 自 0.118.0 恢复这一默认行为。

用合成对象 `Store` 代替游标，`close()` 后读它会抛 `RuntimeError`。读图时，在每一行找出 `Store` 的最后一次读取。JSON 在路由内读完，流响应在路由返回之后仍要读取。

![找出 JSON 和流响应最后一次读 Store 的时刻，再看各作用域在哪里清理](resources/python-fastapi-yield-lifetimes.svg)

~~~python
import asyncio
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()

class Store:
    def __init__(self) -> None:
        self.closed = False

    async def read_row(self) -> bytes:
        await asyncio.sleep(0)
        if self.closed:
            raise RuntimeError("Store is closed")
        return b"acct-17,42\n"

    async def close(self) -> None:
        self.closed = True

async def get_store() -> AsyncIterator[Store]:
    store = Store()
    try:
        yield store
    finally:
        await store.close()

@app.get("/row")
async def read_row(store: Annotated[Store, Depends(get_store, scope="function")]):
    row = await store.read_row()
    return {"row": row.decode().strip()}

@app.get("/stream")
async def stream_rows(store: Annotated[Store, Depends(get_store)]):
    async def body():
        yield b"account,report_id\n"
        yield await store.read_row()

    return StreamingResponse(body(), media_type="text/csv")
~~~

用合成 `Store` 记录 ASGI 事件，`/row` 是 `open → read → close → 发送 JSON`，`/stream` 是 `open → 发送 CSV 表头 → 读取 Store → 发送正文结束 → close`。把 `/stream` 改成 function scope，`close` 会移动到 `response.start(200)` 之前。生成器先交出无需读 `Store` 的表头，直到获取数据行才读到已关闭的资源并报错。此时应用已发出状态与部分正文，最后一帧还没发。

## 下一步：需要可查询的结果时

刚才的响应把游标借到本次正文生成结束。若要让用户日后查询并下载报表，可以把结果交给持久作业生成，每次 attempt 单独借用会话和连接。怎样跨过请求生命周期，见[持久受理](../services/durable-job-acceptance-and-outbox.md)。

接下来的 [Python 支线](python-object-model.md)用一个小 CSV 说明 `yield` 如何暂停、`with` 如何退出，再讨论对象属性。之后主线回到 Node 的 `job-demo-731`，看下游写得慢时怎样[把等待传回读页的源头](stream-backpressure-and-partial-output.md)。

> [!info]- 来源
> - `async def` 返回协程、Task 等待 Future 时挂起、事件循环一次运行一个 Task：[Python 3.11, Coroutines and Tasks](https://docs.python.org/3.11/library/asyncio-task.html#coroutines)，§Coroutines、§Task Object。对照 [Task Groups](https://docs.python.org/3.11/library/asyncio-task.html#task-groups) 与 [Running Tasks Concurrently](https://docs.python.org/3.11/library/asyncio-task.html#running-tasks-concurrently) 的失败和取消规则。原调度示例于 CPython 3.11.13 重放。
> - `asyncio.timeout()` 通过取消当前 Task 实现，`asyncio.to_thread()` 在线程中运行：[Python 3.11, Coroutines and Tasks, §Timeouts、§Running in Threads](https://docs.python.org/3.11/library/asyncio-task.html#timeouts)；已开始运行的 Future 不能被 `cancel()` 终止：[concurrent.futures, `Future.cancel()`](https://docs.python.org/3.11/library/concurrent.futures.html#concurrent.futures.Future.cancel)，2026-11-12 核对。
> - 阻塞后 `sleep(0)` 的恢复与到期回调的排队顺序：[CPython v3.11.13, `tasks.py` (`Task.__step`、`__sleep0`、`sleep`)](https://github.com/python/cpython/blob/v3.11.13/Lib/asyncio/tasks.py)、[`base_events.py` (`_run_once`)](https://github.com/python/cpython/blob/v3.11.13/Lib/asyncio/base_events.py)、[`timeouts.py` (`Timeout.__aexit__`、`_on_timeout`)](https://github.com/python/cpython/blob/v3.11.13/Lib/asyncio/timeouts.py)，2026-12-03 核对并在 CPython 3.11.13 重放。
> - `to_thread()` 使用默认线程执行器，CPU 工作可用进程池：[Python 3.11, Event Loop, Executing code in thread or process pools](https://docs.python.org/3.11/library/asyncio-eventloop.html#executing-code-in-thread-or-process-pools)，2026-11-12 核对。
> - 不能强杀已运行线程，`threading.Event` 作停止信号：[Python 3.11, threading, Event objects](https://docs.python.org/3.11/library/threading.html#event-objects)；AnyIO 工作线程的 `from_thread.check_cancelled()`：[AnyIO, Working with threads, Reacting to cancellation in worker threads](https://anyio.readthedocs.io/en/stable/threads.html)，2026-11-12 核对。
> - FastAPI 的同步路由和同步依赖在线程池执行，直接调用的普通函数不受影响。四条路由在 FastAPI 0.128.0、Starlette 0.47.2、AnyIO 4.12.1 上用 ASGI 客户端重放，2026-12-03 核对。[FastAPI, Concurrency and async / await, Very Technical Details](https://fastapi.tiangolo.com/async/)
> - Starlette 用 AnyIO 运行同步端点、依赖与内部同步操作，默认 40 tokens：[Starlette, Thread Pool, Concurrency Limitations](https://starlette.dev/threadpool/#concurrency-limitations)；AnyIO 限额不影响 asyncio 默认 executor：[AnyIO, Working with threads, Adjusting the default maximum worker thread count](https://anyio.readthedocs.io/en/stable/threads.html)，2026-11-12 核对。
> - 默认 CPython 的 GIL、free-threaded 构建与扩展模块重新启用 GIL：[Python support for free threading](https://docs.python.org/3/howto/free-threading-python.html)，§Installation、§The global interpreter lock in free-threaded Python；3.14 正式支持：[PEP 779](https://peps.python.org/pep-0779/)，§Abstract，2026-11-12 核对。
> - SQLAlchemy 2.0 的 `AsyncSession` 不可在并发 Task 间共享：[Using AsyncSession with Concurrent Tasks](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#using-asyncsession-with-concurrent-tasks)，2026-11-12 核对。
> - `yield` 依赖默认 request scope，function scope 在路由返回后、响应发送前退出：[FastAPI, Dependencies with yield, Early exit and scope](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/)；scope 参数自 [FastAPI 0.121.0](https://fastapi.tiangolo.com/release-notes/#01210) 加入；上下文管理器和两处作用域边界见 [FastAPI 0.128.0, `dependencies/utils.py`](https://github.com/fastapi/fastapi/blob/0.128.0/fastapi/dependencies/utils.py#L541-L551)、[`routing.py`](https://github.com/fastapi/fastapi/blob/0.128.0/fastapi/routing.py#L97-L102)，2026-12-03 核对。
> - Starlette 0.47.2 的 `StreamingResponse` 逐块发送正文，断连或发送错误会结束流生成任务：[pinned responses.py](https://github.com/Kludex/starlette/blob/0.47.2/starlette/responses.py#L220-L278)，2026-11-12 核对；trace 不是 TCP 断线测试。
> - ASGI 最后一个 `http.response.body` 以 `more_body=False` 表示应用已发完正文：[ASGI HTTP, Response Body](https://asgi.readthedocs.io/en/stable/specs/www.html#response-body-send-event)，2026-11-12 核对。
