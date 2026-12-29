"""Run from repo root: python -m unittest discover -s tests"""
import json
from pathlib import Path
import re
import subprocess
import unittest
from ai_task_bank import build_worker_bank, worker_math_text
from tasks_data import TASKS

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / 'index.html').read_text(encoding='utf-8')
APP_TASKS = json.loads(re.search(r'const FIPI_TASKS = (\[.*?\]);\s*\n', HTML, re.S)[1])
BANK = json.loads((ROOT / 'cf_worker/src/tasks_bank.json').read_text(encoding='utf-8'))


class AiBankTests(unittest.TestCase):
    def test_bank_source_and_frontend_match(self):
        self.assertEqual(BANK, build_worker_bank(TASKS))
        self.assertEqual(len(APP_TASKS), len({t['id'] for t in APP_TASKS}))
        self.assertEqual(set(BANK), {str(t['id']) for t in APP_TASKS})
        for task in APP_TASKS:
            entry = BANK[str(task['id'])]
            self.assertEqual((entry[0], entry[6]), (task['num'], task['answer']))

    def test_fraction_worker(self):
        self.assertIn('((1)/(3x − 4)) = 5', BANK['96152'][2])
        self.assertIn('((21)/(15))', BANK['96152'][5])
        self.assertEqual(BANK['96152'][6], '1,4')
        self.assertIn('log₈ 16 / log₈ 2', BANK['3029'][2])
        self.assertEqual(worker_math_text('x < 2; y > 3; x<sup>2</sup>'),
                         'x < 2; y > 3; x<sup>2</sup>')

    def test_frontend_serialization_and_requests(self):
        # Execute the actual frontend serializer and AI request function, with a stub
        # transport; this does not contact Telegram, spend allowance or use credentials.
        def extract(name, end):
            start = HTML.index(name)
            return HTML[start:HTML.index(end, start)]
        serializer = extract('function taskMathToText(value)', '\n\n            function formatPart2CheckHtml')
        explain = extract('window.requestAiExplain = async function', '\n\n            // Listeners for bottom navigation')
        payload = '''const assert = require('node:assert/strict');
const FIPI_TASKS = ''' + json.dumps(APP_TASKS, ensure_ascii=False) + ''';
const taskById = new Map(FIPI_TASKS.map(t=>[t.id,t]));
const window = {}; const document = {getElementById: () => null};
const tg = {initData:'test-only'}, AI_EXPLAIN_URL = '/mock';
const aiSessionCache = {}; let aiBusy = false, currentAiTaskId = 0;
const sent = []; const updateAiQuotaBadge = () => {};
const fetch = async (_url, req) => {sent.push(JSON.parse(req.body)); return {ok:true, json:async()=>({ok:true,answer:'mock'})};};
''' + serializer + '\n' + explain + '''
(async () => {
    assert.equal(taskMathToText('x < 2; y > 3; x<sup>2</sup>; a<sub>1</sub>'), 'x < 2; y > 3; x^(2); a_(1)');
    assert.equal(taskMathToText('a<br>b &lt; c'), 'a\\nb < c');
    assert.equal(taskMathToText('<span class="mvec">AB</span>'), 'vec(AB)');
    for (const t of FIPI_TASKS) for (const f of ['text','hint','trap','solution']) {
        const raw = t[f] || '', out = taskMathToText(raw);
        assert(!/<\\/?(?:span|sup|sub|br|p|b|strong|code)(?:\\s|>)/i.test(out), `${t.id} ${f}: leaked markup`);
        const denCount = (raw.match(/<span class="mfrac-den">/g) || []).length;
        assert((out.match(/\\/\\(/g) || []).length >= denCount, `${t.id} ${f}: missing fraction operator`);
    }
    for (const id of [3029,96152]) {currentAiTaskId=id; await window.requestAiExplain();}
    assert.equal(sent.length, 2);
    assert(sent[0].task.text.includes('((log₈ 16)/(log₈ 2))'));
    assert.equal(sent[0].task.answer, '4');
    assert(sent[1].task.text.includes('((1)/(3x − 4)) = 5'));
    assert(sent[1].task.solution.includes('((21)/(15))'));
    assert.equal(sent[1].task.answer, '1,4');
})().catch(err => {console.error(err); process.exitCode = 1;});
'''
        subprocess.run(['node', '-'], input=payload, text=True, check=True)


if __name__ == '__main__':
    unittest.main()
