# -*- coding: utf-8 -*-
"""Serialize the authoritative TERMIT task catalog for the AI worker."""
import re

_SPAN_RE = re.compile(r'<\/?span(?:\s+[^<>]*?)?\s*>', re.I)
_CLASS_RE = re.compile(r'\bclass\s*=\s*["\']([^"\']+)["\']', re.I)
_MATH_SPANS = {
    'mfrac': ('(', ')'),
    'mfrac-num': ('(', ')'),
    'mfrac-den': ('/(', ')'),
    'mvec': ('vec(', ')'),
}


def worker_math_text(value):
    """Convert visual fraction/vector spans without deleting mathematical operators.

    Leave plain source text and existing line-break, super/subscript markup intact.
    """
    spans = []

    def replace(match):
        tag = match.group(0)
        if tag.lower().startswith('</'):
            return spans.pop() if spans else ''
        cls = _CLASS_RE.search(tag)
        opening, closing = _MATH_SPANS.get(cls.group(1) if cls else '', ('', ''))
        spans.append(closing)
        return opening

    return _SPAN_RE.sub(replace, str(value or ''))


def build_worker_bank(tasks):
    bank = {}
    for task in tasks:
        key = str(task['id'])
        if key in bank:
            raise ValueError(f'Duplicate task ID: {key}')
        bank[key] = [
            int(task.get('num') or 0),
            str(task.get('topic') or ''),
            *(worker_math_text(task.get(field)) for field in ('text', 'hint', 'trap', 'solution')),
            str(task.get('answer') or ''),
        ]
    return bank
