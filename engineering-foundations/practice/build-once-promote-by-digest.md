# 已验证的产物怎样原样晋级到生产？

沿用主线五的案例。[镜像章](container-images-and-builds.md)交来经 registry 核验的报表服务镜像 `d-new`，以及把它和修复提交 `c4f2a91` 连起来的构建记录；生产当前跑的仍是带着跨账户缺陷的稳定版 `d-old`。本章回答：发布流程里“通过了”分别指哪一步；为什么预发布和生产必须运行同一个摘要，而不是各自重建；多平台镜像验收的是哪个平台；谁能放行部署，流水线和配置又怎样固定下来。

本章把预发布的验收记录交给审批者，经批准在生产启动同一个镜像。接下来由[运行时章](production-runtime.md)判断它何时就绪，再由[金丝雀章](canary-rollout-and-rollback.md)验证业务路径并决定是否开始放量。

## “通过了”指的是哪一步

先分开两个常被混用的词。continuous delivery (持续交付) 指代码通过检查后随时**可以**发布；continuous deployment (持续部署) 指门禁满足后**自动**发布。两者都不意味着“CI 绿了，用户就用上了”。

看到流水线的绿色状态时，先问它验的是哪一步、交出了什么。这个例子从提交直到用户流量经过以下几道交接。

| 状态 | 负责方 | 成立时说明什么 |
|---|---|---|
| 构建并登记产物 | CI | 从确切提交构建，得到在 registry 核验过的摘要和来源记录 |
| 预发布验收通过 | 预发布检查负责人 | 同一摘要在预发布通过了约定的业务路径与平台检查 |
| 批准 | 环境审批者 | 部署可以继续，流量还没动 |
| 启动 | 部署系统 | 用获批的摘要和生产配置启动候选实例 |
| 就绪 | 平台探针 | 候选能够成为入口的可选目标 |
| 生产冒烟通过 | 发布负责人 | 受控请求到达候选，核实关键路径的实际响应 |
| 切流 | 流量入口；发布负责人或预先配置的控制器 | 真实用户请求开始到达新版本 |

图中跟随同一个 `d-new` 看审批依据：先有预发布验收，通过审批才启动生产候选。本章到图中的“启动获批摘要”。后面的就绪、定向测试和真实流量各有自己的判据。

![CI 固定提交并只构建一次；预发布用同一摘要验收，生产获批后启动同一摘要，就绪后经定向冒烟检查才开放首轮小流量；任一步失败都不切流。](resources/application-deployment-flow.svg)

## 为什么只构建一次、按摘要晋级

