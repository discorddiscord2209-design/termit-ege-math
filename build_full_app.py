# -*- coding: utf-8 -*-
"""Refresh embedded TERMIT data without regenerating the maintained UI.

index.html is the canonical application, not an output of a stale second UI template.
Unchanged records retain their reviewed display markup. Use --refresh-task ID for
explicit formatting/steps-only changes. --check is read-only.
"""
import os
import json
import sys
import re

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from tasks_data import TASKS
from figures_data import FIGURES
from ai_task_bank import build_worker_bank

def _format_math_fractions(html_str):
    """Convert plain-text math divisions like a/b or (x+1)/(x-2) into stacked .mfrac spans."""
    if '/' not in html_str:
        return html_str

    # Tokenize outer HTML tags so tags/attributes are never touched
    parts = re.split(r'(<[^>]+>)', html_str)
    # Math operand: parenthesized (...), trig/log call with argument (e.g. sin 80°, cos² x, log₈(x+2), log₈ 16), or compact math token
    func_pat = r'(?:sin|cos|tg|ctg|lg|ln|log)(?:[²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉]+)?(?:\s*\([^()]{1,42}\)|\s*[0-9A-Za-zπαβγθ]+(?:[°⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉′\']*)?)?'
    tok_pat = r'(?:[0-9]+(?:[.,][0-9]+)?|[√]?(?:[0-9]+|[A-Za-zπαβγθ]))(?:[A-Za-z0-9παβγθ√°⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ₀₁₂₃₄₅₆₇₈₉′\']*)'
    num_pat = r'(\([^()]{1,48}\)|' + func_pat + r'|' + tok_pat + r')'
    frac_re = re.compile(
        r'(?<![A-Za-zА-Яа-я0-9_/:\.])'
        + num_pat +
        r'\s*/\s*'
        + num_pat +
        r'(?![A-Za-zА-Яа-я0-9_/])'
    )

    def _repl(m):
        num = m.group(1).strip()
        den = m.group(2).strip()
        # Skip non-math text like units or word/word (e.g. км/ч, да/нет)
        if re.search(r'[А-Яа-яёЁ]{2,}', num) or re.search(r'[А-Яа-яёЁ]{2,}', den):
            if not any(ch in num + den for ch in '0123456789√π⁰¹²³⁴⁵⁶⁷⁸⁹'):
                return m.group(0)
        if num in ('м', 'км', 'см', 'мм', 'ч', 'мин', 'с', 'кг', 'г', 'л', 'шт', 'да', 'нет'):
            return m.group(0)
        # Strip redundant outer parentheses inside numerator/denominator if they wrap the whole side
        # unless immediately followed by power ^ (handled outside since ^ is after den, so safe to strip inside!)
        if num.startswith('(') and num.endswith(')') and '^' not in m.string[m.end():m.end()+2]:
            inner = num[1:-1].strip()
            if inner:
                num = inner
        elif num.startswith('(') and num.endswith(')') and ('/' not in m.group(0) or len(num) > 5):
            # If whole (1/2)^x, num is '1', den is '2', parens aren't part of num/den anyway
            pass
        if den.startswith('(') and den.endswith(')'):
            inner = den[1:-1].strip()
            if inner:
                den = inner
        return f'<span class="mfrac"><span class="mfrac-num">{num}</span><span class="mfrac-den">{den}</span></span>'

    out = []
    for seg in parts:
        if seg.startswith('<') and seg.endswith('>'):
            out.append(seg)
        elif 'http' in seg or '://' in seg:
            out.append(seg)
        else:
            out.append(frac_re.sub(_repl, seg))
    return ''.join(out)

def _sanitize_task_text(val, format_fracs=False):
    if not isinstance(val, str):
        return val
    # Replace combining vector arrow (U+20D7) with crisp CSS .mvec span so Android fonts don't show tofu boxes
    val = re.sub(r'([A-Za-zА-Яа-я0-9]+)\u20d7', r'<span class="mvec">\1</span>', val)
    val = val.replace('\u20d7', '').replace('\u200b', '').replace('\u0301', '').replace('\ufffd', '')
    if format_fracs:
        val = _format_math_fractions(val)
    return val


