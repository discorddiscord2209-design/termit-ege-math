"""Exercise the reported defects on the canonical frontend JS, offline."""
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [ROOT / 'index.html']  # Builder uses this exact maintained UI (see rebuild regression).


def extracted(source, start, end):
    a = source.index(start)
    return source[a:source.index(end, a)]


def run_js(code):
    subprocess.run(['node', '-'], input="const assert=require('node:assert/strict');\n" + code,
                   text=True, check=True)


class AuditRegressions(unittest.TestCase):
    def test_calculator(self):
        for path in SOURCES:
            with self.subTest(path=path.name):
                s = path.read_text(encoding='utf-8')
                calc = extracted(s, 'function evaluateCalcExpression(raw)', '// ==================== FORMULA CHEAT SHEET MODAL')
                run_js('''const window={};let calcExpr='';const disp={textContent:'0'};
const document={getElementById:()=>disp};const playClickSound=()=>{};
''' + calc + '''
for(const [keys,expected] of [['010','10'],['7+8','15'],['2+3*4','14'],['(2+3)*4','20'],['-2.5*4','-10'],['.5+0.2','0.7'],['1/0','Ошибка'],['2+','Ошибка'],['(2','Ошибка'],['2/3','0.66666666666667']]){
  window.calcInput('C');for(const k of keys)window.calcInput(k);window.calcInput('=');assert.equal(disp.textContent,expected,keys);
}
window.calcInput('C'); for(const k of '2+7')window.calcInput(k);window.calcInput('sqrt');assert.equal(disp.textContent,'3');
window.calcInput('C');for(const k of '-1')window.calcInput(k);window.calcInput('sqrt');assert.equal(disp.textContent,'Ошибка');
window.calcInput('C');window.calcInput('3');window.calcInput('sqr');assert.equal(disp.textContent,'9');
assert.throws(()=>evaluateCalcExpression('abc'));assert.throws(()=>evaluateCalcExpression('2**3'));
''')

    def test_ai_pro_cta(self):
        for path in SOURCES:
            with self.subTest(path=path.name):
                s=path.read_text(encoding='utf-8')
                self.assertEqual(s.count('onclick="openAiProOffer()"'),2)
                self.assertNotIn('showProModal(',s)
                code=extracted(s,'let aiQuotaPro = false;', 'window.showAiTaskHint')
                run_js('''let userHasPro=false, closed=0, opened=0;const badge={style:{}};const document={getElementById:()=>badge};const window={closeAiTutor:()=>closed++,openProModal:(r,g)=>{assert.equal(g,'ai_limit');opened++}};
''' + code + '''
updateAiQuotaBadge(false,0);window.openAiProOffer();assert.equal(closed,1);assert.equal(opened,1);
updateAiQuotaBadge(true,null);window.openAiProOffer();assert.equal(opened,1);
userHasPro=true;updateAiQuotaBadge(false,0);window.openAiProOffer();assert.equal(opened,1);
''')

    def test_referral_and_leaderboard(self):
        for path in SOURCES:
            with self.subTest(path=path.name):
                s=path.read_text(encoding='utf-8')
                self.assertIn("let myReferralLink = '';",s)
                self.assertIn('verifiedReferralLink(sub.ref_link)',s)
                code=extracted(s,'function verifiedReferralLink(value)', 'let heatmapFilter')
                run_js('''const window={};let myReferralLink='',calls=0,sent=[],toasts=[];
const tg={initData:'test-only',openTelegramLink:x=>sent.push(x)};const triggerHaptic=()=>{},showToast=x=>toasts.push(x),PROGRESS_API_URL='/mock/progress';
const el={innerHTML:''}; const document={getElementById:()=>el};
let response={ok:true,json:async()=>({ok:true,subscription:{ref_link:'https://t.me/Terrmitege_bot?start=ref_test'}})};
const fetch=async()=>{calls++;return response};
''' + code + '''
(async()=>{
assert.equal(verifiedReferralLink('https://t.me/Terrmitege_bot'),'');assert.equal(verifiedReferralLink('https://example.com/Terrmitege_bot?start=x'),'');
tg.initData='';await window.shareReferralInvite();assert.equal(calls,0);assert.equal(sent.length,0);tg.initData='test-only';
await window.shareReferralInvite();assert.equal(sent.length,0);assert(toasts.at(-1).includes('Ссылка готова'));await window.shareReferralInvite();assert.equal(new URL(sent[0]).searchParams.get('url'),'https://t.me/Terrmitege_bot?start=ref_test');
myReferralLink='';response={ok:true,json:async()=>({ok:true,subscription:{ref_link:'https://t.me/Terrmitege_bot'}})};await window.shareReferralInvite();assert.equal(sent.length,1);assert(toasts.at(-1).includes('Не удалось'));
for(const [res,msg] of [[{ok:false,status:503},'Не удалось'],[{ok:false,status:401},'доступен при открытии'],[{ok:true,json:async()=>({ok:true,top:[]})},'Пока нет']]){response=res;window.loadLeaderboard();await new Promise(r=>setImmediate(r));assert(el.innerHTML.includes(msg),el.innerHTML)}
})().catch(e=>{console.error(e);process.exit(1)});
''')

    def test_zero_part2_score(self):
        for path in SOURCES:
            with self.subTest(path=path.name):
                s=path.read_text(encoding='utf-8'); code=extracted(s,'window.markPart2Solved = function','window.addCurrentToSRS = function')
                run_js('''const window={},state={expertScores:{213:0,2132:1},solvedIds:[]};let credits=[],days=[],toasts=[];const recordDailySolveProgress=id=>days.push(id),creditReward=id=>credits.push(id),showToast=m=>toasts.push(m);const saveState=()=>{},playSuccessSound=()=>{},triggerHaptic=()=>{},renderTasks=()=>{};
''' + code + '''
window.markPart2Solved(213);assert.deepEqual(state.solvedIds,[]);assert.deepEqual(credits,[]);assert.deepEqual(days,[]);assert(toasts[0].includes('0 б.'));
window.markPart2Solved(2132);assert.deepEqual(state.solvedIds,[2132]);
''')

    def test_labels_and_variant(self):
        h=SOURCES[0].read_text(encoding='utf-8'); bank=json.loads(re.search(r'const FIPI_TASKS = (\[.*?\]);\s*\n',h,re.S)[1]); by_id={t['id']:t for t in bank}
        self.assertIn('одинаковыми основаниями',by_id[3023]['topic']);self.assertIn('разность квадратов',by_id[3026]['topic']);self.assertIn('точка максимума',by_id[11291]['topic'])
        for p in SOURCES:
            s=p.read_text(encoding='utf-8');self.assertNotIn('Демоверсия ФИПИ 2026',s)
            self.assertIn("{ id: 'v1', name: 'Вариант №1', desc: 'Тренировочный вариант TERMIT', offset: 0, stride: 1 }",s)
