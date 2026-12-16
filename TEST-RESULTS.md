# ADEP v1.4.0-beta.1 — 验证记录

## 本次实际验证（2026-12-16）

- 基线：`ADEP-v1.3.0-beta.1.zip`，26 个文件全部保留；新增架构指南 1 个文件。原有规则逐行比较仅标题版本号替换，其余为插入（新增 98 行）。
- 运行逻辑：以下核心文件及其他未改动文件经逐字节比较完全一致；Python 编译、settings.json 与状态模板 JSON 解析通过。未新增运行时 Hook 或状态字段。
- 回归命令：`python -m unittest discover -s tests -v`，Linux / Python 3.13.5 / Git 2.47.3。5 项已完成并通过；第 6 项执行过程中触及工具时限，未得到结果。剩余 24 项不能计作本版通过。以下保留实际输出及 v1.3 历史报告，历史 29 项通过不等于本版全量重跑。
- 未在真实 Claude Code、Windows/macOS 或多 Agent 宿主验证新增提示词执行效果；新增架构规范由 Leader 执行，不是专用程序化语义门禁。
- 发布修复（2026-12-16）：v1.4 更新未同步修改 `tests/test_adep.py` 中全局规则版本断言，导致 `test_global_rules_backup` 失败；已将断言由 `ADEP v1.3` 修正为 `ADEP v1.4`，运行时代码未改。Windows / Python 3.11.15 / git 2.49.0.windows.1 下执行 `PYTHONUTF8=1 python -m unittest discover -s tests -v`，29 项全部通过（49.647s，退出码 0）。

| 核心文件 | SHA256 | 与 v1.3 对比/说明 |
| --- | --- | --- |
| `hooks/adep.py` | `1e970a43c70fcc8dbc1caa91256318b1ebad22b530651bdaca3974d0a2aa3546` | 相同 |
| `install.py` | `c807bd08ec548da33eef52f513b85a16aadfc0c3776ebcfc5edf063e9b4d03f7` | 相同 |
| `settings.json` | `1ae982330f47484aad40c463973dd09c95252dfd2041817f965c1af45fe8980f` | 相同 |
| `templates/TODO.md` | `2731dea52810bf5025c584ffc95f6f58f5fd251e923dfa7aab1b2b4783d51d83` | 相同 |
| `templates/HANDOFF.md` | `4c67cfe2712f6e4abb9eab0ff893b0d0536a749c03fa529ecd5a5943caa29c01` | 相同 |
| `templates/state.json` | `157646db7c24741996f3a6837223e6a93753c3cbee5086d48fa2d1d6a7458643` | 相同 |
| `tests/test_adep.py` | `f406c4354704d5db6eafe44a60ede58ddc326fd54358b6e58657473fb598c78b` | 发布修复：仅全局规则版本断言由 v1.3 更新为 v1.4 |
| `.github/workflows/ci.yml` | `e87728876d7bb576ddb3c57990217cdd020d0bb42f362d402100357f50b2a471` | 相同 |

```text
test_actual_non_head_ref (test_adep.GateTests.test_actual_non_head_ref)
原生门禁读取实际引用，而不是误检当前 HEAD。 ... ok
test_bom_and_unicode_input (test_adep.GateTests.test_bom_and_unicode_input)
UTF-8 BOM 与长中文、特殊字符输入不应产生假门禁错误。 ... ok
test_config_event_hint (test_adep.GateTests.test_config_event_hint)
每个 Hook 显式传入事件名，避免输入损坏时无法识别提醒型事件。 ... ok
test_design_gate_rejects_invalid (test_adep.GateTests.test_design_gate_rejects_invalid)
缺失事实、重复方案、占位审查或未解决重要问题均不得通过。 ... ok
test_design_gate_required (test_adep.GateTests.test_design_gate_required)
L2/L3 未登记设计证据不能进入 S4–S9，失败不修改状态。 ... ok
test_design_level_and_legacy (test_adep.GateTests.test_design_level_and_legacy)
新任务必须分级，L1 可快速通过；旧活动状态保留但新任务须登记。 ...
[执行时限终止；无最终测试汇总]
```

## v1.3 历史测试记录（非本次重跑）

# ADEP v1.3.0-beta.1 — 实际测试记录

