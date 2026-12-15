#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ADEP 门禁入口：统一交接、Git 引用、Claude Code 生命周期与任务证据检查。"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

DOCS = ('TODO.md', 'HANDOFF.md')
STATE = '.adep/state.json'
TODO_SECTIONS = ('当前目标', '任务状态', '阻塞与验证结论', '工作区状态')
HANDOFF_SECTIONS = ('当前目标与范围', '关键决策与约束', '任务进度', '立即执行步骤', '验收标准与验证证据', '阻塞与风险', '工作区与资源状态', '权限与交接边界')
STAMP = re.compile(r'^代码快照 SHA256: ([a-f0-9]{64})\s*$', re.M)
PLACEHOLDER = re.compile(r'待填写|待补充|<[^>]*填写[^>]*>|\bTBD\b|\bTODO\b[:：]', re.I)


class GateError(Exception):
    """无法证明门禁通过时，返回可执行的中文修正建议。"""


def git(root: Path, *args: str, data: bytes | None = None) -> bytes:
    """运行只读 Git 命令；任何异常均不得冒充成功。"""
    result = subprocess.run(['git', '-C', str(root), *args], input=data,
                            capture_output=True, timeout=15, check=False)
    if result.returncode:
        raise GateError(f'Git 检查失败（{args[0]}，退出码 {result.returncode}），请核对仓库和引用。')
    return result.stdout


def root_at(cwd: str | Path) -> Path:
    """按实际命令目录定位工作树，而非全局项目目录。"""
    return Path(os.fsdecode(git(Path(cwd), 'rev-parse', '--show-toplevel').rstrip(b'\r\n'))).resolve()


def decode(raw: bytes) -> str:
    """交接文档必须可按 UTF-8 正常读取。"""
    return raw.decode('utf-8-sig')


def sections(text: str, required: tuple[str, ...], name: str) -> list[str]:
    """检查固定二级标题及非空内容，而非全文关键词命中。"""
    parts = re.split(r'^##\s+([^\r\n]+)\s*$', text, flags=re.M)
    found = {parts[i].strip(): parts[i+1].strip() for i in range(1, len(parts), 2)}
    errors = []
    for heading in required:
        body = found.get(heading, '')
        if not body or PLACEHOLDER.search(body) or not re.search(r'[\w\u4e00-\u9fff]', body):
            errors.append(f'{name} 的「{heading}」缺失、为空或包含未填写占位符。')
    return errors


def check_documents(todo: str, handoff: str) -> None:
    """检查交接结构、状态标记、链接和可复制命令；语义由负责人审查。"""
    errors = sections(todo, TODO_SECTIONS, DOCS[0]) + sections(handoff, HANDOFF_SECTIONS, DOCS[1])
    if not re.search(r'\]\((?:\./)?HANDOFF\.md\)', todo):
        errors.append('TODO.md 必须包含指向 HANDOFF.md 的 Markdown 链接。')
    if not re.search(r'^\s*-\s*\[[ ~xX]\]\s+\S', todo, re.M):
        errors.append('TODO.md 必须有带实际描述的任务状态标记。')
    if not re.search(r'^```[^\n]*\n[^\n`]+', handoff, re.M):
        errors.append('HANDOFF.md 必须包含至少一段可复制的命令。')
    if errors:
        raise GateError('\n'.join(errors))


def fingerprint(tree: bytes) -> str:
    """哈希 Git 树的路径、类型、权限及对象 ID；只排除 HANDOFF 自身以避免循环。"""
    entries = []
    for entry in tree.split(b'\0'):
        if entry and entry.split(b'\t', 1)[1] != b'HANDOFF.md':
            entries.append(entry)
    return hashlib.sha256(b'\0'.join(sorted(entries)) + b'\0').hexdigest()


def tree_fingerprint(root: Path, ref: str) -> str:
    """读取指定提交或树的快照，不读取其他分支的工作区内容。"""
    return fingerprint(git(root, 'ls-tree', '-r', '-z', ref))


def working_docs(root: Path) -> None:
    """验证实际工作区交接文件结构。"""
    check_documents(*[decode((root / name).read_bytes()) for name in DOCS])


