# Python 的名字、对象和属性按什么规则工作？

[上一章](python-asyncio-and-fastapi.md)把一个打开的资源经 `yield` 交给路由，又在退出时清理。这里缩小到一个同步 Python 脚本，先看传出去的是哪个对象、代码何时从 `yield` 继续，以及资源关闭后已经读出的数据还在不在。然后用同一份报表解释点号读写怎样找到实际的属性。

脚本从一个合成 CSV 收集状态为 `ready`、数量为正的事件，为 `Report("November", rows)` 准备行列表。先挑第一条事件说明列表引用，接着按原顺序读文件。讲属性查找时，再用筛出的两条事件构造一个新报表，为 `title` 加上去空格和非空验证。各段在 CPython 3.11.13 上运行。

## 名字、对象与资源

### 名字绑定到什么，修改会被谁看到？

调用方把 `source_rows` 交给 `Report` 以后，再给列表里的事件加标签，报表会看到吗？Python 赋值会把名字或属性绑定到对象本身。多个入口指向同一个对象，就形成 aliasing (别名)。下面用 `is` 检查 object identity (对象身份)，先确定哪些入口真的指向同一个列表，再看哪些修改会跟着共享。

~~~python
class Report:
    def __init__(self, title, rows):
        self.title = title
        self.rows = rows

source_rows = []
report = Report("November", source_rows)
rows_alias = report.rows
print(report.rows is source_rows, rows_alias is source_rows)   # True True

report.rows.append({"id": "evt-1", "tags": ["new", "priority"]})
rows_alias[0]["tags"].append("reviewed")
copied_rows = report.rows.copy()
copied_rows[0]["tags"].append("shared")
print(report.rows[0]["tags"])   # ['new', 'priority', 'reviewed', 'shared']

rows_alias = []
print(len(report.rows))         # 1
~~~

`self.rows = rows` 把参数所指的列表存进实例的 `__dict__`（普通实例属性的字典）。图停在 `rows_alias = []` 之前。从 `report.rows` 和 `copied_rows` 出发，能看到两个不同的外层列表如何指向同一个事件字典，再一起到达 `tags`。shallow copy (浅拷贝) 就是新建外层容器，保留成员所指向的对象。只想独立修改标签时，要复制或重建到标签这一层。需要隔离整棵对象图时，可以用 `deepcopy`。最后的 `rows_alias = []` 只改了这一处名字的绑定，原报表仍含 1 行。

![比较两条通往同一个标签列表的引用，快照取在 rows_alias 改绑之前](resources/python-object-aliases.svg)

函数调用会在自己的 namespace (命名空间) 里建立局部参数。原地改传入的列表，调用方能看到。给参数改绑新列表，调用方的绑定保持原样。若希望两份报表分别收集记录，默认参数写成 `[]` 会让未传列表的调用都用同一个对象，因为这个表达式在执行 `def` 时只求值一次。

~~~python
def unsafe_add(item, items=[]):
    items.append(item)
    return items

print(unsafe_add("first"), unsafe_add("second"))   # ['first', 'second'] ['first', 'second']

