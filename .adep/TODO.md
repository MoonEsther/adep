# TODO

详细交接：[HANDOFF.md](./HANDOFF.md)

## 当前目标
- 目标及范围：完整模式安装 ADEP v1.8.0-beta.2 并提交推送到 https://github.com/zpm-esther/adep.git（main）。
- 任务级别：L2
- 当前阶段：S9

## 任务状态
- [x] 核对 beta.2 变更并运行 Windows 全量回归（证据：68 项中 64 通过、4 skipped，89.737s，退出码 0）
- [x] 修复 Windows 下 stamp 双重换行问题（证据：test_delivery 15 项通过，2 skipped）
- [x] 完整模式执行 install.py global 并校验 54 个角色（证据：全局文件与仓库一致，agents --check 通过）
- [x] 更新交接文档、绑定快照并提交推送（证据：见 HANDOFF.md 与远程核对）

## 阻塞与验证结论
- 当前阻塞：无
- 验证摘要：Windows / Python 3.11.15 / git 2.49.0.windows.1 下 68 项测试中 64 通过、4 skipped（2 项符号链接平台限制、2 项 POSIX/平台模式检查）；全局安装完整模式完成；提交后核对远程 main 与本地 HEAD 一致。

## 工作区状态
- 分支与基线提交：main；上一提交 2c48bae（v1.8.0-beta.1），本次提交为 v1.8.0-beta.2 更新与 Windows stamp 修复
- 本次改动及用户已有改动摘要：用户提供 beta.2 更新（hooks/adep.py、install.py、CLAUDE.md、54 个 agents、文档与新增测试）；本次补充 TEST-RESULTS 的 Windows 复验与 stamp 换行修复，修复 GitHub Actions Windows 8.3 短路径下 test_upgrade 路径断言，并按用户要求在 CLAUDE.md 记录本仓库维护约定（仅需安装与推送），未修改其他用户内容。
