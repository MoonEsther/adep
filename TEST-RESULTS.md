# ADEP v1.2.0-beta.1 — 实际测试记录

- 环境：Linux / Python 3.13.5 / Git 2.47.3。
- 方式：独立临时仓库，逐用例执行，最多 6 路并行；Claude Code 事件通过 stdin 模拟。无网络、无用户仓库写入。
- 最终版本结果：22/22 通过；失败 0；未完成 0。
- 复现命令：`python -m unittest discover -s tests -v`。
- 修改前复现：长且损坏的 Hook JSON 在 PostToolUse 返回 2 并输出 `Expecting ',' delimiter`；新增测试在旧版失败，升级后验证提醒型处理。
- 13 个原有 Git/交接与任务证据校验函数 AST 与 v1.1 完全一致，原有快照及 Push 门禁不放宽。
- 新增并发测试：12 个独立进程通过 CLI 登记不同任务，验证无丢失且状态文件可解析。
- 未验证：真实 Claude Code 客户端、Windows/macOS 及用户当前项目的实际损坏输入。无法确认截图的原始 JSON 来自 stdin 还是项目状态。Windows 锁与文件替换分支需由 CI 或本机测试验证。

## 最终用例原始输出

### test_actual_non_head_ref — 通过

```text
test_actual_non_head_ref (test_adep.GateTests.test_actual_non_head_ref)
原生门禁读取实际引用，而不是误检当前 HEAD。 ... ok

----------------------------------------------------------------------
Ran 1 test in 11.920s

OK
```

### test_bom_and_unicode_input — 通过

```text
test_bom_and_unicode_input (test_adep.GateTests.test_bom_and_unicode_input)
UTF-8 BOM 与长中文、特殊字符输入不应产生假门禁错误。 ... ok

----------------------------------------------------------------------
Ran 1 test in 9.416s

OK
```

### test_config_event_hint — 通过

```text
test_config_event_hint (test_adep.GateTests.test_config_event_hint)
每个 Hook 显式传入事件名，避免输入损坏时无法识别提醒型事件。 ... ok

----------------------------------------------------------------------
Ran 1 test in 10.179s

OK
```

### test_dirty_docs — 通过

```text
test_dirty_docs (test_adep.GateTests.test_dirty_docs)
工作区交接修改未提交时拒绝推送。 ... ok

----------------------------------------------------------------------
Ran 1 test in 8.503s

OK
```

### test_first_push_and_update — 通过

```text
test_first_push_and_update (test_adep.GateTests.test_first_push_and_update)
首次无 upstream 推送及后续完整交接推送成功。 ... ok

----------------------------------------------------------------------
Ran 1 test in 16.960s

OK
```

### test_foreign_hook_preserved — 通过

```text
test_foreign_hook_preserved (test_adep.GateTests.test_foreign_hook_preserved)
第三方门禁冲突时不覆盖，不创建项目模板。 ... ok

----------------------------------------------------------------------
Ran 1 test in 8.158s

OK
```

### test_global_installer_bootstrap — 通过

```text
test_global_installer_bootstrap (test_adep.GateTests.test_global_installer_bootstrap)
全局安装后不依赖解压目录，Leader 可初始化任意新仓库。 ... ok

----------------------------------------------------------------------
Ran 1 test in 23.066s

OK
```

### test_global_rules_backup — 通过

```text
test_global_rules_backup (test_adep.GateTests.test_global_rules_backup)
安装协议时保留原全局规则备份，重复安装不丢失备份。 ... ok

----------------------------------------------------------------------
Ran 1 test in 11.379s

OK
```

### test_install_merge_idempotent — 通过

```text
test_install_merge_idempotent (test_adep.GateTests.test_install_merge_idempotent)
重复安装不产生重复 Hook，也不删除无关配置。 ... ok

----------------------------------------------------------------------
Ran 1 test in 7.828s

OK
```

### test_invalid_state_advisory_and_strict — 通过

