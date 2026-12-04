# 流怎样把“慢下来”逐段传回源头，中途失败又留下什么？

回到 Node.js 的导出进程。`job-demo-731` 用默认的内置 gzip 路径，把 `acct-17` 的报表 42 压缩写到文件。小报表可以先读完所有行再压缩。改成分页后，如果读取一直快于写入，未写的数据仍会占满内存。流让写入端在积压时逐段阻住上游，代价是每段都要处理自己的缓冲和收尾。

~~~text
异步生成器（读一页，把报表行转成 CSV）
  → Readable.from() → createGzip() → createWriteStream(临时文件)
~~~

先沿这条管线看一次写入怎样减慢读取。管线结束后，协调者接手已关闭的临时文件，决定改名就位还是清理。

## write() 返回 false 意味着什么？

从正在忙的写入端看起。每次给 Writable (可写流) 交一块数据时，生产者要知道**当前块是否交出去了**，以及**下一块能不能继续交**。在正常可写的状态下，`write(chunk)` 会接收当前块，并用返回值告诉上游何时该减速。这就是 backpressure (背压) 的一处交接。

- 返回 `true`，队列还有余量，可以继续提交下一块。
- 返回 `false`，当前块已接收，排队的大小达到或超过 `highWaterMark` (缓冲阈值)。从下一块开始暂停，等 `drain` 事件再继续。
- `drain` 表示又可以提交。单块写入的完成由它自己的回调报告，整条流和文件的完成见下文。

如果流已经结束、被销毁或出错，就转入 `error`、`close` 或管线的失败处理。上面的接收和恢复规则适用于正常写入。

把报表的可写端缩成一个合成接收器，容量阈值设为 64 字节，每块用 10 ms 消化。先预测每块 22 字节时哪次提交会达到阈值，以及恢复后应该从哪一行接着写。

~~~javascript
// 保存为 write-drain.cjs；node write-drain.cjs
const { Writable } = require('node:stream');

const sink = new Writable({
  highWaterMark: 64,
  write(chunk, encoding, callback) { setTimeout(callback, 10); },
});
const rows = Array.from({ length: 6 }, (_, i) =>
  `r${String(i + 1).padStart(2, '0')},acct-17,report-42\n`);   // 每行 22 字节

let i = 0;
function writeMore() {
  while (i < rows.length) {
    const ok = sink.write(rows[i]);
    console.log(`write ${rows[i].trim()} -> ${ok}, buffered=${sink.writableLength}`);
    i++;
    if (!ok) {
      sink.once('drain', () => { console.log('drain'); writeMore(); });
      return;
    }
  }
  sink.end(() => console.log('finish'));
}
writeMore();
~~~

在 Node.js v26.13.1 上，前两行返回 `true`（缓冲 22、44 字节）。第三行照样被接收，22 × 3 = 66 字节，超过阈值才返回 `false`。等到 `drain` 后从第四行继续，正好再走一轮 22、44、66 字节。6 行共触发两次 `false` 和两次 `drain`，最后调用 `end()`，等到 `finish`。

## highWaterMark 管哪一段、按什么计量？

`highWaterMark` 是**每个队列各自**的阈值。Readable (可读流) 用它决定何时又需要向源头取块，Writable 用它决定何时要上游暂停。gzip 是 Transform (转换流)，即一类 Duplex (双工流)，有接收原始 CSV 的写侧和交出压缩块的读侧。两边各有缓冲，因为收到的一块输入可能稍后才产生输出，输出的块数也可能不同。

计量单位取决于队列里存的是什么：

- 存 Buffer 时按字节计。Writable 默认会把字符串转成 Buffer。
- 存 JavaScript 字符串时按 UTF-16 code unit (码元) 计，例如 Readable 调用了 `setEncoding()`，或 Writable 设置了 `decodeStrings: false`。
- object mode (对象模式) 下按对象个数计。`Readable.from()` 默认使用对象模式；本章明确设置 `objectMode: false`，让每行 CSV 文本按字节流处理。

刚才 66 字节已经超过 64 的阈值。做总内存预算时，还要给单个大块、驱动预取和管线之外的队列留空间。如果生产者已经在另一处把整份 CSV 装进数组，流即使暂停拉取，那份数组仍留在内存里。

## 背压怎样逐段传回源头？

用 `pipe()` 或 `pipeline()` 连起相邻的流后，数据从源头向文件走。沿下图编号从文件写侧往回看，才能判断暂停什么时候传到读页的生成器。

![从右侧文件开始，追三次背压交接，直到源头暂停取数](resources/node-stream-backpressure-and-cleanup-buffer-flow.svg)

