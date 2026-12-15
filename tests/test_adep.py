"""测试真实 Git 推送及 Claude JSON 事件；不访问网络或用户仓库。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]
SCRIPT = BASE / 'hooks' / 'adep.py'


def run(cwd, *args, payload=None, env=None):
    """执行隔离命令并保留退出码及输出，便于检查真实失败原因。"""
    return subprocess.run(args, cwd=cwd, input=payload, text=True, encoding='utf-8', capture_output=True, env=env, timeout=30)


class GateTests(unittest.TestCase):
    """每个测试使用独立的本地工作树与裸远程仓库。"""
    def setUp(self):
        """构造仓库、隔离配置并安装真实原生 Hook。"""
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / 'repo'
        self.remote = self.base / 'remote.git'
        self.repo.mkdir()
        self.env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.base / 'config'), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        self.ok('git','init','-b','main')
        self.ok('git','config','user.name','测试者')
        self.ok('git','config','user.email','test@example.invalid')
        self.ok('git','init','--bare',str(self.remote))
        self.ok('git','remote','add','origin',str(self.remote))
        self.ok(sys.executable,str(BASE/'install.py'),'global')
        self.ok(sys.executable,str(BASE/'install.py'),'repo','--init')
        (self.repo/'app.py').write_text('print(1)\n')
        self.write_docs('初始交付')
        self.commit('初始交付')

    def cmd(self,*args,payload=None):
        """在隔离仓库执行命令。"""
        return run(self.repo,*args,payload=payload,env=self.env)

    def ok(self,*args):
        """断言命令真实成功。"""
        p=self.cmd(*args)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        return p.stdout

    def write_docs(self, label):
        """生成有实质内容的测试交接，而非生产证据。"""
        from sys import path
        if str(BASE) not in path: path.insert(0,str(BASE))
        from hooks.adep import TODO_SECTIONS,HANDOFF_SECTIONS
        todo='# TODO\n[HANDOFF.md](./HANDOFF.md)\n\n'+ '\n\n'.join('## '+s+'\n'+('- [x] 已完成测试任务：' if s=='任务状态' else '本次测试：')+label for s in TODO_SECTIONS)
        handoff='# HANDOFF\n\n'+'\n\n'.join('## '+s+'\n本次隔离测试：'+label+ ('\n```bash\npython app.py\n```' if s=='立即执行步骤' else '') for s in HANDOFF_SECTIONS)
        (self.repo/'TODO.md').write_text(todo+'\n',encoding='utf-8')
        (self.repo/'HANDOFF.md').write_text(handoff+'\n',encoding='utf-8')

    def commit(self,label):
        """先暂存代码与 TODO，绑定快照，再暂存 HANDOFF 并提交。"""
        self.ok('git','add','app.py','TODO.md')
        self.ok(sys.executable,str(SCRIPT),'stamp')
        self.ok('git','add','HANDOFF.md')
        self.ok('git','commit','-m',label)

    def hook(self,event,**fields):
        """模拟官方事件输入，检查脚本实际退出码。"""
        return self.cmd(sys.executable,str(SCRIPT),'claude',payload=json.dumps({'cwd':str(self.repo),'hook_event_name':event,**fields}))

    def set_state(self,**fields):
        """为生命周期测试明确登记本地任务状态。"""
        s={'status':'active','stage':'S6','tasks':{},**fields}
        (self.repo/'.adep/state.json').write_text(json.dumps(s),encoding='utf-8')

    def test_first_push_and_update(self):
        """首次无 upstream 推送及后续完整交接推送成功。"""
        self.ok('git','push','-u','origin','main')
        (self.repo/'app.py').write_text('print(2)\n')
        self.write_docs('第二次交付')
        self.commit('第二次交付')
        self.ok('git','push')

    def test_stale_after_commit(self):
        """交接之后再提交代码，原生 Git 和 Claude 均拒绝。"""
        self.ok('git','push','-u','origin','main')
        (self.repo/'app.py').write_text('print(2)\n')
        self.ok('git','add','app.py'); self.ok('git','commit','-m','未更新交接')
        p=self.cmd('git','push'); self.assertNotEqual(p.returncode,0); self.assertIn('快照',p.stderr)
        self.assertEqual(self.hook('PreToolUse',tool_name='Bash',tool_input={'command':'git push'}).returncode,2)

    def test_new_branch_without_update(self):
        """新分支最后提交没有更新交接时拒绝，即使没有 upstream。"""
        self.ok('git','switch','-c','feature')
        (self.repo/'app.py').write_text('print(3)\n')
        self.ok('git','add','app.py'); self.ok('git','commit','-m','新分支未更新交接')
        self.assertNotEqual(self.cmd('git','push','origin','feature').returncode,0)
        self.write_docs('新分支交付'); self.commit('交接'); self.ok('git','push','origin','feature')

    def test_actual_non_head_ref(self):
        """原生门禁读取实际引用，而不是误检当前 HEAD。"""
        self.ok('git','switch','-c','bad')
        (self.repo/'app.py').write_text('print(3)\n')
        self.ok('git','add','app.py'); self.ok('git','commit','-m','交接过时')
        self.ok('git','switch','main')
        self.assertNotEqual(self.cmd('git','push','origin','bad:other').returncode,0)
        self.ok('git','push','origin','main:other')

    def test_dirty_docs(self):
        """工作区交接修改未提交时拒绝推送。"""
        with (self.repo/'TODO.md').open('a',encoding='utf-8') as f: f.write('新增未提交事项\n')
        self.assertNotEqual(self.cmd('git','push','origin','main').returncode,0)

    def test_placeholder(self):
        """模板占位符不能用于打快照。"""
        (self.repo/'HANDOFF.md').write_text((BASE/'templates/HANDOFF.md').read_text(encoding='utf-8'),encoding='utf-8')
        self.assertEqual(self.cmd(sys.executable,str(SCRIPT),'stamp').returncode,2)

    def test_pretool(self):
        """检查独立 push、git.exe、复合命令、跳过 Hook 及普通 Bash。"""
        for cmd,expected in [('git push',0),('git.exe push',0),('git status',0),('echo ok\ngit push',2),('git push --no-verify',2),('git -c core.hooksPath=/tmp push',2),('git -C . push',0)]:
            with self.subTest(cmd=cmd): self.assertEqual(self.hook('PreToolUse',tool_name='Bash',tool_input={'command':cmd}).returncode,expected)

    def test_session_and_compact(self):
        """读取交接、手动压缩阻断和自动压缩保留恢复指令。"""
        self.set_state()
        self.assertIn('初始交付',self.hook('SessionStart').stdout)
        (self.repo/'HANDOFF.md').unlink()
        self.assertEqual(self.hook('PreCompact',trigger='manual').returncode,2)
        p=self.hook('PreCompact',trigger='auto'); self.assertEqual(p.returncode,0); self.assertIn('自动压缩',p.stdout)

    def test_task_and_agents(self):
        """登记任务无证据时阻断，有证据后通过；未登记调查 Agent 放行。"""
        task={'owner':'implementer','agent_id':'agent-1','scope':'app.py','status':'active'}
        self.set_state(tasks={'1':task})
        self.assertEqual(self.hook('TaskCompleted',task_id='1').returncode,2)
        self.assertEqual(self.hook('SubagentStop',agent_id='agent-1').returncode,2)
        self.assertEqual(self.hook('SubagentStop',agent_type='Explore').returncode,0)
        self.assertEqual(self.hook('TeammateIdle',teammate_name='implementer').returncode,2)
        task.update(status='ready_for_review',result='实现 app.py',validation='隔离测试通过',remaining='待 Leader 审查')
        self.set_state(tasks={'1':task})
        for event,fields in [('TaskCompleted',{'task_id':'1'}),('SubagentStop',{'agent_id':'agent-1'}),('TeammateIdle',{'teammate_name':'implementer'})]:
            self.assertEqual(self.hook(event,**fields).returncode,0)

    def test_stop_and_posttool(self):
        """Leader 未完成阻断，等待确认放行，S9 验收后通过，修改后给出提示。"""
        self.set_state(stage='S2')
        self.assertEqual(self.hook('Stop').returncode,2)
        self.set_state(status='awaiting_confirmation',stage='S3',reason='等待用户确认接口契约')
        self.assertEqual(self.hook('Stop').returncode,0)
        self.set_state(stage='S2')
        self.assertIn('additionalContext',self.hook('PostToolUse',tool_name='Edit',tool_input={'file_path':str(self.repo/'app.py')}).stdout)
        self.set_state(status='completed',stage='S9',validation='真实测试记录',review='审查通过',handoff='交接已同步')
        self.assertEqual(self.hook('Stop').returncode,0)

    def test_global_installer_bootstrap(self):
        """全局安装后不依赖解压目录，Leader 可初始化任意新仓库。"""
        config=Path(self.env['CLAUDE_CONFIG_DIR'])
        installed=config/'hooks/adep/install.py'
        self.assertTrue((config/'CLAUDE.md').is_file())
        self.assertTrue(installed.is_file())
        new=self.base/'new project'; new.mkdir()
        self.assertEqual(run(new,'git','init','-b','main',env=self.env).returncode,0)
        payload=json.dumps({'cwd':str(new),'hook_event_name':'SessionStart'})
        p=run(new,sys.executable,str(config/'hooks/adep/adep.py'),'claude',payload=payload,env=self.env)
        self.assertEqual(p.returncode,0,p.stderr); self.assertIn('repo . --init',p.stdout)
        self.assertFalse((new/'TODO.md').exists())
        for args in [('repo','.','--init'),('repo','.','--check')]:
            p=run(new,sys.executable,str(installed),*args,env=self.env)
            self.assertEqual(p.returncode,0,p.stderr)
        self.assertTrue((new/'HANDOFF.md').is_file())
        self.assertTrue((new/'.adep/state.json').is_file())
        self.assertEqual(run(new,'git','check-ignore','.adep/state.json',env=self.env).returncode,0)
        original=(new/'TODO.md').read_bytes()+b'\nkeep existing\n'
        (new/'TODO.md').write_bytes(original)
        p=run(new,sys.executable,str(installed),'repo','.','--init',env=self.env)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual((new/'TODO.md').read_bytes(),original)

    def test_foreign_hook_preserved(self):
        """第三方门禁冲突时不覆盖，不创建项目模板。"""
        new=self.base/'foreign'; new.mkdir()
        self.assertEqual(run(new,'git','init','-b','main',env=self.env).returncode,0)
        hook=new/'.git/hooks/pre-push'; content=b'#!/bin/sh\nexit 0\n'; hook.write_bytes(content)
        p=run(new,sys.executable,str(BASE/'install.py'),'repo','.','--init',env=self.env)
        self.assertEqual(p.returncode,2); self.assertEqual(hook.read_bytes(),content)
        self.assertFalse((new/'TODO.md').exists())

    def test_worktree_bootstrap(self):
        """共享原生 Hook，工作树各自初始化独立状态。"""
        tree=self.base/'work tree'; self.ok('git','worktree','add','-b','feature',str(tree))
        installed=Path(self.env['CLAUDE_CONFIG_DIR'])/'hooks/adep/install.py'
        p=run(tree,sys.executable,str(installed),'repo','.','--init',env=self.env)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertTrue((tree/'.adep/state.json').is_file())
        self.set_state(stage='S6')
        self.assertEqual(json.loads((tree/'.adep/state.json').read_text())['status'],'idle')
        p=run(tree,sys.executable,str(installed),'repo','.','--check',env=self.env)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_global_rules_backup(self):
        """安装协议时保留原全局规则备份，重复安装不丢失备份。"""
        config=Path(self.env['CLAUDE_CONFIG_DIR']); rules=config/'CLAUDE.md'
        rules.write_text('original rules',encoding='utf-8')
        self.ok(sys.executable,str(BASE/'install.py'),'global')
        self.assertIn('ADEP v1.1',rules.read_text(encoding='utf-8'))
        self.assertTrue(any(p.read_text(encoding='utf-8')=='original rules' for p in config.glob('CLAUDE.md.adep-backup-*')))

    def test_install_merge_idempotent(self):
        """重复安装不产生重复 Hook，也不删除无关配置。"""
        path=Path(self.env['CLAUDE_CONFIG_DIR'])/'settings.json'
        s=json.loads(path.read_text(encoding='utf-8')); s['model']='example'; s['hooks']['PreToolUse'].append({'matcher':'Read','hooks':[{'type':'command','command':'echo custom'}]})
        path.write_text(json.dumps(s),encoding='utf-8')
        self.ok(sys.executable,str(BASE/'install.py'),'global')
        result=json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(result['model'],'example'); self.assertEqual(len(result['hooks']['PreToolUse']),2)
        self.assertTrue(any('echo custom'==g['hooks'][0]['command'] for g in result['hooks']['PreToolUse']))


if __name__=='__main__':
    unittest.main(verbosity=2)
