#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""安装全局 Claude Hook 和单仓库 Git 原生 Hook；保留用户已有配置。"""
from __future__ import annotations
import argparse
import datetime
import json
import os
import re
from pathlib import Path
import shlex
import shutil
import sys

BASE = Path(__file__).resolve().parent
# 安装目录与解压目录的模块布局不同。
if (BASE / "adep.py").is_file():
    from adep import git, root_at, state, GateError, atomic_write, TODO_SECTIONS, HANDOFF_SECTIONS
else:
    from hooks.adep import git, root_at, state, GateError, atomic_write, TODO_SECTIONS, HANDOFF_SECTIONS
CONFIG = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude').expanduser().resolve()


def backup(path: Path) -> Path:
    """备份现有文件，不覆盖已有备份。"""
    dst = path.with_name(path.name + '.adep-backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    shutil.copy2(path, dst)
    return dst


# 发布包的固定角色清单仅用于完整性检查，实际角色能力以各 Markdown 定义为准。
ROLE_NAMES = (
    'adep-accessibility', 'adep-ai-evaluator', 'adep-ai-rag', 'adep-api-integration',
    'adep-architect', 'adep-backend', 'adep-build-engineer', 'adep-business-analyst',
    'adep-compatibility-qa', 'adep-critic', 'adep-data-analyst', 'adep-data-engineer',
    'adep-database', 'adep-delivery-coordinator', 'adep-dependency', 'adep-design-system',
    'adep-desktop', 'adep-devops', 'adep-distributed', 'adep-docs',
    'adep-embedded', 'adep-frontend', 'adep-game', 'adep-implementer',
    'adep-incident', 'adep-infrastructure', 'adep-localization', 'adep-migration',
    'adep-ml-engineer', 'adep-mobile', 'adep-network-protocol', 'adep-observability',
    'adep-performance', 'adep-privacy-reviewer', 'adep-product', 'adep-qa',
    'adep-refactor', 'adep-release', 'adep-reliability', 'adep-researcher',
    'adep-reviewer', 'adep-search-engineer', 'adep-security-engineer', 'adep-security-reviewer',
    'adep-sre', 'adep-support-engineer', 'adep-systems', 'adep-test-automation',
    'adep-tester', 'adep-ui-designer', 'adep-ui-reviewer', 'adep-ux-designer',
    'adep-ux-researcher', 'adep-visual-qa',
)
ROLE_MARKER = '<!-- ADEP-MANAGED-AGENT: v1 -->'


def role_bundle() -> dict[str, bytes]:
    """读取并核对本版本全部角色定义；缺失、重复或格式异常时拒绝半套安装。"""
    roles = BASE / 'agents'
    if not roles.is_dir() or roles.is_symlink():
        raise GateError('发布包缺少普通 agents 目录。')
    result = {}
    for name in ROLE_NAMES:
        source = roles / (name + '.md')
        if not source.is_file() or source.is_symlink():
            raise GateError(f'发布包缺少普通角色文件：{name}.md')
        data = source.read_bytes()
        text = data.decode('utf-8').replace('\r\n', '\n')
        parts = text.split('---', 2)
        if len(parts) != 3 or parts[0] or not parts[1].startswith('\n') or ROLE_MARKER not in parts[2]:
            raise GateError(f'角色定义不完整：{name}')
        # 发布包只使用简单单行字段；不依赖第三方 YAML 包，也不执行用户 YAML。
        fields = {}
        for line in parts[1].strip().splitlines():
            key, sep, value = line.partition(': ')
            if not sep or key in fields:
                raise GateError(f'角色头部字段异常：{name}')
            fields[key] = value
        allowed = {'name', 'description', 'tools', 'model', 'isolation'}
        if set(fields) - allowed or fields.get('name') != name or fields.get('model') != 'inherit':
            raise GateError(f'角色名称、模型或头部字段异常：{name}')
        description = json.loads(fields.get('description', 'null'))
        if not isinstance(description, str) or not description.strip():
            raise GateError(f'角色缺少场景说明：{name}')
        tools = set(fields.get('tools', '').split(', '))
        base_tools = {'Read', 'Grep', 'Glob', 'SendMessage'}
        profiles = (base_tools, base_tools | {'WebSearch', 'WebFetch'},
                    base_tools | {'Bash', 'PowerShell'},
                    base_tools | {'Bash', 'PowerShell', 'Edit', 'Write'})
        if tools not in profiles or (('Edit' in tools) != (fields.get('isolation') == 'worktree')):
            raise GateError(f'角色工具或隔离配置异常：{name}')
        if 'isolation' in fields and fields['isolation'] != 'worktree':
            raise GateError(f'角色隔离配置异常：{name}')
        result[name] = data
    return result


def role_destinations(bundle: dict[str, bytes]) -> list[tuple[Path, bytes]]:
    """预检分发副本和用户级角色；不覆盖第三方同名定义或符号链接。"""
    target = CONFIG / 'hooks' / 'adep' / 'agents'
    active = CONFIG / 'agents'
    destinations = []
    for directory in (target, active):
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise GateError(f'角色目录不是普通目录，未修改：{directory}')
        if directory == active and directory.is_dir():
            # 同名角色可以位于不同文件名下，先检查常见单行 YAML name 字段。
            for existing in directory.glob('*.md'):
                if existing.stem.casefold() in bundle and existing.stem not in bundle:
                    raise GateError(f'检测到大小写冲突角色，未修改：{existing}')
                if existing.stem in bundle or not existing.is_file() or existing.is_symlink():
                    continue
                content = existing.read_text(encoding='utf-8-sig', errors='replace')
                parts = content.split('---', 2)
                if len(parts) != 3 or parts[0]:
                    continue
                match = re.search(r'^name\s*:\s*[\"\']?(adep-[a-z0-9-]+)[\"\']?\s*(?:#.*)?$', parts[1], re.M | re.I)
                if match and match.group(1).casefold() in bundle:
                    raise GateError(f'检测到其他文件声明同名角色，未修改：{existing}')
        for name, data in bundle.items():
            path = directory / (name + '.md')
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise GateError(f'角色路径不是普通文件，未修改：{path}')
            if path.is_file() and path.read_bytes() != data:
                if ROLE_MARKER not in path.read_text(encoding='utf-8-sig', errors='replace'):
                    raise GateError(f'已有非 ADEP 管理的同名角色，未覆盖：{path}')
            destinations.append((path, data))
    return destinations


def deploy_roles(destinations: list[tuple[Path, bytes]]) -> None:
    """仅写入缺失或变更的 ADEP 角色；已有定义先备份，单文件原子替换。"""
    for path, data in destinations:
        if path.is_file() and path.read_bytes() == data:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file():
            print('旧角色备份：', backup(path))
        atomic_write(path, data)
    print(f'已部署 {len(ROLE_NAMES)} 个全局专业角色；请重启后使用 /agents 核对。')


def check_roles() -> None:
    """检查部署文件与发布副本是否一致；不启动 Claude Code 或修改配置。"""
    destinations = role_destinations(role_bundle())
    for path, data in destinations:
        if not path.is_file() or path.read_bytes() != data:
            raise GateError(f'角色未安装或与发布版不同：{path}')
    print(f'【ADEP】{len(ROLE_NAMES)} 个角色文件检查通过；实际客户端加载仍需 /agents 验证。')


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
    # 先检查角色冲突，再修改任何全局文件。
    destinations = role_destinations(role_bundle())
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
    deploy_roles(destinations)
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
    print('请重启 Claude Code，使用 /hooks 和 /agents 检查事件与角色是否加载。')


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
    if (root / '.adep').is_symlink():
        raise GateError('治理目录不能使用符号链接。')
    for name in ('.adep/TODO.md','.adep/HANDOFF.md'):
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
    for name in ('.adep/runtime/check', '.adep/tmp/check'):
        if subprocess.run(['git','-C',str(root),'check-ignore','-q','--',name], timeout=15).returncode != 0:
            raise GateError('运行/临时目录未排除；请执行 repo . --init。')
    if subprocess.run(['git','-C',str(root),'check-ignore','-q','--','.adep/TODO.md'], timeout=15).returncode == 0:
        raise GateError('交接文件被忽略；禁止忽略整个 .adep。')
    print('【ADEP】项目初始化结构检查通过：',root,'；交接内容及真实运行仍需独立验收。')


def migrate_legacy(root: Path) -> None:
    """仅迁移具有旧 ADEP 结构的完整文档对；冲突时保留原件。"""
    names = ('TODO.md', 'HANDOFF.md', 'TODO-FIN.md')
    old = [root / n for n in names]
    new = [root / '.adep' / n for n in names]
    if not any(p.exists() or p.is_symlink() for p in old):
        return
    if not all(p.is_file() and not p.is_symlink() for p in old[:2]):
        print('【ADEP】根目录存在未识别文档，保留；请人工确认是否迁移。')
        return
    if not all(all('## '+h in p.read_text(encoding='utf-8-sig') for h in headings)
               for p, headings in zip(old, (TODO_SECTIONS, HANDOFF_SECTIONS))):
        print('【ADEP】根目录文档不符合旧版结构，保留。')
        return
    pairs = list(zip(old[:2], new[:2]))
    # 历史归档没有可靠的机器可识别格式，必须人工确认归属。
    if old[2].exists() or old[2].is_symlink():
        print('【ADEP】请确认根目录 TODO-FIN.md 属于 ADEP 后手动迁入 .adep/，不自动移动。')
    if any(b.exists() or b.is_symlink() for a,b in pairs):
        raise GateError('旧版与新版交接文件同时存在；请人工合并，未覆盖任何文件。')
    moved = []
    try:
        for a,b in pairs:
            # 独占创建目标，避免覆盖并发生成的文件。
            with b.open('xb') as out:
                moved.append((a,b))
                out.write(a.read_bytes())
        for a,b in moved:
            a.unlink()
    except BaseException:
        for a,b in reversed(moved):
            if not a.exists():
                shutil.copy2(b,a)
            b.unlink()
        raise
    print('【ADEP】已迁移旧版交接；请核对内容、更新链接并重新 stamp。')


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
        for name in ('.adep/TODO.md','.adep/HANDOFF.md','.adep/TODO-FIN.md','.adep/state.json'):
            path = root / name
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise GateError(f'{name} 不是普通文件，未覆盖。')
        if (root / '.adep').is_symlink() or git(root,'ls-files','--','.adep/state.json','.adep/runtime','.adep/tmp').strip():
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
        (root / '.adep').mkdir(exist_ok=True)
        migrate_legacy(root)
        for name in ('.adep/TODO.md','.adep/HANDOFF.md'):
            target = root / name
            if not target.exists():
                shutil.copy2(BASE / 'templates' / Path(name).name,target)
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
        missing = [pattern for pattern in ('/.adep/state.json','/.adep/.state.json-*.tmp','/.adep/runtime/','/.adep/tmp/') if pattern not in previous.splitlines()]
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
    agents = sub.add_parser('agents',help='检查全局专业角色文件')
    agents.add_argument('--check',action='store_true',required=True,help='只读校验安装角色')
    repo = sub.add_parser('repo',help='安装指定仓库原生门禁')
    repo.add_argument('directory',nargs='?',default='.')
    options = repo.add_mutually_exclusive_group()
    options.add_argument('--init',action='store_true',help='生成缺失交接模板和本地状态')
    options.add_argument('--check',action='store_true',help='只读检查项目初始化结构')
    args = parser.parse_args()
    try:
        if args.mode == 'global':
            global_install(args.keep_claude)
        elif args.mode == 'agents':
            check_roles()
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
