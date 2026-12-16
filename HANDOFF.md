# HANDOFF

## 当前目标与范围
将仓库中的 ADEP v1.4.0-beta.1 更新安装到本机全局环境并提交推送到 GitHub 仓库 MoonEsther/adep（main），同时修复回归测试暴露的全局规则版本断言遗留。非目标：不改动 v1.4 运行时代码与架构文档内容，不创建标签、Release 或开启远程分支保护。

## 关键决策与约束
- 已按 R0–R7 完成设计论证并登记 L2 设计记录（state design 与 state design-check 均通过）。
- 事实与发现：v1.4 更新包含 10 个已跟踪文件修改并新增 docs/core-flows.zh-CN.md；初始运行 29 项回归测试时 test_global_rules_backup 失败，原因是 tests/test_adep.py 第 207 行仍断言 ADEP v1.3 而 v1.4 CLAUDE.md 已升级；其余 28 项通过且 hooks/adep.py 等运行时代码与 v1.3 一致。
- 备选方案：带已知失败直接发布（拒绝，测试失败破坏门禁可信度）与最小更新测试断言为 ADEP v1.4 后重跑（采用，不修改运行时代码）。
- 第 4.1 节架构评估：本次仅涉及协议文档、版本号与测试断言修正，无核心流程、扩展点或运行时代码变更，架构分类不适用；架构说明沿用已有 docs/architecture.md 与新增 docs/core-flows.zh-CN.md，不新建架构记录。
- 反例与风险：若重跑仍有失败、全局文件不一致或快照校验失败则停止发布并依据备份恢复；真实 Claude Code 客户端端到端加载尚未实测，需重启客户端确认。
- 全局安装通过仓库根目录 `install.py global` 完成并保留备份（后缀 .adep-backup-20261216-165855-*）；随后执行全局 `install.py repo . --init` 与 `--check`。
- 状态管理仅通过全局 `adep.py state` CLI 执行；推送前按固定标题更新 TODO.md 与 HANDOFF.md，暂存代码与 TODO 后运行 stamp，再暂存 HANDOFF 提交。

## 任务进度
- [x] S0–S2：检查工作区、阅读 v1.4 第 4.1 节与 docs/core-flows.zh-CN.md，复核差异并运行回归测试定位断言失败。
- [x] S3：登记 L2 设计记录并通过 state design-check。
- [x] S6：将 tests/test_adep.py 版本断言由 ADEP v1.3 更新为 ADEP v1.4，并在 TEST-RESULTS.md 如实记录修复与复验。
- [x] S7：Windows / Python 3.11.15 / git 2.49.0.windows.1 下 29 项回归测试全部通过（49.647s，退出码 0）。
- [x] 全局安装完成，全局 ~/.claude/CLAUDE.md 与仓库 v1.4 经 diff 确认一致；repo . --check 通过。
- [x] 更新交接文档、绑定快照并提交推送（以推送后实际远程状态为准）。

## 立即执行步骤
在干净克隆中复验或检查当前状态：

```bash
git clone https://github.com/MoonEsther/adep.git
cd adep
PYTHONUTF8=1 python -m unittest discover -s tests -v
python "$HOME/.claude/hooks/adep/adep.py" state show
```

## 验收标准与验证证据
- 验收标准：全局 ~/.claude 更新为 v1.4；回归测试全部通过；远程 main 包含 v1.4.0-beta.1 更新与测试修复且 HEAD 与本地一致。
- 验证证据：`PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v` 在 Windows 下 29 项通过（49.647s，退出码 0）；`install.py repo . --check` 通过；全局 CLAUDE.md 与仓库版本 diff 一致；推送后 `git ls-remote origin` 核对远程 main 与本地 HEAD 一致。
- 未验证事项：真实 Claude Code 客户端端到端事件加载与跨平台集成尚未实测，需要重启 Claude Code 并通过 /hooks 确认配置生效。

## 阻塞与风险
无未决阻塞。风险与限制：本地 Hooks 非不可绕过安全边界；全局安装覆盖 ~/.claude/CLAUDE.md 并备份原文件；v1.4 新增架构约束由提示词执行而非专用语义 Hook；原 Linux 记录仅完成 5 项，本轮 Windows 全量通过不等同于全平台验证。

## 工作区与资源状态
- 本地仓库 C:/mypro/JavaProject/adep，分支 main，远程 origin 指向 https://github.com/MoonEsther/adep.git；上一提交 7521191。
- 全局配置备份位于 ~/.claude 与 ~/.claude/hooks/adep 下（后缀 .adep-backup-20261216-165855-*）。
- .idea、.adep/state.json、__pycache__ 与临时状态文件均由忽略规则排除，不纳入版本控制；无后台进程或临时服务运行。

## 权限与交接边界
用户已明确授权将本次 v1.4 更新推送至 MoonEsther/adep.git 并完成全局安装。本次仅最小修正测试版本断言与记录验证结果，未改动运行时源码与架构规范内容，未执行强制推送、标签、分支删除或镜像推送操作。

代码快照 SHA256: 88d847ad842763130fc69b53022da942325d0b90863da6c4609b03c53b64c8e1
