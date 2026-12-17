import tempfile
import unittest
from pathlib import Path
from install import migrate_legacy
from hooks.adep import TODO_SECTIONS, HANDOFF_SECTIONS, GateError

class WorkspaceTests(unittest.TestCase):
    def test_migration_and_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'.adep').mkdir()
            for name, sections in [('TODO.md',TODO_SECTIONS),('HANDOFF.md',HANDOFF_SECTIONS)]:
                (root/name).write_text('\n'.join('## '+h for h in sections),encoding='utf-8')
            migrate_legacy(root); migrate_legacy(root)
            self.assertFalse((root/'TODO.md').exists())
            self.assertTrue((root/'.adep/HANDOFF.md').exists())
    def test_unrelated_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'.adep').mkdir(); (root/'TODO.md').write_text('user notes')
            migrate_legacy(root)
            self.assertEqual((root/'TODO.md').read_text(),'user notes')
    def test_conflict(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'.adep').mkdir()
            for name, sections in [('TODO.md',TODO_SECTIONS),('HANDOFF.md',HANDOFF_SECTIONS)]:
                (root/name).write_text('\n'.join('## '+h for h in sections),encoding='utf-8')
            (root/'.adep/TODO.md').write_text('existing')
            with self.assertRaises(GateError): migrate_legacy(root)
            self.assertTrue((root/'TODO.md').exists())
            self.assertEqual((root/'.adep/TODO.md').read_text(),'existing')