- 环境：Linux / Python 3.13.5 / Git 2.47.3。
- 结果：29 个不同测试用例全部通过（22 个原有回归用例、7 个新增用例）。逐用例在独立临时仓库执行，分批并行；不访问网络，不写用户仓库。Claude Code 事件为模拟输入。
- 复现：`python -m unittest discover -s tests -v`。本次以 `python -m unittest discover -s tests -p test_adep.py -k <用例名> -v` 分别运行，避免长任务整体超时。
- RED：新增设计门禁用例在 v1.2 实现上运行失败（不接受 level 字段），随后实现设计记录校验，新增用例通过。
- 测试期间进一步补强旧版空闲状态迁移；再次执行 6 个直接受该调整影响的设计用例，均通过。记录以下最新结果；其他已通过用例的证据保留，未声称最终字节版本完整串行重跑。
- 源码核对：settings.json、install.py 与 v1.2 逐字节一致；原有 23 个顶层函数 AST 一致，3 个函数更新（validate_state、state_cli、lifecycle），新增 2 个设计校验函数。Git/交接/快照及任务证据核心校验未修改。
- Python 编译检查通过；文档相对链接检查通过。
- 限制：未在真实 Claude Code、Windows/macOS 或 Superpowers 环境验证。结构检查不能证明分析质量、证据真实性、真实代理调用或强制每次编辑。Worktree 规则由提示词约束，未新增专门的工具拦截。旧活动状态兼容迁移，不自动重置。

## 逐用例实际输出

### test_actual_non_head_ref

```text
test_actual_non_head_ref (test_adep.GateTests.test_actual_non_head_ref)
原生门禁读取实际引用，而不是误检当前 HEAD。 ... ok

----------------------------------------------------------------------
Ran 1 test in 38.961s

OK
```

### test_bom_and_unicode_input

```text
test_bom_and_unicode_input (test_adep.GateTests.test_bom_and_unicode_input)
UTF-8 BOM 与长中文、特殊字符输入不应产生假门禁错误。 ... ok

----------------------------------------------------------------------
Ran 1 test in 32.229s

OK
```

### test_config_event_hint

```text
test_config_event_hint (test_adep.GateTests.test_config_event_hint)
每个 Hook 显式传入事件名，避免输入损坏时无法识别提醒型事件。 ... ok

----------------------------------------------------------------------
Ran 1 test in 34.641s

OK
```

### test_design_gate_rejects_invalid

```text
test_design_gate_rejects_invalid (test_adep.GateTests.test_design_gate_rejects_invalid)
缺失事实、重复方案、占位审查或未解决重要问题均不得通过。 ... ok

----------------------------------------------------------------------
Ran 1 test in 71.192s

OK
```

### test_design_gate_required

```text
test_design_gate_required (test_adep.GateTests.test_design_gate_required)
L2/L3 未登记设计证据不能进入 S4–S9，失败不修改状态。 ... ok

----------------------------------------------------------------------
Ran 1 test in 87.577s

OK
```

### test_design_level_and_legacy

```text
test_design_level_and_legacy (test_adep.GateTests.test_design_level_and_legacy)
新任务必须分级，L1 可快速通过；旧活动状态保留但新任务须登记。 ... ok

----------------------------------------------------------------------
Ran 1 test in 74.613s

OK
```

### test_design_old_idle_migration_and_no_downgrade

```text
test_design_old_idle_migration_and_no_downgrade (test_adep.GateTests.test_design_old_idle_migration_and_no_downgrade)
旧空闲状态开始新任务须分级；活动任务不得降低等级。 ... ok

----------------------------------------------------------------------
Ran 1 test in 69.456s

OK
```

### test_design_recovery_requires_recheck

```text
test_design_recovery_requires_recheck (test_adep.GateTests.test_design_recovery_requires_recheck)
从旧备份恢复后不得直接复用设计通过记录继续正式实现。 ... ok

----------------------------------------------------------------------
Ran 1 test in 64.730s

OK
```

### test_design_rollback_invalidates

```text
test_design_rollback_invalidates (test_adep.GateTests.test_design_rollback_invalidates)
回退需求或设计时自动废止旧记录，不能复用失效的审查。 ... ok

----------------------------------------------------------------------
Ran 1 test in 60.073s

OK
```

### test_design_stop_and_advisory

```text
test_design_stop_and_advisory (test_adep.GateTests.test_design_stop_and_advisory)
结构化记录缺失时不能完整交付，编辑后仍是提醒而非阻断。 ... ok

----------------------------------------------------------------------
Ran 1 test in 30.196s

OK
```

### test_dirty_docs

```text
test_dirty_docs (test_adep.GateTests.test_dirty_docs)
工作区交接修改未提交时拒绝推送。 ... ok

----------------------------------------------------------------------
Ran 1 test in 25.330s

OK
```

### test_first_push_and_update

```text
test_first_push_and_update (test_adep.GateTests.test_first_push_and_update)
首次无 upstream 推送及后续完整交接推送成功。 ... ok

----------------------------------------------------------------------
Ran 1 test in 37.982s

OK
```

### test_foreign_hook_preserved

