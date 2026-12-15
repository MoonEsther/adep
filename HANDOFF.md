# HANDOFF

## 当前目标与范围
将仓库中的 ADEP v1.2.0-beta.1 更新提交并推送到 GitHub 仓库 MoonEsther/adep（main），同时完成本机全局安装与项目初始化升级。非目标：不修改用户提供的 v1.2 代码与文档内容，不创建标签、Release 或开启远程分支保护。

## 关键决策与约束
- 全局安装通过仓库根目录 `install.py global` 完成，保留原有备份；随后执行全局 `install.py repo . --init` 补齐临时文件排除规则并复查。
- 遵守 ADEP v1.2 协议：状态变更仅通过全局 `adep.py state` CLI 执行，禁止直接编辑状态 JSON。
- 推送前按固定标题更新 TODO.md 与 HANDOFF.md，暂存代码与 TODO 后运行 stamp，再暂存 HANDOFF 提交。

## 任务进度
- [x] 审查 v1.2 差异：hooks/adep.py 新增状态 CLI、原子写入与进程锁、UTF-8/BOM 解析、诊断日志与事件显式参数；install.py 与 settings.json 同步更新；文档与测试更新。
- [x] 执行 Windows 回归测试：22 项全部通过（62.867s）。
- [x] 执行全局安装 `python install.py global`：已备份并更新 ~/.claude 下的 CLAUDE.md、settings.json 与 hooks/adep 文件。
- [x] 执行全局 `install.py repo . --init` 与 `--check`：通过，保留已有原生 pre-push 门禁。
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
- 验收标准：远程 main 包含 v1.2.0-beta.1 更新且 HEAD 与本地一致；本机全局 ~/.claude/hooks/adep 已更新为 v1.2；项目初始化检查通过。
- 验证证据：`PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v` 在 Windows 下 22 项通过（62.867s，退出码 0）；`install.py repo . --check` 通过；推送后 `git ls-remote origin` 与本地 HEAD 核对一致（以实际结果为准）。
- 未验证事项：真实 Claude Code 客户端端到端事件加载与跨平台集成尚未实测，需要重启 Claude Code 并通过 /hooks 确认新配置生效。

## 阻塞与风险
无未决阻塞。风险与限制：本地 Hooks 非不可绕过安全边界；全局安装覆盖了 ~/.claude/CLAUDE.md（已有备份，如需保留旧规则可从备份合并）；v1.2 的 PostToolUse 诊断不会冒充通过，严格推送与任务门禁保持默认拒绝。

## 工作区与资源状态
- 本地仓库位于 C:/mypro/JavaProject/adep，当前分支 main，远程 origin 指向 https://github.com/MoonEsther/adep.git；上一提交为 ca51453。
- 全局配置备份位于 ~/.claude 与 ~/.claude/hooks/adep 下（后缀 .adep-backup-20261215-153035-*）。
- .idea、.adep/state.json、__pycache__ 与临时状态文件均由忽略规则排除，不纳入版本控制；无后台进程或临时服务运行。

## 权限与交接边界
用户已明确授权将本次更新 push 到 MoonEsther/adep.git 并完成全局安装。本次未修改用户更新的源码内容，未执行强制推送、标签、分支删除或镜像推送操作。

代码快照 SHA256: f3d57ca42c49b8d9e5b3c96af6746fa5e4df7696b34ac43ff6ea5c20ac7be49a