各环境可以从同一个提交各自构建，适合彼此独立的开发环境。到了发布，若两次构建之间基础镜像的 tag 指向了新内容，预发布的验收就覆盖不了生产实际运行的产物，原因见[构建上下文和层缓存](container-images-and-builds.md#构建上下文和层缓存决定构建读到什么)。本流程让 CI **构建一次，预发布和生产都按这次构建的摘要拉取和启动**。环境仍各自提供运行配置和验收，镜像仓库需保留已验证的产物并允许目标环境读取。若必须在目标环境重建，至少核对内容摘要是否相同，或对新产物重新验收。

本例在 CI 检出确切的 `c4f2a91`，用干净的、经过检查的源码树构建。若合并或改写提交改变了源码树，就在最终提交上重跑必要门禁，见[被测快照必须等于提交快照](git-snapshots-and-recovery.md#被测快照必须等于提交快照)。验收记录同时保存提交 ID、产物摘要和[构建来源记录](container-images-and-builds.md#摘要标识内容，不证明来源)。

检查随风险而定。提交级检查覆盖静态规则、单元和集成路径（测试该放在哪一层，见[测试章](testing-by-failure-boundary.md)）。这次修复涉及账户授权，预发布要用同一个 `d-new` 启动 API 与 worker，然后：

- 用两个经真实认证流程建立的身份读取报表 42：`user-17` 经 acct-17 读到 `200` 和预期内容；`user-29` 经自己的 acct-29 请求 `GET /v1/accounts/acct-29/reports/42`，得到与不存在的报表 43 相同的通用 `404`。不能用客户端自填的账户头代替身份。
- 用同一镜像的 worker 经真实代理执行导出测试，检查投递、领取、持久提交和 ACK。读取修复也会随共享镜像交付给 worker，所以要复验任务路径，证据边界见[测试章的消息代理集成](testing-by-failure-boundary.md#测试边界由要排除的失败决定)。

通过后，预发布记录的是“`d-new` 通过了这些检查”，交给生产的也正是 `d-new`。

## 多平台镜像验收的是哪个平台

多平台镜像的 index digest (索引摘要) 会指向各平台的 manifest digest (清单摘要)。[镜像章](container-images-and-builds.md#镜像、容器和摘要各是什么)讲过这层映射。预发布验收要进一步记录实际启动的是哪个平台、哪一个子摘要，才能供生产核对。

例如，审批记录里的 `d-new` 是索引摘要，预发布只登记了 `linux/amd64` 的验收结果。若生产要启动 `linux/arm64` 子镜像，先补这个平台和对应子摘要的验收，或把这次部署限制在已验过的 amd64。上线后把实例实际选中的子摘要和同平台的验收记录逐个对照。

## 谁能放行部署，流水线自己也要固定

若 CI 在测试通过后直接取得生产权限，产物虽有固定摘要，团队仍缺少控制部署时机的关口。环境门禁把批准放在生产部署步骤前。审批依赖流水线按审查过的方式执行，所以也要固定它使用的外部代码。

> [!info] 实例：GitHub Actions 的环境门禁与依赖固定（核对于 2026-11-12）
> `environment` 可以配置必需审查者、部署分支限制、等待规则和环境 secrets；引用该 environment 的 job 只有通过已生效的保护规则，才会执行受保护的部署步骤或拿到相应 secret。哪些规则可用取决于 GitHub 计划和仓库配置。审批通过只表示这个 job 可以继续。
>
> 流水线引用的外部代码也要固定，否则同一份 workflow 可能在不同时刻执行不同的代码：
>
> - 远端 Action 少且依赖已固定时，可直接把每个 `ref` 写成已核验的完整 commit SHA。若只固定外层 Action，它仍可能按可移动的 tag 调用另一层。workflow dependency lockfile (工作流依赖锁文件) 保留原来的引用，把远端步骤级 Action 及其传递依赖锁到提交 SHA。维护者要逐条启用 workflow 锁定，并在升级时审查锁文件差异。GitHub 于 2026-10-28 宣布该功能正式可用。
> - 本地步骤级 Action `uses: ./path` 来自调用方的工作区，默认不被锁文件锁定。
> - 同仓 reusable workflow (可复用工作流) `uses: ./.github/workflows/deploy.yml` 的版本由调用方的同一个提交决定。跨仓引用 `owner/repo/.github/workflows/deploy.yml@ref` 要固定完整 SHA；它内部的 Action 依赖只能由定义它的仓库把它纳入自己的锁文件来锁定，调用方的锁文件替代不了。
> - Action 锁文件不锁定 job 级可复用 workflow 调用、构建参数、secret 或 runner (工作流执行器) 镜像。

## 配置与密钥随版本记录

镜像之外，运行配置也要随部署版本一起记录，但密钥值始终留在 secret store：

- 数据库地址、启用的功能开关和配置版本可以放进受控配置，部署记录写明用的是哪个配置版本。
- 部署记录只保存 secret 的名称或版本引用及其适用范围，不保存值。
- 静态前端可以把环境地址编译进 bundle (打包文件)。若预发布和生产的地址不同，这样会产生两份字节不同的产物。要晋级同一个 bundle，就在运行时加载各环境自己的公开配置，并记录 bundle ID、配置版本和校验和，代价是新增配置加载及其失败处理。只有一种环境配置时，编译期配置更直接。浏览器能取到的值都应视为公开，密钥只由服务端或密钥服务提供。前端构建侧的做法见[前端构建产物](../../frontend/delivery/build-pipeline-and-bundling.md)。

这份记录到回退时会再用到：回退目标是“摘要 + 配置版本 + secret 引用”的组合，不只是一个旧摘要。

## 进入生产前核对什么

审批者先用预发布记录核对候选摘要和适用的平台，再检查生产的 identity and access management (身份和访问管理，IAM) 权限、网络路由、密钥来源和数据库状态。审批通过后，部署系统带着记录中的配置版本和 secret 引用，用同一个 `d-new` 启动生产候选。

API 候选启动后，先留在可定向检查的入口，常规读请求仍走已隔离的稳定路径。worker 要单独控制，待批准接手真实任务后再接入共享消费路径。两种工作如何分别开始和停止，见[生产运行时章](production-runtime.md)及[发布 worker 的控制](canary-rollout-and-rollback.md#HTTP%20入口放量管不到%20worker)。

## 交给下一步的是什么

本章结束时：`d-new` 在预发布通过了验收，生产已获批并以同一个摘要启动，部署记录写明了摘要、平台子摘要、配置版本和 secret 引用。下一个问题是平台层面的：这个服务该跑在哪种运行时上，平台怎样探测它是否就绪、怎样停止它，每个运行角色拿着什么身份？见[生产运行时章](production-runtime.md)。

> [!info]- 来源
> - **持续交付与持续部署**（“‘通过了’指的是哪一步”）：DORA，[Continuous delivery](https://dora.dev/capabilities/continuous-delivery/)，核对于 2026-11-12；区分随时可发布与门禁满足后自动发布。
> - **构建输入、缓存与来源记录**（“为什么只构建一次、按摘要晋级”）：Docker Docs，[Building best practices](https://docs.docker.com/build/building/best-practices/)、[Optimize cache usage](https://docs.docker.com/build/cache/optimize/)、[Build provenance attestations](https://docs.docker.com/build/metadata/attestations/slsa-provenance/)，核对于 2026-11-12。
> - **多平台索引与子清单**（“多平台镜像验收的是哪个平台”）：Docker Docs，[Multi-platform builds](https://docs.docker.com/build/building/multi-platform/)、[Image digests](https://docs.docker.com/dhi/explore/security-concepts/digests/)（tag、索引与子清单）、[`imagetools inspect`](https://docs.docker.com/reference/cli/docker/buildx/imagetools/inspect/)，核对于 2026-11-12。
> - **GitHub 环境门禁与 workflow 依赖**（GitHub Actions 实例 callout）：GitHub Docs，[Deployments and environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)、[Secure use reference](https://docs.github.com/en/actions/reference/security/secure-use)、[Lock workflow dependencies](https://docs.github.com/en/actions/how-tos/secure-your-work/lock-workflow-dependencies)、[Reuse workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows)；GitHub Changelog，[Workflow lockfiles are generally available](https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/)（2026-10-28），核对于 2026-11-12。锁文件默认不锁本地路径 Action；跨仓可复用 workflow 的依赖只能由定义仓库锁定。
> - **配置与密钥分离**（“配置与密钥随版本记录”）：Docker Docs，[Build secrets](https://docs.docker.com/build/building/secrets/)，核对于 2026-11-12；构建期不把密钥放入 `ARG`/`ENV`。部署记录只存 secret 引用、前端 bundle 运行时读配置是本章基于这一边界的工程安排。
