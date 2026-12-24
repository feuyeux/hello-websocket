# 依赖自动更新运行手册

## 1. 文档定位

本文档说明 `hello-websocket` 的 GitHub 依赖自动化流程及其实现状态。目标是：

1. 覆盖所有语言实现、Docker 基础镜像和 GitHub Actions。
2. 自动创建、验证、变基依赖更新 PR。
3. 阻止引入高危漏洞的依赖变更。
4. 保留主版本升级的人工兼容性评审。

**实现状态**：依赖自动化全链路已实现并纳入版本控制，包括 Dependabot 配置、依赖评审、Docker 依赖校验、OSV 周期扫描、自动合并、自动变基，以及对应的脚本测试。对应工作流见第 3 节。

---

## 2. 覆盖范围

| 实现 | Dependabot 生态 | 依赖文件 | 自动更新 |
|---|---|---|---|
| Java | `maven` | `pom.xml` | 是 |
| Kotlin | `gradle` | `*.gradle.kts`、`gradle.lockfile` | 是 |
| Go | `gomod` | `go.mod`、`go.sum` | 是 |
| Rust | `cargo` | `Cargo.toml`、`Cargo.lock` | 是 |
| Node.js | `npm` | `package*.json` | 是 |
| TypeScript | `npm` | `package*.json` | 是 |
| Dart | `pub` | `pubspec.*` | 是 |
| PHP | `composer` | `composer.*` | 是 |
| Python | `pip` | `requirements*.txt` | 是 |
| C# | `nuget` | `*.csproj`、`packages.lock.json` | 是 |
| Swift | `swift` | `Package.swift` | 是 |
| C++ | 无外部 CMake 包 | Docker 工具链 | 间接覆盖 |
| Docker | `docker` | `Dockerfile.*` | 是 |
| GitHub Actions | `github-actions` | 工作流 | 是 |

C++ 当前没有外部 CMake 依赖。新增此类依赖时，必须同步扩展更新工具和校验脚本。

所有 Dependabot 更新项统一标记 `dependencies` 标签、目标分支为 `main`，并启用 `rebase-strategy: auto`；自动变基流程依赖该标签筛选 PR。

---

## 3. 自动化流程

### 3.1 版本更新

`.github/dependabot.yml` 每周一（Asia/Shanghai 时区）按生态错峰检查更新：

1. `minor` 和 `patch` 更新按语言分组，减少 PR 数量。
2. `major` 更新（不在分组内）单独创建 PR。
3. 所有 PR 目标分支为 `main`，并带有 `dependencies` 标签。
4. Dependabot 自身启用 `rebase-strategy: auto`。

### 3.2 PR 验证

1. `Build & Test`（`.github/workflows/build-test.yml`）：聚合工作流，调用 10 个可复用语言工作流（`ws-*.yml`）覆盖全部 12 种语言，执行各自 `scripts/build.sh`；每天定时全量运行，并强制汇总结果。
2. `Code Quality Checks`（`.github/workflows/code-quality.yml`）：语言格式化/静态检查，以及自动变基脚本测试。
3. `Dependency Review`（`.github/workflows/dependency-review.yml`）：拒绝引入 `high` 或 `critical` 漏洞的依赖变更。
4. `Docker Dependency Validation`（`.github/workflows/docker-dependency-validation.yml`）：语言依赖或 Docker 基础镜像变化时，构建全部 server/client target。
5. `WebSocket Integration Tests`（`.github/workflows/ws-integration-tests.yml`）：构建全部镜像并运行跨语言 smoke + 12 × 12 互操作矩阵。
6. 覆盖校验（`scripts/validate-dependency-automation.rb`）：确认生态、目录、Dockerfile、lockfile 和调度策略完整。

### 3.3 自动合并

`.github/workflows/auto-merge.yml` 对 Dependabot PR 执行：

- `patch`、`minor`：在必需检查满足后启用 squash auto-merge。
- `major`：仅运行 CI 并评论提示人工评审，不自动合并。
- PR 必须由依赖更新产生、作者为 `dependabot[bot]`。
- 分支保护中的必需检查是最终合并门禁。

该工作流使用 `pull_request_target`，因为普通 `pull_request` 事件下 Dependabot PR 的 `GITHUB_TOKEN` 没有写权限。工作流不检出或执行 PR 代码，仅读取 Dependabot 元数据并调用 `gh pr merge --auto`。

### 3.4 自动变基

`.github/workflows/auto-rebase.yml` 在以下时机运行：推送 `main`、PR 评论 `/rebase`、每日定时任务、手工 `workflow_dispatch`。

- 配置：`.github/auto-rebase-config.yml`。
- 过滤：必须带 `dependencies` 标签，作者限定为 `dependabot[bot]`、`github-actions[bot]`，可排除 `no-rebase`、`wip`、`do-not-merge`、`hold`。
- 安全：输入校验、协作者权限校验、`--force-with-lease` 推送。
- 冲突：中止变基并清理分支，评论说明，并添加 `rebase-conflict` 标签。
- 重试：网络失败按指数退避重试，默认 3 次。
- 通知：PR 评论 + 工作流摘要。

