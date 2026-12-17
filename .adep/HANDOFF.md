# HANDOFF

## 当前目标与范围
将仓库中用户提供的 ADEP v1.8.0-beta.1 更新（含 v1.7/v1.8：交接路径迁移至 `.adep/`、P0–P9 生产级工程治理、54 个角色增强及新增文档/测试）安装到全局并提交推送到 GitHub 仓库 zpm-esther/adep（main）。非目标：不修改用户提供的更新内容，不创建标签、Release 或开启远程分支保护。

## 关键决策与约束
- 已按 R0–R7 完成设计论证并登记 L2 设计记录（state design 与 state design-check 通过，审查模式 independent，记录首轮审查发现与处置）。
- 关键事实：工作区包含 70 个已跟踪/新增文件的 v1.7/v1.8 更新；原基线提交 997328c；`hooks/adep.py` 将 DOCS 统一为 `.adep/TODO.md` 与 `.adep/HANDOFF.md` 并增加符号链接检查；`install.py` 新增旧版交接迁移与 runtime/tmp 排除规则；新增 `docs/production.zh-CN.md`、`docs/test-results-v1.6.md`、`docs/test-results-v1.7.md`、`tests/test_production.py`、`tests/test_workspace.py`。
- 迁移执行：按 v1.7 升级说明运行全局 `install.py repo . --init`，已验证旧版结构的根目录 TODO.md/HANDOFF.md 自动迁移到 `.adep/`，`.adep/runtime/`、`.adep/tmp/` 通过本地排除规则忽略，`.adep/state.json` 保持忽略；`.adep/TODO.md` 与 `.adep/HANDOFF.md` 纳入版本控制。
- 备选方案：不合入迁移直接推送旧根目录交接（新门禁要求 `.adep/` 路径，不采用）；执行迁移后以新路径更新交接再提交（采用，具备冲突保护且测试覆盖）。
- 第 4.1 节架构评估：本次为已有协议与角色资产发布，新增生产治理文档与交接路径迁移，无新增业务核心流程或扩展点实现；迁移与冲突保护由 install.py migrate_legacy 及 test_workspace 覆盖，架构分类沿用现状。
- 独立审查：adep-reviewer 首轮审查（T-REVIEW-V18）发现 2 项 Important：TEST-RESULTS 与实际验证基线矛盾、交接状态提前声明未完成事实；已补充 TEST-RESULTS 的 Windows 全量复验与基线说明，并将交接状态调整为与真实状态一致、登记设计记录；复核已通过，无新的 Critical/Important。5 项 Minor（新测试缺中文 docstring、迁移失败回滚与 TODO-FIN/repo --init 覆盖缺口、部分文档版本号仍为 v1.7、生产文档与 CLAUDE.md 重复维护、安装器边角提示与顺序）不阻塞本次发布，为保持用户更新内容范围未修改，记录供后续改进。
- 全局安装已执行：`python install.py global` 更新全局规则、安装器、Hooks 与 54 个角色（备份后缀 .adep-backup-20261217-115040-* 与 .adep-backup-20261217-115041-*）；`install.py agents --check` 通过，全局 CLAUDE.md/hooks/adep.py/install.py 与仓库一致。
- 状态管理仅通过全局 `adep.py state` CLI 执行；提交前更新 `.adep/TODO.md` 与 `.adep/HANDOFF.md`，暂存代码与 TODO 后运行 stamp，再暂存 HANDOFF 提交。

## 任务进度
- [x] S0–S2：检查工作区与远端基线，阅读 v1.7/v1.8 变更（迁移逻辑、生产治理 P0–P9、角色增强、测试与文档）。
- [x] S3：登记 L2 设计记录并通过 state design-check。
- [x] S4：明确发布任务分工（Leader + adep-reviewer 独立审查）与文件边界。
- [x] S7：Windows / Python 3.11.15 / git 2.49.0.windows.1 下执行 `python -m unittest discover -s tests -v`，45 项中 44 通过、1 项 skipped（平台不支持创建符号链接），66.515s，退出码 0。
- [x] S8：adep-reviewer 独立审查首轮 2 项 Important 修复后复核通过（T-REVIEW-V18）。
- [~] S9：已执行全局安装与旧交接迁移并更新交接文档；本次提交推送及远程核对待执行。

## 立即执行步骤
在干净克隆中复验或检查当前状态：

```bash
git clone https://github.com/zpm-esther/adep.git
cd adep
PYTHONUTF8=1 python -m unittest discover -s tests -v
python "$HOME/.claude/hooks/adep/adep.py" state show
```

## 验收标准与验证证据
- 验收标准：远程 main 包含 ADEP v1.8.0-beta.1 全部更新及 `.adep/` 交接迁移且 HEAD 与本地一致；全局安装为 v1.8；测试与独立审查通过。
- 验证证据：`PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v` 45 项中 44 通过、1 skipped（66.515s，退出码 0）；`install.py repo . --check` 与 `install.py agents --check` 通过；全局 CLAUDE.md/hooks/adep.py/install.py 与仓库 v1.8 经 diff 一致；测试结果与基线说明已补充到 TEST-RESULTS.md；提交后执行 `git ls-remote origin` 核对远程 main 与本地 HEAD。
- 未验证事项：真实 Claude Code 客户端中 v1.8 规则与 54 角色的实际加载执行（需重启客户端并通过 /hooks 与 /agents 确认）；Windows 符号链接保护用例因平台限制跳过；本次未在 Linux CI 重跑。

## 阻塞与风险
无未决阻塞。风险与限制：交接路径迁移属于持久化结构变更，旧分支仍使用根目录路径，需在本次提交后使用 `.adep/` 交接；本地 Hooks 非不可绕过安全边界；生产治理 P0–P9 为提示词与证据约束而非新增自动 Hook；全局安装覆盖全局配置已保留备份。

## 工作区与资源状态
- 本地仓库 C:/mypro/JavaProject/adep，分支 main，远程 origin 指向 https://github.com/zpm-esther/adep.git；上一提交 997328c。
- 全局配置备份位于 ~/.claude、~/.claude/hooks/adep 与 ~/.claude/agents 下（后缀 .adep-backup-20261217-115040-* 与 .adep-backup-20261217-115041-*）。
- `.adep/runtime/`、`.adep/tmp/`、`.adep/state.json`、`.idea/` 与 `__pycache__/` 均被忽略规则排除；根目录旧 TODO.md/HANDOFF.md 已迁入 `.adep/` 并在本次提交中删除；无后台进程或临时服务运行。

## 权限与交接边界
用户已明确授权将本次 v1.8 更新安装到全局并提交推送到 zpm-esther/adep.git。本次未修改用户提供的源码、角色与文档内容（仅补充 TEST-RESULTS 的 Windows 复验与基线说明），未执行强制推送、标签、分支删除或镜像推送操作。

代码快照 SHA256: 5c75e0efab25aa8d957b674eddd5d6b423f6e7610c23a3ba7f14a28108f4a7ea