def add(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items

print(add("first"), add("second"))                 # ['first'] ['second']
~~~

两次 `unsafe_add` 返回同一个默认列表。等 `print` 开始执行时，第二次调用已把 `"second"` 加进去了，因此两边都打印两项。`add` 则在每次缺省调用时新建列表。如果 `None` 也是有效输入，可以用独立的 sentinel (哨兵值) 表示“未提供”。

> [!info]- 对象的身份、类型与值
> `is` 比较身份，`==` 按对象所属类型的规则比较值。`id(obj)` 在对象存续时恒定，对象销毁后可能被复用，长期业务标识要另选。不可变性也只沿当前对象判断，例如元组的元素引用固定，元素指向的列表仍可修改。
>
> CPython 3.11.13 中，两个普通空类 `A` 和 `B` 的实例内存布局兼容。对 `obj = A()` 执行 `obj.__class__ = B` 后，`type(obj) is B`，`id(obj)` 则保持原值。若布局（包括 `__slots__`）不兼容，赋值会失败。

### 生成器怎样按需交出记录？

数据很小时，可以把 CSV 读完、筛成列表再交给报表代码，列表还能反复遍历。文件变大后，第一条有效事件也要等整批读取结束，内存同时保留所有筛出的行。生成器保留同样的解析和筛选，在每次消费时推进到下一条结果。它只能沿迭代位置继续，读到后半段才发现错误也可能已经交出部分结果。

iterable (可迭代对象) 能提供 iterator (迭代器)；迭代器每次返回一个值，没有下一个值时抛出 `StopIteration`，`for` 循环自动处理这个结束信号。含有 `yield` 的函数是生成器函数：调用它只返回一个生成器对象，函数体要等 `for` 或 `next()` 要下一个值时才执行，执行到下一个 `yield` 就暂停。`list(generator)` 则一口气取完所有产出，也就失去了逐条处理的内存优势。

下面的 `ready_rows` 借用调用方打开的文件，按表头逐条解析。它用集合 `{"ready", "queued"}` 检查状态是否合法，再用字段字典组装结果。外层 `for` 每取一个结果，生成器要读到下一条满足 `status == "ready"` 且 `count > 0` 的事件才会暂停，所以可能消耗多条原始记录。例子仍把入选记录追加到列表，以便观察遇到坏数据前已经拿到了什么。

~~~python
import csv
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TextIO

def ready_rows(source: TextIO) -> Iterator[dict[str, object]]:
    reader = csv.reader(source)
    try:
        headers = next(reader)
    except StopIteration:
        return
    if headers != ["id", "status", "count", "tags", "note"]:
        raise ValueError("unexpected CSV header")
    for values in reader:
        line = reader.line_num
        if len(values) != len(headers):
            raise ValueError(f"CSV physical line {line}: wrong column count")
        fields = dict(zip(headers, values))
        status = fields["status"]
        if status not in {"ready", "queued"}:
            raise ValueError(f"CSV physical line {line}: unknown status {status!r}")
        try:
            count = int(fields["count"])
        except ValueError as error:
            raise ValueError(f"CSV physical line {line}: count must be an integer") from error
        if status == "ready" and count > 0:
            yield {**fields, "count": count, "tags": fields["tags"].split("|")}

CSV_TEXT = (
    "id,status,count,tags,note\n"
    'evt-1,ready,3,new|priority,"account\n'
    'export"\n'
    "evt-2,queued,1,backlog,skip\n"
    "evt-3,ready,2,review,year-end\n"
    "evt-4,unknown,1,bad,invalid\n"
)

rows = []
source = path = None
try:
    with TemporaryDirectory() as directory:
        path = Path(directory) / "events.csv"
        path.write_text(CSV_TEXT, encoding="utf-8")
        with path.open(encoding="utf-8", newline="") as source:
            for row in ready_rows(source):
                rows.append(row)
except ValueError as error:
    print(f"Rejected input: {error}")

print(source.closed, path.exists())
print([row["id"] for row in rows])
print(repr(rows[0]["note"]))
~~~

最后三次打印依次给出文件与路径的状态、已收集的事件 ID、第一条事件 `note` 的实际字符串。解析错误中的物理行号包括表头和字段内部的换行。

~~~text
Rejected input: CSV physical line 6: unknown status 'unknown'
True False
['evt-1', 'evt-3']
'account\nexport'
~~~

图上方是每次请求共有的路径，下方才展开这个文件的三次请求。看第二次请求为什么读了两条、只交出一条，再看第三次报错时前两次交出的值去了哪里。

![三次 next() 驱动同一个 CSV 生成器，最后一次出错时分开看资源和已交出的事件](resources/python-report-pipeline.svg)

1. 第一次请求：读表头，再取到占物理行 2–3 的 `evt-1`（`note` 字段含换行）。它满足条件，生成器 `yield`，循环把它追加到 `rows`。
2. 第二次请求：取到合法但状态为 `queued` 的 `evt-2`，不满足条件，生成器继续取下一条，`yield` 满足条件的 `evt-3`。
3. 第三次请求：读到物理行 6 的 `evt-4`，状态不合法，抛出 `ValueError`，不再产出。

> [!info]- CSV 中用到的读取和容器规则
> `csv.reader.line_num` 统计已读的源文件物理行数，和记录编号分开计算。打开文件时传 `newline=""`，让 `csv` 模块处理字段内的换行。状态集合 `set` 保存不重复的元素，可用于成员检查。字段字典 `dict` 把键映射到值，自 Python 3.7 起按插入顺序迭代属于语言保证（CPython 3.6 已有这个实现行为）。

### with 清理了资源，没有撤销什么？

单个资源可以用 `try/finally` 确保关闭。文件还放在临时目录里时，要先关文件、再删目录，发生解析异常也得按这个顺序。`with` 把进入和退出交给 context manager (上下文管理器)，两个 `with` 嵌套时按由内到外的顺序退出。生成器在 `yield` 暂停，资源关闭发生在拥有它的块退出时。

上例的 `True False` 分别对应 `source.closed` 和 `path.exists()`。异常离开 `for` 后，内层关闭文件，外层的 `TemporaryDirectory` 删除临时目录，最后异常才到外层 `except`。`source` 仍指向已关闭的文件对象，`path` 也仍是一个 `Path` 值。它们现在报告的是资源退出后的状态。

`rows` 仍有之前追加的 `evt-1`、`evt-3`，因为文件和目录的退出方法只清理各自的资源。要保证结果全有或全无，可以先验证并暂存，再在合适的事务边界一次提交。

还要注意，自定义上下文管理器的 `__exit__` 可以返回真值来吞掉块内异常，也可能在清理失败时抛出新异常；错误能否到达外层 `except`，要看退出方法怎么写。本例的两个管理器都在清理成功后让原异常继续传播。资源也不应等垃圾回收再关闭，`with` 把关闭放在确定的控制流边界上。

> [!info]- 运行这些脚本时，类型提示和虚拟环境的作用
> type hint (类型提示) 帮助读者、IDE 和静态类型检查器理解预期的数据形状；Python 运行时默认不会因为实际对象不符合注解就拒绝它。上例真正拦下坏数据的是表头检查、状态判断和 `int()` 转换。
>
> 不同项目若往同一个 Python 环境装依赖，在一个项目中升级 HTTP 客户端，可能让另一个项目的旧代码不能运行。virtual environment (虚拟环境) 为每个项目保留自己的第三方包，仍由创建它时选定的 Python 版本运行。代价是每个环境单独安装依赖；只用标准库的独立脚本可以直接用已有解释器。要试下面这组 POSIX 命令，先把上面的 CSV 脚本保存为 `app.py`，再在该文件所在目录运行。
>
> ~~~sh
> python3.11 -m venv .venv
> .venv/bin/python -m pip install httpx
> .venv/bin/python app.py
> ~~~

## 属性查找与 MRO

现在把两个已入选的事件 ID 放进新定义的 `Report`，专门追普通实例的点号读写。例如读 `report.title`，要先沿 method resolution order (方法解析顺序，MRO) 找到第一个定义 `title` 的类，再判断这个定义能否接管对实例字典的访问。先用标题看这两步，随后对照普通属性、方法和查找失败。文中的代码片段使用节末完整脚本定义的对象。

### 描述符怎样接管 title 的读写？

只在 `__init__` 初始化时去空格，后续的 `report.title = "   "` 仍会写进空白标题。只有这一处时，用 `property` 给属性加 setter (设置方法) 就够了。若几个字段都要复用校验，可以把规则封装成类上的一个对象，让它处理每次点号读写。

descriptor (描述符) 是类型实现了 `__get__`、`__set__` 或 `__delete__` 的对象。点号访问从类或基类字典里找到这样的定义时，可调用它的相应方法。若把同一个对象直接存进实例字典，它就和其他值一样被取出。

`Report` 在类体内声明 `title = NonEmptyText()`。创建类时，`__set_name__` 拿到公开名 `title`，从它生成存储键 `_title`。每个实例的实际值写入各自的字典。先看拦下赋值、校验、落到存储键这三步，校验方法在类之间怎样协作留到后面。

~~~python
class NonEmptyText:
    def __set_name__(self, owner, name):        # 类创建时得知自己的属性名
        self.public_name = name
        self.storage_name = "_" + name

    def __get__(self, instance, owner=None):
        if instance is None:                     # 经类访问时返回描述符本身
            return self
        try:
            return instance.__dict__[self.storage_name]
        except KeyError:
            raise AttributeError(self.public_name) from None

    def __set__(self, instance, value):
        if not isinstance(value, str):
            raise TypeError("title must be text")
        instance.__dict__[self.storage_name] = instance.validate_title(value)
~~~

`NonEmptyText` 提供 `__set__`，因此属于 data descriptor (数据描述符)。初始化时，`self.title = title` 和之后的普通赋值都进入这个 `__set__`。它拿到 `"  November  "`，调用实例的 `validate_title` 得到 `"November"`，再写入 `report.__dict__["_title"]`。读 `report.title` 会触发 `__get__`，从同一个键取值。若从类读 `Report.title`，这里的 `__get__(None, Report)` 返回描述符自身，与直接查看 `vars(Report)["title"]` 得到的是同一个对象。

如果直接给实例字典加一个同名的 `title` 键，再通过点号读取，两个值会用到哪个？接着用普通赋值试一次空白标题，看看校验失败后旧值是否还在。

~~~python
report.__dict__["title"] = "forged"
print(report.title, report.__dict__["title"])   # November forged
try:
    report.title = "   "
except ValueError as error:
    print(error)                                # title must contain non-whitespace text
print(report.title)                             # November
~~~

直接写字典加进去的是 `title`，而点号读取优先走描述符，仍从 `_title` 得到 `November`。赋值时只有校验成功才会写入 `_title`，所以空白标题引发异常后，原值仍在。直接改存储键 `_title` 则可以绕过这项校验。

### 实例属性按什么优先级读取？

默认读取 `obj.x` 时，Python 先沿 `type(obj).__mro__` 找到第一个定义了 `x` 的类属性（下表称“类候选”）。找到候选后，才判断它有什么描述符方法，以及实例字典有没有同名键。上面的 `title` 候选在 `Report` 类里，有 `__get__` 和 `__set__`，所以走表的第一行。

| 类 MRO 找到的候选 | 实例字典有同名键 | `obj.x` 的结果 |
| --- | --- | --- |
| 有 `__get__`，且有 `__set__` 或 `__delete__`（可读的数据描述符） | 有或没有 | 调用描述符的 `__get__` |
| 有 `__get__`，没有 `__set__` / `__delete__`，属于 non-data descriptor (非数据描述符) | 有 | 返回实例字典的值 |
| 同上的非数据描述符 | 没有 | 调用描述符的 `__get__` |
| 没有 `__get__` 的类候选，包括只定义 `__set__` / `__delete__` 的描述符 | 有 | 返回实例字典的值 |
| 没有 `__get__` 的类候选 | 没有 | 返回类候选本身 |
| 没有类候选 | 有 | 返回实例字典的值 |
| 没有类候选 | 没有 | 默认查找抛 `AttributeError`，之后才尝试 `__getattr__` |

实例没有 `__dict__` 时（例如类用 `__slots__` 省去了实例字典），跳过字典这一步。用下图追 `report.title`，会在第一个判断处向右进入 getter (读取方法)。追普通的 `report.category` 则要先看实例字典里有没有覆盖类的默认值。若连类候选和实例键都没有，例如 `row_count`，就走到底部的回退入口。

![读取普通实例属性时从类 MRO、描述符和实例字典得到结果的分支](resources/python-attribute-lookup.svg)

### 赋值为什么另有一套分派？

赋值仍从同一个类候选出发，关心的是它能否接管修改。有 `__set__` 就调用它，拒绝时把异常交还调用者。只定义了 `__delete__` 的数据描述符也会拦下默认赋值，此时因为缺少 `__set__` 而抛出 `AttributeError`。类候选没有拦截时，默认赋值才写进实例字典。没有实例字典时，类可以限制实例新增哪些属性。

~~~python
class DeleteOnly:
    def __delete__(self, instance):
        pass

class Holder:
    value = DeleteOnly()

holder = Holder()
holder.__dict__["value"] = "kept"
try:
    holder.value = "new"
except AttributeError as error:
    print(type(error).__name__, error)  # AttributeError __set__
print(holder.value)                    # kept
~~~

赋值被拦截并报错，旧值不变；而读取时 `DeleteOnly` 没有 `__get__`，按读取表第四行返回实例字典里的 `kept`。

### 方法为什么会自动绑定 self？

类里定义的普通函数是非数据描述符。读取 `report.publish` 时调用函数的 `__get__`，得到一个 bound method (绑定方法)：它的 `__self__` 是 `report`，`__func__` 是类字典里的那个函数。只有放在类上、经实例读取的函数才会绑定；把函数直接存进实例字典，读出来的仍是原函数，不会自动补上 `self`。

按上面的优先级，实例字典里的同名键可先于类上的函数被读到。对单个实例做 monkey patch (运行时替换) 就利用了这一点。下面先用 `category` 看普通类默认值，再用 `publish` 对照方法被遮住前后。

~~~python
report.category = "draft"
print(report.category, Report.category)    # draft monthly

bound = report.publish
print(bound.__self__ is report, bound.__func__ is vars(Report)["publish"])   # True True
print(bound())                              # Published November (2 events)
report.__dict__["publish"] = "temporary label"
print(report.publish)                       # temporary label
del report.__dict__["publish"]
print(report.publish())                     # Published November (2 events)
~~~

### __getattribute__ 与 __getattr__ 怎样分工？

默认查找可以取出存好的标题或方法。若 `row_count` 想随 `rows` 动态计算，可以在默认查找失败时才接手。显式读取先调用 `__getattribute__`，它的默认实现就是前面的优先级表。点号访问和 `getattr(obj, "x")` 还在这个调用外包了一层，收到 `AttributeError` 后才尝试类上定义的 `__getattr__(self, name)`。

- 这个 `AttributeError` 可以来自默认查找，也可以来自重写后的 `__getattribute__`，或来自描述符的 `__get__`。
- 类没有定义 `__getattr__`，或回退方法也抛 `AttributeError`，错误传给调用方。
- 直接调用 `object.__getattribute__` 只做默认查找，不会自行调用回退。
- 重写 `__getattribute__` 会接管整条默认路径。要保留默认行为，在实现里委托给 `object.__getattribute__(self, name)`，并避免在里面用 `self.other` 读取内部状态，否则会无限递归。

~~~python
events.clear()
print(report.row_count, getattr(report, "row_count"))   # 2 2
try:
    object.__getattribute__(report, "row_count")
except AttributeError:
    print("direct object.__getattribute__: AttributeError")
print(events)        # ['__getattr__(row_count)', '__getattr__(row_count)']
~~~

普通类调用先由 `__new__` 取得实例，随后由 `__init__` 写入初始属性。为了看出 getter 已被选中却读不到值时会发生什么，下面只执行 `__new__`，实例因此缺少 `_title`。再在字典里放入一个同名的 `title` 键。

~~~python
events.clear()
incomplete = Report.__new__(Report)
incomplete.__dict__["title"] = "forged"
try:
    print(incomplete.title)
except AttributeError:
    print(events)    # ['__getattr__(title)']
~~~

getter 抛出 `AttributeError` 后，点号访问转入 `__getattr__("title")`；回退也抛错，最终仍是 `AttributeError`，字典里的伪造值没有被读出。这只用来显露查找分支，正常对象仍通过 `Report(...)` 初始化。

### MRO 怎样从多继承中算出来？

`Report` 的标题验证有两层可复用的步骤，`AuditMixin` 记日志，`NormalizeMixin` 去掉空格，最后由 `FieldBase` 拒绝空字符串。这种给类提供一部分行为的基类称为 mixin (混入类)。`Report(AuditMixin, NormalizeMixin)` 声明审计在前，两边又都继承 `FieldBase`，构成菱形。若沿审计的父链一路找，会提前进入 `FieldBase`，把只有空格的字符串当成非空。Python 用 C3 linearization (C3 线性化) 保住基类的顺序约束，把共同的基类安排一次。

记 `L(C)` 为类 `C` 的 MRO。`merge` 的前两个输入来自两个基类各自的 MRO，最后一组是 `Report` 声明的直接基类顺序。

~~~text
L(AuditMixin)     = [AuditMixin, FieldBase, object]
L(NormalizeMixin) = [NormalizeMixin, FieldBase, object]
L(Report) = [Report] + merge(
    [AuditMixin, FieldBase, object],
    [NormalizeMixin, FieldBase, object],
    [AuditMixin, NormalizeMixin],
)
~~~

每一轮依次查看这些列表的首项。若某个首项还出现在另一张表的尾部（首项之后），说明至少有一个前置类还没选到，暂时不能取它。选出第一个满足条件的类后，把它加入结果，并从所有以它开头的列表移除。

1. 选 `AuditMixin`。剩余 `[FieldBase, object]`、`[NormalizeMixin, FieldBase, object]`、`[NormalizeMixin]`。
2. `FieldBase` 是第一张表的首项，但出现在第二张表的尾部，暂时不能选；选 `NormalizeMixin`。剩余 `[FieldBase, object]`、`[FieldBase, object]` 和空表。
3. 依次选出 `FieldBase`、`object`。

把 `Report` 放在合并结果前面，得到 `Report → AuditMixin → NormalizeMixin → FieldBase → object`，可以通过 `Report.__mro__` 查看。若某轮还有剩余项却无合法候选，就抛 `TypeError`。例如 `class Bad(FieldBase, AuditMixin)` 要求先 `FieldBase`，`AuditMixin` 自己的 MRO 又要求先 `AuditMixin`，两边都找不到能先出的类。

### super() 为什么会到达另一个 mixin？

不带参数的 `super()` 从“实例实际类型的 MRO”里找到“当前方法所在的类”，再从它**后面一个类**开始查找；它不会固定跳到当前类定义时写的直接父类。

跟着 `"  November  "` 走一次。描述符调用 `Report.validate_title`，它把值传给下一站 `AuditMixin`。审计记下 `AuditMixin.before`，再沿 MRO 找到 `NormalizeMixin`。后者用 `value.strip()` 得出 `"November"`，再交给 `FieldBase` 做非空检查。检查返回后先记 `NormalizeMixin.after`，再记 `AuditMixin.after`，最后描述符把返回值写进 `_title`。图左是类声明的继承边，右边才是这次调用查找所用的顺序。

![Report 的菱形继承结构、C3 线性化结果和 super 调用顺序](resources/python-super-mro.svg)

改变直接基类的顺序，就改变了 MRO，也改变了同一套 `super()` 的执行顺序：

~~~python
class NormalizeFirst(NormalizeMixin, AuditMixin):
    pass

print([cls.__name__ for cls in NormalizeFirst.__mro__])
# ['NormalizeFirst', 'NormalizeMixin', 'AuditMixin', 'FieldBase', 'object']
events.clear()
print(NormalizeFirst().validate_title("  November  "), events)
# November ['NormalizeMixin.before', 'AuditMixin.before', 'FieldBase', 'AuditMixin.after', 'NormalizeMixin.after']
~~~

`NormalizeFirst` 只继承两个 mixin，没有 `Report.validate_title` 这一层，所以轨迹里也没有它。两个 mixin 的相对顺序随基类声明顺序改变，`super()` 的规则本身不变。

这种协作要求每层 mixin 遵守共同约定：参数形式相互兼容，并在需要链条继续时调用 `super()`；任何一层漏掉这次调用，后面的步骤都会被跳过。如果调用顺序很难讲清楚，改用显式组合对象，或直接按名字调用各个步骤，代码会更易读。

> [!example]- 本节完整可运行脚本
> ~~~python
> events = []
>
> class NonEmptyText:
>     def __set_name__(self, owner, name):
>         self.public_name = name
>         self.storage_name = "_" + name
>
>     def __get__(self, instance, owner=None):
>         if instance is None:
>             return self
>         try:
>             return instance.__dict__[self.storage_name]
>         except KeyError:
>             raise AttributeError(self.public_name) from None
>
>     def __set__(self, instance, value):
>         if not isinstance(value, str):
>             raise TypeError("title must be text")
>         instance.__dict__[self.storage_name] = instance.validate_title(value)
>
> class FieldBase:
>     def validate_title(self, value):
>         events.append("FieldBase")
>         if not value:
>             raise ValueError("title must contain non-whitespace text")
>         return value
>
> class NormalizeMixin(FieldBase):
>     def validate_title(self, value):
>         events.append("NormalizeMixin.before")
>         result = super().validate_title(value.strip())
>         events.append("NormalizeMixin.after")
>         return result
>
> class AuditMixin(FieldBase):
>     def validate_title(self, value):
>         events.append("AuditMixin.before")
>         result = super().validate_title(value)
>         events.append("AuditMixin.after")
>         return result
>
> class Report(AuditMixin, NormalizeMixin):
>     title = NonEmptyText()
>     category = "monthly"
>
>     def __init__(self, title, rows):
>         self.title = title
>         self.rows = rows
>
>     def validate_title(self, value):
>         events.append("Report.validate_title")
>         return super().validate_title(value)
>
>     def __getattr__(self, name):
>         events.append(f"__getattr__({name})")
>         if name == "row_count":
>             return len(self.rows)
>         raise AttributeError(name)
>
>     def publish(self):
>         return f"Published {self.title} ({len(self.rows)} events)"
>
> report = Report("  November  ", [{"id": "evt-1"}, {"id": "evt-3"}])
> print(Report.title is vars(Report)["title"], vars(Report)["title"].storage_name)
> print(report.title, report.__dict__["_title"])
> print(events)
>
> report.__dict__["title"] = "forged"
> print(report.title, report.__dict__["title"])
> try:
>     report.title = "   "
> except ValueError as error:
>     print(type(error).__name__, error, "|", report.title)
>
> report.category = "draft"
> print(report.category, Report.category)
> bound = report.publish
> print(bound.__self__ is report, bound.__func__ is vars(Report)["publish"], bound())
> report.__dict__["publish"] = "temporary label"
> print(report.publish)
> del report.__dict__["publish"]
> print(report.publish())
>
> events.clear()
> print(report.row_count, getattr(report, "row_count"))
> try:
>     object.__getattribute__(report, "row_count")
> except AttributeError:
>     print("direct object.__getattribute__: AttributeError")
> print(events)
>
> events.clear()
> incomplete = Report.__new__(Report)
> incomplete.__dict__["title"] = "forged"
> try:
>     incomplete.title
> except AttributeError as error:
>     print(type(error).__name__, events)
>
> class DeleteOnly:
>     def __delete__(self, instance):
>         pass
>
> class Holder:
>     value = DeleteOnly()
>
> holder = Holder()
> holder.__dict__["value"] = "kept"
> try:
>     holder.value = "new"
> except AttributeError as error:
>     print(type(error).__name__, error, holder.__dict__["value"])
> print(holder.value)
>
> print([cls.__name__ for cls in Report.__mro__])
>
> class NormalizeFirst(NormalizeMixin, AuditMixin):
>     pass
>
> print([cls.__name__ for cls in NormalizeFirst.__mro__])
> events.clear()
> print(NormalizeFirst().validate_title("  November  "), events)
>
> try:
>     class Bad(FieldBase, AuditMixin):
>         pass
> except TypeError as error:
>     print(error)
> ~~~

## 回到主线

刚才由外层 `for` 决定何时向源头取下一条，读到坏记录时已经交出去的行仍在。回到 Node 的导出流水线，这两个问题分别变成[文件写得慢时怎样暂缓读页，以及流中止后怎样处置已写出的字节](stream-backpressure-and-partial-output.md)。

> [!info]- 来源
> - 对象的身份、类型与值，可变性，不可变容器中的可变成员，不要依赖对象立即终结：[Python 3.15.2 Language Reference, Data model §3.1](https://docs.python.org/3.15/reference/datamodel.html#objects-values-and-types)，2026-11-12 核对。
> - `id()` 在对象生命周期内唯一且恒定，生命周期不重叠的对象可能复用：[Built-in Functions, `id`](https://docs.python.org/3.15/library/functions.html#id)；受限 `__class__` 赋值须布局兼容：[Data model, `__slots__`](https://docs.python.org/3.15/reference/datamodel.html#object.__slots__)，并于 CPython 3.11.13 验证（实现：[Objects/typeobject.c `compatible_for_assignment` / `object_set_class`](https://github.com/python/cpython/blob/v3.11.13/Objects/typeobject.c#L4715-L4869)）。
> - 类调用经 `__new__` 取得实例、`__init__` 初始化；名字与别名：[Data model, Basic customization](https://docs.python.org/3.15/reference/datamodel.html#classes)、[Tutorial §9.1](https://docs.python.org/3.15/tutorial/classes.html#a-word-about-names-and-objects)，2026-11-12 核对。
> - 默认参数在定义时求值：[Tutorial, Default Argument Values](https://docs.python.org/3.15/tutorial/controlflow.html#default-argument-values)；字典插入顺序自 3.7 起是语言保证：[Built-in Types, dict](https://docs.python.org/3.15/library/stdtypes.html#dict)，2026-11-12 核对。
> - 生成器函数与 `yield`：[Language Reference, Yield expressions](https://docs.python.org/3.15/reference/expressions.html#yield-expressions)；`reader.line_num` 的物理行计数与 `newline=""`：[`csv` library](https://docs.python.org/3.15/library/csv.html#csv.csvreader.line_num)，2026-11-12 核对；CSV 示例于 CPython 3.11.13 重放。
> - `with` 的进入、退出与异常传播：[Language Reference, The with statement](https://docs.python.org/3.15/reference/compound_stmts.html#the-with-statement)；文件在块退出时关闭：[`io.IOBase`](https://docs.python.org/3.15/library/io.html#io.IOBase)；临时目录退出时清理：[`tempfile.TemporaryDirectory`](https://docs.python.org/3.15/library/tempfile.html#tempfile.TemporaryDirectory)，2026-11-12 核对。
> - 运行时默认不强制注解：[`typing`](https://docs.python.org/3.15/library/typing.html)；虚拟环境隔离包并由创建命令选定解释器：[`venv`](https://docs.python.org/3.15/library/venv.html)，2026-11-12 核对。
> - 描述符的定义、须作为类属性才自动触发、`__set_name__`、实例读取优先级、函数绑定：[Python 3.15.2 Descriptor Guide](https://docs.python.org/3.15/howto/descriptor.html)，Descriptor Protocol、Invocation from an Instance、Automatic Name Notification、Functions and Methods，2026-11-12 核对。
> - `__getattribute__` 抛 `AttributeError` 时才回退到 `__getattr__`，描述符 getter 的错误也可进入回退：[Data model, Customizing Attribute Access](https://docs.python.org/3.15/reference/datamodel.html#customizing-attribute-access)；类候选与默认实例属性查找：[Data model, Custom classes](https://docs.python.org/3.15/reference/datamodel.html#custom-classes)，2026-11-12 核对。
> - CPython 3.11.13 的读取与赋值顺序（含只实现 `__delete__` 时赋值报 `__set__` 缺失）：[Objects/object.c `_PyObject_GenericGetAttrWithDict` / `_PyObject_GenericSetAttrWithDict`](https://github.com/python/cpython/blob/v3.11.13/Objects/object.c#L1242-L1438)、[Objects/typeobject.c `slot_tp_descr_set`](https://github.com/python/cpython/blob/v3.11.13/Objects/typeobject.c#L7822-L7839)。
> - C3 线性化：[Python 3.15.2 MRO HOWTO](https://docs.python.org/3.15/howto/mro.html#the-c3-method-resolution-order)；零参数 `super()` 沿实例类型 MRO 从当前类之后查找：[Built-in Functions, `super`](https://docs.python.org/3.15/library/functions.html#super)，2026-11-12 核对。
> - 第二节完整脚本（含 `Bad` 冲突例与 `holder.value` 读取）于 CPython 3.11.13 运行，输出与正文一致。
