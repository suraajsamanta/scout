import json
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / 'brief'
ASK = ['ask', 'What matters most?', 'Speed - Cut latency.', 'Cost - Limit spend.', 'Quality - Reduce errors.']


class Session(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cwd = folder.name

    def cli(self, *args, fail=False):
        p = subprocess.run([str(CLI), *args], cwd=self.cwd, text=True, capture_output=True)
        self.assertEqual(p.returncode, int(fail), p.stderr)
        return p.stderr if fail else json.loads(p.stdout)

    def test_routes(self):
        for i in range(6):
            route = self.cli('new')['options'][i]['label']
            s = self.cli('answer', str(i+1))
            self.assertEqual((s['scenario'],s['kind']), (route,'depth'))
        self.assertEqual(self.cli('--session','001','show')['scenario'], '0 → 1')

    def test_depth_and_controls(self):
        self.cli('new','Example','--scenario','Exploration')
        for value in ['∞','infinite','eternity','Infinity']:
            self.cli('depth')
            self.assertIsNone(self.cli('answer',value)['limit'])
        self.cli('depth')
        self.cli('answer','0',fail=True)
        self.cli('answer','1')
        self.cli(*ASK,'--recommend','2')
        for cmd in ['why?', 'visualize', "let’s talk about it more"]:
            s = self.cli('answer',cmd)
            self.assertEqual((s['control'],s['count'],s['kind']),(cmd,0,'question'))
        self.assertEqual(self.cli('answer','you decide')['history'][-1]['answer'],'Cost')
        self.cli(*ASK,fail=True)
        self.cli('review')
        self.assertEqual(self.cli('answer','dive deeper')['kind'],'waiting')

    def test_approval(self):
        self.cli('new','Build','--scenario','Feature development')
        self.cli('depth','Build',fail=True)
        self.cli('depth','Plan')
        self.cli('answer','1')
        self.cli('update','--plan','Add export and verify the CSV.')
        self.cli('approve',fail=True)
        for decision in ('Pause','Revise','Approve'):
            self.cli('review')
            self.cli('answer','Continue')
            self.cli('approve')
            actual = self.cli('answer',decision)
            self.assertEqual(actual['approved'],decision=='Approve')
        self.cli('depth','Build')
        self.cli('answer','1')
        self.cli(*ASK,'--kind','milestone')
        self.assertEqual(self.cli('answer','2')['count'],0)
        self.assertFalse(self.cli('update','--plan','Change scope')['approved'])
        self.cli('depth','Build',fail=True)

    def test_read_only_route_and_finish(self):
        self.cli('new','Trace','--scenario','System comprehension')
        self.cli('done',fail=True)
        self.cli('answer','1')
        self.cli('review')
        self.cli('answer','Continue')
        self.cli('depth','Understand')
        self.cli('answer','1')
        self.cli('update','--summary','A → B','--flow','A|B','--notes','<!-- workbrief -->')
        self.cli('review','--finish')
        self.cli('answer','Finish')
        self.assertEqual(self.cli('done')['kind'],'done')
        self.assertEqual(self.cli('show')['flow'],['A','B'])
        md = Path(self.cwd,'.workbrief','sessions','001.md')
        self.assertIn('A → B',md.read_text())
        self.assertEqual(md.stat().st_mode & 0o077,0)

    def test_racing_submissions(self):
        s = self.cli('new')
        def submit(n):
            return subprocess.run([str(CLI),'answer',n,'--rev',str(s['rev'])],
                                  cwd=self.cwd,capture_output=True).returncode
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(submit,['1','2'])),[0,1])
        self.assertEqual(len(self.cli('show')['history']),1)