```text
test_invalid_state_advisory_and_strict (test_adep.GateTests.test_invalid_state_advisory_and_strict)
坏状态不冒充规则违规，编辑后提示、任务验收仍拒绝；不静默重置。 ... ok

----------------------------------------------------------------------
Ran 1 test in 15.796s

OK
```

### test_malformed_hook_input — 通过

```text
test_malformed_hook_input (test_adep.GateTests.test_malformed_hook_input)
长输入损坏时根据配置事件分类，提醒不冒充通过，推送前仍阻断。 ... ok

----------------------------------------------------------------------
Ran 1 test in 18.027s

OK
```

### test_new_branch_without_update — 通过

```text
test_new_branch_without_update (test_adep.GateTests.test_new_branch_without_update)
新分支最后提交没有更新交接时拒绝，即使没有 upstream。 ... ok

----------------------------------------------------------------------
Ran 1 test in 18.502s

OK
```

### test_placeholder — 通过

```text
test_placeholder (test_adep.GateTests.test_placeholder)
模板占位符不能用于打快照。 ... ok

----------------------------------------------------------------------
Ran 1 test in 13.008s

OK
```

### test_pretool — 通过

```text
test_pretool (test_adep.GateTests.test_pretool)
检查独立 push、git.exe、复合命令、跳过 Hook 及普通 Bash。 ... ok

----------------------------------------------------------------------
Ran 1 test in 22.855s

OK
```

### test_repair_without_backup — 通过

```text
test_repair_without_backup (test_adep.GateTests.test_repair_without_backup)
旧版没有备份时，必须显式按交接重建，原件保留并标记阻塞。 ... ok

----------------------------------------------------------------------
Ran 1 test in 12.569s

OK
```

### test_session_and_compact — 通过

```text
test_session_and_compact (test_adep.GateTests.test_session_and_compact)
读取交接、手动压缩阻断和自动压缩保留恢复指令。 ... ok

----------------------------------------------------------------------
Ran 1 test in 12.400s

OK
```

### test_stale_after_commit — 通过

```text
test_stale_after_commit (test_adep.GateTests.test_stale_after_commit)
交接之后再提交代码，原生 Git 和 Claude 均拒绝。 ... ok

----------------------------------------------------------------------
Ran 1 test in 13.462s

OK
```

### test_state_cli_concurrent_updates — 通过

```text
test_state_cli_concurrent_updates (test_adep.GateTests.test_state_cli_concurrent_updates)
多个进程同时登记不同任务，不丢失更新或产生半截 JSON。 ... ok

----------------------------------------------------------------------
Ran 1 test in 20.080s

OK
```

### test_state_recovery — 通过

```text
test_state_recovery (test_adep.GateTests.test_state_recovery)
保留损坏原件，显式恢复有效备份并标记阻塞，不伪造完成。 ... ok

----------------------------------------------------------------------
Ran 1 test in 18.164s

OK
```

### test_stop_and_posttool — 通过

```text
test_stop_and_posttool (test_adep.GateTests.test_stop_and_posttool)
Leader 未完成阻断，等待确认放行，S9 验收后通过，修改后给出提示。 ... ok

----------------------------------------------------------------------
Ran 1 test in 17.546s

OK
```

### test_task_and_agents — 通过

```text
test_task_and_agents (test_adep.GateTests.test_task_and_agents)
登记任务无证据时阻断，有证据后通过；未登记调查 Agent 放行。 ... ok

----------------------------------------------------------------------
Ran 1 test in 16.275s

OK
```

### test_worktree_bootstrap — 通过

```text
test_worktree_bootstrap (test_adep.GateTests.test_worktree_bootstrap)
共享原生 Hook，工作树各自初始化独立状态。 ... ok

----------------------------------------------------------------------
Ran 1 test in 9.569s

OK
```

## v1.1 历史记录（以下非本次测试）

# ADEP v1.1 — 实际测试记录