脚本与测试位于 `.github/scripts/`，详细说明见 `.github/docs/`：

- `.github/docs/workflow-integration.md`
- `.github/docs/security-measures.md`
- `.github/docs/integration-verification.md`

---

## 4. 周期扫描与镜像构建

1. `Dependency Health`（`.github/workflows/dependency-health.yml`）：每周通过 `google/osv-scanner-action` 递归扫描全部 manifest/lockfile，并运行覆盖校验。
2. `Version Check`（`.github/workflows/version-check.yml`）：每日及 Dockerfile/工作流/AGENTS 变更时运行 `scripts/validate-version-pins.rb`，确保 CI 运行时版本、Docker 基础镜像、Kotlin wrapper 与 AGENTS.md 的 JVM 约定一致。
3. `Docker Scheduled Build`（`.github/workflows/docker-scheduled-build.yml`）：每周构建全部 Docker 镜像并推送。
4. `Docker Build & Push`（`.github/workflows/docker-build-push.yml`）：可复用工作流；版本 tag 推送时构建并推送，`workflow_dispatch` 通过 `push_images` 控制是否推送。PR 镜像验证由 `Docker Dependency Validation` 与集成测试覆盖。

---

## 5. GitHub 仓库设置

以下条件需要在仓库设置中启用，才能让自动合并真正闭环：

1. 在 `Settings > Code security` 启用 Dependency graph、Dependabot alerts、Dependabot security updates、Code scanning。
2. 在 `Settings > General > Pull Requests` 启用 `Allow auto-merge`。
3. 在 `Settings > Actions > General` 允许工作流写权限。
4. 为 `main` 配置分支保护，要求 `Build & Test`、`Code Quality Checks`、`Dependency Review`、`WebSocket Integration Tests` 通过。
5. 要求分支保持最新，并禁止直接 push 到 `main`。

如果组织禁止 `GITHUB_TOKEN` 合并 PR，应改用最小权限 GitHub App token。

---

## 6. 日常操作

### 6.1 本地校验

```bash
ruby scripts/validate-dependency-automation.rb
bash .github/scripts/test-smart-skip.sh
bash .github/scripts/test-security-validation.sh
bash .github/scripts/test-error-handling.sh
bash .github/scripts/test-workflow-integration.sh
```

校验覆盖矩阵、脚本语法、安全校验、错误处理和流程集成；四套脚本测试同时由 `Code Quality Checks` 中的 `Workflow Automation Tests` 任务执行。

### 6.2 手动触发工作流

进入 GitHub Actions，选择对应工作流后执行 `Run workflow`：

- `Build & Test`：全量构建测试 12 种语言。
- `WebSocket Integration Tests`：全量 Docker smoke + 互操作矩阵。
- `Docker Build & Push`：按需构建/推送镜像。
- `Auto Rebase PRs`：可填写 `pr_number` 只处理一个 PR。
- `Dependency Health`：立即执行 OSV 扫描。

### 6.3 手动请求变基

在目标 PR 下评论 `/rebase`，需要评论者具有仓库写权限。PR 必须来自允许的作者且带有 `dependencies` 标签。

### 6.4 暂停某个依赖

在对应生态配置中增加 `ignore`，并注明原因、负责人和恢复日期。不得关闭全部更新来规避单个兼容问题。

---

## 7. 故障处理

| 现象 | 排查方向 | 处理方式 |
|---|---|---|
| 没有更新 PR | 安全设置、目录配置 | 运行 `scripts/validate-dependency-automation.rb` |
| lockfile 反复变化 | manifest 不一致 | 重新生成 lockfile |
| `Build & Test` 失败 | 对应语言的 `scripts/build.sh` 输出 | 查看语言工作流日志 |
| 自动变基未执行 | PR 标签/作者/CI 状态 | 检查 `dependencies` 标签和 `.github/auto-rebase-config.yml` |
| 变基冲突 | `rebase-conflict` 标签和 PR 评论 | 手工解决冲突后移除标签 |
| 自动合并未启用 | 分支保护/必需检查/仓库设置 | 检查第 5 节设置与 Required checks |
| OSV 扫描失败 | 新增高危漏洞 | 升级或替换依赖 |

---

## 8. 验收标准

1. `scripts/validate-dependency-automation.rb` 校验通过，输出 13 个更新目标和 12 个 Dockerfile。
2. `Build & Test` 在 push/PR 时对 12 种语言全部运行，并支持定时与手动触发。
3. 所有 lockfile 与 manifest 一致。
4. `Dependency Review`、`Docker Dependency Validation`、`WebSocket Integration Tests`、`Code Quality Checks`、`Dependency Health` 工作流可用。
5. 非主版本 PR 通过必需检查后可以 squash 自动合并；主版本升级不自动合并。
6. 自动变基工作流通过四套脚本测试，并可在既有 PR 上完成变基。
7. OSV 扫描可手动和定时执行，高危变更被阻止。
