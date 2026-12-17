"""新旧交界处的回归。用既有隔离仓库和裸远程，所有修改均发生在临时目录。"""
import json
import os
import sys
import unittest

import test_adep as fixture
from hooks.adep import GateError, check_documents


class DeliveryTests(unittest.TestCase):
    # 复用 fixture 的准备步骤，不重复收集原套件。
    setUp = fixture.GateTests.setUp
    cmd = fixture.GateTests.cmd
    ok = fixture.GateTests.ok
    hook = fixture.GateTests.hook
    set_state = fixture.GateTests.set_state
    write_docs = fixture.GateTests.write_docs
    commit = fixture.GateTests.commit

    def change(self, *args, expected=0, **patch):
        path = self.repo/'.adep/state.json'
        before = path.read_bytes()
        result = self.cmd(sys.executable, str(fixture.SCRIPT), 'state', *args,
                          '--json', json.dumps(patch))
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        if expected:
            self.assertEqual(before, path.read_bytes())
        return json.loads(path.read_bytes())

    def test_no_idle_escape_and_no_false_completion(self):
        self.set_state(level='L2')
        self.change('update', status='idle', expected=2)
        self.change('update', status='completed', stage='S2', expected=2)
        self.change('update', status='blocked', reason='待填写', expected=2)
        self.set_state(level='L1', stage='S9')
        self.change('update', status='completed', expected=2)

    def test_closed_task_cannot_silently_seed_next_task(self):
        self.set_state(level='L1', stage='S9', status='completed',
                       review='旧审查', validation='旧测试', handoff='旧交接')
        for status in ('active', 'idle', 'blocked', 'awaiting_confirmation'):
            self.change('update', status=status, stage='S0', reason='下一项', expected=2)
        self.ok(sys.executable, str(fixture.SCRIPT), 'state', 'reset', '--confirm')
        data = self.change('update', status='active', level='L2', stage='S0')
        for field in ('review', 'validation', 'handoff', 'tasks'):
            self.assertFalse(data[field])

    def test_rework_invalidates_stale_delivery_evidence(self):
        self.set_state(level='L1', stage='S8', validation='旧测试', review='旧评审', handoff='旧交接')
        data = self.change('update', stage='S6')
        self.assertFalse(any(data.get(k) for k in ('validation','review','handoff')))
        self.change('update', stage='S9', status='completed', expected=2)

    def test_review_and_accept_must_be_separate(self):
        self.set_state(level='L1', stage='S6')
        evidence = dict(owner='tester', agent_id='x', scope='app.py', result='行 1 覆盖输出',
                        validation='python app.py 返回 1', remaining='无遗留')
        self.change('task','t',status='accepted',expected=2,**evidence)
        self.change('task','t',status='ready_for_review',**evidence)
        self.change('task','t',status='accepted',result='替换了结果',expected=2)
        self.change('task','t',status='accepted')
        self.change('task','t',owner='other',expected=2)
        t = self.change('task','t',status='active',owner='other',agent_id='y')['tasks']['t']
        self.assertFalse(t.get('validation') or t.get('result'))
        self.change('task','t',status='ready_for_review',expected=2)

    def test_complete_checks_same_evidence_as_stop(self):
        self.set_state(level='L1', stage='S8')
        self.change('task','t',status='active',owner='tester',scope='app.py')
        final = dict(stage='S9',status='completed',validation='python app.py 输出 1',
                     review='核对输出接口无差异',handoff='.adep/HANDOFF.md')
        self.change('update', expected=2, **final)
        self.change('task','t',status='ready_for_review',result='行为已记录',
                    validation='python app.py 输出 1',remaining='无遗留')
        self.change('task','t',status='accepted')
        doc = self.repo/'.adep/HANDOFF.md'
        original = doc.read_bytes()
        doc.write_bytes((fixture.BASE/'templates/HANDOFF.md').read_bytes())
        self.change('update', expected=2, **final)
        doc.write_bytes(original)
        self.change('update', **final)
        self.assertEqual(self.hook('Stop').returncode,0)

    def test_agent_id_beats_role_name(self):
        role='adep-backend'
        self.set_state(tasks={'a':dict(owner=role,agent_id='A',status='active'),
                              'b':dict(owner=role,agent_id='B',status='blocked',remaining='缺服务，恢复后再测')})
        for actor, expected in [('A',2), ('B',0), ('C',0)]:
            self.assertEqual(self.hook('SubagentStop',agent_id=actor,agent_type=role).returncode,expected)
        self.assertEqual(self.hook('TeammateIdle',teammate_name=role).returncode,2)
        self.set_state(tasks={'legacy':dict(owner=role,status='active')})
        self.assertEqual(self.hook('SubagentStop',agent_id='C',agent_type=role).returncode,2)

    def test_repo_check_and_push_reject_private_files(self):
        private=self.repo/'.adep/runtime/results.log'
        private.parent.mkdir(exist_ok=True)
        private.write_text('local only')
        self.ok('git','add','-f','.adep/runtime/results.log')
        self.assertEqual(self.cmd(sys.executable,str(fixture.BASE/'install.py'),'repo','--check').returncode,2)
        self.write_docs('本地运行结果不能进仓库')
        self.assertEqual(self.cmd(sys.executable,str(fixture.SCRIPT),'stamp').returncode,2)
        # 构造快照本身一致的负例，证明拦截原因是本地文件。
        from hooks.adep import fingerprint
        import subprocess
        self.ok('git','add','.adep/TODO.md')
        tree=self.ok('git','write-tree').strip()
        raw = subprocess.check_output(['git','ls-tree','-r','-z',tree],cwd=self.repo,env=self.env)
        with (self.repo/'.adep/HANDOFF.md').open('a', encoding='utf-8') as stream:
            stream.write('\n代码快照 SHA256: '+fingerprint(raw)+'\n')
        self.ok('git','add','.adep/HANDOFF.md')
        self.ok('git','commit','-m','fixture')
        pushed = self.cmd('git','push','origin','main')
        self.assertNotEqual(pushed.returncode,0)
        self.assertIn('本地',pushed.stderr)
        self.assertFalse(self.ok('git','ls-remote','--heads','origin').strip())

    def test_ignored_handoff_detected_even_when_already_tracked(self):
        for name in ('HANDOFF.md','TODO.md'):
            (self.repo/'.gitignore').write_text('/.adep/'+name+'\n')
            result = self.cmd(sys.executable,str(fixture.BASE/'install.py'),'repo','--check')
            self.assertEqual(result.returncode,2,result.stdout)
            self.assertIn(name,result.stderr)

    def test_stamp_requires_index_todo(self):
        self.ok('git','rm','--cached','.adep/TODO.md')
        path = self.repo/'.adep/HANDOFF.md'
        original = path.read_bytes()
        self.assertEqual(self.cmd(sys.executable,str(fixture.SCRIPT),'stamp').returncode,2)
        self.assertEqual(original,path.read_bytes())

    @unittest.skipIf(os.name=='nt','Windows 不按 POSIX 模式位判定可执行性')
    def test_preflight_requires_live_hook(self):
        hook = self.repo/'.git/hooks/pre-push'
        hook.chmod(0o644)
        self.assertEqual(self.hook('PreToolUse', tool_name='Bash',tool_input={'command':'git push'}).returncode,2)

    def test_document_examples_do_not_count_as_evidence(self):
        todo, handoff = [(self.repo/'.adep'/p).read_text(encoding='utf-8') for p in ('TODO.md','HANDOFF.md')]
        for a,b in [
            (todo, handoff.replace('python app.py','# python app.py')),
            (todo, handoff.replace('python app.py\n```','python app.py')),
            (todo, handoff.replace('## 立即执行步骤','## 立即执行步骤\n无可运行命令\n## 其他')),
            (todo+'\n## 当前目标\n冲突\n', handoff),
            (todo.replace('## 任务状态','## 任务状态\n见示例\n## 示例'), handoff),
            (todo, handoff.split('## 权限与交接边界')[0]+'## 权限与交接边界\n代码快照 SHA256: '+'0'*64),
        ]:
            with self.subTest(end=b[-80:]),self.assertRaises(GateError):
                check_documents(a,b)
        check_documents(todo, handoff.replace('python app.py','\n# 复现\npython app.py'))


    def test_reopen_preserves_contract_and_drops_stale_evidence(self):
        # beta.1 可把尚未验收的任务留在 completed，升级后必须能无损返工。
        tasks={'a':{'owner':'backend','scope':'app.py','status':'active'}}
        self.set_state(status='completed',stage='S9',level='L1',validation='旧结果',
                       handoff='旧路径',review='旧审查',tasks=tasks)
        self.ok(sys.executable,str(fixture.SCRIPT),'state','reopen','--stage','S6','--reason','发现边界输入漏测')
        data = json.loads(self.ok(sys.executable,str(fixture.SCRIPT),'state','show'))
        self.assertEqual(data['tasks'],tasks)
        self.assertEqual((data['status'],data['stage'],data['level']),('active','S6','L1'))
        self.assertFalse(data['review'] or data['validation'] or data['handoff'])
        self.assertEqual(self.hook('Stop').returncode,2)

    def test_cannot_mark_complete_with_generic_claims(self):
        self.set_state(level='L1',stage='S9')
        self.change('update',status='completed',validation='OK',review='通过',handoff='已完成',expected=2)
        self.change('task','t',status='ready_for_review',owner='qa',scope='app.py',result='完成',
                    validation='成功',remaining='无',expected=2)

    def test_fenced_todo_example_is_not_a_task_or_link(self):
        todo, handoff = [(self.repo/'.adep'/p).read_text(encoding='utf-8') for p in ('TODO.md','HANDOFF.md')]
        for line in todo.splitlines():
            if line.startswith(('[HANDOFF','- [x]')):
                with self.subTest(line=line),self.assertRaises(GateError):
                    check_documents(todo.replace(line,'```md\n'+line+'\n```'), handoff)

    def test_legacy_and_new_shell_event_commands(self):
        import shutil
        from pathlib import Path
        if os.name == 'nt' or not shutil.which('bash'):
            self.skipTest('此项检查 POSIX bash 的命令，Git Bash 另行验收')
        settings=json.loads((Path(self.env['CLAUDE_CONFIG_DIR'])/'settings.json').read_bytes())
        self.set_state(stage='S3',status='blocked',level='L2',reason='需要真实约束')
        for name, groups in settings['hooks'].items():
            payload={'hook_event_name':name,'cwd':str(self.repo),'tool_name':'Bash',
                     'tool_input':{'command':'git status'},'trigger':'manual'}
            output=self.cmd('bash','-c',groups[0]['hooks'][0]['command'],payload=json.dumps(payload))
            with self.subTest(event=name):
                # 未登记的任务必须阻断，其他事件按对应状态放行。
                self.assertEqual(output.returncode,2 if name=='TaskCompleted' else 0,output.stderr)
                if name=='SessionStart':
                    self.assertIn('初始交付',output.stdout)
                if name=='TaskCompleted':
                    self.assertIn('尚未登记',output.stderr)
