# Contributing / 贡献指南

欢迎 Bug 报告、兼容性反馈、文档改进及小范围功能 PR。建议先通过 Issue 讨论架构、权限或工作流行为的重大变化。

## Development

- Use Python 3.10+ and Git. No external Python packages are required.
- Run `python -m unittest discover -s tests -v` before and after changes. Tests must not alter your actual Claude configuration or push to a real remote.
- Keep existing ADEP behavior unless the change is intentional and documented. For bugs, add a reproducing test; for new behavior, add a failing test first.
- Update protocol, documentation, templates and tests together when their contracts change.
- Use a temporary directory and `CLAUDE_CONFIG_DIR` to test the installer, and temporary local repositories for Git operations.
- For integration changes, report actual OS, Python, Git and Claude Code versions and distinguish simulated events from real client runs.
- Avoid broad unrelated formatting, unnecessary dependencies, secrets, personal paths, and unverified claims.
- Include in the PR: problem, scope, design decisions, test command/output, real-runtime status, risks and remaining work. Never disable gates merely to get tests to pass.

## License

By contributing, you represent that you have the right to submit the contribution and agree to license it under this project's MIT license. Identify third-party material and retain its required notices. AI-assisted contributions are welcome when reviewed and verified by the contributor.
