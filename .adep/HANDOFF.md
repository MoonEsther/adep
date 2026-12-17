# HANDOFF

## 当前目标与范围
完整模式安装并发布 ADEP v1.8.0-beta.2 更新到 GitHub 仓库 zpm-esther/adep（main）。非目标：不创建标签、Release 或开启远程分支保护。

## 关键决策与约束
- 按用户要求使用完整模式安装（未使用 `--compact`）：`python install.py global` 更新全局规则、Hooks、安装器与 54 个角色，原文件保留 `.adep-backup-20261217-141102-*` 与修复后钩子备份 `.adep-backup-20261217-141417-*`。
- Windows 实测发现 `hooks/adep.py` 的 `stamp` 使用文本模式 `write_text` 会在已有 CRLF 交接文件上产生双重换行，导致 `test_delivery` 失败；已最小修复为按原换行风格 `write_bytes` 写回并重新安装全局钩子，未改变校验规则。
- 改动范围：用户提供的 beta.2 更新 + 以上 stamp 修复 + `TEST-RESULTS.md` 的 Windows 复验补充 + 按用户要求在 `CLAUDE.md` 顶部记录本仓库维护约定（仅适用于 adep 仓库自身：只需全局安装与代码提交推送，无需遵循完整 ADEP 流程）。
- CI 修复：GitHub Actions windows-latest 上 `test_compact_full_coverage_and_roundtrip` 失败，原因是 runner 临时目录为 8.3 短路径（`RUNNER~1`）而 `install.py` 规范化后写入长路径；已将 `tests/test_upgrade.py:24` 断言改为比较 `(target/'CLAUDE.md').resolve()` 后的路径，`test_upgrade` 8 项通过（1 skipped）。

## 任务进度
- [x] 核对 beta.2 变更（严格待验收/已验收、S9/Stop 同条件、state reopen、compact 入口、安装前检查与迁移改进、新增 test_delivery/test_upgrade 等）。
- [x] Windows 全量回归：68 项中 64 通过、4 skipped，89.737s，退出码 0。
- [x] 完整模式全局安装与 54 角色检查通过，全局 hooks/adep.py 与仓库修复版一致。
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
- 验收标准：远程 main 包含 ADEP v1.8.0-beta.2 更新与 Windows stamp 修复且 HEAD 与本地一致；全局安装为 beta.2 完整模式；测试通过。
- 验证证据：`PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v` 68 项中 64 通过、4 skipped（89.737s，退出码 0）；`install.py agents --check` 与 `repo . --check` 通过；全局 hooks/adep.py 与仓库一致；推送后以 ls-remote 核对远程 main。
- 未验证事项：真实 Claude Code 客户端重启后的 v1.8.0-beta.2 规则/角色加载与执行；Linux 原始 68/68 记录来自用户环境，本次未在 Linux CI 重跑。

## 阻塞与风险
无未决阻塞。风险：本地 Hooks 非不可绕过安全边界；beta.2 的严格交付/重开规则在真实客户端的执行效果需重启后验证。

## 工作区与资源状态
- 本地仓库 C:/mypro/JavaProject/adep，分支 main，origin 指向 https://github.com/zpm-esther/adep.git；上一提交 2c48bae。
- 全局配置备份位于 ~/.claude 与 ~/.claude/hooks/adep、~/.claude/agents 下；`.adep/state.json`、`.adep/runtime/`、`.adep/tmp/`、`.idea/` 与 `__pycache__/` 均被忽略；无后台进程或临时服务运行。

## 权限与交接边界
用户已明确授权执行完整模式安装并推送本次更新。本次仅修复 stamp 换行问题与补充验证记录，未执行强制推送、标签、分支删除或镜像推送操作。

代码快照 SHA256: 00ee29b611d1b93395d325356245cc14d95712be5b7f43daa893ee4b8b136265
