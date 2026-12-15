#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""安装全局 Claude Hook 和单仓库 Git 原生 Hook；保留用户已有配置。"""
from __future__ import annotations
import argparse
import datetime
import json
import os
from pathlib import Path
import shlex
import shutil
import sys

BASE = Path(__file__).resolve().parent
# 安装目录与解压目录的模块布局不同。
if (BASE / "adep.py").is_file():
    from adep import git, root_at, state, GateError
else:
    from hooks.adep import git, root_at, state, GateError
CONFIG = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude').expanduser().resolve()


def backup(path: Path) -> Path:
    """备份现有文件，不覆盖已有备份。"""
    dst = path.with_name(path.name + '.adep-backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    shutil.copy2(path, dst)
    return dst


def global_install(keep_claude: bool = False) -> None:
    """合并全部事件，移除被替代的旧 ADEP 入口，不覆盖其他 Hook。"""
    settings = CONFIG / 'settings.json'
    current = json.loads(settings.read_text(encoding='utf-8-sig')) if settings.exists() else {}
    if not isinstance(current, dict) or not isinstance(current.get('hooks', {}), dict):
        raise GateError('settings.json 结构异常，未修改。')
    new = json.loads((BASE / 'settings.json').read_text(encoding='utf-8'))
    hooks = current.setdefault('hooks', {})
    for event, groups in new['hooks'].items():
        old = hooks.get(event, [])
        if not isinstance(old, list):
            raise GateError(f'{event} 配置不是数组，未修改。')
        keep = []
        for group in old:
            remaining = [h for h in group.get('hooks', []) if not any(marker in h.get('command', '') for marker in ('/hooks/adep/adep.py', '/hooks/pre-push-handoff-check.py'))]
            if remaining:
                keep.append({**group, 'hooks': remaining})
        hooks[event] = keep + groups
    target = CONFIG / 'hooks' / 'adep'
    target.mkdir(parents=True, exist_ok=True)
    # 部署完整工具，解压目录删除后仍可初始化新项目。
    source_script = BASE / 'hooks' / 'adep.py' if (BASE / 'hooks' / 'adep.py').is_file() else BASE / 'adep.py'
    assets = [(source_script, target / 'adep.py'),
              (BASE / 'install.py', target / 'install.py'),
              (BASE / 'settings.json', target / 'settings.json'),
              (BASE / 'CLAUDE.md', target / 'CLAUDE.md')]
    assets.extend((BASE / 'templates' / name, target / 'templates' / name)
                  for name in ('TODO.md', 'HANDOFF.md', 'state.json'))
    for source, destination in assets:
        if source.resolve() == destination.resolve():
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.is_file():
            if destination.read_bytes() == source.read_bytes():
                continue
            print('旧文件备份：', backup(destination))
        shutil.copy2(source, destination)
    rules = CONFIG / 'CLAUDE.md'
    if not keep_claude:
        source = target / 'CLAUDE.md'
        if not rules.exists() or rules.read_bytes() != source.read_bytes():
            if rules.exists():
                print('原全局规则备份（请合并仍需保留的自定义规则）：', backup(rules))
            shutil.copy2(source, rules)
        print('已安装全局研发协议：', rules)
    else:
        print('已保留现有全局规则，请手动合并 ADEP CLAUDE.md。')
    if settings.exists():
        print('配置备份：', backup(settings))
    temp = settings.with_suffix('.json.adep-tmp')
    temp.write_text(json.dumps(current, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    temp.replace(settings)
    print('已合并 Claude Code 配置：', settings)
    print('请重启 Claude Code，使用 /hooks 检查事件是否加载。')


def native_hook(root: Path) -> Path:
    """定位当前工作树的有效 Git Hook（worktree 可能共享该路径）。"""
    raw = os.fsdecode(git(root, 'rev-parse','--git-path','hooks/pre-push').strip())
    hook = Path(raw)
    return hook if hook.is_absolute() else root / hook


def repo_check(directory: Path) -> None:
    """只读检查初始化结构，不将模板或存在的文件冒充交接验收。"""
    import subprocess
    root = root_at(directory)
    script = CONFIG / 'hooks' / 'adep' / 'adep.py'
    if not script.is_file():
        raise GateError('缺少全局校验脚本。')
    hook = native_hook(root)
    if not hook.is_file() or not os.access(hook, os.X_OK):
        raise GateError('缺少可执行的 Git 原生 pre-push；由 Leader 调用 repo . --init。')
    content = hook.read_text(encoding='utf-8')
    if 'ADEP_NATIVE_HOOK' not in content or 'git-pre-push' not in content:
        raise GateError('原生 Hook 未接入 ADEP；不得覆盖第三方 Hook。')
    for name in ('TODO.md','HANDOFF.md'):
        path = root / name
        if not path.is_file() or path.is_symlink():
            raise GateError(f'缺少普通交接文件 {name}；由 Leader 初始化。')
    if (root / '.adep').is_symlink() or (root / '.adep/state.json').is_symlink():
        raise GateError('本地状态不能使用符号链接。')
    if state(root) is None:
        raise GateError('缺少本工作树状态；由 Leader 调用 repo . --init。')
    if git(root, 'ls-files', '--', '.adep/state.json').strip():
        raise GateError('本地状态已被 Git 跟踪；请先处理，不自动解除跟踪。')
    ignored = subprocess.run(['git','-C',str(root),'check-ignore','-q','--','.adep/state.json'], timeout=15, check=False)
    if ignored.returncode != 0:
        raise GateError('本地状态未正确排除；请修复 ignore 规则。')
    temporary = subprocess.run(['git','-C',str(root),'check-ignore','-q','--','.adep/.state.json-check.tmp'], timeout=15, check=False)
    if temporary.returncode != 0:
        raise GateError('状态原子写入临时文件未正确排除；由 Leader 执行 repo . --init 升级本地排除规则。')
    print('【ADEP】项目初始化结构检查通过：',root,'；交接内容及真实运行仍需独立验收。')


def repo_install(directory: Path, init: bool) -> None:
    """仅安装当前仓库，拒绝覆盖自定义 Hook 路径或第三方 pre-push。"""
    root = root_at(directory)
    script = CONFIG / 'hooks' / 'adep' / 'adep.py'
    if not script.is_file():
        raise GateError('请先运行 global 安装全局脚本。')
    # Git 的自定义 hooksPath 可能被多个仓库共享，不自动写入。
    import subprocess
    custom = subprocess.run(['git','-C',str(root),'config','--get','core.hooksPath'],capture_output=True,check=False,timeout=15)
    if custom.returncode == 0:
        raise GateError('检测到 core.hooksPath，未覆盖。请按 README 手动串联原有 Hook。')
    if custom.returncode != 1:
        raise GateError('无法检查 core.hooksPath。')
    hook = native_hook(root)
    if hook.is_symlink():
        raise GateError('pre-push 为符号链接，不自动覆盖。')
    if hook.exists():
        text = hook.read_text(encoding='utf-8',errors='replace')
        if 'ADEP_NATIVE_HOOK' not in text or 'git-pre-push' not in text:
            raise GateError('已有第三方 pre-push，未覆盖；请按 README 手动串联。')
        # 保留管理员已经串联的其他检查器。
        if not os.access(hook, os.X_OK):
            raise GateError('已有 pre-push 无执行权限，请检查后修复。')
    if init:
        for name in ('TODO.md','HANDOFF.md','.adep/state.json'):
            path = root / name
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise GateError(f'{name} 不是普通文件，未覆盖。')
        if (root / '.adep').is_symlink() or git(root,'ls-files','--','.adep/state.json').strip():
            raise GateError('本地状态目录为符号链接或状态已被跟踪，未自动修改。')
        state(root)  # 不重置进行中任务。
    if not hook.exists():
        hook.parent.mkdir(parents=True,exist_ok=True)
        command = shlex.quote(Path(sys.executable).resolve().as_posix())+' '+shlex.quote(script.as_posix())
        hook.write_bytes(('#!/bin/sh\n# ADEP_NATIVE_HOOK\nexec '+command+' git-pre-push "$@"\n').encode())
        hook.chmod(hook.stat().st_mode | 0o111)
        print('已安装 Git 原生门禁：', hook)
    else:
        print('保留已有 ADEP 原生门禁：', hook)
    if init:
        for name in ('TODO.md','HANDOFF.md'):
            target = root / name
            if not target.exists():
                shutil.copy2(BASE / 'templates' / name,target)
        state_path = root / '.adep' / 'state.json'
        state_path.parent.mkdir(exist_ok=True)
        if not state_path.exists():
            shutil.copy2(BASE / 'templates' / 'state.json',state_path)
        # 仅修改 Git 本地排除清单，不污染项目 .gitignore。
        raw = os.fsdecode(git(root,'rev-parse','--git-path','info/exclude').strip())
        exclude = Path(raw)
        exclude = exclude if exclude.is_absolute() else root / exclude
        exclude.parent.mkdir(parents=True,exist_ok=True)
        previous = exclude.read_text(encoding='utf-8') if exclude.exists() else ''
        # 原子替换期间的临时文件也必须排除，避免并发 git add 误入库。
        missing = [pattern for pattern in ('/.adep/state.json','/.adep/.state.json-*.tmp') if pattern not in previous.splitlines()]
        if missing:
            with exclude.open('a',encoding='utf-8') as out:
                out.write('\n'+'\n'.join(missing)+'\n')
        print('已初始化缺失模板（未自动填充、暂存或提交）；请填写真实内容。')
        repo_check(root)


def main() -> int:
    """处理安装参数并给出明确结果；不修改 Git 授权或远程状态。"""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode',required=True)
    glob = sub.add_parser('global',help='安装全局规则、Hook 与项目初始化工具')
    glob.add_argument('--keep-claude',action='store_true',help='保留现有全局规则，需手动合并')
    repo = sub.add_parser('repo',help='安装指定仓库原生门禁')
    repo.add_argument('directory',nargs='?',default='.')
    options = repo.add_mutually_exclusive_group()
    options.add_argument('--init',action='store_true',help='生成缺失交接模板和本地状态')
    options.add_argument('--check',action='store_true',help='只读检查项目初始化结构')
    args = parser.parse_args()
    try:
        if args.mode == 'global':
            global_install(args.keep_claude)
        elif args.check:
            repo_check(Path(args.directory))
        else:
            repo_install(Path(args.directory),args.init)
        return 0
    except (GateError,OSError,ValueError,TypeError,AttributeError) as exc:
        print('【安装失败】',exc,file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
