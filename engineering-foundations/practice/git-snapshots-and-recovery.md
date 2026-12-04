# Git 怎样记录一次改动，出错时又怎样按层撤回？

本章回答：Git 把一次改动依次存在哪几层，怎样保证提交里的内容正是测试过的那份快照，整合别人的提交时怎样守住语义，以及出错时怎样按改动所在的层选恢复命令。读者手上有上一章通过的测试和修复后的代码，它们此刻还只是磁盘上的文件。

**案例。** 沿用主线五的报表服务修复。修复只涉及两个文件：`src/reports.py` 把读取改成按 `(account_id, report_id)` 显式查询，`tests/test_report_scope.py` 加入跨账户反例。开发者在分支 `fix/report-account-scope` 上工作，要把这份已审查的源码快照变成一个可追溯的提交，交给 CI 构建。文中的提交 ID 是示意值：rebase 前的修复提交记作 `6ab06f8`，rebase 后成为 `c4f2a91`，后续构建章都从 `c4f2a91` 接手。

## 一次改动停在哪一层

磁盘上刚写的修复、准备提交的内容、已经提交的快照，以及同事能从远端取到的快照，可能是四个不同状态。下图左边跟随一次改动经过哪些层，右边用两个 `diff` 回答“刚写的改动有多少已放进下一次提交”。

![改动自上而下经过工作区、暂存区、提交与分支、远端：git add 复制执行那一刻的内容，git commit 写成提交并移动分支，git push 共享引用；git diff 比较工作区与暂存区，git diff --cached 比较暂存区与 HEAD。](resources/git-change-layers.svg)

本章只讨论在分支上工作的常见情况：`HEAD` 指向当前分支，分支指向当前提交，提交成功后分支移动到新提交。分清改动停在哪一层，后面才能选对比较命令和恢复命令。

## 被测快照必须等于提交快照

`git add` 复制的是**执行那一刻**的文件内容。下面假设开发者原本只打算提交账户条件，暂存之后又试写了一段错误处理。`v0` 是原内容，`v1` 加上账户条件，`v2` 再加这段试写的改动。表中每格是 `src/reports.py` 在该层的内容。

| 执行到哪一步 | 工作区 | 暂存区 | HEAD 提交 |
| --- | --- | --- | --- |
| 编辑为 `v1` | `v1` | `v0` | `v0` |
| `git add src/reports.py` | `v1` | `v1` | `v0` |
| 再编辑为 `v2`，没有再次 add | `v2` | `v1` | `v0` |
| `git commit` | `v2` | `v1` | `v1` |

最后一步只提交了账户条件，错误处理仍是未暂存的改动：此刻 `git diff` 显示 `v1` 到 `v2` 的错误处理，`git diff --cached` 为空。

测试通常读取工作区里的文件。`v2` 通过后仍要确认 `v1` 能通过，因为那段额外的错误处理可能影响断言。简单改动可以先把工作区整理到与暂存区相同，再运行测试。若工作区还含别的任务，可先把要验收的暂存内容提交到本地，再用 `git worktree` 检出这个提交的干净副本。worktree 从提交取文件，自然得到 `v1`，代价是多一个目录并要准备其中的测试依赖。

## 只把这次修复放进提交

两个常见误解会让提交混进无关内容：

- **创建分支不保存改动。** `git switch -c <name>` 只新建一个指向当前提交的引用，未提交的改动会跟着留在工作区和暂存区。切换任务前要保护它们，应先提交，或用 `git stash` 搁置。
- **按路径暂存不是“只暂存这次修复”。** `git add <path>` 不会移除暂存区里原有的其他改动，而且会暂存所选文件的**全部**修改，包括与本次修复无关的部分。

所以先用 `status` 看所有状态，再暂存要提交的内容。最后的 `diff --cached` 要看完整范围，才能发现原来已暂存的其他文件。

~~~bash
git status --short
git diff -- src/reports.py tests/test_report_scope.py

git add src/reports.py tests/test_report_scope.py
git diff --cached           # 只应出现本次修复的文件和代码块
git diff --cached --check   # 检查空白错误和遗留的冲突标记
~~~

## 把提交和验收证据绑在同一个 ID 上

对准备提交的同一份内容跑完测试，再创建提交：