- 测试环境：Linux / Python 3.13.5 / git version 2.47.3
- 测试方法：每项 unittest 在独立临时 Git 工作树和裸远程仓库运行；模拟 Claude Code JSON 事件，不联网，不修改用户仓库。
- 结果：15 项全部通过（每项单独执行，4 路并行）。新增初始化测试在修改前失败，修复后通过。
- 复现命令：`python -m unittest discover -s tests -v`。
- 未验证：真实 Claude Code 客户端、Windows/Git Bash、用户现有第三方 Hook 的实际串联、真实多 Agent 自动遵守流程。初始化由 Leader 按 S0 触发，非 Hook 自动执行；结构检查不能证明交接语义或真实测试结果。本地门禁不是不可绕过的安全边界。

## 用例

- [x] `test_actual_non_head_ref`
- [x] `test_dirty_docs`
- [x] `test_first_push_and_update`
- [x] `test_foreign_hook_preserved`
- [x] `test_global_installer_bootstrap`
- [x] `test_global_rules_backup`
- [x] `test_install_merge_idempotent`
- [x] `test_new_branch_without_update`
- [x] `test_placeholder`
- [x] `test_pretool`
- [x] `test_session_and_compact`
- [x] `test_stale_after_commit`
- [x] `test_stop_and_posttool`
- [x] `test_task_and_agents`
- [x] `test_worktree_bootstrap`

## 原始输出

```text
test_actual_non_head_ref: 0
test_actual_non_head_ref (test_adep.GateTests.test_actual_non_head_ref)
原生门禁读取实际引用，而不是误检当前 HEAD。 ... ok

----------------------------------------------------------------------
Ran 1 test in 5.454s

OK

test_dirty_docs: 0
test_dirty_docs (test_adep.GateTests.test_dirty_docs)
工作区交接修改未提交时拒绝推送。 ... ok

----------------------------------------------------------------------
Ran 1 test in 4.379s

OK

test_first_push_and_update: 0
test_first_push_and_update (test_adep.GateTests.test_first_push_and_update)
首次无 upstream 推送及后续完整交接推送成功。 ... ok

----------------------------------------------------------------------
Ran 1 test in 6.168s

OK

test_foreign_hook_preserved: 0
test_foreign_hook_preserved (test_adep.GateTests.test_foreign_hook_preserved)
第三方门禁冲突时不覆盖，不创建项目模板。 ... ok

----------------------------------------------------------------------
Ran 1 test in 4.307s

OK

test_global_installer_bootstrap: 0
test_global_installer_bootstrap (test_adep.GateTests.test_global_installer_bootstrap)
全局安装后不依赖解压目录，Leader 可初始化任意新仓库。 ... ok

----------------------------------------------------------------------
Ran 1 test in 6.735s

OK

test_global_rules_backup: 0
test_global_rules_backup (test_adep.GateTests.test_global_rules_backup)
安装协议时保留原全局规则备份，重复安装不丢失备份。 ... ok

----------------------------------------------------------------------
Ran 1 test in 3.853s

OK

test_install_merge_idempotent: 0
test_install_merge_idempotent (test_adep.GateTests.test_install_merge_idempotent)
重复安装不产生重复 Hook，也不删除无关配置。 ... ok

----------------------------------------------------------------------
Ran 1 test in 3.853s

OK

test_new_branch_without_update: 0
test_new_branch_without_update (test_adep.GateTests.test_new_branch_without_update)
新分支最后提交没有更新交接时拒绝，即使没有 upstream。 ... ok

----------------------------------------------------------------------
Ran 1 test in 5.994s

OK

test_placeholder: 0
test_placeholder (test_adep.GateTests.test_placeholder)
模板占位符不能用于打快照。 ... ok

----------------------------------------------------------------------
Ran 1 test in 3.751s

OK

test_pretool: 0
test_pretool (test_adep.GateTests.test_pretool)
检查独立 push、git.exe、复合命令、跳过 Hook 及普通 Bash。 ... ok

----------------------------------------------------------------------
Ran 1 test in 10.200s

OK

test_session_and_compact: 0
test_session_and_compact (test_adep.GateTests.test_session_and_compact)
读取交接、手动压缩阻断和自动压缩保留恢复指令。 ... ok

----------------------------------------------------------------------
Ran 1 test in 5.596s

OK

test_stale_after_commit: 0
test_stale_after_commit (test_adep.GateTests.test_stale_after_commit)
交接之后再提交代码，原生 Git 和 Claude 均拒绝。 ... ok

----------------------------------------------------------------------
Ran 1 test in 5.960s

OK

test_stop_and_posttool: 0
test_stop_and_posttool (test_adep.GateTests.test_stop_and_posttool)
Leader 未完成阻断，等待确认放行，S9 验收后通过，修改后给出提示。 ... ok

----------------------------------------------------------------------
Ran 1 test in 6.760s

OK

test_task_and_agents: 0
test_task_and_agents (test_adep.GateTests.test_task_and_agents)
登记任务无证据时阻断，有证据后通过；未登记调查 Agent 放行。 ... ok

----------------------------------------------------------------------
Ran 1 test in 7.674s

OK

test_worktree_bootstrap: 0
test_worktree_bootstrap (test_adep.GateTests.test_worktree_bootstrap)
共享原生 Hook，工作树各自初始化独立状态。 ... ok

----------------------------------------------------------------------
Ran 1 test in 3.825s

OK

```