def committed_docs(root: Path, ref: str) -> None:
    """验证实际待推送提交中的普通文件及快照绑定。"""
    for name in DOCS:
        record = git(root, 'ls-tree', ref, '--', name)
        if not record.startswith((b'100644 blob ', b'100755 blob ')):
            raise GateError(f'{ref[:12]} 缺少已提交的普通文件 {name}。')
    todo, handoff = [decode(git(root, 'show', f'{ref}:{name}')) for name in DOCS]
    check_documents(todo, handoff)
    stamps = STAMP.findall(handoff)
    if stamps != [tree_fingerprint(root, ref)]:
        raise GateError('HANDOFF.md 快照与待推送代码或 TODO.md 不一致。请更新两份交接，暂存后执行 stamp 并重新提交。')


def clean_docs(root: Path) -> None:
    """阻止当前工作区交接存在未提交或未跟踪修改的推送。"""
    if git(root, 'status', '--porcelain', '--untracked-files=all', '--', *DOCS).strip():
        raise GateError('两份交接文档存在未提交修改；请先确认并提交，再单独执行 git push。')


def push_refs(root: Path, lines: str) -> None:
    """原生 Git 门禁：逐一校验真实引用；首次推送以提交父节点作为更新基线。"""
    clean_docs(root)
    rows = [line.split() for line in lines.splitlines() if line.strip()]
    if not rows:
        committed_docs(root, 'HEAD')
    for row in rows:
        if len(row) != 4:
            raise GateError('无法解析 Git pre-push 引用输入。')
        local_ref, oid, remote_ref, old = row
        if not all(re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', x) for x in (oid, old)):
            raise GateError('Git 对象 ID 无效。')
        if not remote_ref.startswith('refs/heads/') or not oid.strip('0'):
            raise GateError('默认只允许分支推送；标签、删除分支需要独立的仓库治理流程。')
        committed_docs(root, oid)
        if old == oid:
            continue
        if old.strip('0'):
            # 必须基于远程实际旧提交检查，避免误用当前分支的 upstream。
            git(root, 'cat-file', '-e', old + '^{commit}')
            changed = git(root, 'diff', '--name-only', '-z', old, oid, '--', *DOCS)
        else:
            # 首次推送同样要求最新提交更新两份交接，不因无 upstream 而跳过。
            changed = git(root, 'diff-tree', '--root', '--first-parent', '-m', '--no-commit-id', '--name-only', '-r', '-z', oid, '--', *DOCS)
        missing = [name for name in DOCS if name.encode() not in changed.split(b'\0')]
        if missing:
            raise GateError(f'{local_ref} → {remote_ref} 未同步更新：{"、".join(missing)}。')


def stamp(root: Path) -> None:
    """绑定已暂存的快照；不自动暂存、不提交、不推送。"""
    working_docs(root)
    if git(root, 'diff', '--name-only', '-z', '--', 'TODO.md'):
        raise GateError('请先暂存最新 TODO.md，避免快照绑定错误。')
    tree = decode(git(root, 'write-tree')).strip()
    path = root / 'HANDOFF.md'
    if path.is_symlink():
        raise GateError('不允许通过符号链接写交接文件。')
    text = decode(path.read_bytes())
    text = STAMP.sub('', text).rstrip()
    path.write_text(text + '\n\n代码快照 SHA256: ' + tree_fingerprint(root, tree) + '\n', encoding='utf-8')
    print('【ADEP】已绑定暂存区快照；请检查交接内容并暂存 HANDOFF.md，再提交。')


def push_command(command: str, cwd: Path) -> Path | None:
    """提前识别常见直接推送；复杂 shell 不尝试模拟执行，原生 Git 门禁兜底。"""
    # 包括多行、git.exe、绝对路径和常见环境前缀；宁可要求拆开复合推送。
    if not re.search(r'(?i)\bgit(?:\.exe)?[\"\']?\s+[^\n;|&]*?\bpush\b', command):
        return None
    try:
        tokens = shlex.split(command, posix=True)
    except ValueError as exc:
        raise GateError('请将 git push 拆成单独命令。') from exc
    if (not tokens or Path(tokens[0].replace('\\', '/')).name.lower() not in ('git', 'git.exe')
            or re.search(r'[\n;|&`$<>]', command)):
        raise GateError('检测到复合或间接推送，请改为独立的 git push 命令。')
    pos = 1
    while pos < len(tokens) and tokens[pos] == '-C':
        if pos + 1 >= len(tokens):
            raise GateError('git -C 缺少目录。')
        cwd = cwd / tokens[pos+1]
        pos += 2
    if pos >= len(tokens) or tokens[pos] != 'push':
        raise GateError('仅支持直接 git push 或 git -C 目录 push；禁止临时覆盖 Git Hook 配置。')
    if any(t in ('--no-verify', '--delete', '-d', '--tags', '--mirror') or t.startswith('--no-verify=') for t in tokens[pos+1:]):
        raise GateError('禁止跳过 pre-push 或使用默认不支持的标签/删除/镜像推送。')
    return root_at(cwd)


def state(root: Path) -> dict | None:
    """仅已初始化项目启用生命周期门禁；状态文件不是可信安全边界。"""
    path = root / STATE
    if not path.exists():
        return None
    value = json.loads(decode(path.read_bytes()))
    if not isinstance(value, dict) or value.get('status') not in ('idle','active','awaiting_confirmation','blocked','completed') or value.get('stage') not in [f'S{i}' for i in range(10)] or not isinstance(value.get('tasks'), dict):
        raise GateError('ADEP 状态文件无效，请依据模板修复。')
    return value


def has_text(value: object) -> bool:
    """证据字段必须有实际非占位文字。"""
    return isinstance(value, str) and bool(value.strip()) and not PLACEHOLDER.search(value)


def task_errors(task: dict) -> list[str]:
    """子任务至少提交结果、变更范围、验证与未完成项；独立核实仍由 Leader 负责。"""
    if not isinstance(task, dict):
        return ['任务记录不是对象。']
    errors = []
    if task.get('status') not in ('ready_for_review','accepted'):
        errors.append('任务尚未进入待验收或已验收状态。')
    for key in ('owner','scope','result','validation','remaining'):
        if not has_text(task.get(key)):
            errors.append(f'任务缺少有效 {key}。')
    return errors


def additional(event: str, message: str) -> None:
    """向支持附加上下文的事件输出正式 JSON，不授予额外工具权限。"""
    print(json.dumps({'hookSpecificOutput': {'hookEventName': event, 'additionalContext': message}}, ensure_ascii=False))


def lifecycle(root: Path, event: str, payload: dict) -> None:
    """各生命周期事件只检查自己负责的边界，避免只读工作被全局任务误拦截。"""
    s = state(root)
    if event == 'SessionStart':
        print('【ADEP S0】正式 Git 开发由 Leader 自主检查并初始化工作树：使用全局 hooks/adep/install.py repo . --check；缺失时运行 repo . --init，再复查。只读问答不创建文件，初始化不授权 commit 或 push。')
        if s is not None or any((root / n).exists() for n in DOCS):
            chunks = ['【ADEP】先读取项目规则，核对真实 Git 状态；以下是当前交接摘录，完整内容以文件为准。']
            if s is not None:
                chunks.append('阶段：'+s['stage']+'；状态：'+s['status'])
            for name in DOCS:
                path = root / name
                chunks.append(name + ':\n' + (decode(path.read_bytes())[:3500] if path.is_file() else '缺失'))
            print('\n\n'.join(chunks))
        return
    if s is None or s['status'] == 'idle':
        return
    if event == 'PreCompact':
        try:
            working_docs(root)
        except (GateError, OSError, UnicodeError) as exc:
            if payload.get('trigger') == 'manual':
                raise GateError('压缩前请同步交接：' + str(exc)) from exc
            print('【ADEP】自动压缩前交接不完整；摘要必须保留真实阻塞、阶段和下一步，恢复后先修复。')
        print(f'【ADEP】摘要保留阶段 {s["stage"]}、任务状态、验证证据和 TODO.md/HANDOFF.md 路径；恢复后重新读取。')
    elif event == 'TaskCompleted':
        task_id = str(payload.get('task_id', ''))
        task = s['tasks'].get(task_id)
        if task is None:
            raise GateError(f'活动 ADEP 项目中的任务 {task_id} 尚未登记，请 Leader 补充任务契约与证据。')
        errors = task_errors(task)
        if errors:
            raise GateError('\n'.join(errors))
    elif event in ('SubagentStop','TeammateIdle'):
        identities = {str(payload.get(k)) for k in ('agent_id','agent_type','teammate_name') if payload.get(k)}
        for task in s['tasks'].values():
            if not isinstance(task, dict) or not identities.intersection({str(task.get('owner')), str(task.get('agent_id'))}):
                continue
            if task.get('status') == 'blocked' and has_text(task.get('remaining')):
                continue
            errors = task_errors(task)
            if errors:
                if event == 'SubagentStop' and payload.get('stop_hook_active'):
                    print('【ADEP】仍有未验收任务；允许结束本次子代理回合以避免死循环，Leader 不得据此验收。', file=sys.stderr)
                    return
                raise GateError('登记的子任务尚未提交证据：' + '\n'.join(errors) + '\n若确实阻塞，请记录原因与解阻条件。')
    elif event == 'Stop':
        if s['status'] in ('awaiting_confirmation','blocked'):
            if has_text(s.get('reason')):
                return
            raise GateError('等待确认或阻塞必须填写明确原因。')
        if payload.get('stop_hook_active'):
            print('【ADEP】停止重试已触发；如门禁仍未通过，必须披露未完成，禁止宣称成功。', file=sys.stderr)
            return
        if s['status'] != 'completed' or s['stage'] != 'S9':
            raise GateError('开发流程仍在进行；请继续执行，或记录真实阻塞/待确认事项。')
        working_docs(root)
        if not all(has_text(s.get(k)) for k in ('validation','review','handoff')):
            raise GateError('S9 缺少整体验证、审查或交接证据。')
        if any(task_errors(t) or t.get('status') != 'accepted' for t in s['tasks'].values()):
            raise GateError('仍有未经 Leader 接收的子任务。')
    elif event == 'PostToolUse':
        tool = payload.get('tool_input', {})
        path = tool.get('file_path') if isinstance(tool, dict) else None
        if isinstance(path, str):
            target = (root / path).resolve()
            if target.is_relative_to(root) and target.is_file():
                rel = target.relative_to(root).as_posix()
                try:
                    git(root, 'diff', '--check', '--', rel)
                    git(root, 'diff', '--cached', '--check', '--', rel)
                except GateError:
                    additional(event, f'【ADEP】{rel} 存在 Git diff --check 问题或检查失败，请核实并修复本次改动。')
                    return
                if rel not in DOCS and rel != STATE and s['stage'] not in ('S5','S6','S7','S8','S9'):
                    additional(event, f'【ADEP】当前阶段 {s["stage"]}，修改了 {rel}；请确认是否属于已授权的文档/测试准备，禁止提前实现业务。')


def main() -> int:
    """命令入口；对推送和阻断事件默认失败关闭，不将异常伪装为通过。"""
    try:
        mode = sys.argv[1] if len(sys.argv) > 1 else 'claude'
        if mode == 'git-pre-push':
            push_refs(root_at(Path.cwd()), sys.stdin.read())
        elif mode in ('stamp','check'):
            root = root_at(Path.cwd())
            stamp(root) if mode == 'stamp' else committed_docs(root, 'HEAD')
        elif mode == 'claude':
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise GateError('Hook 输入必须为 JSON 对象。')
            event = payload.get('hook_event_name')
            cwd = Path(payload.get('cwd') or os.getcwd())
            if event == 'PreToolUse':
                if payload.get('tool_name') not in ('Bash','PowerShell'):
                    return 0
                command = payload.get('tool_input', {}).get('command')
                if not isinstance(command, str):
                    raise GateError('缺少可检查的命令。')
                root = push_command(command, cwd)
                if root is not None:
                    # 原生 Hook 是实际引用检查的必要第二道防线。
                    hook = Path(os.fsdecode(git(root, 'rev-parse', '--git-path', 'hooks/pre-push').strip()))
                    hook = hook if hook.is_absolute() else root / hook
                    if not hook.is_file() or 'ADEP_NATIVE_HOOK' not in decode(hook.read_bytes()):
                        raise GateError('当前仓库未安装 ADEP 原生 pre-push；由 Leader 调用全局 hooks/adep/install.py repo . --init，完成后再检查。')
                    clean_docs(root)
                    committed_docs(root, 'HEAD')
            else:
                try:
                    root = root_at(cwd)
                except GateError:
                    return 0  # 非 Git 目录不启用项目生命周期门禁。
                lifecycle(root, event, payload)
        else:
            raise GateError('未知命令模式。')
        return 0
    except (GateError, OSError, UnicodeError, ValueError, TypeError, AttributeError, subprocess.TimeoutExpired) as exc:
        print('【ADEP 门禁未通过】' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