~~~bash
git commit -m "fix(reports): scope report reads by account"
git show --stat --oneline HEAD
~~~

提交 ID 是后续一切证据的锚点：CI 在哪个提交上运行、镜像由哪个提交构建、发布了哪个镜像，都要能追溯到它。若验收依赖提交后的 CI，就核对实际通过检查的是哪一个提交 ID，再晋级产物。任何会改变提交 ID 的操作（rebase、cherry-pick、squash）之后，旧 ID 上的检查结果不再自动适用于新提交。

commit message (提交说明) 描述改了什么、改的对象是谁。`fix(reports): ...` 是 Conventional Commits (约定式提交) 格式，属于团队约定，不是 Git 的要求；仓库若规定 squash、merge commit 或签名提交，按仓库策略执行。标题写得好不代表测试通过，审查要看实际的差异和测试覆盖。

## 整合前先看清两边：fetch 与三点比较

提交只在本地分支上。推送或发起合并前，先看远端 `main` 在此期间是否有了新提交：

- `git fetch`（获取）把远端的新对象取到本地，并更新 `origin/main` 这类 remote-tracking ref (远程跟踪引用)。它记录上一次获取时看到的远端分支位置，当前分支继续指向自己的提交。
- `git pull`（拉取）先获取，再按配置快进、合并或变基。

更稳妥的做法是先获取，看清两边差异，再决定怎样整合：

~~~bash
git fetch origin
git log --left-right --oneline --graph HEAD...origin/main
~~~

三点写法 `HEAD...origin/main` 配合 `--left-right`，列出两边各自独有的提交。图中的 `<` 对应左参数 `HEAD`，是本地的账户修复。`>` 对应右参数 `origin/main`，是同事为减少读取量加入的正文延迟加载。先确认双方改的是什么，才能在重放冲突中保住两条要求。

![共同祖先之后分成两支：origin/main 上是 perf(reports): defer report body，标为 >；本地分支 fix/report-account-scope 上是修复提交 6ab06f8，标为 <。](resources/git-before-rebase.svg)

两点写法 `HEAD..origin/main` 只列远端独有的提交，即图中 `>` 那一支，看不出本地是否还有没推送的提交。

## merge 还是 rebase

| 当前状态 | 常见做法 | 原因 |
| --- | --- | --- |
| 本地分支还没推送，只有自己用过 | 按仓库策略 rebase (变基) 或 merge (合并) | rebase 把本地提交重放到新基点上，生成新的提交 ID；merge 保留两侧历史，必要时生成合并提交 |
| 别人已基于这个分支继续提交 | 先协调，通常不改写共享提交 | 改写后提交 ID 不同，别人的分支仍基于旧提交，要重新整合两条历史 |
| 仓库要求保留合并节点 | `git merge --no-ff` | 普通 merge 在可快进时只移动分支；`--no-ff` 为这次合并创建节点 |

两个容易误解的边界：如果当前提交是远端提交的祖先（本地没有新提交），`git merge` 会 fast-forward (快进)，直接移动分支，不新增合并提交；如果远端没有本地缺少的提交，就没有需要整合的东西，也不会凭空生成合并节点。具体用哪种，以仓库现行策略为准，不要套用某个通用分支模型。

本案例的分支还没推送，团队约定用 `git rebase origin/main`。Git 先以同事的提交为新基点，再尝试应用 `6ab06f8` 的改动。下图先展示期望的结果，下一节再看中途停住时怎样得到 `c4f2a91`。

![rebase 把 6ab06f8 重放到 perf 之后，得到新提交 c4f2a91，分支移到它上面，旧提交不再被分支指向；重放冲突时 ours 即 HEAD 是上游 perf 一侧，theirs 是本地修复；CI 要在新 ID 上重跑。](resources/git-after-rebase.svg)

## 冲突按语义不变量解决

rebase 在 `src/reports.py` 上停了下来，因为两边改了同一行：

~~~text
<<<<<<< HEAD
    report = session.get(Report, report_id, options=[defer(Report.body)])
=======
    report = session.scalar(
        select(Report).where(
            Report.account_id == account_id,
            Report.report_id == report_id,
        )
    )
>>>>>>> 6ab06f8 (fix(reports): scope report reads by account)
~~~

