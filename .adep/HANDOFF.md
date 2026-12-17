# HANDOFF

## 当前目标与范围
完整模式安装并发布 ADEP v1.8.0-beta.3 更新到 GitHub 仓库 zpm-esther/adep（main）。非目标：不创建标签、Release 或开启远程分支保护。

## 关键决策与约束
- 按用户要求执行完整模式安装（未使用 `--compact`）：`python install.py global` 更新全局规则、Hooks、安装器与 54 个角色，原文件保留 `.adep-backup-*` 备份；`install.py agents --check` 与 `repo . --check` 通过，全局文件与仓库 beta.3 一致。
- 改动范围：用户提供的 beta.3 更新（工作树检查点/续接摘要、state brief/note/sync/checkpoint/recover --checkpoint、stamp 重复 CRLF 与 BOM 修复、增量交接同步、tests/test_resume.py 16 项新增、docs/resume.zh-CN.md 等），本次未修改其代码与文档。

## 任务进度
- [x] 核对 beta.3 变更并运行 Windows（Python 3.13.4）全量回归：84 项中 80 通过、4 skipped，121.370s，退出码 0。
- [x] 完整模式全局安装与 54 角色检查通过，全局 CLAUDE.md/hooks/adep.py/install.py 与仓库一致。
- [x] 更新交接文档、绑定快照并提交推送（以推送后实际远程状态为准）。

## 立即执行步骤
在干净克隆中复验：

```bash
git clone https://github.com/zpm-esther/adep.git
cd adep
PYTHONUTF8=1 python -m unittest discover -s tests -v
python "$HOME/.claude/hooks/adep/adep.py" state show
```

## 验收标准与验证证据
- 验收标准：远程 main 包含 ADEP v1.8.0-beta.3 更新且 HEAD 与本地一致；全局安装为 beta.3 完整模式；测试通过。
- 验证证据：Windows / Python 3.13.4 下 `PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v`，84 项中 80 通过、4 skipped（121.370s，退出码 0）；全局安装文件 diff 一致；推送后以 ls-remote 核对远程 main 与本地 HEAD。
- 未验证事项：真实 Claude Code 客户端中 beta.3 检查点/恢复与续接功能的实际执行；Linux/macOS CI 由 GitHub Actions 另行验证。

## 阻塞与风险
无未决阻塞。风险与限制：本地 Hooks 非不可绕过安全边界；检查点与续接功能依赖实际客户端和文件系统行为，真实环境仍需重启验证。

## 工作区与资源状态
- 本地仓库 C:/mypro/JavaProject/adep，分支 main，origin 指向 https://github.com/zpm-esther/adep.git；上一提交 920bf91。
- 全局配置备份位于 ~/.claude 与 ~/.claude/hooks/adep、~/.claude/agents 下；`.adep/state.json`、`.adep/runtime/`、`.adep/tmp/`、`.idea/` 与 `__pycache__/` 均被忽略；无后台进程或临时服务运行。

## 权限与交接边界
用户已明确授权执行完整模式安装并推送本次更新。本次未执行强制推送、标签、分支删除或镜像推送操作。

代码快照 SHA256: e45bba74fe12b6386384c077c8f05e05c9a8ea4b937f83b151bcbded9fa52d9f
