# ADEP v1.8.0-beta.1 验证记录

作者原始部分运行记录（Linux/历史）：本版实际通过 20 项测试：新增生产规则 2、团队治理 3、角色安装 8、工作区迁移 3、核心精选回归 4（首次及后续真实 Git 推送、陈旧快照阻断、设计门禁、全局安装初始化）。完整 29 项核心回归未完成，不计为通过。源码比对确认旧文件无删除，54 个角色原正文完整保留，CLAUDE.md 除标题版本外仅插入新规则。相对 v1.7 包，hooks、templates、CI、install.py、settings.json 逐字节一致；相对仓库上一提交 997328c（v1.6），v1.7 的 `.adep/` 交接迁移已修改 hooks/adep.py 与 install.py。

P0–P9 是提示词和证据治理，不是新增自动 Hook；静态测试不代表实际 Agent 遵从或业务生产能力。真实 Claude Code、跨平台和生产负载未验收。旧版记录见 docs/test-results-v1.7.md。

## Windows 全量复验（2026-12-17）

- 环境：Windows / Python 3.11.15 / git 2.49.0.windows.1。
- 命令：`PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v`。
- 结果：45 项中 44 通过、1 项 skipped（`test_role_symlink_protection`，当前平台不允许创建符号链接），耗时 66.515s，退出码 0；覆盖 test_adep 29 项、test_agents 8 项、test_team_governance 3 项、test_production 2 项、test_workspace 3 项。
- 说明：本记录由发布负责人实际执行后补充，不改变作者原始部分运行记录的基线含义。