from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path


def format_task(task):
    task = deepcopy(task)
    for key in ('text', 'hint', 'trap', 'solution'):
        if key in task:
            task[key] = _sanitize_task_text(task[key], format_fracs=True)
    if 'answer' in task:
        task['answer'] = _sanitize_task_text(task['answer'], format_fracs=False)
    if isinstance(task.get('steps'), list):
        task['steps'] = [_sanitize_task_text(step, format_fracs=True) for step in task['steps']]
    return task


def embedded_json(html, name):
    marker = f'const {name} = '
    if html.count(marker) != 1:
        raise ValueError(f'Expected exactly one {name} declaration')
    start = html.index(marker) + len(marker)
    value, span = json.JSONDecoder().raw_decode(html[start:])
    if html[start+span:start+span+1] != ';':
        raise ValueError(f'Invalid {name} declaration')
    return value, start, start + span


def replace_embedded(html, name, value):
    old, start, end = embedded_json(html, name)
    if old == value:
        return html
    return html[:start] + json.dumps(value, ensure_ascii=False, separators=(',', ':')) + html[end:]


def build_assets(root, refresh_ids=()):
    html = (root / 'index.html').read_bytes().decode('utf-8')
    worker_path = root / 'cf_worker/src/tasks_bank.json'
    old_worker_raw = worker_path.read_bytes()
    old_worker = json.loads(old_worker_raw)
    old_tasks, _, _ = embedded_json(html, 'FIPI_TASKS')
    by_id = {t['id']: t for t in old_tasks}
    new_ids = {t['id'] for t in TASKS}
    if len(by_id) != len(old_tasks) or len(new_ids) != len(TASKS):
        raise ValueError('Duplicate task IDs')
    if set(by_id) - new_ids:
        raise ValueError('Task removal requires a reviewed edit; no files written')
    if set(refresh_ids) - new_ids:
        raise ValueError('Unknown --refresh-task ID')
    bank = build_worker_bank(TASKS)
    refreshed = []
    for task in TASKS:
        tid = task['id']
        # Preserve reviewed/manual rendering for unchanged source records. For
        # steps-only/format-only corrections use the explicit --refresh-task option.
        same = old_worker.get(str(tid)) == bank[str(tid)] and tid in by_id and tid not in refresh_ids
        displayed = by_id[tid] if same else format_task(task)
        if displayed['answer'] != task['answer'] or displayed['num'] != task['num'] or displayed['topic'] != task['topic']:
            raise ValueError(f'Frontend/source mismatch for task {tid}')
        refreshed.append(displayed)
    html = replace_embedded(html, 'FIPI_TASKS', refreshed)
    html = replace_embedded(html, 'FIGURES', FIGURES)
    worker = old_worker_raw if bank == old_worker else json.dumps(bank, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    return html.encode('utf-8'), worker


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify generated data would not modify the maintained files')
    parser.add_argument('--refresh-task', type=int, action='append', default=[], metavar='ID')
    parser.add_argument('--output-dir', type=Path, help='Write into a separate directory for tests/review')
    args = parser.parse_args()
    root = Path(SCRIPT_DIR)
    html, worker = build_assets(root, args.refresh_task)
    if args.check:
        if html != (root / 'index.html').read_bytes() or worker != (root / 'cf_worker/src/tasks_bank.json').read_bytes():
            parser.exit(1, 'Embedded data needs review; no files written.\n')
        print(f'OK: {len(TASKS)} tasks; UI and Worker data unchanged')
        return
    target = args.output_dir or root
    (target / 'cf_worker/src').mkdir(parents=True, exist_ok=True)
    (target / 'index.html').write_bytes(html)
    (target / 'cf_worker/src/tasks_bank.json').write_bytes(worker)
    print(f'Built {len(TASKS)} tasks without replacing the UI template.')


if __name__ == '__main__':
    main()