```text
test_foreign_hook_preserved (test_adep.GateTests.test_foreign_hook_preserved)
第三方门禁冲突时不覆盖，不创建项目模板。 ... ok

----------------------------------------------------------------------
Ran 1 test in 23.977s

OK
```

### test_global_installer_bootstrap

```text
test_global_installer_bootstrap (test_adep.GateTests.test_global_installer_bootstrap)
全局安装后不依赖解压目录，Leader 可初始化任意新仓库。 ... ok

----------------------------------------------------------------------
Ran 1 test in 47.599s

OK
```

### test_global_rules_backup

```text
test_global_rules_backup (test_adep.GateTests.test_global_rules_backup)
安装协议时保留原全局规则备份，重复安装不丢失备份。 ... ok

----------------------------------------------------------------------
Ran 1 test in 28.033s

OK
```

### test_install_merge_idempotent

```text
test_install_merge_idempotent (test_adep.GateTests.test_install_merge_idempotent)
重复安装不产生重复 Hook，也不删除无关配置。 ... ok

----------------------------------------------------------------------
Ran 1 test in 22.995s

OK
```

### test_invalid_state_advisory_and_strict

```text
test_invalid_state_advisory_and_strict (test_adep.GateTests.test_invalid_state_advisory_and_strict)
坏状态不冒充规则违规，编辑后提示、任务验收仍拒绝；不静默重置。 ... ok

----------------------------------------------------------------------
Ran 1 test in 36.139s

OK
```

### test_malformed_hook_input

```text
test_malformed_hook_input (test_adep.GateTests.test_malformed_hook_input)
长输入损坏时根据配置事件分类，提醒不冒充通过，推送前仍阻断。 ... ok

----------------------------------------------------------------------
Ran 1 test in 50.670s

OK
```

### test_new_branch_without_update

```text
test_new_branch_without_update (test_adep.GateTests.test_new_branch_without_update)
新分支最后提交没有更新交接时拒绝，即使没有 upstream。 ... ok

----------------------------------------------------------------------
Ran 1 test in 49.288s

OK
```

### test_placeholder

```text
test_placeholder (test_adep.GateTests.test_placeholder)
模板占位符不能用于打快照。 ... ok

----------------------------------------------------------------------
Ran 1 test in 32.181s

OK
```

### test_pretool

```text
test_pretool (test_adep.GateTests.test_pretool)
检查独立 push、git.exe、复合命令、跳过 Hook 及普通 Bash。 ... ok

----------------------------------------------------------------------
Ran 1 test in 90.441s

OK
```

### test_repair_without_backup

```text
test_repair_without_backup (test_adep.GateTests.test_repair_without_backup)
旧版没有备份时，必须显式按交接重建，原件保留并标记阻塞。 ... ok

----------------------------------------------------------------------
Ran 1 test in 40.483s

OK
```

### test_session_and_compact

```text
test_session_and_compact (test_adep.GateTests.test_session_and_compact)
读取交接、手动压缩阻断和自动压缩保留恢复指令。 ... ok

----------------------------------------------------------------------
Ran 1 test in 46.857s

OK
```

### test_stale_after_commit

```text
test_stale_after_commit (test_adep.GateTests.test_stale_after_commit)
交接之后再提交代码，原生 Git 和 Claude 均拒绝。 ... ok

----------------------------------------------------------------------
Ran 1 test in 61.562s

OK
```

### test_state_cli_concurrent_updates

```text
test_state_cli_concurrent_updates (test_adep.GateTests.test_state_cli_concurrent_updates)
多个进程同时登记不同任务，不丢失更新或产生半截 JSON。 ... ok

----------------------------------------------------------------------
Ran 1 test in 64.335s

OK
```

### test_state_recovery

```text
test_state_recovery (test_adep.GateTests.test_state_recovery)
保留损坏原件，显式恢复有效备份并标记阻塞，不伪造完成。 ... ok

----------------------------------------------------------------------
Ran 1 test in 77.991s

OK
```

### test_stop_and_posttool

```text
test_stop_and_posttool (test_adep.GateTests.test_stop_and_posttool)
Leader 未完成阻断，等待确认放行，S9 验收后通过，修改后给出提示。 ... ok

----------------------------------------------------------------------
Ran 1 test in 66.126s

OK
```

### test_task_and_agents

```text
test_task_and_agents (test_adep.GateTests.test_task_and_agents)
登记任务无证据时阻断，有证据后通过；未登记调查 Agent 放行。 ... ok

----------------------------------------------------------------------
Ran 1 test in 74.878s

OK
```

### test_worktree_bootstrap

```text
test_worktree_bootstrap (test_adep.GateTests.test_worktree_bootstrap)
共享原生 Hook，工作树各自初始化独立状态。 ... ok

----------------------------------------------------------------------
Ran 1 test in 44.669s

OK
```

