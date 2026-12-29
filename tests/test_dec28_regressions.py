"""Dec 28 audit regressions. Real source functions, synthetic local storage and HTTP."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_audit_regressions import extracted, run_js

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / 'index.html').read_text(encoding='utf-8')


def progress_js(account=True):
    start = extracted(HTML, 'const memoryStorage =', "            window.addEventListener('online'")
    merge = extracted(HTML, 'function mergeCloudState(cloudData)', 'function saveState()')
    backup = extracted(HTML, 'function setProgressStatus(message)', 'window.importProgressFile')
    return '''
const cells=new Map(), elements=new Map();
const element=id=>{if(!elements.has(id))elements.set(id,{textContent:'',hidden:true,classList:{contains:()=>false}});return elements.get(id)};
const window={localStorage:{getItem:k=>cells.get(k)??null,setItem:(k,v)=>cells.set(k,v)}};
const document={getElementById:element};
let toasts=[],calls=[],retries=[],applied=[],responses=[];
const showToast=x=>toasts.push(x), updateDashboard=()=>{}, renderNumStrip=()=>{}, renderTasks=()=>{}, renderConverter=()=>{};
const setTimeout=(fn,ms)=>{retries.push({fn,ms});return retries.length;},clearTimeout=()=>{};
const fetch=async (_url,opts)=>{calls.push(opts);if(!responses.length)throw Error('unexpected network request');return responses.shift();};
const applyServerInfo=res=>applied.push(res.subscription);
const getTodayISO=()=> '2026-12-29',getYesterdayISO=()=> '2026-12-28';
let converterTouchedLocally=false;
const taskById=new Map([[96001,{}],[1018,{}]]);
let confirmResult=true;const confirm=()=>confirmResult;
cells.set('termit_ege_liquid_state_v2',JSON.stringify({solvedIds:[96001]}));
const tg=''' + ("{initData:'fixture-only',initDataUnsafe:{user:{id:123}}};" if account else 'null;') + '\n' + start + '\n' + merge + '\n' + backup + '''
function saveState(){storageSet(persistKey,JSON.stringify(state));if(accountId)throw Error('guest recovery must never save an account');}
const reply=(body,status=200)=>({ok:status<300,status,json:async()=>body});
'''


class Dec28Regressions(unittest.TestCase):
    def test_scoped_guest_recovery(self):
        run_js(progress_js(False) + '''
assert.deepEqual(state.solvedIds,[]);refreshLegacyProgressActions();assert.equal(element('restoreLegacyGuestBtn').hidden,false);
confirmResult=false;window.restoreLegacyGuestProgress();assert.deepEqual(state.solvedIds,[]);
confirmResult=true;state.solvedIds=[1018];window.restoreLegacyGuestProgress();assert.deepEqual(state.solvedIds,[1018,96001]);
assert.deepEqual(JSON.parse(cells.get(persistKey)).solvedIds,[96001]);assert.deepEqual(JSON.parse(cells.get(localKey(persistKey))).solvedIds,[1018,96001]);
assert.equal(element('restoreLegacyGuestBtn').hidden,true);assert.equal(calls.length,0);
''')
        run_js(progress_js(True) + '''
refreshLegacyProgressActions();assert.equal(element('restoreLegacyGuestBtn').hidden,true);window.restoreLegacyGuestProgress();
assert.deepEqual(state.solvedIds,[]);assert.deepEqual(JSON.parse(cells.get(persistKey)).solvedIds,[96001]);assert.equal(calls.length,0);
''')

    def test_partial_progress_keeps_converter_and_existing_history(self):
        run_js(progress_js() + '''
(async()=>{
assert.equal(Object.values(state.converterScores).reduce((a,b)=>a+b,0),18);
state.variantHistory=[{date:1}];state.srsQueue={1018:{stage:1}};
responses.push(reply({ok:true,account_id:123,updated_at:2,state:{solvedIds:[96001]},subscription:{active:true}}));
await flushProgress();assert.deepEqual(state.solvedIds,[96001]);assert.equal(Object.values(state.converterScores).reduce((a,b)=>a+b,0),18);
assert.equal(state.variantHistory.length,1);assert.deepEqual(state.srsQueue,{1018:{stage:1}});assert.equal(applied.length,1);assert.equal(ready,true);assert.equal(calls.length,1);
ready=false;responses.push(reply({ok:true,account_id:123,updated_at:3,state:{converterScores:{1:1,13:2}}}));await flushProgress();
assert.equal(Object.values(state.converterScores).reduce((a,b)=>a+b,0),3);
})().catch(err=>{console.error(err);process.exit(1)});
''')

    def test_legacy_or_wrong_account_never_writes(self):
        run_js(progress_js() + '''
(async()=>{
dirty=true;state.solvedIds=[1018];responses.push(reply({ok:true,state:{solvedIds:[96001]},subscription:{active:true}}));await flushProgress();
assert.equal(ready,false);assert.equal(calls.length,1);assert.equal(calls[0].method,undefined);assert.deepEqual(state.solvedIds,[1018]);assert.equal(applied.length,0);
responses.push(reply({ok:true,account_id:999,updated_at:3,state:{solvedIds:[96001]},subscription:{active:true}}));await flushProgress();
assert.equal(calls.length,2);assert.equal(applied.length,0);assert.deepEqual(state.solvedIds,[1018]);
responses.push(reply({ok:true,account_id:123,subscription:{active:true}}));await flushProgress();
assert.equal(calls.length,3);assert.equal(applied.length,1);assert.equal(ready,false);assert.equal(element('progressSyncStatus').hidden,false);
})().catch(err=>{console.error(err);process.exit(1)});
''')

    def test_oversized_progress_stops_unchanged_retry_and_allows_resume(self):
        run_js(progress_js() + '''
(async()=>{
state.solvedIds=[1018];dirty=true;responses.push(reply({ok:true,account_id:123,updated_at:1,state:{solvedIds:[]}}),reply({},413));
await flushProgress();assert.equal(calls.length,2);assert.equal(calls[1].method,'POST');assert.equal(dirty,true);assert(oversizedPayload);assert.equal(element('retryProgressBtn').hidden,false);assert(element('progressSyncStatus').textContent.includes('резервную копию'));
await flushProgress();assert.equal(calls.length,2);assert.equal(dirty,true);
state.solvedIds.push(96001);seq++;responses.push(reply({ok:true,updated_at:2}));await flushProgress();
assert.equal(calls.length,3);assert.equal(dirty,false);assert.equal(version,2);assert.equal(element('progressSyncStatus').hidden,true);
})().catch(err=>{console.error(err);process.exit(1)});
''')
        self.assertIn('onclick="exportProgressJSON()"', HTML)
        self.assertIn('onclick="exportLegacyProgressJSON()"', HTML)
        self.assertIn('onclick="retryProgressSync()"', HTML)

    def test_free_exam_scope_and_active_controls(self):
        # Exercise the actual card-lock code with a valid task; full HTML for a
        # free Part 1 card is rendered from the real function in integration below.
        prefix = extracted(HTML, 'function createTaskHTML(t, freeExamTask', 'const isSolved =')
        run_js('''let userHasPro=false;const FREE_TASK_IDS=new Set([1]);const escapeHTML=x=>x;''' + prefix + '''return 'OPEN';}
const t={id:2,part:1,text:'test',num:1,topic:'test'};
assert(createTaskHTML(t).includes('Открыть в PRO'));assert.equal(createTaskHTML(t,true),'OPEN');assert(createTaskHTML(t,1).includes('Открыть в PRO'));
assert.equal(createTaskHTML({...t,id:1}),'OPEN');userHasPro=true;assert.equal(createTaskHTML(t),'OPEN');
''')
        self.assertIn("box.innerHTML = createTaskHTML(t, activeVariantId === 'v1') + navBarHTML", HTML)
        self.assertIn("if (!userHasPro && targetPreset !== 'v1')", HTML)
        helper = extracted(HTML, 'function taskControl(id)', 'function createTaskHTML')
        run_js('''const active={querySelector:s=>s==='#ans-1'?'visible answer':null};const CSS={escape:x=>x};const document={querySelector:()=>active,getElementById:x=>'hidden '+x};''' + helper + '''assert.equal(taskControl('ans-1'),'visible answer');''')

    def test_builder_preserves_exact_ui_and_task_catalog(self):
        with tempfile.TemporaryDirectory() as output:
            subprocess.run(['python',str(ROOT/'build_full_app.py'),'--output-dir',output],check=True,capture_output=True)
            for path in ('index.html','cf_worker/src/tasks_bank.json'):
                self.assertEqual((ROOT/path).read_bytes(),(Path(output)/path).read_bytes())
        subprocess.run(['python',str(ROOT/'build_full_app.py'),'--check'],check=True,capture_output=True)

    def test_numeric_normalizer(self):
        f=extracted(HTML,'function normalizeAnswer(str)','window.toggleAnswerMinus')
        run_js(f+"assert.equal(normalizeAnswer('0,40'),normalizeAnswer('0,4'));assert.equal(normalizeAnswer('−2,50'),normalizeAnswer('-2.5'));")
        self.assertIn('m ≠ 0.',HTML)
        self.assertIn('Площадь S = ∫<sub>a</sub><sup>b</sup> |f(x)| dx',HTML)
        self.assertIn('имеют одинаковый знак (не обязательно равны)',HTML)


if __name__ == '__main__':
    unittest.main()
