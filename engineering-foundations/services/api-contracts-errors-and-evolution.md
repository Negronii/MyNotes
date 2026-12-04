# 怎样让调用方可靠地判断 API 的成功、失败和变化？

读取报表 42 时，调用方可以从状态码看出请求通过或被拒。要写出可靠的客户端，还得知道成功时有哪些字段、失败时该重新登录还是改参数，以及这些约定改版后是否仍成立。本章用读取报表和创建命名视图两次操作，把这些判断变成能核对的契约。

## 契约约定什么

HTTP 提供通用的方法和状态语义（见[第一章](http-semantics-and-transport.md)）；API 契约在其上约定领域输入、表示结构、错误类别、分页规则和兼容政策。契约有几层载体：说明文档、代码里的类型、OpenAPI 描述和运行中的实现。它们彼此独立，写出 schema（结构模式）不证明部署的行为符合它，后文专门讲怎样核对。

沿用[主线四的报表读取案例](http-semantics-and-transport.md#案例：账户报表服务里的一次读取)。API 为报表定义了两种明确的 JSON 形状：

- **详情表示**：`GET /v1/accounts/acct-17/reports/42` 返回，带强 ETag `"report-42-v7"`，必有 `id`、`title`、`status`、`delivery`；可选的 `note` 没有值时省略，不输出 JSON `null`。

  ~~~json
  {"id":42,"title":"Service health","status":"ready","delivery":{"channel":"email","recipients":["reader@example.test"]},"note":"Draft"}
  ~~~

- **摘要表示**：集合列表里的每一项，只有 `id`、`title`、`status`。列表怎样分页、怎样给出结束信号，见[键集分页章](../data/keyset-pagination-and-snapshots.md)。

要观察只读接口上看不到的写入冲突，再给报表加一个命名视图。`POST /v1/accounts/acct-17/views` 接收 `{"name":"Weekly","reportId":42}`，把名字 `Weekly` 和目标报表 42 保存成可单独访问的资源。名称原样最多 60 个字符，去掉首尾空白后须有内容，同一账户按不区分大小写的规则保持唯一。成功时回 `201 Created`，`Location` 给出新视图的地址。受理一个还没做完的作业会回另一种状态。见[201 和 202 承诺的是不同的事](durable-job-acceptance-and-outbox.md#201%20和%20202%20承诺的是不同的事)。

## 错误正文：Problem Details

只用 HTTP 状态码，客户端知道这一类请求失败了。例如 `409` 能表示视图名重复，也能表示别种状态冲突，无法据此决定该提示改名还是重读资源。返回自由文本能告诉人原因，程序解析文案却会受改写或翻译影响。本 API 保留状态码，再用 RFC 9457 的 Problem Details 统一错误结构，媒体类型为 `application/problem+json`。服务要维护稳定类型和扩展字段。已有稳定错误码、且调用双方受同一套契约约束时，可以继续用原结构。

~~~http
HTTP/1.1 409 Conflict
Content-Type: application/problem+json

{"type":"https://api.reports.example.test/problems/duplicate-name","title":"View name already exists","status":409,"detail":"Choose another name."}
~~~

- **程序依赖 `type`。** 调用方按稳定的 `type` URI 或约定的扩展错误码分支，不解析给人看的 `title` 和 `detail`。改 `type` 等于改契约。
- **服务生成的 `status` 与它发出的 HTTP 状态一致。** 上例两处都是 `409`。客户端收到响应后，仍用 HTTP 状态行判定通用结果，再用 `type` 判定具体原因。
- **扩展字段放机器需要的细节。** 例如校验失败时用 `errors` 列出字段路径和稳定错误代码。
- **不泄漏内部信息。** 不回显秘密、异常栈或 SQL 文本。

## 多个错误同时成立时先报哪个

设 `user-29` 向 `acct-17` 提交 `POST /views`，用 `text/plain` 发送不完整的正文 `{`。下图展示请求会在哪一关停下，以及保持正文不变、先换成 `user-17` 再改用 `application/json` 时，各会暴露哪个错误。

~~~mermaid
---
config:
  theme: neutral
  themeVariables:
    fontSize: 16px
  flowchart:
    nodeSpacing: 42
    rankSpacing: 20
    padding: 8
    wrappingWidth: 250
---
flowchart TD
    accTitle: POST /views 的检查顺序
    accDescr: 依次检查认证、账户、媒体类型、JSON 和字段。正文通过校验后才按 reportId 检查目标报表，保存视图时按账户裁决名称是否重复。
    Auth["验证凭据"]
    Auth -->|有效| Account["查路径中账户的成员关系"]
    Auth --> E401["401 · 无有效凭据"]
    Account -->|通过| Media["检查 Content-Type"]
    Account --> E404a["404 · 账户不可见"]
    Media -->|application/json| Parse["解析 JSON 并校验字段"]
    Media --> E415["415 · 媒体类型不受支持"]
    Parse -->|字段合规| Report["按该账户和 reportId 查报表"]
    Parse --> E400["400 · JSON 语法无效<br/>422 · 字段不合规"]
    Report -->|可见| Name["保存视图，按账户裁决重名"]
    Report --> E404b["404 · 报表不可见"]
    Name -->|保存成功| Created["201 + Location"]
    Name --> E409["409 · 名称重复"]
    E401 ~~~ E404a ~~~ E415 ~~~ E400 ~~~ E404b ~~~ E409
    classDef rejected fill:MistyRose,stroke:IndianRed
    classDef created fill:HoneyDew,stroke:SeaGreen
    class E401,E404a,E415,E400,E404b,E409 rejected
    class Created created
~~~

原请求在账户检查处得到隐藏式 `404`。换成 `user-17` 后，媒体类型检查返回 `415`。改用 `application/json` 后才会解析同一份正文，回 `400`。

如果对象 ID 已在路径上且合法，就能和账户一起核对可见性及动作权限。无权查看报表 42 时，过时的 `If-Match` 也不能改变隐藏式 `404`。对已可见对象缺少动作权限，见[授权章](per-request-authorization.md#隐藏式%20404%20还是%20403)的 `403` 政策。字段级校验与版本条件若都依赖正文，先后顺序由端点约定。

会受理异步作业的端点还有准入拒绝（`429` 速率令牌不足、`503` 等待槽已满，见[容量章](capacity-admission-and-backpressure.md#准入、背压与拒绝怎样对应到响应？)）。请求先通过这个端点的认证、授权和输入检查，再做幂等裁决。只有新意图才竞争额度，所以同键同指纹的重放即使赶上额度耗尽，也照常返回原 job 的当前状态。令牌和等待槽同时不足时先报 `429`。

RFC 9110 对条件请求规定了一条判断方法。先设想去掉 `If-Match` 等条件，如果服务能在处理正文前就确定会返回 `2xx`、`412` 以外的状态，例如 `404` 或 `415`，就按这个原本的结果回应。真正写入时，仍要由同一次原子操作裁决版本和并发更新。

## 常见失败映射到哪个状态码

下表是本 API 的映射政策。它不是所有服务都必须采用的唯一一张表，但一旦公开，就是调用方可以依赖的契约：

| 条件 | 结果 | 约定与链接 |
| --- | --- | --- |
| 报表存在，身份与资源权限都通过 | `200` + 详情表示 | — |
| 缺少有效凭据，即使 ID 不是整数 | `401` | 带 `WWW-Authenticate`，例如 `Bearer realm="reports"` |
| 对象不存在，或主体无权看到；即使带陈旧 `If-Match` | `404` | 两种情况 `type` 与详情相同；与 `403` 的取舍见[授权章](per-request-authorization.md#隐藏式%20404%20还是%20403) |
| 对象可见，但缺少某个动作的权限 | `403` | 同上 |
| JSON 语法无效，例如正文 `{` | `400` | 说明内容无法解析 |
| `Content-Type` 不受端点支持 | `415` | 补丁类端点用 `Accept-Patch` 公布接受的格式；创建视图只收 `application/json` |
| 能解析，但字段值、路径 ID 或范围不合契约 | `422` | 指出字段路径和错误代码；本 API 把非整数路径 ID 也归为 `422` |
| 与当前状态冲突，例如视图重名 | `409` | 告诉调用方怎样刷新或解决冲突 |
| `If-Match` 不匹配或是弱标签 | `412` | 见[条件写章](conditional-updates-and-etags.md#412%20和%20428%20各说明什么) |
| `If-Match` 语法错误，或端点不接受的 `*` 与标签列表 | `400` | 同上 |
| 缺少端点要求的 `If-Match` | `428` | 同上；`428` 响应不得被缓存 |
| 超过调用额度 | `429` | 可附 `Retry-After`；不得被缓存；准入与额度见[容量章](capacity-admission-and-backpressure.md) |
| 暂时不能处理 | `503` | 同上 |
| 未预期的服务端错误 | `500` | 只给稳定的机器类别；写入结果未知时按幂等契约查询，见[未知结果章](deadlines-retries-and-unknown-outcomes.md) |

`422 Unprocessable Content` 的含义是“内容语法能理解，但其中的指令无法处理”。本 API 据此把畸形 JSON 归为 `400`，把能解析但字段不合规的正文归为 `422`；把非整数路径 ID 也映射为 `422`，是本 API 额外的约定。

## OpenAPI 描述与运行时是否一致

人读的端点文档可以先写几个代表性报文。客户端生成和契约核验却要知道完整形状，例如 `note` 可以省略还是必须出现，创建响应是否带 `Location`。OpenAPI 把这些约定连同路径、参数、媒体类型和错误响应写成机器可读的描述。框架可从模型生成一部分结构，维护者仍要补异常处理器产生的响应，并核对描述与部署行为。单个内部脚本只需读少量稳定端点时，样例可能已足够。

核对时从同一请求出发，比对描述与实际 HTTP 响应。比如请求创建 `Weekly`，除了 `201`，还要能从响应里读到文档承诺的 `Location`。描述也要区分可省略的 `note` 与必返回但允许为 `null` 的分页结束游标。字段形状和约束看 schema，实际是否按媒体类型、认证与授权拒绝请求，则要给部署的处理器发请求核对。

例如契约要求视图名至少有一个非空白字符。生成的 schema 用 `pattern: '\S'`，客户端可以用 ECMAScript 正则执行这条规则。下面的 FastAPI 示例在运行时先用 Python 的 `str.strip()` 判空，再做模型校验。这两条路径对部分字符的判定相反。

| 输入字符 | ECMAScript 正则 `\S` | Python `str.strip()` 后 | 结果 |
| --- | --- | --- | --- |
| `U+0085`（NEL） | 匹配，schema 通过 | 被去掉，变成空串，运行时拒绝 | 不一致 |
| `U+FEFF`（BOM） | 不匹配，schema 拒绝 | 不被去掉，运行时通过 | 相反方向不一致 |

只测普通空格和长度边界时会漏掉这两种输入。若客户端要在请求发出前执行同一个规则，双方就要明确使用哪套空白字符定义，并用这些反例核对。

## 实例：用 FastAPI 复现契约

下面的复现用与正文相同的数据：账户 `acct-17` 的报表 42（`Service health`，ETag `"report-42-v7"`），`acct-29` 的 `user-29`，以及不存在的报表 43。它演示三件事：

- **检查顺序。** 最外层的 `APIRoute.get_route_handler()` 会在解析参数和正文前检查凭据、路径上的账户和媒体类型。视图正文通过校验后，`create_view` 才能拿到 `reportId`、查报表并判定是否重名。
- **错误映射。** `RequestValidationError` 中类型为 `json_invalid` 的映射为 `400`，其余映射为 `422` 并列出字段路径；视图名的前置校验器先检查原始长度，再去首尾空白。
- **文档核对。** 用 `TestClient` 断言状态码与正文，再断言 `app.openapi()` 为每个操作声明了对应的错误响应、`Location` 头和请求媒体类型。

示例用固定 token 表模拟认证结果，用账户成员表和账户内的报表字典模拟可见性。运行时断言和 OpenAPI 断言放在同一个 `check()` 中，方便拿同一操作的两份结果对照。

> [!example]- FastAPI 契约复现（FastAPI 0.128.0、Pydantic 2.11.7、Starlette 0.47.2、httpx 0.28.1，生成 OpenAPI 3.1.0）
>
> ~~~python
> from typing import Any, Literal
>
> from fastapi import APIRouter, FastAPI, Request, Response
> from fastapi.exceptions import RequestValidationError
> from fastapi.responses import JSONResponse
> from fastapi.routing import APIRoute
> from fastapi.testclient import TestClient
> from pydantic import BaseModel, Field, field_validator
>
> PROBLEM_BASE = "https://api.reports.example.test/problems/"
> TOKENS = {"token-user-17": "user-17", "token-user-29": "user-29"}   # 代替真实令牌验证
> MEMBERS = {("acct-17", "user-17"), ("acct-29", "user-29")}
>
>
> class Delivery(BaseModel):
>     channel: Literal["email", "download"]
>     recipients: list[str] | None = None
>
>
> class ReportDetail(BaseModel):
>     id: int
>     title: str
>     status: str
>     delivery: Delivery
>     note: str | None = None          # 无值时省略，不输出 null
>
>
> class CreateView(BaseModel):
>     name: str = Field(min_length=1, max_length=60, pattern=r"\S")
>     reportId: int
>
>     @field_validator("name", mode="before")
>     @classmethod
>     def normalize_name(cls, value: Any) -> Any:
>         if isinstance(value, str):
>             if len(value) > 60:      # 先查原始长度，再去首尾空白
>                 raise ValueError("name must be at most 60 characters before trimming")
>             if not value.strip():
>                 raise ValueError("name must contain a non-whitespace character")
>             return value.strip()
>         return value
>
>
> class View(BaseModel):
>     id: int
>     name: str
>     reportId: int
>
>
> class Problem(BaseModel):
>     type: str
>     title: str
>     status: int
>     detail: str
>     errors: list[dict[str, str]] | None = None
>
>
> class ApiProblem(Exception):
>     def __init__(self, status, kind, title, detail, headers=None):
>         self.status, self.kind, self.title, self.detail = status, kind, title, detail
>         self.headers = headers
>
>
> def problem(status, kind, title, detail, headers=None, **extensions):
>     response_headers = dict(headers or {})
>     if status in (401, 403, 404):
>         response_headers["Cache-Control"] = "private, no-store"
>     return JSONResponse(
>         status_code=status, media_type="application/problem+json", headers=response_headers,
>         content={"type": PROBLEM_BASE + kind, "title": title, "status": status,
>                  "detail": detail, **extensions},
>     )
>
>
> NOT_VISIBLE = ("not-found", "Report not found", "No report is visible under this identifier.")
>
>
> class ContractRoute(APIRoute):
>     """在 FastAPI 解析参数和正文之前，按契约顺序做认证、可见性与媒体类型检查。"""
>
>     def get_route_handler(self):
>         handler = super().get_route_handler()
>
>         async def ordered_checks(request: Request):
>             auth = request.headers.get("authorization", "")
>             subject = TOKENS.get(auth.removeprefix("Bearer ")) if auth.startswith("Bearer ") else None
>             if subject is None:
>                 raise ApiProblem(401, "unauthenticated", "Authentication required",
>                                  "Send a valid bearer token.",
>                                  headers={"WWW-Authenticate": 'Bearer realm="reports"'})
>             if (request.path_params.get("account_id"), subject) not in MEMBERS:
>                 raise ApiProblem(404, *NOT_VISIBLE)
>             if request.method == "POST":
>                 media = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
>                 if media != "application/json":
>                     raise ApiProblem(415, "unsupported-media-type", "Unsupported media type",
>                                      "Send this resource using application/json.")
>             return await handler(request)
>
>         return ordered_checks
>
>
> def doc(description):
>     return {"description": description,
>             "content": {"application/problem+json": {"schema": Problem.model_json_schema()}}}
>
>
> reports = {("acct-17", 42): ReportDetail(
>     id=42, title="Service health", status="ready",
>     delivery=Delivery(channel="email", recipients=["reader@example.test"]), note="Draft")}
> views: dict[tuple[str, int], View] = {}
> next_view_id = 1
>
> app = FastAPI()
> router = APIRouter(prefix="/v1/accounts/{account_id}", route_class=ContractRoute)
>
>
> @app.exception_handler(ApiProblem)
> async def on_api_problem(request: Request, exc: ApiProblem):
>     return problem(exc.status, exc.kind, exc.title, exc.detail, headers=exc.headers)
>
>
> @app.exception_handler(RequestValidationError)
> async def on_validation(request: Request, exc: RequestValidationError):
>     errors = exc.errors()
>     if any(e.get("type") == "json_invalid" for e in errors):
>         return problem(400, "malformed-json", "Malformed JSON", "Send a syntactically valid JSON body.")
>     fields = [{"field": ".".join(str(p) for p in e["loc"]), "code": "invalid_value"} for e in errors]
>     return problem(422, "validation", "Request validation failed",
>                    "Correct the fields listed in errors and resubmit.", errors=fields)
>
>
> @router.get("/reports/{report_id}", response_model=ReportDetail, response_model_exclude_none=True,
>             responses={401: doc("Missing or invalid credentials"), 404: doc("Report not visible"),
>                        422: doc("Report ID is not an integer")})
> async def get_report(account_id: str, report_id: int, response: Response):
>     report = reports.get((account_id, report_id))
>     if report is None:
>         raise ApiProblem(404, *NOT_VISIBLE)
>     response.headers["ETag"] = f'"report-{report_id}-v7"'
>     return report
>
>
> @router.post("/views", status_code=201, response_model=View,
>              responses={201: {"description": "View created",
>                               "headers": {"Location": {"schema": {"type": "string"}}}},
>                         400: doc("Malformed JSON body"), 401: doc("Missing or invalid credentials"),
>                         404: doc("Account or report not visible"), 409: doc("View name already exists"),
>                         415: doc("Content-Type must be application/json"),
>                         422: doc("Invalid view fields")})
> async def create_view(account_id: str, payload: CreateView, response: Response):
>     global next_view_id
>     if (account_id, payload.reportId) not in reports:
>         raise ApiProblem(404, *NOT_VISIBLE)
>     if any(a == account_id and v.name.casefold() == payload.name.casefold() for (a, _), v in views.items()):
>         raise ApiProblem(409, "duplicate-name", "View name already exists", "Choose another name.")
>     view = View(id=next_view_id, name=payload.name, reportId=payload.reportId)
>     views[(account_id, view.id)] = view
>     response.headers["Location"] = f"/v1/accounts/{account_id}/views/{view.id}"
>     next_view_id += 1
>     return view
>
>
> app.include_router(router)
>
>
> def check():
>     c = TestClient(app)
>     u17 = {"Authorization": "Bearer token-user-17"}
>     u29 = {"Authorization": "Bearer token-user-29"}
>     base = "/v1/accounts/acct-17"
>
>     ok = c.get(f"{base}/reports/42", headers=u17)
>     assert ok.status_code == 200 and ok.headers["etag"] == '"report-42-v7"'
>     assert ok.json()["title"] == "Service health" and ok.json()["note"] == "Draft"
>
>     missing = c.get(f"{base}/reports/43", headers=u17)
>     hidden = c.get(f"{base}/reports/42", headers=u29)
>     assert missing.status_code == hidden.status_code == 404
>     assert missing.json() == hidden.json()                     # 不存在与跨账户不可区分
>     assert missing.headers["content-type"].startswith("application/problem+json")
>     assert missing.headers["cache-control"] == hidden.headers["cache-control"] == "private, no-store"
>
>     anon = c.get(f"{base}/reports/not-an-integer")
>     assert anon.status_code == 401 and anon.headers["www-authenticate"] == 'Bearer realm="reports"'
>     assert c.get(f"{base}/reports/not-an-integer", headers=u29).status_code == 404
>     assert c.get(f"{base}/reports/not-an-integer", headers=u17).status_code == 422
>
>     post = lambda body, media="application/json", h=u17: c.post(
>         f"{base}/views", content=body, headers={**h, "Content-Type": media})
>     assert post("{", "text/plain").status_code == 415          # 415 先于 400
>     assert post("{", "text/plain", u29).status_code == 404      # 可见性先于 415
>     assert post("{").status_code == 400
>     assert post('{"name":"   ","reportId":42}').status_code == 422
>     assert post('{"name":"' + " " * 61 + 'x","reportId":42}').status_code == 422
>     created = post('{"name":" Weekly ","reportId":42}', "Application/JSON; charset=UTF-8")
>     assert created.status_code == 201 and created.json() == {"id": 1, "name": "Weekly", "reportId": 42}
>     assert created.headers["location"] == "/v1/accounts/acct-17/views/1"
>     duplicate = post('{"name":"weekly","reportId":42}')
>     assert duplicate.status_code == 409 and duplicate.json()["type"] == PROBLEM_BASE + "duplicate-name"
>     assert post('{"name":"Other","reportId":43}').status_code == 404
>
>     spec = app.openapi()
>     get_op = spec["paths"]["/v1/accounts/{account_id}/reports/{report_id}"]["get"]
>     post_op = spec["paths"]["/v1/accounts/{account_id}/views"]["post"]
>     assert {"401", "404", "422"} <= set(get_op["responses"]) and "409" not in get_op["responses"]
>     assert {"400", "401", "404", "409", "415", "422"} <= set(post_op["responses"])
>     assert "Location" in post_op["responses"]["201"]["headers"]
>     assert set(post_op["requestBody"]["content"]) == {"application/json"}
>     name = spec["components"]["schemas"]["CreateView"]["properties"]["name"]
>     assert (name["minLength"], name["maxLength"], name["pattern"]) == (1, 60, r"\S")
>     print("GET 42 -> 200 + ETag; 43 and cross-account -> identical 404; no token -> 401 before 422")
>     print("POST views: 404 > 415 > 400 > 422; 201 + Location; duplicate -> 409")
>     print("OpenAPI", spec["openapi"], "declares per-operation errors, Location and media type")
>
>
> check()
> ~~~
>
> 运行输出：
>
> ~~~text
> GET 42 -> 200 + ETag; 43 and cross-account -> identical 404; no token -> 401 before 422
> POST views: 404 > 415 > 400 > 422; 201 + Location; duplicate -> 409
> OpenAPI 3.1.0 declares per-operation errors, Location and media type
> ~~~

## 返回的链接能替客户端做什么

客户端可以按文档把报表 ID 拼进固定的 URL。调用端和 API 一起发布时，这种做法直接。如果详情路径独立更改，旧客户端就得更新。Hypermedia as the Engine of Application State (超媒体作为应用状态引擎，HATEOAS) 让客户端从表示里发现可用的后续操作。下面给详情表示加一个 `links` 扩展示例。双方约定 `self` 表示详情地址、`export` 表示导出入口，服务端就可以在保持关系语义的前提下换地址。

~~~json
{
  "id": 42,
  "links": [
    { "rel": "self", "href": "/v1/accounts/acct-17/reports/42" },
    { "rel": "export", "href": "/v1/accounts/acct-17/reports" }
  ]
}
~~~

这个 `links` 数组是本 API 自定的结构，不是通用的 HTTP 链接编码。链接能否被程序使用，取决于几个前提：

- **关系名要有定义。** 只有媒体类型或 API 契约规定了 `self`、`export` 的含义，客户端才能据此操作；给任意 JSON 加一个 `href` 字段，不会自动带来这些语义。
- **只有安全导航适合直接跟随。** `self` 可以渲染成普通链接。`export` 只给了 `href`，没说用什么方法、带什么正文；有副作用的操作要按契约声明的 affordance（操作描述）发送，不能伪装成 `<a>`。
- **异源链接不盲目跟随。** 只有契约允许时才跟随异源地址，也不能把当前站点的认证信息附到异源请求上。
- **链接不配置前端路由。** 单页应用可以用路由接管内部导航，但路由按自己的加载和历史规则工作，服务端返回链接不会自动配置它。

~~~tsx
type ApiLink = { rel: string; href: string };
type Report = { id: number; links: ApiLink[] };

function ReportDetailsLink({ report }: { report: Report }) {
  const self = report.links.find(link => link.rel === "self");
  return self ? <a href={self.href}>查看报表详情</a> : null;
}
~~~

## 兼容演进需要显式政策

把上节的 `links` 发布为可选字段时，忽略未知字段的旧客户端仍能使用原来的详情字段，严格解码器却可能直接拒绝新表示。兼容政策要写明调用方可以依赖哪些变化规则。

- **通常兼容**：新增可选的响应字段，对忽略未知字段的客户端无害；但严格解码器或生成的客户端代码可能拒绝它。
- **可能破坏调用方**：删除字段，改变字段类型或含义，把可选请求字段改为必填，改变 Problem `type`，调整分页结束信号。

做法是公开兼容政策，检查重要调用方，为不兼容的变更安排版本切换或迁移窗口。没有唯一强制的版本化方案。数据库结构变更与新旧版本并存时的 expand/contract 做法，见[新版本怎样逐步放量，出问题时能撤回什么？](../practice/canary-rollout-and-rollback.md)。

## 下一步：两个人同时改报表 42 会怎样？

读取详情时，调用方还会拿到 v7 的 ETag。接下来两位编辑者都从这份详情开始修改。下一章说明服务怎样在写入时使用这个标签，以及客户端收到 `412` 或 `428` 时能做什么。见[两个客户端同时修改同一资源时，API 怎样防止互相覆盖？](conditional-updates-and-etags.md)。

> [!info]- 来源
> - Problem Details 的 `type`、`title`、`status`、`detail` 与扩展字段（“错误正文”）：[IETF RFC 9457, Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457.html)，2023-07，§3–§4。正文 `status` 与生成方发出的 HTTP 状态一致，见 §3.1.2。
> - `400`、`401` 质询、`403`、`404`、`409`、`415`、`422` 的语义，条件请求的评估优先级（“多个错误同时成立时先报哪个”“常见失败映射到哪个状态码”）：[IETF RFC 9110, HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)，2022-06，§11.6.1、§13.2.1–§13.2.2、§15.5；`428` 与 `429` 及二者不得缓存：[IETF RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html)，2012-04，§3–§4；核对于 2026-11-12。
> - 操作、参数、媒体类型、响应与 schema 的接口描述（“OpenAPI 描述与运行时是否一致”）：[OpenAPI Specification v3.2.1](https://spec.openapis.org/oas/v3.2.1.html)，2026-09-10，§4–§5；核对于 2026-11-12。复现环境生成的是 OpenAPI 3.1.0，以 `app.openapi()['openapi']` 为准。
> - ECMAScript 与 Python 空白集合的差异：本机 Node v26.13.1 与 Python 3.11.13 实测 `U+0085`、`U+FEFF` 两个字符，核对于 2026-11-26。
> - FastAPI 请求模型、响应模型、自定义错误处理与 `APIRoute.get_route_handler()`（“实例”）：[Request Body](https://fastapi.tiangolo.com/tutorial/body/)、[Response Model](https://fastapi.tiangolo.com/tutorial/response-model/)、[Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/)、[Custom Request and APIRoute](https://fastapi.tiangolo.com/how-to/custom-request-and-route/)；Pydantic 2.11 的前置校验器与 JSON Schema：[Validators](https://docs.pydantic.dev/2.11/concepts/validators/)、[JSON Schema](https://docs.pydantic.dev/2.11/concepts/json_schema/)；官方文档核对于 2026-11-12。复现代码在 FastAPI 0.128.0、Pydantic 2.11.7、Starlette 0.47.2、httpx 0.28.1 上运行通过。
> - 超媒体约束（“返回的链接能替客户端做什么”）：[Roy T. Fielding, Architectural Styles and the Design of Network-based Software Architectures](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm)，2000，§5.1.5。