1. 文件 Writable 的 `write(chunk)` 返回 `false`，Node 暂停它的直接上游，也就是 gzip 的读侧向文件交块。
2. gzip 继续产生的输出留在自己的读缓冲里。读缓冲积压到阈值后，gzip 延后处理新的输入，写侧的消化随之变慢。
3. gzip 的写侧还能吸收在途数据。它也达到阈值后，`Transform.write()` 返回 `false`，更上游的 Readable 也暂停向 gzip 交数据。Readable 自己的缓冲填够后，就暂停再向生成器要行。

`drain` 也逐段恢复。文件先允许 gzip 继续交块，gzip 两边逐步腾出余量，源头就能继续生产。

只向一个可写流送几块数据，可以像前面的示例那样手写 `write()` / `drain`。接上 gzip 和文件后，任一段出错都要通知其他段退出，手工接线容易漏掉异常和收尾。`pipeline()` 沿用各段自己的背压，把错误和结束一并接好。它也会销毁失败路径中的流，调用者仍要管理管线之外的队列、预取和远端操作。

## 源头怎样按需生产？

把上一章从 `next()` 到 `yield` 的按需迭代换成异步生成器。Readable 向生成器要一行来填自己的缓冲，缓冲有余量时可以提前取。生成器保留当前页，逐行转成 CSV，交完本页后才读取下一页。查询在演示里叫 `fetchPage()`，对应前面协调者的一次读页。生成器持有游标，退出时由它在 `finally` 里关闭。

