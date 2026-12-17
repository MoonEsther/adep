from pathlib import Path
import unittest

BASE = Path(__file__).resolve().parents[1]
class ProductionTests(unittest.TestCase):
    def test_policy(self):
        text = (BASE / 'CLAUDE.md').read_text(encoding='utf-8')
        for i in range(10):
            self.assertIn(f'P{i} ', text)
        for term in ('N+1', '至少两个独立进程', '不机械并行化', '不新增根目录文件', '不声称已有 Hook'):
            self.assertIn(term, text)
    def test_roles(self):
        roles = list((BASE / 'agents').glob('*.md'))
        self.assertEqual(len(roles), 54)
        sections = [r.read_text(encoding='utf-8').split('## 生产级专项职责（强制）')[1].split('## 交付与通信')[0] for r in roles]
        self.assertEqual(len(set(sections)), 54)
        self.assertTrue(all('P0–P9' in s and '未验证项' in s for s in sections))