## GitHub 公开版复验（2026-12-15）

保留原运行时代码，重新执行完整测试集：`python -m unittest discover -s tests -v`。Linux / Python 3.13.5 / git version 2.47.3。退出码 0，15 项通过。以下为本次原始输出；Windows、macOS 及真实 Claude Code 集成尚未验证，新增 CI 尚未在 GitHub 运行。

```text
test_actual_non_head_ref (test_adep.GateTests.test_actual_non_head_ref)
原生门禁读取实际引用，而不是误检当前 HEAD。 ... ok
test_dirty_docs (test_adep.GateTests.test_dirty_docs)
工作区交接修改未提交时拒绝推送。 ... ok
test_first_push_and_update (test_adep.GateTests.test_first_push_and_update)
首次无 upstream 推送及后续完整交接推送成功。 ... ok
test_foreign_hook_preserved (test_adep.GateTests.test_foreign_hook_preserved)
第三方门禁冲突时不覆盖，不创建项目模板。 ... ok
test_global_installer_bootstrap (test_adep.GateTests.test_global_installer_bootstrap)
全局安装后不依赖解压目录，Leader 可初始化任意新仓库。 ... ok
test_global_rules_backup (test_adep.GateTests.test_global_rules_backup)
安装协议时保留原全局规则备份，重复安装不丢失备份。 ... ok
test_install_merge_idempotent (test_adep.GateTests.test_install_merge_idempotent)
重复安装不产生重复 Hook，也不删除无关配置。 ... ok
test_new_branch_without_update (test_adep.GateTests.test_new_branch_without_update)
新分支最后提交没有更新交接时拒绝，即使没有 upstream。 ... ok
test_placeholder (test_adep.GateTests.test_placeholder)
模板占位符不能用于打快照。 ... ok
test_pretool (test_adep.GateTests.test_pretool)
检查独立 push、git.exe、复合命令、跳过 Hook 及普通 Bash。 ... ok
test_session_and_compact (test_adep.GateTests.test_session_and_compact)
读取交接、手动压缩阻断和自动压缩保留恢复指令。 ... ok
test_stale_after_commit (test_adep.GateTests.test_stale_after_commit)
交接之后再提交代码，原生 Git 和 Claude 均拒绝。 ... ok
test_stop_and_posttool (test_adep.GateTests.test_stop_and_posttool)
Leader 未完成阻断，等待确认放行，S9 验收后通过，修改后给出提示。 ... ok
test_task_and_agents (test_adep.GateTests.test_task_and_agents)
登记任务无证据时阻断，有证据后通过；未登记调查 Agent 放行。 ... ok
test_worktree_bootstrap (test_adep.GateTests.test_worktree_bootstrap)
共享原生 Hook，工作树各自初始化独立状态。 ... ok

----------------------------------------------------------------------
Ran 15 tests in 80.504s

OK
```