完整服务的 `Report` 还带有正文列 `body`，上一章的最小夹具只展示了读取契约用到的字段。这个响应只返回报表 ID 和标题，所以上游推迟加载正文。修复则要求查找同时限定账户和编号。把这两个要求都写入合并后的查询，才能保住各自的行为。

~~~python
    report = session.scalar(
        select(Report)
        .options(defer(Report.body))
        .where(
            Report.account_id == account_id,
            Report.report_id == report_id,
        )
    )
~~~

**重放时先认出两侧。** 普通 merge 的 ours 从当前分支出发。rebase 已经站在上游的新基点上，所以这次冲突的 `HEAD`（ours）是同事那行带 `defer` 的查询，theirs 是正在重放的账户修复。只留前一块会恢复原来的取数缺陷，只留后一块会丢掉延迟加载。上面的解法把两条行为要求落进同一条查询。

解决后的检查顺序：

1. 用 `git diff --cc` 和源文件确认冲突标记都已清除。
2. 运行测试；跨账户反例会拦住误选上游一侧的结果。
3. 暂存并继续：`git add src/reports.py`，然后 `git rebase --continue`（如果进行的是 merge，用 `git merge --continue`；先看 `git status` 确认当前操作）。

rebase 完成后得到上一节图中的 `c4f2a91`。CI 必须在新 ID 上重新验证，“证据绑定提交 ID”的规则在这里生效。

**想放弃整合时：**

- `git rebase --abort` 回到变基前的状态。
- `git merge --abort` 回到合并前的状态。但如果开始合并时已有未提交的改动，Git 在某些情况下无法完整还原它们，所以整合前最好让工作区保持干净。

## 临时搁置与跨分支带修复：stash 与 cherry-pick

这是两种不同的需求。

**临时切走：`git stash`。** 修复做到一半要去处理别的任务时：

- `git stash push -m "report scope in progress"` 保存已跟踪文件在工作区和暂存区的改动；默认不含未跟踪文件，需要时加 `-u`。
- `git stash apply` 默认只恢复改动内容，不恢复“哪些改动原先已暂存”；要同时恢复暂存划分，用 `git stash apply --index`。
- `apply` 保留这条 stash 记录；`pop` 在应用成功后删除它。
- 应用后检查状态和冲突。stash 不是备份，重要工作仍应保存在提交里。

**把修复带到另一个分支：`git cherry-pick`。** 若维护分支只需要这次账户修复，整分支合并也会带入尚未计划发布的其他改动。`git cherry-pick <commit>` 只把指定提交的改动应用到当前分支，并创建新提交。要核对被选提交是否依赖先前的改动，并在维护分支重跑检查。目标分支需要整批改动时，正常合并可保留原来的历史关系。

## 按变化所在层恢复

出错时，先判断要撤销的改动停在哪一层，再选命令。下图沿用上面的四层：右侧箭头是 restore 从哪一层把内容复制回哪一层，左侧竖条是 `git reset` 各选项改动的层，共享边界以下只用 revert：

![restore --staged 把暂存区恢复为 HEAD 的版本，restore 把工作区恢复为暂存区的版本；reset --soft 只移动分支，--mixed 还重置暂存区，--hard 再改工作区，只用于未共享的本地提交；已共享的提交用 revert 新增反向提交；reflog 找回误移前的提交。](resources/git-recovery-by-layer.svg)

回到提交前的 `v2 / v1 / v0`。如果只想丢掉工作区里试写的错误处理，`git restore src/reports.py` 从暂存区复制 `v1` 到工作区。如果想取消暂存、保留正在编辑的 `v2`，`git restore --staged src/reports.py` 会把 HEAD 的 `v0` 复制到暂存区。先问清要改哪一层、想从哪一层取内容，再查下表的适用条件。