脚本的游标返回 100、100、50 三页，生成器交完最后 50 行后按短页结束。Readable 若因下游积压在一页中途暂停拉取，生成器要等当前页交完才会发起下一次查询。耗尽页预算仍未看到短页时，示例按[后台批量读取的页预算规则](../data/keyset-pagination-and-snapshots.md#后台批量读取：页预算与“宁可失败不截断”)报告范围超限。

为单独观察缓冲填充，演示先去掉数据库和 gzip。源头生成 200 行，接收端每行模拟处理 1 ms。`maxGap` 记录生成器已产出的行数减去已经进入 Writable 写回调的行数，也就是有多少行已经产出、还没开始处理。

~~~javascript
// 保存为 pull-on-demand.cjs，分别运行下面两条命令。
// node pull-on-demand.cjs
// node pull-on-demand.cjs default
const { Readable, Writable } = require('node:stream');
const { pipeline } = require('node:stream/promises');

const small = process.argv[2] !== 'default';
let produced = 0;
let started = 0;
let maxGap = 0;

async function* csvRows() {
  for (let n = 1; n <= 200; n++) {
    produced++;
    maxGap = Math.max(maxGap, produced - started);
    yield `row-${n},acct-17,42\n`;
  }
}

const sink = new Writable({
  ...(small ? { highWaterMark: 64 } : {}),
  write(chunk, encoding, callback) { started++; setTimeout(callback, 1); },
});

pipeline(
  Readable.from(csvRows(), { objectMode: false, ...(small ? { highWaterMark: 64 } : {}) }),
  sink,
).then(() => console.log({ produced, started, maxGap }));
~~~

在 Node.js v26.13.1 上，两侧都设 64 字节时，测得 `maxGap = 7`。带参数 `default` 时，Writable 用本机默认的 64 KiB 阈值。按行号的一位数、两位数、三位数分组，总大小为 9 × 17 + 90 × 18 + 101 × 19 = 3,692 字节，能全部装入这一侧的队列。测得 `maxGap = 199`，即第一行已经开始处理，其余 199 行也已产出。调小阈值让上游更早暂停，实际领先量还取决于块大小和调度。

背压还有一个容易忽略的代价。如果生成器在整个导出期间一直持有同一个数据库游标，**下游背压会让持有游标的事务和连接一起变长**：文件写得慢，游标就停在那里，连接一直借着不还。这段时间必须计入连接池和 worker 槽的预算。另一种做法（也是主线三分页一章采用的默认）是每页用一个短事务，读完一页就归还连接，代价是各页不再来自同一个数据库快照。两种做法怎样取舍、分页游标怎样设计，见[怎样无重复、无遗漏地分页读取一个还在变化的集合？](../data/keyset-pagination-and-snapshots.md)。

## 各完成信号分别证明什么？

在正常路径上，最后一页的行交完，生成器关闭游标，Readable 发出 `end`。gzip 此时还要把压缩收尾的字节交给文件流。等文件流收到 `end()` 且写入交给底层系统，才发出 `finish`。随后文件流关闭文件描述符，发出 `close`。对于本例的文件流，等 `pipeline()` 成功返回就可以把临时文件交给协调者决定是否改名。

下图上半部追踪输入结束怎样变成临时文件关闭，下半部从这个文件继续走到本地就位和业务结果提交。失败时也可能收到 `close`，所以正常路径还要等到管线成功结算。

![临时文件写完、在指定路径就位、数据库接受引用，是三个不同的交接点](resources/node-stream-completion-signals.svg)

示例的文件流默认自动关闭。若要求断电后仍可恢复，需要另行安排持久化。以 Linux 为例，文件内容可以在关闭前用 `sync()` 同步。改名后目录项的持久化还需要按文件系统契约同步相关目录。输出目标若是 HTTP 或对象存储，则要查相应协议或 SDK 的确认边界。

## 取消一条流会停下什么？

在正常关闭之前请求取消，`pipeline(..., { signal })` 会销毁参与的流，按取消路径以 `AbortError` 拒绝。已经交给文件系统的字节可能仍在文件里，生成器等待的查询也受驱动自己的契约约束。驱动若不支持取消，就等查询返回，丢弃迟到的行，再在 `finally` 关闭游标。由连接所有者依据驱动报告的清理结果决定何时可以归还连接。

章末脚本的 `--abort-replay` 从第一次查页开始计时，约 20 ms 时请求取消，模拟查询约 100 ms 时才返回。这个 `Readable.from()` 包装的生成器仍卡在那次读取，直到它恢复后才进入 `finally`。因此日志依次是查询开始、请求取消、查询返回、游标关闭、管线以 `AbortError` 结束。这段等待描述的是演示所用的生成器与游标，不同驱动的取消确认要按驱动契约判断。

## 中途失败留下什么：部分输出与发布裁决

若直接写入交付路径，其他进程可能打开一份只写了一半的报表。即使用 `AbortSignal` 取消 `fsPromises.writeFile()`，一部分字节也可能已经落到文件中。这里用 `mkdtemp()` 为 attempt 1 建立独占的临时目录，等文件完整关闭再移到 attempt 路径。代价是失败时要回收这个目录。只供本进程使用、允许丢掉的结果，直接写到临时文件就够了。

本地改名的目标是 `jobs/job-demo-731/attempt-1/report-42.csv.gz`，按 job 和 attempt 区分。Linux 在同一文件系统内原子地执行 `rename`，因此其他进程走目标路径会看到完整就位的文件。目标已存在时会被原子替换，所以把不同 attempt 的路径分开。

文件关闭后，协调者可能还在等目标目录建好，期间也可能收到取消。导出进程用[单写者规则](shared-state-races-and-deadlocks.md#共享不变量要选哪种所有权规则？)在取消和提交改名之间做选择。图中的状态属于**本地 attempt**，从 `running` 出发只接受其中一条转移。

~~~mermaid
stateDiagram-v2
    [*] --> running
    running --> publishing: 文件已关闭且目录就绪，提交 rename
    running --> cancelling: 取消先被接受
    publishing --> file_ready: rename 成功，文件就位
    publishing --> publish_failed: rename 失败
    cancelling --> stopped: 在途工作结束并完成清理
~~~

- **先接受取消。** 转到 `cancelling` 后停止取新页并开始清理。查询、压缩和文件写入按各自的方式结束。对照方案还要按[工作线程的停止确认](node-threads-processes-and-workers.md#worker%20为什么收不到取消消息？)处理槽。等文件关闭才能删除临时目录，清理完成才到 `stopped`。
- **先提交改名。** 目标目录准备好后，协调者检查状态、标记 `publishing` 并发出 `rename`。这几个动作在同一段同步代码里完成。随后即使收到取消，本地文件是否就位仍取决于这次 `rename` 的结果。失败时也要清理临时目录。

文件就位后，数据库还要接受这次 attempt 的条件提交，把结果引用附到持久 job 上，用户才有可查的结果。若这次执行已被接管，或者持久作业已经收到取消请求，数据库可以拒绝提交，文件仍需按持久状态处置。条件写见[领取与栅栏一章](../services/job-claims-leases-and-fencing.md)。

**崩溃留下的残余。** 取消和普通错误路径上的本地清理，覆盖不了进程崩溃或被强杀：临时目录或已上传的私有对象可能遗留下来。它们要由独立的回收方在持久状态确认安全后删除，删除条件见[任务失败、被取消或 worker 失联后，怎样收尾而不重复也不留孤儿？](../services/job-retries-cancellation-and-cleanup.md)。如果一次远端写入结果未知，不能因为本地 Promise 被取消就假设远端没有生效，要用专属对象键、幂等标识或服务端状态查询来确认。

> [!example]- 可运行的导出脚本：分页源、gzip、临时目录与发布
> 这个脚本重放 `acct-17` 的报表 42 从读页到本地文件就位的过程，以及查询挂起时的取消清理。合成游标返回 250 行（100、100、50），前面的背压实验另用小阈值观察 `false` / `drain`。产物和本次 attempt 的临时目录都建在同一个临时导出根目录下。持久 job 的条件提交由上文的数据库流程接手。
>
> ~~~javascript
> // 保存为 export-job.cjs，分别运行下面两条命令。
> // node export-job.cjs
> // node export-job.cjs --abort-replay
> const { createWriteStream } = require('node:fs');
> const { mkdtemp, mkdir, rename, rm } = require('node:fs/promises');
> const { Readable } = require('node:stream');
> const { pipeline } = require('node:stream/promises');
> const { createGzip } = require('node:zlib');
> const { tmpdir } = require('node:os');
> const { join } = require('node:path');
>
> const PAGE_SIZE = 100;
> const MAX_PAGES = 12;
>
> function openCursor() {
>   let next = 1;
>   return {
>     async fetchPage() {
>       const rows = [];
>       while (rows.length < PAGE_SIZE && next <= 250) {
>         rows.push({ id: `r${next++}`, account: 'acct-17', value: 1 });
>       }
>       return rows;
>     },
>     async close() { console.error('cursor closed'); },
>   };
> }
>
> function openPendingCursor(controller) {
>   return {
>     fetchPage() {
>       console.error('1 fetchPage started; query pending');
>       setTimeout(() => { console.error('2 abort requested'); controller.abort(); }, 20);
>       return new Promise(resolve =>
>         setTimeout(() => { console.error('3 query returned'); resolve([]); }, 100));
>     },
>     async close() { console.error('4 cursor closed'); },
>   };
> }
>
> function csvCell(value) {
>   const text = String(value);
>   return /[",\r\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
> }
>
> async function* csvLines(makeCursor, signal) {
>   signal.throwIfAborted();
>   const cursor = makeCursor();
>   try {
>     yield 'id,account,value\n';
>     for (let page = 1; page <= MAX_PAGES; page++) {
>       signal.throwIfAborted();
>       const rows = await cursor.fetchPage();
>       signal.throwIfAborted();
>       const isLastPage = rows.length < PAGE_SIZE;
>       if (page === MAX_PAGES && !isLastPage) {
>         throw new Error('page budget exhausted before end of report');
>       }
>       for (const row of rows) yield [row.id, row.account, row.value].map(csvCell).join(',') + '\n';
>       if (isLastPage) return;
>     }
>   } finally {
>     await cursor.close();
>   }
> }
>
> async function runAttempt({ exportRoot, signal, makeCursor }) {
>   const tempDir = await mkdtemp(join(exportRoot, '.tmp-job-demo-731-attempt-1-'));
>   const tempPath = join(tempDir, 'report-42.csv.gz.part');
>   try {
>     await pipeline(
>       Readable.from(csvLines(makeCursor, signal), { objectMode: false }),
>       createGzip(),
>       createWriteStream(tempPath),
>       { signal },
>     );
>     const finalDir = join(exportRoot, 'jobs', 'job-demo-731', 'attempt-1');
>     await mkdir(finalDir, { recursive: true });
>     const finalPath = join(finalDir, 'report-42.csv.gz');
>     // 检查取消和发出改名在同一段同步代码中。
>     signal.throwIfAborted();
>     await rename(tempPath, finalPath);
>     return finalPath;
>   } finally {
>     await rm(tempDir, { recursive: true, force: true });
>   }
> }
>
> async function main() {
>   const abortReplay = process.argv.includes('--abort-replay');
>   const controller = new AbortController();
>   const exportRoot = await mkdtemp(join(tmpdir(), 'exports-'));
>   const makeCursor = abortReplay ? () => openPendingCursor(controller) : openCursor;
>   try {
>     console.log(await runAttempt({ exportRoot, signal: controller.signal, makeCursor }));
>   } catch (error) {
>     console.error('attempt stopped:', error.name);
>     if (!(abortReplay && error.name === 'AbortError')) process.exitCode = 1;
>   }
> }
>
> main();
> ~~~
>
> 正常运行会打印最终路径，`gzip -dc` 读取该路径可得到表头加 250 行数据。`--abort-replay` 会在 stderr 依次记录编号 1–4 的日志和 `attempt stopped: AbortError`，退出码为 0。这个分支清理了 attempt 的临时目录，导出根目录为空。

## 下一步：进程本身要停下时

现在已经能判断一条导出管线还有谁在用游标、压缩器和文件。[下一章](graceful-shutdown.md)把问题扩大到整个进程。平台发来 `SIGTERM` 时，导出进程要收尾这次 attempt，API 进程则要排空正在写给客户端的响应，两者都得先挡住各自的新工作。

> [!info]- 来源
> - 持续生产与慢下游导致缓冲增加、管线如何将等待传回生产者：[Node.js Learn, Backpressuring in Streams](https://nodejs.org/learn/modules/backpressuring-in-streams)，The Problem with Data Handling、Lifecycle of .pipe()。章内缓冲阈值对照采用下列版本与合成数据。
> - `write()` 返回 `false` 后停止写入直到 `drain`；`highWaterMark` 是阈值；字节、字符串、对象模式的计量单位：[Node.js v26.13.1, Stream, Buffering](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#buffering)、[`writable.write()`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#writablewritechunk-encoding-callback)、[`'drain'`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#event-drain)，2026-11-12 核对。
> - `pipeline()` 的 Promise、`AbortSignal` 销毁流、流 API 不涵盖外部数据库请求：[Node.js v26.13.1, Stream, Promises API](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#streams-promises-api)，2026-11-12 核对。
> - `Readable.from()` 与对象模式、`'end'`、Transform 输出块数与 `_flush()` 尾块、Writable `'finish'` 与 `'close'`：[Node.js v26.13.1, Stream, `Readable.from()`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#streamreadablefromiterable-options)、[`'end'`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#event-end)、[`'finish'`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#event-finish)、[`'close'`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#event-close)、[`_flush()`](https://nodejs.org/download/release/v26.13.1/docs/api/stream.html#transform_flushcallback)，2026-11-12 核对。
> - gzip 是 Transform，异步 zlib 使用内部线程池，结束压缩流才完成 gzip 成员：[Node.js v26.13.1, Zlib](https://nodejs.org/download/release/v26.13.1/docs/api/zlib.html#zlib)、[Threadpool usage](https://nodejs.org/download/release/v26.13.1/docs/api/zlib.html#threadpool-usage-and-performance-considerations)、[Flushing](https://nodejs.org/download/release/v26.13.1/docs/api/zlib.html#flushing)，2026-11-12 核对。
> - `mkdtemp()` 建唯一临时目录；文件写流默认自动关闭；`fs.rm()` 与 `filehandle.sync()`：[Node.js v26.13.1, File system, `fsPromises.mkdtemp()`](https://nodejs.org/download/release/v26.13.1/docs/api/fs.html#fspromisesmkdtempprefix-options)、[`fs.createWriteStream()`](https://nodejs.org/download/release/v26.13.1/docs/api/fs.html#fscreatewritestreampath-options)、[`fs.rm()`](https://nodejs.org/download/release/v26.13.1/docs/api/fs.html#fsrmpath-options-callback)、[`filehandle.sync()`](https://nodejs.org/download/release/v26.13.1/docs/api/fs.html#filehandlesync)，2026-11-12 核对。
> - `fsPromises.writeFile()` 的 `AbortSignal` 只尽力取消内部缓冲，部分数据可能已写入：[Node.js v26.13.0, File system, `fsPromises.writeFile()`](https://nodejs.org/download/release/v26.13.0/docs/api/fs.html#fspromiseswritefilefile-data-options)，2026-11-12 核对，并于 Node.js v26.13.0 单独复现。
> - `fsPromises.rename()` 在 Promise 成功时完成改名；Linux 要求同一文件系统，目标已存在时原子替换：[Node.js v26.13.0, `fsPromises.rename()`](https://nodejs.org/download/release/v26.13.0/docs/api/fs.html#fspromisesrenameoldpath-newpath)、[Linux man-pages, rename(2)](https://man7.org/linux/man-pages/man2/rename.2.html)，2026-11-12 核对。
> - 2026-12-03 核对文件和目录项的持久化要求。[Linux man-pages, fsync(2), Description](https://man7.org/linux/man-pages/man2/fsync.2.html)
> - `Readable.from()` 销毁流时按迭代器结束约定等待生成器。`write-drain.cjs`、`pull-on-demand.cjs`、`export-job.cjs` 于 Node.js v26.13.1 重放。[Node.js v26.13.1, `lib/internal/streams/from.js`](https://github.com/nodejs/node/blob/v26.13.1/lib/internal/streams/from.js#L70-L102)