| 命令 | 什么时候用，风险是什么 |
| --- | --- |
| `git restore <path>` | 丢弃未暂存的编辑；被覆盖的编辑**无法找回** |
| `git reset --soft` 或 `--mixed <target>`（`--mixed` 是默认） | 重新划分未共享的本地提交，如把两个合成一个；改动留在暂存区或工作区 |
| `git reset --hard <target>` | 连同改动一起丢弃：受跟踪文件的改动被丢弃，可能覆盖同名的未跟踪文件，目标中没有的受跟踪文件被删除；先确认工作区内容可以丢弃 |
| `git revert -m 1 <merge-commit>` | 撤销已共享的合并提交；`-m` 指定以哪个父提交为主线；先检查反向差异，以及它对之后再次合并同一分支的影响 |
| `git reflog`，再 `git branch recovery/report-scope <commit-id>` | 分支被误移时找回原提交；reflog 只是本地记录，会过期，不同步到远端 |

撤销共享历史用 revert，不要把远端分支强制指回旧位置：别人可能已经基于那些提交工作了。

找回误移的提交后，先 `git show --stat recovery/report-scope` 检查这份快照，再决定是否推送。三个命令的分工可以这样记：reset 移动当前分支（并可重置暂存区和工作区），restore 恢复文件内容，revert 新增反向提交。

## 提交之后：交给构建，Git 管不到的部分

修复提交为构建系统提供了固定输入，但它还不是部署产物。之后要由 CI 用这个提交构建镜像，记录镜像摘要，验证并晋级那一份镜像。若仓库要求通过 PR 和状态检查后再发布，这些检查就是晋级条件。

Git 命令也只改变工作区、暂存区、提交和引用。`git revert` 撤回的是源码，不会撤销已执行的数据库迁移、已发布的镜像或其他生产副作用；这些要靠发布侧的回退和兼容设计处理。

下一章[源码怎样变成可运行、可追溯的容器镜像？](container-images-and-builds.md)讲怎样从这个提交构建出可追溯的镜像；本主线把修复版本的镜像摘要记作 `d-new`。镜像怎样按摘要晋级见[已验证的产物怎样原样晋级到生产？](build-once-promote-by-digest.md)，发布后能撤回什么见[新版本怎样逐步放量，出问题时能撤回什么？](canary-rollout-and-rollback.md)。

> [!info]- 来源
> - **工作区、暂存区与提交的差异；`--check` 检查空白错误与冲突标记**（“一次改动停在哪一层”“被测快照必须等于提交快照”“只把这次修复放进提交”）：Git 手册 [git-status](https://git-scm.com/docs/git-status)、[git-diff](https://git-scm.com/docs/git-diff)、[git-add](https://git-scm.com/docs/git-add)、[git-commit](https://git-scm.com/docs/git-commit)、[git-worktree](https://git-scm.com/docs/git-worktree)，核对于 2026-11-06。
> - **fetch 与 pull、三点与两点区间、merge 快进与 `--no-ff`、`merge --abort` 的限制**（“整合前先看清两边”“merge 还是 rebase”“冲突按语义不变量解决”）：Git 手册 [git-fetch](https://git-scm.com/docs/git-fetch)、[git-pull](https://git-scm.com/docs/git-pull)、[git-log](https://git-scm.com/docs/git-log)、[git-merge](https://git-scm.com/docs/git-merge)，核对于 2026-11-06。
> - **rebase 重放提交、冲突时 ours/theirs 对调**（“冲突按语义不变量解决”）：Git 手册 [git-rebase](https://git-scm.com/docs/git-rebase)，“the side reported as ours is the so-far rebased series … and theirs is the working branch”；冲突标记的形式与 rebase 后提交 ID 改变为本地 Git 2.56.1 演示结果（文中 ID 为示意值），2026-11-25。
> - **stash 的范围与 `--index`、cherry-pick 创建新提交**（“临时搁置与跨分支带修复”）：Git 手册 [git-stash](https://git-scm.com/docs/git-stash)、[git-cherry-pick](https://git-scm.com/docs/git-cherry-pick)，核对于 2026-11-06。
> - **restore、reset 三种模式、revert 与 `-m`、reflog**（“按变化所在层恢复”）：Git 手册 [git-restore](https://git-scm.com/docs/git-restore)、[git-reset](https://git-scm.com/docs/git-reset)、[git-revert](https://git-scm.com/docs/git-revert)、[git-reflog](https://git-scm.com/docs/git-reflog)，核对于 2026-11-06，`--hard` 的措辞按本地 Git 2.56.1 手册；`restore`/`switch` 需要 Git 2.23 及以上。
