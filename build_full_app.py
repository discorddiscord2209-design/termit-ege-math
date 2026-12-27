# -*- coding: utf-8 -*-
"""
TERMIT ЕГЭ — Profile Mathematics (FIPI 2026)
Tier-1 Product Upgrade Builder
Assembles the complete standalone web application with Adaptive Learning,
Blitz Sprint 1-12, Interactive SVG Highlighter, Step-by-Step Solver,
Heatmap Dashboard, Spaced Repetition 2.0, Backup/Restore, and Apple VisionOS Liquid Glass 2.0 UI.
"""

import os
import json
import sys
import base64
import re

SCRIPT_DIR = r"C:\Users\fadee\.gemini\antigravity\scratch\termit_ege_math"
sys.path.insert(0, SCRIPT_DIR)

from tasks_data import TASKS
from figures_data import FIGURES
from ai_task_bank import build_worker_bank

# Export from unformatted source: a visual formatter must not change the AI bank.
_worker_bank_payload = build_worker_bank(TASKS)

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

for _t in TASKS:
    for _k in ('text', 'hint', 'trap', 'solution'):
        if _k in _t:
            _t[_k] = _sanitize_task_text(_t[_k], format_fracs=True)
    if 'answer' in _t:
        _t['answer'] = _sanitize_task_text(_t['answer'], format_fracs=False)
    if isinstance(_t.get('steps'), list):
        _t['steps'] = [_sanitize_task_text(s, format_fracs=True) for s in _t['steps']]

OUTPUT_FILE = os.path.join(SCRIPT_DIR, "index.html")

print(f"Loaded {len(TASKS)} authentic FIPI tasks and {len(FIGURES)} exact SVGs.")

tasks_json = json.dumps(TASKS, ensure_ascii=False)
figures_json = json.dumps(FIGURES, ensure_ascii=False)

HTML_CONTENT = """<!DOCTYPE html>
<html lang="ru" data-theme="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
    <meta name="mobile-web-app-capable" content="yes">
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <script>
        try {
            if (window.Telegram && window.Telegram.WebApp) {
                window.Telegram.WebApp.ready();
                window.Telegram.WebApp.expand();
            }
        } catch(e) {}
    </script>
    <link rel="manifest" href="./manifest.json">
    <meta name="theme-color" id="metaThemeColor" content="#F5F8FC">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="default">
    <title>TERMIT ЕГЭ — Профильная математика</title>

    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&family=Unbounded:wght@500;600;700;800&display=swap" rel="stylesheet">

    <style>
        :root,
        [data-theme="light"] {
            color-scheme: light;
            --tg-safe-top: var(--tg-viewport-safe-area-inset-top, env(safe-area-inset-top, 0px));
            --tg-safe-bottom: var(--tg-viewport-safe-area-inset-bottom, env(safe-area-inset-bottom, 0px));
            --safe-bottom: max(var(--tg-safe-bottom), 10px);

            /* TERMIT Brand Light Palette (White / Pale Ice / Cobalt / Teal / Gold) */
            --bg-page: #F5F8FC;
            --bg-card: #FFFFFF;
            --bg-subtle: #EFF4FB;
            --bg-hover: #E5EEF9;
            --bg-active: #D8E6F7;

            --border: #DCE5F2;
            --border-strong: #C2D1E6;

            --text-main: #0F172A;
            --text-sub: #334155;
            --text-muted: #64748B;

            /* Brand Cobalt Blue */
            --accent: #1D63ED;
            --accent-hover: #1551CA;
            --accent-soft: #E8F0FE;
            --accent-border: #BBD4FC;
            --accent-text: #1D63ED;
            --accent-contrast: #FFFFFF;

            /* Brand Mint-Teal & Gold Semantics */
            --success: #0D9488;
            --success-bg: #E8FAF5;
            --success-border: #9CE6D4;

            --warning: #C97A04;
            --warning-bg: #FFF9E6;
            --warning-border: #FDE08D;

            --danger: #DC2626;
            --danger-bg: #FEF2F2;
            --danger-border: #FECACA;

            --overlay-bg: rgba(15, 23, 42, 0.45);
            --toast-bg: #0F172A;
            --toast-text: #FFFFFF;
            --canvas-bg: #FFFFFF;
            --canvas-grid: rgba(15, 23, 42, 0.065);
            --canvas-dot: rgba(15, 23, 42, 0.16);

            /* Rounded Termit Brand Geometry */
            --radius-sm: 8px;
            --radius-md: 12px;
            --radius-lg: 16px;
            --radius-xl: 18px;
            --radius-2xl: 20px;
            --radius-pill: 999px;

            /* Legacy Aliases (Cleanly Mapped) */
            --bg-deep: var(--bg-page);
            --bg-surface: var(--bg-card);
            --bg-inset: var(--bg-subtle);
            --border-glass: var(--border);
            --border-glass-bright: var(--border-strong);
        }

        [data-theme="dark"] {
            color-scheme: dark;
            /* Harmonized TERMIT Navy-Slate Dark Palette */
            --bg-page: #0B1221;
            --bg-card: #111B30;
            --bg-subtle: #172440;
            --bg-hover: #1E2E50;
            --bg-active: #263963;

            --border: #223254;
            --border-strong: #334975;

            --text-main: #F1F5F9;
            --text-sub: #CBD5E1;
            --text-muted: #94A3B8;

            --accent: #1D63ED;
            --accent-hover: #256FF7;
            --accent-soft: #172542;
            --accent-border: #2E4B85;
            --accent-text: #7AA7FC;
            --accent-contrast: #FFFFFF;

            --success: #2DD4BF;
            --success-bg: #0F2926;
            --success-border: #1A4741;

            --warning: #FBBF24;
            --warning-bg: #271F0E;
            --warning-border: #4D3D17;

            --danger: #F87171;
            --danger-bg: #2A161A;
            --danger-border: #54242D;

            --overlay-bg: rgba(7, 10, 17, 0.72);
            --toast-bg: #F1F5F9;
            --toast-text: #0F172A;
            --canvas-bg: #0D111A;
            --canvas-grid: rgba(255, 255, 255, 0.06);
            --canvas-dot: rgba(255, 255, 255, 0.16);
        }

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            -webkit-tap-highlight-color: transparent;
        }

        html, body {
            overscroll-behavior-y: contain;
            -webkit-overflow-scrolling: touch;
            -webkit-touch-callout: none;
            background-color: var(--bg-page);
            color: var(--text-main);
        }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'SF Pro Text', sans-serif;
            min-height: 100vh;
            min-height: var(--tg-viewport-stable-height, 100vh);
            overflow-x: hidden;
            position: relative;
            padding-top: max(8px, var(--tg-safe-top));
            padding-bottom: calc(108px + var(--safe-bottom));
            line-height: 1.5;
            font-size: 14px;
            font-feature-settings: "cv02", "cv03", "cv04", "cv11";
            -webkit-font-smoothing: antialiased;
        }

        h1, h2, h3, h4,
        .brand-title h1,
        .card-title,
        .modal-header h3,
        .sprint-mode-card h3,
        #dashUserName {
            font-family: 'Unbounded', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            letter-spacing: -0.02em;
        }

        button:focus { outline: none; }
        button:focus-visible, .btn:focus-visible, .nav-tab-btn:focus-visible, a:focus-visible, input:focus-visible, textarea:focus-visible {
            outline: 2px solid var(--accent);
            outline-offset: 2px;
        }

        ::placeholder {
            color: var(--text-muted);
            opacity: 1;
        }

        /* No atmospheric blobs / gradients */
        .liquid-bg-viewport, .liquid-orb {
            display: none !important;
        }

        /* Airy Swiss Centered Column (leaves wide breathing space around work area) */
        .container {
            max-width: 720px;
            margin: 0 auto;
            padding: 16px 16px 24px;
            position: relative;
            z-index: 10;
        }

        /* Flat Surfaces with 1px Borders (No blur, No shadow) */
        .card,
        .glass,
        .task-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: var(--radius-lg);
            box-shadow: 0 2px 12px rgba(15, 23, 42, 0.035);
            backdrop-filter: none;
            -webkit-backdrop-filter: none;
            position: relative;
        }

        [data-theme="dark"] .card,
        [data-theme="dark"] .task-card {
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.28);
        }

        .card {
            padding: 20px 22px;
            margin-bottom: 16px;
        }

        .task-card {
            padding: 20px 22px;
            margin-bottom: 16px;
            contain: layout style;
        }

        .glass-inner {
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
        }

        /* HEADER */
        header.glass {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px 16px;
            border-radius: var(--radius-lg);
            margin-bottom: 20px;
            gap: 12px;
            background-color: #FFFFFF;
            background-image: url("data:image/png;base64,__HEADER_BG_B64__");
            background-size: cover;
            background-position: center bottom;
            background-repeat: no-repeat;
            border: 1px solid var(--border);
        }

        header.glass .brand-title h1 {
            color: #0F172A;
        }

        header.glass .brand-title p {
            color: #475569;
        }

        header.glass .header-actions .btn,
        header.glass .header-actions .icon-btn {
            background: rgba(255, 255, 255, 0.88);
            color: #0F172A;
            border-color: #D5E0F0;
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 10px;
            min-width: 0;
            flex: 1;
            cursor: pointer;
            overflow: hidden;
        }

        .brand-logo {
            width: 40px;
            height: 40px;
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
            background: #FFFFFF;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            overflow: hidden;
        }

        .brand-logo img {
            width: 100%;
            height: 100%;
            object-fit: cover;
            padding: 0;
            display: block;
        }

        .brand-title {
            min-width: 0;
            flex: 1;
        }

        .brand-title h1 {
            font-size: 14.5px;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: var(--text-main);
            line-height: 1.2;
            white-space: nowrap;
        }

        .brand-title p {
            font-size: 12px;
            color: var(--text-muted);
            font-weight: 400;
            line-height: 1.25;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .brand-sub-short { display: none; }
        .brand-sub-full { display: inline; }

        #headerStreakPill {
            height: 36px;
            padding: 0 10px;
            font-size: 13px;
            background: var(--warning-bg);
            border-color: var(--warning-border);
            color: var(--warning);
        }

        .header-actions {
            display: flex;
            align-items: center;
            gap: 6px;
            flex-wrap: nowrap;
            justify-content: flex-end;
            flex-shrink: 0;
        }

        /* UNIFORM LINEAR ICON SIZING */
        .ui-icon {
            width: 16px;
            height: 16px;
            fill: none;
            stroke: currentColor;
            stroke-width: 1.7;
            stroke-linecap: round;
            stroke-linejoin: round;
            flex-shrink: 0;
            display: inline-block;
            vertical-align: middle;
        }

        .btn-streak-bg {
            background-image: url("data:image/png;base64,__BTN_STREAK_B64__") !important;
            background-size: cover !important;
            background-position: center !important;
            background-repeat: no-repeat !important;
            color: #FFFFFF !important;
            border: 1px solid #1555D4 !important;
            font-family: 'Unbounded', 'Inter', sans-serif;
            font-weight: 700;
            text-shadow: 0 1px 2px rgba(10, 31, 80, 0.35);
            overflow: hidden;
        }

        .btn-check-bg {
            background-image: url("data:image/jpeg;base64,__BTN_CHECK_B64__") !important;
            background-size: cover !important;
            background-position: center !important;
            background-repeat: no-repeat !important;
            color: #FFFFFF !important;
            border: 1px solid #1555D4 !important;
            font-family: 'Unbounded', 'Inter', sans-serif;
            font-weight: 700;
            text-shadow: 0 1px 2px rgba(10, 31, 80, 0.35);
            overflow: hidden;
        }

        .btn-sprint-bg {
            background-image: url("data:image/jpeg;base64,__BTN_SPRINT_B64__") !important;
            background-size: cover !important;
            background-position: center !important;
            background-repeat: no-repeat !important;
            color: #FFFFFF !important;
            border: 1px solid #1555D4 !important;
            font-family: 'Unbounded', 'Inter', sans-serif;
            font-weight: 700;
            text-shadow: 0 1px 2px rgba(10, 31, 80, 0.35);
            overflow: hidden;
        }

        .score-forecast-card {
            background-color: #FFFFFF;
            background-image: url("data:image/jpeg;base64,__SCORE_CARD_B64__");
            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
            color: #0F172A;
        }

        .score-forecast-card .card-title,
        .score-forecast-card .big-metric,
        .score-forecast-card .score-breakdown-item .val {
            color: #0F172A;
        }

        .score-forecast-card .big-metric-sub,
        .score-forecast-card .score-breakdown-item .label {
            color: #475569;
        }

        .score-forecast-card .score-breakdown-item {
            background: rgba(239, 244, 251, 0.88);
            border-color: rgba(213, 224, 240, 0.95);
        }

        /* BUTTONS */
        .btn {
            font-family: inherit;
            padding: 7px 14px;
            min-height: 36px;
            max-width: 100%;
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
            background: var(--bg-card);
            color: var(--text-main);
            font-size: 13.5px;
            font-weight: 500;
            cursor: pointer;
            transition: background-color 0.14s ease, border-color 0.14s ease;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 7px;
            white-space: nowrap;
            text-decoration: none;
            box-sizing: border-box;
        }

        .btn:hover {
            background: var(--bg-subtle);
            border-color: var(--border-strong);
        }

        .btn:active {
            background: var(--bg-hover);
        }

        .btn-primary,
        .btn-sprint {
            background: var(--accent);
            border: 1px solid var(--accent);
            color: var(--accent-contrast);
            font-weight: 500;
        }

        [data-theme="dark"] .btn-primary,
        .btn-sprint {
            background: linear-gradient(135deg, #1D63ED 0%, #0D9488 100%);
            border-color: #1555D4;
            font-family: 'Unbounded', 'Inter', sans-serif;
            font-weight: 700;
            color: #FFFFFF;
        }

        .btn-sprint:hover {
            filter: brightness(1.04);
        }

        .btn-primary:hover,
        .btn-sprint:hover {
            background: var(--accent-hover);
            border-color: var(--accent-hover);
            color: var(--accent-contrast);
        }

        .btn-full {
            width: 100%;
            height: 40px;
            font-size: 13.5px;
            font-weight: 600;
        }

        .btn-success {
            background: var(--success-bg);
            border-color: var(--success-border);
            color: var(--success);
        }

        .btn-success:hover {
            filter: brightness(0.97);
        }

        .btn-danger {
            background: var(--danger-bg);
            border-color: var(--danger-border);
            color: var(--danger);
        }

        .btn-danger:hover {
            filter: brightness(0.97);
        }

        .btn-telegram {
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            color: var(--text-main);
            font-weight: 500;
        }

        .btn-telegram:hover {
            background: var(--bg-hover);
            border-color: var(--border-strong);
        }

        .icon-btn {
            width: 36px;
            height: 36px;
            border-radius: var(--radius-md);
            background: var(--bg-card);
            border: 1px solid var(--border);
            color: var(--text-sub);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            transition: background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease;
            flex-shrink: 0;
        }

        .icon-btn:hover {
            background: var(--bg-subtle);
            border-color: var(--border-strong);
            color: var(--text-main);
        }

        .icon-btn svg {
            width: 17px;
            height: 17px;
            fill: none;
            stroke: currentColor;
            stroke-width: 1.7;
            stroke-linecap: round;
            stroke-linejoin: round;
        }

        /* PROFILE HERO CARD */
        .profile-hero-card {
            position: relative;
            overflow: hidden;
        }

        .profile-hero-waves {
            position: absolute;
            top: 0;
            right: 0;
            width: 150px;
            height: 130px;
            pointer-events: none;
            z-index: 0;
        }

        .profile-hero-inner {
            position: relative;
            z-index: 1;
        }

        .profile-hero-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            flex-wrap: wrap;
            margin-bottom: 14px;
        }

        .profile-hero-user {
            display: flex;
            align-items: center;
            gap: 10px;
            min-width: 0;
        }

        .profile-avatar-circle {
            width: 38px;
            height: 38px;
            border-radius: 50%;
            background: var(--accent-soft);
            border: 1px solid var(--accent-border);
            color: var(--accent);
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }

        .profile-avatar-circle svg {
            width: 19px;
            height: 19px;
            fill: none;
            stroke: currentColor;
            stroke-width: 1.8;
            stroke-linecap: round;
            stroke-linejoin: round;
        }

        .profile-ref-box {
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            border-radius: var(--radius-lg);
            padding: 14px 16px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 10px;
        }

        .profile-ref-left {
            flex: 1;
            min-width: 0;
        }

        .profile-ref-title {
            font-size: 12px;
            color: var(--text-sub);
            font-weight: 500;
            margin-bottom: 2px;
        }

        .profile-ref-count {
            font-family: 'Unbounded', 'Inter', sans-serif;
            font-size: 20px;
            font-weight: 700;
            color: var(--accent);
            line-height: 1.2;
            margin-bottom: 7px;
        }

        .profile-ref-track {
            width: 100%;
            height: 6px;
            border-radius: 4px;
            background: var(--bg-card);
            border: 1px solid var(--border);
            overflow: hidden;
            margin-bottom: 6px;
        }

        .profile-ref-fill {
            height: 100%;
            width: 0%;
            border-radius: 4px;
            background: var(--accent);
            transition: width 0.3s ease;
        }

        .profile-ref-sub {
            font-size: 11.5px;
            color: var(--text-sub);
        }

        .btn-invite-pill {
            border-radius: var(--radius-md);
            background: var(--accent);
            border: 1px solid var(--accent);
            color: #FFFFFF;
            padding: 9px 14px;
            font-size: 13px;
            font-weight: 600;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            cursor: pointer;
            white-space: nowrap;
            flex-shrink: 0;
            font-family: inherit;
        }

        .btn-invite-pill:hover {
            background: var(--accent-hover);
        }

        .profile-two-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
        }

        .profile-stat-card {
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            border-radius: var(--radius-lg);
            padding: 12px 14px;
        }

        .profile-stat-head {
            display: flex;
            align-items: center;
            gap: 7px;
            font-size: 12.5px;
            font-weight: 500;
            color: var(--text-sub);
            margin-bottom: 6px;
        }

        .profile-stat-val {
            font-family: 'Unbounded', 'Inter', sans-serif;
            font-size: 21px;
            font-weight: 700;
            color: var(--text-main);
            line-height: 1.15;
        }

        /* BADGES & TAGS */
        .badge,
        .tag,
        .pill-badge {
            padding: 4px 10px;
            border-radius: 999px;
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            color: var(--text-sub);
            font-size: 12px;
            font-weight: 500;
            display: inline-flex;
            align-items: center;
            gap: 5px;
            line-height: 1.3;
        }

        .pill-badge strong {
            color: var(--text-main);
            font-family: 'JetBrains Mono', monospace;
        }

        .tag-part2 {
            background: var(--accent-soft);
            border-color: var(--accent-border);
            color: var(--accent-text);
        }

        .tag-solved {
            background: var(--success-bg);
            border-color: var(--success-border);
            color: var(--success);
        }

        .tag-danger {
            background: var(--danger-bg);
            border-color: var(--danger-border);
            color: var(--danger);
        }

        .status-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            display: inline-block;
            flex-shrink: 0;
        }

        .dot-good { background: var(--success); }
        .dot-warn { background: var(--warning); }
        .dot-bad { background: var(--text-muted); }

        /* PROFILE METRIC STRIP */
        .profile-metrics-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 8px;
        }

        .profile-metric-cell {
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            padding: 12px 8px;
            min-width: 0;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            gap: 4px;
        }

        .profile-metric-label {
            font-size: 13px;
            color: var(--text-muted);
            font-weight: 500;
            line-height: 1.2;
            white-space: nowrap;
        }

        .profile-metric-val {
            font-size: 21px;
            font-weight: 700;
            line-height: 1.15;
            color: var(--text-main);
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
        }

        /* BOTTOM NAVIGATION DOCK (FLAT SWISS BAR) */
        .nav-dock {
            position: fixed;
            bottom: calc(18px + var(--safe-bottom));
            left: 50%;
            transform: translateX(-50%);
            display: flex;
            align-items: center;
            gap: 4px;
            padding: 6px;
            border-radius: 16px;
            background: var(--bg-card);
            border: 1px solid var(--border-strong);
            box-shadow: 0 4px 16px rgba(15, 23, 42, 0.08);
            z-index: 10000;
            max-width: calc(100vw - 16px);
            overflow-x: auto;
            overflow-y: hidden;
            -webkit-overflow-scrolling: touch;
            scrollbar-width: none;
        }

        [data-theme="dark"] .nav-dock {
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35);
        }

        .nav-dock::-webkit-scrollbar { display: none; }

        .nav-dock-wave {
            position: absolute;
            bottom: 0;
            width: 82px;
            height: 46px;
            pointer-events: none;
            z-index: 0;
        }
        .nav-dock-wave-left { left: 0; }
        .nav-dock-wave-right { right: 0; }

        .nav-pill-slider {
            position: absolute;
            top: 0;
            left: 0;
            border-radius: 12px;
            background: var(--accent);
            transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1), width 0.18s cubic-bezier(0.22, 1, 0.36, 1), height 0.18s cubic-bezier(0.22, 1, 0.36, 1);
            will-change: transform, width, height;
            pointer-events: none;
            z-index: 1;
        }

        .nav-pill-sparkle {
            position: absolute;
            top: -5px;
            right: -5px;
            width: 15px;
            height: 15px;
            pointer-events: none;
        }

        .nav-tab-btn {
            position: relative;
            z-index: 2;
            border: none;
            background: transparent;
            color: var(--text-sub);
            padding: 10px 15px;
            border-radius: 12px;
            font-family: inherit;
            font-size: 13.5px;
            font-weight: 500;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 7px;
            white-space: nowrap;
            transition: color 0.14s ease;
        }

        .nav-label-short { display: none; }
        .nav-label-full { display: inline; }

        .nav-tab-btn:hover { color: var(--text-main); }

        .nav-tab-btn.active {
            color: var(--accent-contrast) !important;
            font-weight: 600;
        }

        .nav-tab-btn .badge-count {
            padding: 2px 6px;
            border-radius: 6px;
            background: #FBBF24;
            color: #0F172A;
            font-size: 10px;
            font-family: 'JetBrains Mono', monospace;
            font-weight: 700;
            display: none;
        }

        .nav-tab-btn .badge-count.visible { display: inline-block; }

        .nav-icon svg {
            width: 16px;
            height: 16px;
            fill: none;
            stroke: currentColor;
            stroke-width: 1.75;
            stroke-linecap: round;
            stroke-linejoin: round;
            display: block;
        }

        /* SECTIONS & HEADINGS */
        .section { display: none; }
        .section.active {
            display: block;
            animation: fadeIn 0.14s ease both;
        }

        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }

        .card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 14px;
            flex-wrap: wrap;
            gap: 10px;
        }

        .card-title {
            font-size: 14.5px;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: var(--text-main);
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .grid-2 {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 12px;
            margin-bottom: 14px;
        }

        /* MONO METRICS & PROGRESS */
        .big-metric-box {
            display: flex;
            align-items: baseline;
            gap: 8px;
            margin: 6px 0;
        }

        .big-metric {
            font-size: 40px;
            font-weight: 700;
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            line-height: 1;
            letter-spacing: -0.03em;
            color: var(--text-main);
        }

        .big-metric-sub {
            font-size: 14px;
            font-weight: 500;
            color: var(--text-muted);
        }

        .progress-track {
            height: 7px;
            border-radius: 4px;
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            overflow: hidden;
            margin: 10px 0 14px 0;
            position: relative;
        }

        .progress-fill {
            height: 100%;
            border-radius: 4px;
            background: var(--accent);
            transition: width 0.35s ease;
        }

        .score-breakdown-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 8px;
            margin-top: 12px;
        }

        .score-breakdown-item {
            padding: 12px 10px;
            border-radius: var(--radius-md);
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            text-align: center;
        }

        .score-breakdown-item .label {
            font-size: 12.5px;
            color: var(--text-muted);
            font-weight: 500;
        }

        .score-breakdown-item .val {
            font-size: 19px;
            font-weight: 700;
            margin-top: 5px;
            color: var(--text-main);
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
        }

        /* LEADERBOARD ROWS */
        .lb-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 11px 12px;
            border-radius: var(--radius-md);
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            margin-bottom: 6px;
            font-size: 14px;
        }

        .lb-row:last-child { margin-bottom: 0; }

        .lb-row.me {
            border-color: var(--accent-border);
            background: var(--accent-soft);
        }

        .lb-rank {
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            font-weight: 600;
            font-size: 12px;
            width: 28px;
            color: var(--text-muted);
            flex-shrink: 0;
        }

        .lb-rank.top {
            color: var(--accent-text);
            background: var(--accent-soft);
            border-radius: 6px;
            padding: 2px 6px;
            text-align: center;
            font-weight: 700;
        }

        .lb-empty {
            padding: 12px;
            border-radius: var(--radius-md);
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            color: var(--text-muted);
            font-size: 13px;
        }

        /* HEATMAP */
        .heatmap-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(156px, 1fr));
            gap: 10px;
            margin-top: 12px;
        }

        .heatmap-filter-row {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            margin-top: 10px;
            margin-bottom: 12px;
        }

        .heatmap-filter-btn {
            height: 30px;
            padding: 0 12px;
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
            background: var(--bg-card);
            color: var(--text-sub);
            font-size: 12.5px;
            font-weight: 600;
            font-family: inherit;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            cursor: pointer;
            transition: background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease;
        }

        .heatmap-filter-btn.active {
            background: var(--accent);
            border-color: var(--accent);
            color: #FFFFFF;
        }

        .heatmap-tile {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            padding: 12px 13px;
            cursor: pointer;
            transition: border-color 0.14s ease, background-color 0.14s ease;
            position: relative;
            text-align: left;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 108px;
            overflow: hidden;
        }

        .heatmap-tile:hover {
            border-color: var(--border-strong);
            background: var(--bg-hover);
        }

        .heatmap-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 6px;
        }

        .heatmap-num {
            font-family: 'Unbounded', 'Inter', sans-serif;
            font-size: 15.5px;
            font-weight: 700;
            color: var(--text-main);
        }

        .heatmap-pts {
            font-size: 11.5px;
            font-weight: 600;
            color: var(--text-sub);
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            padding: 2px 8px;
            white-space: nowrap;
        }

        .heatmap-topic {
            font-size: 13px;
            font-weight: 500;
            color: var(--text-main);
            margin-top: 6px;
            line-height: 1.3;
            white-space: normal;
            word-break: break-word;
        }

        .heatmap-stat {
            font-size: 12.5px;
            font-weight: 600;
            margin-top: 10px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-variant-numeric: tabular-nums;
            color: var(--text-sub);
        }

        .heatmap-bar-track {
            width: 100%;
            height: 5px;
            border-radius: 4px;
            background: var(--bg-subtle);
            overflow: hidden;
            margin-top: 6px;
        }

        .heatmap-bar-fill {
            height: 100%;
            border-radius: 4px;
            transition: width 0.25s ease;
        }

        /* TASKS TAB: SEARCH, STRIP & FILTERS */
        .task-search-wrap {
            position: relative;
            margin-bottom: 12px;
        }

        .task-search-icon {
            position: absolute;
            left: 11px;
            top: 50%;
            transform: translateY(-50%);
            color: var(--text-muted);
            pointer-events: none;
            display: flex;
            align-items: center;
        }

        .task-search-input {
            width: 100%;
            height: 38px;
            padding: 8px 36px 8px 34px;
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
            background: var(--bg-subtle);
            color: var(--text-main);
            font-size: 13.5px;
            font-family: inherit;
            transition: border-color 0.14s ease, background-color 0.14s ease;
        }

        .task-search-input:focus {
            outline: none;
            background: var(--bg-card);
            border-color: var(--accent);
        }

        .task-search-clear {
            position: absolute;
            right: 6px;
            top: 50%;
            transform: translateY(-50%);
            background: transparent;
            border: none;
            color: var(--text-muted);
            cursor: pointer;
            padding: 4px 6px;
            display: none;
            align-items: center;
            justify-content: center;
        }

        .task-search-clear:hover { color: var(--text-main); }

        .num-strip {
            display: flex;
            gap: 6px;
            overflow-x: auto;
            padding: 2px 0 8px;
            -webkit-overflow-scrolling: touch;
            scrollbar-width: none;
        }

        .num-strip::-webkit-scrollbar { display: none; }

        .num-btn {
            padding: 7px 12px;
            border-radius: var(--radius-md);
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            color: var(--text-sub);
            font-size: 13.5px;
            font-weight: 500;
            font-family: 'JetBrains Mono', monospace;
            cursor: pointer;
            white-space: nowrap;
            transition: background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease;
            flex-shrink: 0;
        }

        .num-btn:hover {
            background: var(--bg-hover);
            border-color: var(--border-strong);
            color: var(--text-main);
        }

        .num-btn.active {
            background: var(--accent);
            border-color: var(--accent);
            color: var(--accent-contrast);
            font-weight: 600;
        }

        .filter-tags {
            display: flex;
            gap: 6px;
            overflow-x: auto;
            margin: 6px 0 0;
            padding-bottom: 2px;
            scrollbar-width: none;
        }

        .filter-tags::-webkit-scrollbar { display: none; }

        .filter-tag-btn {
            padding: 6px 12px;
            border-radius: var(--radius-md);
            background: transparent;
            border: 1px solid var(--border);
            font-size: 13px;
            color: var(--text-muted);
            cursor: pointer;
            transition: background-color 0.14s ease, color 0.14s ease, border-color 0.14s ease;
            white-space: nowrap;
            font-weight: 500;
        }

        .filter-tag-btn:hover {
            background: var(--bg-subtle);
            color: var(--text-main);
            border-color: var(--border-strong);
        }

        .filter-tag-btn.active {
            background: var(--accent-soft);
            color: var(--accent-text);
            border-color: var(--accent-border);
            font-weight: 600;
        }

        /* TASK CARD CONTENT */
        .task-meta {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
            flex-wrap: wrap;
            gap: 8px;
        }

        .task-text {
            font-size: 15px;
            line-height: 1.65;
            color: var(--text-main);
            margin-bottom: 14px;
        }

        /* SVG & IMAGE FIGURE CONTAINER (BOTH THEMES CRISP) */
        .figure-box {
            margin: 14px 0;
            padding: 14px;
            border-radius: var(--radius-md);
            text-align: center;
            position: relative;
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            overflow-x: auto;
        }

        .figure-box svg {
            width: 100%;
            max-width: 340px;
            height: auto;
            max-height: 260px;
            display: block;
            margin: 0 auto;
            cursor: zoom-in;
        }

        .figure-box img {
            max-width: 100%;
            height: auto;
            max-height: 240px;
            display: inline-block;
            vertical-align: middle;
            cursor: zoom-in;
        }

        .figure-box > div:not(.figure-controls) {
            max-width: 100%;
            margin-left: auto;
            margin-right: auto;
            text-align: center;
        }

        .figure-controls {
            width: 100%;
        }

        .figure-box img {
            border-radius: var(--radius-md);
            background: #FFFFFF;
            padding: 6px;
            border: 1px solid var(--border);
        }

        .figure-box svg.grid-graph-svg {
            width: 100%;
            max-width: 370px;
            max-height: 305px;
            border-radius: var(--radius-md);
        }

        /* Adapt dark-authored FIPI SVG diagrams cleanly for Swiss Light Theme */
        [data-theme="light"] .figure-box svg rect[fill="#0c0f17"],
        [data-theme="light"] #imgZoomBody svg rect[fill="#0c0f17"] {
            fill: #F7F7F5 !important;
        }
        [data-theme="light"] .figure-box svg [stroke="#0c0f17"],
        [data-theme="light"] #imgZoomBody svg [stroke="#0c0f17"] {
            stroke: #F7F7F5 !important;
        }
        [data-theme="light"] .figure-box svg [stroke="#262e3d"],
        [data-theme="light"] #imgZoomBody svg [stroke="#262e3d"] {
            stroke: #D6D6D0 !important;
        }
        [data-theme="light"] .figure-box svg [stroke="rgba(148,163,184,0.34)"],
        [data-theme="light"] .figure-box svg [stroke="rgba(148,163,184,0.35)"],
        [data-theme="light"] .figure-box svg [stroke="rgba(148,163,184,0.3)"],
        [data-theme="light"] #imgZoomBody svg [stroke="rgba(148,163,184,0.34)"] {
            stroke: rgba(20, 20, 19, 0.16) !important;
        }
        [data-theme="light"] .figure-box svg [stroke="rgba(148,163,184,0.20)"],
        [data-theme="light"] .figure-box svg [stroke="rgba(148,163,184,0.45)"],
        [data-theme="light"] .figure-box svg [stroke="rgba(148,163,184,0.5)"],
        [data-theme="light"] #imgZoomBody svg [stroke="rgba(148,163,184,0.20)"] {
            stroke: rgba(20, 20, 19, 0.09) !important;
        }
        [data-theme="light"] .figure-box svg [stroke="#cbd5e1"],
        [data-theme="light"] .figure-box svg [stroke="#94a3b8"],
        [data-theme="light"] #imgZoomBody svg [stroke="#cbd5e1"],
        [data-theme="light"] #imgZoomBody svg [stroke="#94a3b8"] {
            stroke: #575752 !important;
        }
        [data-theme="light"] .figure-box svg [fill="#cbd5e1"],
        [data-theme="light"] .figure-box svg [fill="#94a3b8"],
        [data-theme="light"] #imgZoomBody svg [fill="#cbd5e1"],
        [data-theme="light"] #imgZoomBody svg [fill="#94a3b8"] {
            fill: #575752 !important;
        }
        [data-theme="light"] .figure-box svg [fill="#f8fafc"],
        [data-theme="light"] .figure-box svg [fill="#f1f5f9"],
        [data-theme="light"] #imgZoomBody svg [fill="#f8fafc"],
        [data-theme="light"] #imgZoomBody svg [fill="#f1f5f9"] {
            fill: #141413 !important;
        }
        [data-theme="light"] .figure-box svg [stroke="#f8fafc"],
        [data-theme="light"] .figure-box svg [stroke="#f1f5f9"],
        [data-theme="light"] #imgZoomBody svg [stroke="#f8fafc"],
        [data-theme="light"] #imgZoomBody svg [stroke="#f1f5f9"] {
            stroke: #141413 !important;
        }
        [data-theme="light"] .figure-box svg [stroke="#38bdf8"],
        [data-theme="light"] .figure-box svg [stroke="#60a5fa"],
        [data-theme="light"] #imgZoomBody svg [stroke="#38bdf8"],
        [data-theme="light"] #imgZoomBody svg [stroke="#60a5fa"] {
            stroke: #1D63ED !important;
        }
        [data-theme="light"] .figure-box svg [fill="#38bdf8"],
        [data-theme="light"] .figure-box svg [fill="#60a5fa"],
        [data-theme="light"] .figure-box svg [fill="#7dd3fc"],
        [data-theme="light"] #imgZoomBody svg [fill="#38bdf8"],
        [data-theme="light"] #imgZoomBody svg [fill="#7dd3fc"] {
            fill: #1D63ED !important;
        }
        [data-theme="light"] .figure-box svg [stroke="#818cf8"],
        [data-theme="light"] .figure-box svg [stroke="#c7d2fe"],
        [data-theme="light"] #imgZoomBody svg [stroke="#818cf8"] {
            stroke: #3730A3 !important;
        }
        [data-theme="light"] .figure-box svg [fill="#818cf8"],
        [data-theme="light"] .figure-box svg [fill="#c7d2fe"],
        [data-theme="light"] #imgZoomBody svg [fill="#818cf8"],
        [data-theme="light"] #imgZoomBody svg [fill="#c7d2fe"] {
            fill: #3730A3 !important;
        }
        [data-theme="light"] .figure-box svg [stroke="#fbbf24"],
        [data-theme="light"] .figure-box svg [stroke="#f59e0b"],
        [data-theme="light"] #imgZoomBody svg [stroke="#fbbf24"] {
            stroke: #C97A04 !important;
        }
        [data-theme="light"] .figure-box svg [fill="#fbbf24"],
        [data-theme="light"] .figure-box svg [fill="#fde68a"],
        [data-theme="light"] #imgZoomBody svg [fill="#fbbf24"],
        [data-theme="light"] #imgZoomBody svg [fill="#fde68a"] {
            fill: #C97A04 !important;
        }
        [data-theme="light"] .figure-box svg [stroke="#34d399"],
        [data-theme="light"] #imgZoomBody svg [stroke="#34d399"] {
            stroke: #0D9488 !important;
        }
        [data-theme="light"] .figure-box svg [fill="#34d399"],
        [data-theme="light"] .figure-box svg [fill="#6ee7b7"],
        [data-theme="light"] .figure-box svg [fill="#4ade80"],
        [data-theme="light"] #imgZoomBody svg [fill="#34d399"] {
            fill: #0D9488 !important;
        }
        [data-theme="light"] .figure-box svg [stroke="#f43f5e"],
        [data-theme="light"] #imgZoomBody svg [stroke="#f43f5e"] {
            stroke: #B91C1C !important;
        }
        [data-theme="light"] .figure-box svg [fill="#f43f5e"],
        [data-theme="light"] .figure-box svg [fill="#fda4af"],
        [data-theme="light"] #imgZoomBody svg [fill="#f43f5e"],
        [data-theme="light"] #imgZoomBody svg [fill="#fda4af"] {
            fill: #B91C1C !important;
        }

        .figure-controls {
            display: flex;
            justify-content: center;
            gap: 8px;
            margin-top: 10px;
            flex-wrap: wrap;
        }

        .btn-fig-tool {
            padding: 5px 10px;
            border-radius: var(--radius-md);
            background: var(--bg-card);
            border: 1px solid var(--border);
            font-size: 12px;
            color: var(--text-sub);
            cursor: pointer;
            font-weight: 500;
            transition: background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease;
        }

        .btn-fig-tool:hover, .btn-fig-tool.active {
            background: var(--bg-hover);
            color: var(--text-main);
            border-color: var(--border-strong);
        }

        .btn-transfer-fig {
            background: var(--accent-soft);
            border-color: var(--accent-border);
            color: var(--accent-text);
        }

        .btn-transfer-fig:hover {
            background: var(--accent);
            border-color: var(--accent);
            color: var(--accent-contrast);
        }

        .figure-box.highlighted svg [stroke="#38bdf8"],
        .figure-box.highlighted svg [stroke="#818cf8"],
        .figure-box.highlighted svg [stroke="#fbbf24"],
        .figure-box.highlighted svg [stroke="#f43f5e"],
        .figure-box.highlighted svg [stroke="#34d399"] {
            stroke-width: 3.2px !important;
        }

        /* EXPERT NOTICE */
        .expert-trap-card {
            margin: 12px 0;
            padding: 10px 14px;
            border-radius: var(--radius-md);
            background: var(--warning-bg);
            border: 1px solid var(--warning-border);
            border-left: 3px solid var(--warning);
        }

        .expert-trap-title {
            font-size: 11.5px;
            font-weight: 600;
            color: var(--warning);
            margin-bottom: 3px;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }

        .expert-trap-body {
            font-size: 13px;
            color: var(--text-main);
            line-height: 1.5;
        }

        /* STEP-BY-STEP SOLVER */
        .step-solver-box {
            margin-top: 14px;
            border-radius: var(--radius-md);
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            overflow: hidden;
            display: none;
        }

        .step-solver-box.open { display: block; }

        .step-solver-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px 14px;
            background: var(--bg-card);
            border-bottom: 1px solid var(--border);
            font-weight: 600;
            font-size: 13px;
            color: var(--text-main);
        }

        .step-item {
            padding: 12px 14px;
            border-bottom: 1px solid var(--border);
            display: none;
        }

        .step-item.visible { display: block; }

        .step-title {
            font-size: 12.5px;
            font-weight: 600;
            color: var(--accent-text);
            margin-bottom: 4px;
        }

        .step-body {
            font-size: 13.5px;
            color: var(--text-sub);
            line-height: 1.6;
        }

        .step-actions {
            padding: 10px 14px;
            display: flex;
            justify-content: flex-end;
            background: var(--bg-card);
        }

        /* ANSWER INTERACTION */
        .answer-box {
            margin-top: 14px;
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
        }

        .answer-input-group {
            flex: 1;
            min-width: 210px;
            height: 38px;
            display: flex;
            align-items: stretch;
            border-radius: var(--radius-md);
            background: var(--bg-card);
            border: 1px solid var(--border-strong);
            overflow: hidden;
            transition: border-color 0.14s ease;
        }

        .answer-input-group:focus-within {
            border-color: var(--accent);
        }

        .answer-input-group input[type="text"] {
            flex: 1;
            min-width: 0;
            border: none;
            background: transparent;
            padding: 0 12px;
            color: var(--text-main);
            font-size: 14px;
            font-weight: 500;
            font-family: 'JetBrains Mono', monospace;
            outline: none;
        }

        .btn-minus-chip {
            width: 38px;
            flex-shrink: 0;
            border: none;
            border-right: 1px solid var(--border);
            background: var(--bg-subtle);
            color: var(--text-sub);
            font-size: 18px;
            font-weight: 600;
            font-family: 'JetBrains Mono', monospace;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            user-select: none;
        }

        .btn-minus-chip:hover {
            background: var(--bg-hover);
            color: var(--text-main);
        }

        .btn-kbd-toggle {
            width: 38px;
            flex-shrink: 0;
            border: none;
            border-left: 1px solid var(--border);
            background: var(--bg-subtle);
            color: var(--text-muted);
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .btn-kbd-toggle:hover, .btn-kbd-toggle.active {
            background: var(--accent-soft);
            color: var(--accent-text);
        }

        /* PART 2 WORKSPACE */
        .part2-workspace-box {
            margin-top: 14px;
            padding-top: 14px;
            border-top: 1px solid var(--border);
        }

        .part2-ans-input {
            width: 100%;
            background: var(--bg-card);
            border: 1px solid var(--border-strong);
            border-radius: var(--radius-md);
            color: var(--text-main);
            font-family: 'JetBrains Mono', monospace;
            font-size: 13px;
            padding: 10px 12px;
            resize: vertical;
            min-height: 54px;
            outline: none;
        }

        .part2-ans-input:focus { border-color: var(--accent); }

        .part2-math-chips {
            display: flex;
            gap: 6px;
            flex-wrap: wrap;
            margin-top: 8px;
        }

        .math-chip-btn {
            padding: 6px 12px;
            border-radius: var(--radius-sm);
            border: 1px solid var(--border);
            background: var(--bg-subtle);
            color: var(--text-sub);
            font-family: 'JetBrains Mono', monospace;
            font-size: 14px;
            font-weight: 500;
            cursor: pointer;
        }

        .math-chip-btn:hover {
            background: var(--bg-hover);
            border-color: var(--border-strong);
            color: var(--text-main);
        }

        .part2-verify-result {
            display: none;
            margin-top: 10px;
            padding: 12px 14px;
            border-radius: var(--radius-md);
            font-size: 13px;
            background: var(--bg-subtle);
            border: 1px solid var(--border);
        }

        .expert-criteria-box {
            margin-top: 14px;
            padding-top: 12px;
            border-top: 1px solid var(--border);
        }

        .criteria-item {
            display: flex;
            align-items: flex-start;
            gap: 10px;
            padding: 7px 10px;
            border-radius: var(--radius-md);
            background: transparent;
            border: 1px solid transparent;
            margin-bottom: 4px;
            cursor: pointer;
        }

        .criteria-item:hover {
            background: var(--bg-subtle);
            border-color: var(--border);
        }

        .criteria-item input[type="radio"] {
            margin-top: 3px;
            accent-color: var(--accent);
            width: 15px;
            height: 15px;
            flex-shrink: 0;
        }

        .criteria-text {
            font-size: 12.5px;
            line-height: 1.45;
            color: var(--text-sub);
        }

        .task-actions-group {
            display: flex;
            gap: 6px;
            flex-wrap: wrap;
            margin-top: 12px;
        }

        .collapsible-box {
            margin-top: 12px;
            padding: 14px 16px;
            border-radius: var(--radius-md);
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            display: none;
            font-size: 13.5px;
            line-height: 1.65;
            color: var(--text-sub);
        }

        .collapsible-box.open { display: block; }

        /* SPRINT & VARIANT MODES */
        .sprint-modes-wrapper {
            padding: 12px;
            border-radius: var(--radius-md);
            margin-bottom: 14px;
            background: var(--bg-subtle);
            border: 1px solid var(--border);
        }

        .sprint-modes-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 8px;
            width: 100%;
        }

        .sprint-mode-card {
            display: flex;
            align-items: flex-start;
            gap: 10px;
            padding: 12px 14px;
            border-radius: var(--radius-md);
            background: var(--bg-card);
            border: 1px solid var(--border);
            cursor: pointer;
            transition: border-color 0.14s ease, background-color 0.14s ease;
        }

        .sprint-mode-card:hover { border-color: var(--border-strong); }

        .sprint-mode-card:has(input:checked),
        .sprint-mode-card.selected {
            border-color: var(--accent);
            background: var(--accent-soft);
        }

        .sprint-mode-card input[type="radio"] {
            margin-top: 3px;
            accent-color: var(--accent);
            width: 15px;
            height: 15px;
            flex-shrink: 0;
        }

        .sprint-mode-body { flex: 1; min-width: 0; }

        .sprint-mode-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            margin-bottom: 3px;
            flex-wrap: wrap;
        }

        .sprint-mode-time {
            font-size: 16px;
            font-weight: 700;
            color: var(--text-main);
        }

        .sprint-mode-sub {
            font-size: 13px;
            color: var(--text-muted);
            font-family: 'JetBrains Mono', monospace;
        }

        .sprint-mode-badge-rec {
            font-size: 11px;
            font-weight: 500;
            padding: 2px 7px;
            border-radius: var(--radius-sm);
            background: var(--success-bg);
            border: 1px solid var(--success-border);
            color: var(--success);
        }

        .sprint-mode-badge-hard {
            font-size: 11px;
            font-weight: 500;
            padding: 2px 7px;
            border-radius: var(--radius-sm);
            background: var(--danger-bg);
            border: 1px solid var(--danger-border);
            color: var(--danger);
        }

        .sprint-stepper {
            display: flex;
            gap: 6px;
            overflow-x: auto;
            padding: 4px 0 8px;
            margin-bottom: 12px;
            -webkit-overflow-scrolling: touch;
            scrollbar-width: none;
        }

        .sprint-stepper::-webkit-scrollbar { display: none; }

        .sprint-step-btn {
            width: 38px;
            height: 38px;
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
            background: var(--bg-subtle);
            color: var(--text-muted);
            font-weight: 600;
            font-size: 13.5px;
            font-family: 'JetBrains Mono', monospace;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            flex-shrink: 0;
            position: relative;
        }

        .sprint-step-btn.current {
            background: var(--accent);
            color: var(--accent-contrast);
            border-color: var(--accent);
        }

        .sprint-step-btn.correct {
            background: var(--success-bg);
            border-color: var(--success-border);
            color: var(--success);
        }

        .sprint-step-btn.incorrect {
            background: var(--danger-bg);
            border-color: var(--danger-border);
            color: var(--danger);
        }

        .sprint-step-btn.answered {
            background: var(--success-bg);
            border-color: var(--success-border);
            color: var(--success);
        }

        .sprint-step-btn.answered::after {
            content: '';
            position: absolute;
            top: 3px;
            right: 3px;
            width: 4px;
            height: 4px;
            background: var(--success);
            border-radius: 50%;
        }

        .sprint-timer-card {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 14px 16px;
            border-radius: var(--radius-lg);
            margin-bottom: 14px;
            flex-wrap: wrap;
            gap: 12px;
        }

        .sprint-clock {
            font-size: 28px;
            font-weight: 700;
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            color: var(--text-main);
        }

        .sprint-clock.urgent { color: var(--danger); }

        .sprint-pace-badge {
            font-size: 11.5px;
            padding: 3px 8px;
            border-radius: var(--radius-sm);
            background: var(--warning-bg);
            border: 1px solid var(--warning-border);
            color: var(--warning);
            font-weight: 500;
            display: inline-flex;
            align-items: center;
            gap: 5px;
            margin-top: 4px;
        }

        .variant-timer-badge {
            font-size: 16px;
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            font-weight: 600;
            color: var(--text-main);
            background: var(--bg-subtle);
            padding: 6px 10px;
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
        }

        .variant-presets-grid {
            display: flex;
            gap: 8px;
            overflow-x: auto;
            padding: 2px 0 10px;
            margin-bottom: 12px;
            -webkit-overflow-scrolling: touch;
            scrollbar-width: none;
        }

        .variant-presets-grid::-webkit-scrollbar { display: none; }

        .variant-preset-chip {
            flex-shrink: 0;
            padding: 10px 14px;
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
            background: var(--bg-subtle);
            color: var(--text-sub);
            font-size: 13.5px;
            font-weight: 600;
            cursor: pointer;
            display: flex;
            flex-direction: column;
            align-items: flex-start;
            gap: 3px;
            min-width: 150px;
            text-align: left;
        }

        .variant-preset-chip:hover {
            border-color: var(--border-strong);
            background: var(--bg-hover);
        }

        .variant-preset-chip.active {
            background: var(--accent-soft);
            border-color: var(--accent);
            color: var(--accent-text);
        }

        .variant-preset-sub {
            font-size: 12px;
            font-weight: 400;
            color: var(--text-muted);
        }

        .variant-nav-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 14px;
            padding: 12px 14px;
            background: var(--bg-subtle);
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
            flex-wrap: wrap;
            gap: 8px;
        }

        /* CONVERTER SEGMENTED SWITCHES */
        .conv-row-card {
            padding: 10px 12px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
        }

        .conv-seg-group {
            display: inline-flex;
            align-items: center;
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: var(--radius-sm);
            padding: 2px;
            gap: 2px;
            flex-shrink: 0;
        }

        .conv-seg-btn {
            min-width: 28px;
            height: 28px;
            padding: 0 7px;
            border: none;
            border-radius: 3px;
            background: transparent;
            color: var(--text-muted);
            font-family: 'JetBrains Mono', monospace;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            transition: background-color 0.12s ease, color 0.12s ease;
        }

        .conv-seg-btn:hover {
            background: var(--bg-hover);
            color: var(--text-main);
        }

        .conv-seg-btn.active {
            background: var(--accent);
            color: var(--accent-contrast);
        }

        /* TABLES */
        .analytics-table, .variant-summary-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 14px;
            font-size: 12.5px;
        }

        .analytics-table th, .variant-summary-table th {
            background: var(--bg-subtle);
            color: var(--text-muted);
            font-weight: 600;
            padding: 8px 10px;
            text-align: left;
            border-top: 1px solid var(--border);
            border-bottom: 1px solid var(--border);
        }

        .analytics-table td, .variant-summary-table td {
            padding: 8px 10px;
            border-bottom: 1px solid var(--border);
            color: var(--text-main);
            vertical-align: middle;
        }

        /* FLOATING QUICK-TOOLS CAPSULE (FLAT 1PX) */
        .floating-tools-dock {
            position: fixed;
            bottom: calc(74px + var(--safe-bottom));
            right: 16px;
            display: flex;
            flex-direction: column;
            padding: 4px;
            gap: 4px;
            background: var(--bg-card);
            border: 1px solid var(--border-strong);
            border-radius: var(--radius-lg);
            z-index: 15000;
        }

        .floating-dock-divider {
            height: 1px;
            background: var(--border);
            margin: 0 4px;
        }

        .calc-fab, .scratchpad-fab, .scroll-fab {
            width: 38px;
            height: 38px;
            border-radius: var(--radius-sm);
            background: transparent;
            color: var(--text-sub);
            border: none;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
        }

        .calc-fab:hover, .scratchpad-fab:hover, .scroll-fab:hover {
            background: var(--bg-subtle);
            color: var(--text-main);
        }

        .scratchpad-fab, .scroll-fab { color: var(--accent-text); }

        .scroll-fab.is-return {
            background: var(--accent);
            color: var(--accent-contrast);
        }

        .scroll-fab.is-return:hover {
            background: var(--accent-hover);
            color: var(--accent-contrast);
        }

        .calc-fab svg, .scratchpad-fab svg, .scroll-fab svg {
            width: 17px;
            height: 17px;
            fill: none;
            stroke: currentColor;
            stroke-width: 1.65;
            stroke-linecap: round;
            stroke-linejoin: round;
        }

        /* SCRATCHPAD PANEL (LIGHT & DARK SAFE) */
        .scratchpad-panel {
            position: fixed;
            bottom: calc(74px + var(--safe-bottom));
            right: 16px;
            width: 480px;
            max-width: calc(100vw - 32px);
            height: 540px;
            max-height: calc(100vh - 110px);
            border-radius: var(--radius-lg);
            z-index: 15001;
            display: none;
            flex-direction: column;
            overflow: hidden;
            background: var(--bg-card);
            border: 1px solid var(--border-strong);
        }

        .scratchpad-panel.open { display: flex; }

        .scratchpad-panel.fullscreen {
            position: fixed !important;
            top: 12px !important;
            bottom: 12px !important;
            left: 12px !important;
            right: 12px !important;
            width: auto !important;
            height: auto !important;
            max-width: none !important;
            max-height: none !important;
            border-radius: var(--radius-lg) !important;
            z-index: 16000 !important;
        }

        .scratchpad-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px 14px;
            border-bottom: 1px solid var(--border);
            background: var(--bg-card);
            color: var(--text-main);
            flex-shrink: 0;
        }

        .scratchpad-tools {
            display: flex;
            flex-wrap: wrap;
            gap: 5px;
            align-items: center;
            padding: 8px 12px;
            border-bottom: 1px solid var(--border);
            background: var(--bg-subtle);
            flex-shrink: 0;
        }

        .scratchpad-divider {
            width: 1px;
            height: 16px;
            background: var(--border-strong);
            margin: 0 2px;
        }

        .tool-color-btn {
            width: 18px;
            height: 18px;
            border-radius: 50%;
            border: 1.5px solid var(--border-strong);
            cursor: pointer;
            flex-shrink: 0;
        }

        .tool-color-btn.active {
            outline: 2px solid var(--accent);
            outline-offset: 1px;
        }

        .scratchpad-canvas-wrap {
            flex: 1;
            position: relative;
            background: var(--bg-subtle);
            overflow: hidden;
            touch-action: none;
            overscroll-behavior: none;
            user-select: none;
            -webkit-user-select: none;
        }

        #scratchCanvas {
            position: absolute;
            left: 0;
            top: 0;
            width: 2400px;
            height: 2400px;
            cursor: crosshair;
            touch-action: none;
            background-color: var(--canvas-bg);
            background-image: linear-gradient(var(--canvas-grid) 1px, transparent 1px),
                              linear-gradient(90deg, var(--canvas-grid) 1px, transparent 1px);
            background-size: 24px 24px;
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            transform-origin: 0 0;
            will-change: transform;
        }

        /* OVERLAYS & MODALS (NO BLUR, NO SHADOW) */
        .modal-overlay,
        #calcOverlay,
        .img-zoom-overlay {
            position: fixed;
            inset: 0;
            background: var(--overlay-bg);
            backdrop-filter: none;
            -webkit-backdrop-filter: none;
            display: none;
            align-items: center;
            justify-content: center;
            z-index: 20000;
            padding: 14px;
        }

        #calcOverlay { z-index: 25000; padding-bottom: calc(90px + var(--safe-bottom)); }
        .img-zoom-overlay { z-index: 22000; }

        .modal-overlay.open,
        #calcOverlay.open,
        .img-zoom-overlay.open {
            display: flex;
        }

        .calc-modal {
            width: 300px;
            max-width: calc(100vw - 32px);
            max-height: calc(100vh - 140px);
            border-radius: var(--radius-lg);
            display: flex;
            flex-direction: column;
            padding: 16px;
            background: var(--bg-card);
            border: 1px solid var(--border-strong);
            overflow-y: auto;
        }

        .calc-display {
            width: 100%;
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            padding: 10px 12px;
            font-size: 22px;
            font-family: 'JetBrains Mono', monospace;
            font-variant-numeric: tabular-nums;
            text-align: right;
            color: var(--text-main);
            margin-bottom: 10px;
            overflow-x: auto;
        }

        .calc-keys {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 6px;
        }

        .calc-btn {
            padding: 13px 6px;
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
            background: var(--bg-subtle);
            color: var(--text-main);
            font-size: 17px;
            font-weight: 600;
            font-family: 'JetBrains Mono', monospace;
            cursor: pointer;
        }

        .calc-btn:hover { background: var(--bg-hover); }

        .calc-btn.op {
            background: var(--bg-card);
            color: var(--accent-text);
            border-color: var(--border-strong);
        }

        .calc-btn.clear {
            background: var(--danger-bg);
            color: var(--danger);
            border-color: var(--danger-border);
        }

        .calc-btn.eq {
            background: var(--accent);
            color: var(--accent-contrast);
            border-color: var(--accent);
            font-weight: 600;
            grid-column: span 2;
        }

        .modal-glass,
        .img-zoom-content {
            background: var(--bg-card);
            border: 1px solid var(--border-strong);
            border-radius: var(--radius-lg);
            color: var(--text-main);
        }

        .img-zoom-content {
            padding: 16px;
            max-width: 96vw;
            max-height: 88vh;
            overflow: auto;
            text-align: center;
        }

        .img-zoom-content svg {
            width: min(86vw, 640px);
            height: auto;
            max-height: 75vh;
        }

        .img-zoom-content img {
            max-width: 88vw;
            max-height: 75vh;
            border-radius: var(--radius-md);
            background: #FFFFFF;
            padding: 8px;
            border: 1px solid var(--border);
        }

        .modal-glass {
            width: 96%;
            max-width: 780px;
            max-height: 86vh;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }

        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 14px 18px;
            border-bottom: 1px solid var(--border);
            background: var(--bg-card);
            flex-shrink: 0;
        }

        .formula-tabs {
            display: flex;
            gap: 6px;
            padding: 10px 16px;
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
            border-bottom: 1px solid var(--border);
            background: var(--bg-subtle);
            flex-shrink: 0;
        }

        .formula-tab-btn {
            padding: 6px 12px;
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
            background: var(--bg-card);
            color: var(--text-muted);
            font-size: 12px;
            font-weight: 500;
            cursor: pointer;
            white-space: nowrap;
        }

        .formula-tab-btn:hover { color: var(--text-main); }

        .formula-tab-btn.active {
            background: var(--accent);
            color: var(--accent-contrast);
            font-weight: 600;
            border-color: var(--accent);
        }

        .formula-content {
            padding: 16px 18px;
            overflow-y: auto;
            flex: 1;
            font-size: 13.5px;
            line-height: 1.6;
            max-height: calc(86vh - 115px);
            background: var(--bg-card);
        }

        .formula-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 10px;
            margin-bottom: 10px;
        }

        .formula-card {
            padding: 12px 14px;
            border-radius: var(--radius-md);
            background: var(--bg-subtle);
            border: 1px solid var(--border);
        }

        .formula-card h4 {
            color: var(--text-main);
            margin-bottom: 10px;
            font-size: 14px;
            font-weight: 700;
        }

        .formula-code {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-left: 3px solid var(--accent);
            padding: 9px 12px;
            border-radius: var(--radius-md);
            color: var(--text-main);
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 8px;
            margin: 6px 0;
            font-size: 14.5px;
            font-weight: 600;
            line-height: 1.5;
            white-space: normal;
            overflow-wrap: anywhere;
        }

        .formula-math {
            display: inline-flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 4px;
        }

        .formula-note {
            font-size: 12px;
            font-weight: 500;
            color: var(--text-sub);
        }

        .mfrac {
            display: inline-flex;
            flex-direction: column;
            align-items: center;
            vertical-align: middle;
            line-height: 1.15;
            margin: 0 3px;
            font-size: 0.88em;
        }

        .mfrac-num {
            padding: 0 5px 2px;
            border-bottom: 1.5px solid currentColor;
            text-align: center;
        }

        .mfrac-den {
            padding: 2px 5px 0;
            text-align: center;
        }

        .mvec {
            display: inline-block;
            position: relative;
            padding-top: 4px;
        }

        .mvec::before {
            content: '→';
            position: absolute;
            top: -5px;
            left: 50%;
            transform: translateX(-50%);
            font-size: 9px;
            line-height: 1;
            font-weight: 700;
        }

        .formula-table {
            width: 100%;
            border-collapse: collapse;
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            overflow: hidden;
            font-size: 13.5px;
        }

        .formula-table th,
        .formula-table td {
            padding: 8px 6px;
            text-align: center;
            border-bottom: 1px solid var(--border);
            border-right: 1px solid var(--border);
        }

        .formula-table th {
            background: var(--bg-subtle);
            color: var(--text-sub);
            font-weight: 600;
            font-size: 12.5px;
        }

        .formula-table td {
            font-weight: 600;
            color: var(--text-main);
        }

        .formula-table tr:last-child td { border-bottom: none; }
        .formula-table th:last-child,
        .formula-table td:last-child { border-right: none; }

        /* AI TUTOR MODAL */
        .ai-hero-head {
            display: flex;
            align-items: flex-start;
            gap: 12px;
            padding: 14px 16px 10px;
            border-bottom: 1px solid var(--border);
            background: var(--bg-card);
        }
        .ai-mascot-img {
            width: 56px;
            height: 76px;
            object-fit: contain;
            background: transparent;
            flex-shrink: 0;
        }
        .ai-greet-bubble {
            display: inline-block;
            font-size: 11.5px;
            font-weight: 500;
            color: var(--text-sub);
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 3px 10px;
            margin-bottom: 5px;
        }
        .ai-quota-pill {
            display: inline-flex;
            align-items: center;
            gap: 4px;
            font-size: 11.5px;
            font-weight: 700;
            padding: 3px 10px;
            border-radius: var(--radius-md);
            background: #FEF3C7;
            color: #92400E;
            border: 1px solid #FDE68A;
            margin-top: 4px;
        }
        [data-theme="dark"] .ai-quota-pill {
            background: rgba(245, 158, 11, 0.16);
            color: #FCD34D;
            border-color: rgba(245, 158, 11, 0.35);
        }
        .ai-task-card {
            display: flex;
            gap: 10px;
            align-items: center;
            justify-content: space-between;
            background-color: var(--bg-subtle);
            background-image: linear-gradient(var(--canvas-grid) 1px, transparent 1px),
                              linear-gradient(90deg, var(--canvas-grid) 1px, transparent 1px);
            background-size: 16px 16px;
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
            padding: 10px 12px;
            margin-bottom: 11px;
        }
        .ai-task-badge {
            display: inline-block;
            font-size: 11px;
            font-weight: 700;
            color: var(--accent-text);
            background: var(--accent-soft);
            border: 1px solid var(--accent-border);
            border-radius: var(--radius-md);
            padding: 2px 8px;
            margin-bottom: 5px;
        }
        .ai-task-fig-mini {
            width: 82px;
            flex-shrink: 0;
            display: none;
            flex-direction: column;
            align-items: center;
            gap: 3px;
        }
        .ai-task-fig-mini svg,
        .ai-task-fig-mini img {
            width: 82px;
            height: 48px;
            border-radius: 6px;
            border: 1px solid var(--border);
            background: var(--bg-card);
            object-fit: contain;
            display: block;
        }
        .ai-preset-row {
            display: grid;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
            gap: 6px;
            margin-bottom: 10px;
        }
        .ai-preset-row .btn {
            width: 100%;
            min-width: 0;
            font-family: 'Inter', sans-serif !important;
            font-weight: 600 !important;
            font-size: 11.5px !important;
            padding: 7px 6px !important;
            justify-content: center;
            text-align: center;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .ai-btn-warn {
            background: #FEF3C7 !important;
            border-color: #FDE68A !important;
            color: #92400E !important;
        }
        [data-theme="dark"] .ai-btn-warn {
            background: rgba(245, 158, 11, 0.16) !important;
            border-color: rgba(245, 158, 11, 0.35) !important;
            color: #FCD34D !important;
        }
        .ai-btn-hint {
            background: var(--accent-soft) !important;
            border-color: var(--accent-border) !important;
            color: var(--accent-text) !important;
        }
        .ai-chat-row {
            display: flex;
            align-items: flex-start;
            gap: 8px;
        }
        .ai-chat-avatar {
            width: 28px;
            height: 38px;
            object-fit: contain;
            background: transparent;
            flex-shrink: 0;
            margin-top: 2px;
        }
        .ai-response-box {
            flex: 1;
            min-width: 0;
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            border-radius: 4px 12px 12px 12px;
            padding: 11px 13px;
            font-size: 13.5px;
            line-height: 1.55;
            color: var(--text-main);
            min-height: 88px;
            max-height: 36vh;
            overflow-y: auto;
            white-space: pre-wrap;
            overflow-wrap: anywhere;
        }
        .ai-ask-row {
            display: flex;
            gap: 8px;
            margin-top: 11px;
            padding: 5px;
            background: var(--bg-subtle);
            border: 1px solid var(--border);
            border-radius: var(--radius-md);
        }
        .ai-ask-row input {
            flex: 1;
            min-width: 0;
            height: 36px;
            padding: 0 10px;
            border: none;
            background: transparent;
            color: var(--text-main);
            font-size: 13px;
            font-family: inherit;
            outline: none;
        }

        /* TOAST NOTIFICATION */
        .toast-glass {
            position: fixed;
            bottom: calc(68px + var(--safe-bottom));
            left: 50%;
            transform: translateX(-50%) translateY(12px);
            opacity: 0;
            background: var(--toast-bg);
            color: var(--toast-text);
            border: 1px solid var(--border-strong);
            padding: 8px 14px;
            border-radius: var(--radius-md);
            font-weight: 500;
            font-size: 12.5px;
            z-index: 99999;
            pointer-events: none;
            transition: transform 0.16s ease, opacity 0.16s ease;
            display: flex;
            align-items: center;
            gap: 8px;
            max-width: calc(100vw - 32px);
            text-align: center;
        }

        .toast-glass.show {
            opacity: 1;
            transform: translateX(-50%) translateY(0);
        }

        #confettiCanvas {
            position: fixed;
            inset: 0;
            pointer-events: none;
            z-index: 999999;
        }

        @media (prefers-reduced-motion: reduce) {
            * { transition-duration: 0.05s !important; animation: none !important; }
        }

        /* RESPONSIVE */
        @media (max-width: 680px) {
            body { padding-bottom: calc(118px + var(--safe-bottom)); }
            .container { padding: 10px 12px 16px; }
            header.glass {
                padding: 9px 10px;
                margin-bottom: 14px;
                gap: 6px;
            }
            .brand { gap: 7px; }
            .brand-logo { width: 38px; height: 38px; }
            .brand-title h1 { font-size: 12px; letter-spacing: -0.03em; }
            .brand-title p { font-size: 10.5px; }
            .brand-sub-full { display: none; }
            .brand-sub-short { display: inline; }
            .header-actions { gap: 5px; }
            .header-btn-label { display: none; }
            .header-actions #btnOpenCalc { display: none; }
            .header-actions #btnOpenFormulaModal,
            .header-actions .icon-btn {
                width: 32px;
                height: 32px;
                padding: 0;
            }
            #headerStreakPill {
                height: 32px;
                padding: 0 7px;
                font-size: 12px;
                gap: 4px;
            }

            body {
                padding-bottom: calc(122px + var(--safe-bottom));
            }

            .nav-dock {
                bottom: calc(16px + var(--safe-bottom));
                left: 10px;
                right: 10px;
                transform: none;
                width: calc(100vw - 20px);
                max-width: none;
                display: grid;
                grid-template-columns: repeat(6, minmax(0, 1fr));
                gap: 2px;
                padding: 6px;
                overflow: hidden;
            }
            .nav-tab-btn {
                flex-direction: column;
                padding: 8px 2px;
                min-height: 54px;
                min-width: 0;
                font-size: 10.5px;
                line-height: 1.15;
                gap: 4px;
                overflow: hidden;
            }
            .nav-label-full { display: none; }
            .nav-label-short {
                display: block;
                max-width: 100%;
                overflow: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
            }
            .nav-tab-btn .badge-count {
                position: absolute;
                top: 3px;
                right: 4px;
                padding: 1px 4px;
                font-size: 9px;
                line-height: 1.2;
            }
            .nav-icon svg { width: 19px; height: 19px; }

            .card, .task-card { padding: 16px; margin-bottom: 12px; }
            .card-title { font-size: 14px; }
            .task-text { font-size: 15px; line-height: 1.6; }
            .profile-metric-label { font-size: 12.5px; }
            .profile-metric-val { font-size: 19px; }
            .lb-row { font-size: 13.5px; padding: 9px 11px; }

            .heatmap-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
            .score-breakdown-grid, .grid-2, .sprint-modes-grid { grid-template-columns: 1fr; }
            .big-metric { font-size: 36px; }
            .sprint-clock { font-size: 26px; }

            .floating-tools-dock {
                bottom: calc(96px + var(--safe-bottom));
                right: 10px;
                padding: 4px;
                gap: 4px;
            }
            .calc-fab, .scratchpad-fab, .scroll-fab {
                width: 38px;
                height: 38px;
            }

            .scratchpad-panel {
                top: calc(8px + var(--tg-safe-top));
                bottom: calc(96px + var(--safe-bottom));
                left: 8px;
                right: 8px;
                width: auto !important;
                height: auto !important;
                max-width: none !important;
                max-height: none !important;
            }
        }
    </style>
</head>
<body>
    <canvas id="confettiCanvas"></canvas>
    <div id="toastNotification" class="toast-glass"></div>
    <div id="imgZoomModal" class="img-zoom-overlay" onclick="if(event.target===this) closeImageZoom()">
        <div class="img-zoom-content">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; gap:12px;">
                <span style="font-size:13px; font-weight:600; color:var(--text-sub);">Увеличенный просмотр</span>
                <button type="button" class="icon-btn" onclick="closeImageZoom()" aria-label="Закрыть" style="width:28px; height:28px;">
                    <svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
            </div>
            <div id="imgZoomBody"></div>
        </div>
    </div>
    <div id="proModal" class="img-zoom-overlay" onclick="if(event.target===this) closeProModal()">
        <div class="img-zoom-content" style="max-width:420px; width:92vw; text-align:left; padding:22px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
                <span class="tag tag-part2">TERMIT ЕГЭ PRO</span>
                <button type="button" class="icon-btn" onclick="closeProModal()" aria-label="Закрыть" style="width:28px; height:28px;">
                    <svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
            </div>
            <h3 style="font-size:17px; font-weight:600; color:var(--text-main); margin-bottom:8px;">Полный доступ к подготовке</h3>
            <p id="proModalReason" style="font-size:13.5px; color:var(--text-sub); line-height:1.55; margin-bottom:14px;">
                На базовом уровне открыты 10 задач 1-й части (обновляются каждые 24 часа), 3 задачи 2-й части и 1 Спринт раз в 2 дня.
            </p>
            <div class="glass-inner" style="padding:12px 14px; margin-bottom:16px; font-size:13px; line-height:1.65; color:var(--text-sub);">
                <div>— Все <strong>1022 задания ФИПИ</strong> (№1–19) без дневных лимитов</div>
                <div>— <strong>Подсказки, решения и пошаговый разбор</strong> каждой задачи</div>
                <div>— <strong>Безлимитный Спринт 1–12</strong> и все варианты КИМ</div>
                <div>— <strong>Неограниченный доступ к ИИ-функциям</strong> (ИИ-репетитор и проверка 2-й части по критериям ЕГЭ)</div>
            </div>
            <div style="display:flex; flex-direction:column; gap:8px;">
                <button type="button" class="btn btn-primary btn-full" onclick="openBotForPro()">
                    Активировать PRO в боте
                </button>
                <button type="button" class="btn btn-telegram btn-full" onclick="shareReferralInvite()">
                    Пригласить 3 друзей (+5 дней PRO)
                </button>
            </div>
        </div>
    </div>

    <div class="container">
        <!-- HEADER -->
        <header class="glass">
            <div class="brand" onclick="switchTab('dashboard')">
                <div class="brand-logo" title="TERMIT ЕГЭ">
                    <img src="data:image/jpeg;base64,__AVATAR_B64__" alt="TERMIT ЕГЭ" onerror="this.src='./avatar.jpg?v=4';" />
                    <span style="display:none; font-weight:900; font-size:22px; color:#38bdf8;">T</span>
                </div>
                <div class="brand-title">
                    <h1>TERMIT ЕГЭ</h1>
                    <p><span class="brand-sub-full">Профильная математика</span><span class="brand-sub-short">Проф. математика</span></p>
                </div>
            </div>
            <div class="header-actions">
                <button type="button" class="btn" id="btnOpenFormulaModal" title="Формулы ФИПИ">
                    <svg class="ui-icon" viewBox="0 0 24 24"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
                    <span class="header-btn-label">Формулы</span>
                </button>
                <button type="button" class="btn" id="btnOpenCalc" title="Калькулятор">
                    <svg class="ui-icon" viewBox="0 0 24 24"><rect x="4" y="2" width="16" height="20" rx="2"/><line x1="8" y1="6" x2="16" y2="6"/><line x1="8" y1="10" x2="8" y2="10.01"/><line x1="12" y1="10" x2="12" y2="10.01"/><line x1="16" y1="10" x2="16" y2="10.01"/><line x1="8" y1="14" x2="8" y2="14.01"/><line x1="12" y1="14" x2="12" y2="14.01"/><line x1="16" y1="14" x2="16" y2="14.01"/><line x1="8" y1="18" x2="12" y2="18"/><line x1="16" y1="18" x2="16" y2="18.01"/></svg>
                    <span class="header-btn-label">Калькулятор</span>
                </button>
                <button type="button" class="icon-btn" id="btnToggleTheme" onclick="toggleAppTheme()" title="Сменить тему (Светлая / Тёмная)" aria-label="Сменить тему">
                    <span id="themeIcon" style="display:inline-flex; align-items:center; justify-content:center;">
                        <svg class="ui-icon" viewBox="0 0 24 24"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
                    </span>
                </button>
                <div class="pill-badge" id="headerStreakPill" title="Серия дней">
                    <svg class="ui-icon" viewBox="0 0 24 24"><path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/></svg>
                    <strong id="headerStreakVal" style="color: var(--warning);">0 дн.</strong>
                </div>
            </div>
        </header>

        <!-- FLOATING NAVIGATION DOCK -->
        <nav class="nav-dock" id="mainNav" aria-label="Навигация">
            <svg class="nav-dock-wave nav-dock-wave-left" viewBox="0 0 82 46" fill="none" aria-hidden="true">
                <path d="M0 10 C22 14, 34 28, 56 46 L0 46 Z" fill="rgba(29,99,237,0.14)"/>
                <path d="M0 18 C18 22, 28 32, 42 46 L0 46 Z" fill="#FBBF24" opacity="0.85"/>
                <path d="M0 24 C14 28, 22 36, 32 46 L0 46 Z" fill="#0D9488" opacity="0.9"/>
                <path d="M0 31 C10 34, 16 40, 22 46 L0 46 Z" fill="#1D63ED"/>
                <path d="M12 36 L14 40 L18 42 L14 44 L12 48 L10 44 L6 42 L10 40 Z" fill="#FFFFFF"/>
            </svg>
            <svg class="nav-dock-wave nav-dock-wave-right" viewBox="0 0 82 46" fill="none" aria-hidden="true">
                <path d="M82 10 C60 14, 48 28, 26 46 L82 46 Z" fill="rgba(29,99,237,0.14)"/>
                <path d="M82 18 C64 22, 54 32, 40 46 L82 46 Z" fill="#FBBF24" opacity="0.85"/>
                <path d="M82 24 C68 28, 60 36, 50 46 L82 46 Z" fill="#0D9488" opacity="0.9"/>
                <path d="M82 31 C72 34, 66 40, 60 46 L82 46 Z" fill="#1D63ED"/>
                <path d="M68 18 L70 22 L74 24 L70 26 L68 30 L66 26 L62 24 L66 22 Z" fill="#FBBF24"/>
            </svg>
            <div class="nav-pill-slider" id="navPill">
                <svg class="nav-pill-sparkle" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                    <path d="M8 1 L9.8 6.2 L15 8 L9.8 9.8 L8 15 L6.2 9.8 L1 8 L6.2 6.2 Z" fill="#FBBF24"/>
                </svg>
            </div>
            <button type="button" class="nav-tab-btn active" data-tab="dashboard" onclick="switchTab('dashboard')">
                <span class="nav-icon">
                    <svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="9" rx="2"/><rect x="14" y="3" width="7" height="5" rx="2"/><rect x="14" y="12" width="7" height="9" rx="2"/><rect x="3" y="16" width="7" height="5" rx="2"/></svg>
                </span>
                <span class="nav-label-full">Главная</span>
                <span class="nav-label-short">Главная</span>
            </button>
            <button type="button" class="nav-tab-btn" data-tab="tasks" onclick="switchTab('tasks')">
                <span class="nav-icon">
                    <svg viewBox="0 0 24 24"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>
                </span>
                <span class="nav-label-full">Тренажёр №1–19</span>
                <span class="nav-label-short">Задачи</span>
            </button>
            <button type="button" class="nav-tab-btn" data-tab="sprint" onclick="switchTab('sprint')">
                <span class="nav-icon">
                    <svg viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                </span>
                <span class="nav-label-full">Спринт 1–12</span>
                <span class="nav-label-short">Спринт</span>
            </button>
            <button type="button" class="nav-tab-btn" data-tab="variant" onclick="switchTab('variant')">
                <span class="nav-icon">
                    <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                </span>
                <span class="nav-label-full">КИМ (235м)</span>
                <span class="nav-label-short">КИМ</span>
            </button>
            <button type="button" class="nav-tab-btn" data-tab="srs" onclick="switchTab('srs')">
                <span class="nav-icon">
                    <svg viewBox="0 0 24 24"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>
                </span>
                <span class="nav-label-full">Повтор</span>
                <span class="nav-label-short">Повтор</span>
                <span class="badge-count" id="navSrsBadge">0</span>
            </button>
            <button type="button" class="nav-tab-btn" data-tab="converter" onclick="switchTab('converter')">
                <span class="nav-icon">
                    <svg viewBox="0 0 24 24"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
                </span>
                <span class="nav-label-full">Прогноз и цель</span>
                <span class="nav-label-short">Прогноз</span>
            </button>
        </nav>

        <!-- TAB 1: DASHBOARD -->
        <section id="dashboard" class="section active">
            <!-- COMPACT PROFILE, SUBSCRIPTION & STREAK BAR -->
            <div class="card profile-hero-card">
                <svg class="profile-hero-waves" viewBox="0 0 150 130" fill="none" aria-hidden="true">
                    <path d="M55 0 C72 35, 110 42, 150 85" stroke="rgba(29,99,237,0.12)" stroke-width="18" stroke-linecap="round"/>
                    <path d="M78 0 C92 30, 122 36, 150 66" stroke="rgba(13,148,136,0.18)" stroke-width="2" fill="none"/>
                    <path d="M98 0 C110 24, 130 30, 150 52" stroke="rgba(29,99,237,0.22)" stroke-width="2" fill="none"/>
                    <path d="M126 12 L130 20 L138 24 L130 28 L126 36 L122 28 L114 24 L122 20 Z" fill="#FBBF24"/>
                    <path d="M108 6 L110 10 L114 12 L110 14 L108 18 L106 14 L102 12 L106 10 Z" fill="#1D63ED"/>
                    <path d="M138 40 L140 44 L144 46 L140 48 L138 52 L136 48 L132 46 L136 44 Z" fill="#0D9488"/>
                </svg>
                <div class="profile-hero-inner">
                    <div class="profile-hero-top">
                        <div class="profile-hero-user">
                            <div class="profile-avatar-circle">
                                <svg viewBox="0 0 24 24"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                            </div>
                            <strong id="dashUserName" style="font-size: 15.5px; font-weight: 700; color: var(--text-main);">Ученик</strong>
                        </div>
                        <span class="tag tag-part2" id="subStatusBadge" style="border-radius: var(--radius-md); padding: 4px 10px;">Базовый</span>
                    </div>

                    <div class="profile-ref-box">
                        <div class="profile-ref-left">
                            <div class="profile-ref-title">Приглашено друзей</div>
                            <div class="profile-ref-count" id="subStatusDesc">0 из 3</div>
                            <div class="profile-ref-track">
                                <div class="profile-ref-fill" id="refProgressFill"></div>
                            </div>
                            <div class="profile-ref-sub">3 друга = +5 дн. PRO</div>
                        </div>
                        <button type="button" class="btn-invite-pill" onclick="shareReferralInvite()">
                            <svg class="ui-icon" viewBox="0 0 24 24"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/><line x1="20" y1="8" x2="20" y2="14"/><line x1="23" y1="11" x2="17" y2="11"/></svg>
                            <span>Пригласить</span>
                        </button>
                    </div>

                    <div class="profile-two-grid">
                        <div class="profile-stat-card">
                            <div class="profile-stat-head">
                                <span style="width:18px; height:18px; border-radius:50%; background:var(--success); color:#FFFFFF; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0;">
                                    <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>
                                </span>
                                <span>Решено</span>
                            </div>
                            <div class="profile-stat-val" id="dashSolvedTotal">0</div>
                        </div>
                        <div class="profile-stat-card">
                            <div class="profile-stat-head">
                                <span style="width:18px; height:18px; border-radius:50%; background:var(--warning); color:#FFFFFF; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0;">
                                    <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor"><path d="M12.8 2c.4 3.5-1.7 5.7-3.6 7.4C7.5 11 6.2 12.7 6.2 15a5.8 5.8 0 0 0 11.6 0c0-3-1.9-5.4-3.4-7.5-.3 1.8-1.3 3-2.6 3.5.9-2.2 2.4-4.9 1-9z"/></svg>
                                </span>
                                <span>Серия</span>
                            </div>
                            <div class="profile-stat-val" id="streakBadge">0 дн.</div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- WEEKLY LEADERBOARD -->
            <div class="card" id="leaderboardCard">
                <div class="card-header">
                    <span class="card-title">
                        <svg class="ui-icon" viewBox="0 0 24 24"><path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/></svg>
                        <span>Рейтинг учеников: Топ-10</span>
                    </span>
                    <button type="button" class="btn" onclick="loadLeaderboard(true)" style="height: 28px; padding: 4px 10px; font-size: 12px;">Обновить</button>
                </div>
                <div id="leaderboardList">
                    <div class="lb-empty">Загрузка рейтинга...</div>
                </div>
            </div>

            <!-- TODAY'S GOAL & WEAK SPOTS -->
            <div class="card">
                <div class="card-header" style="margin-bottom: 8px;">
                    <span class="card-title">Цель на сегодня</span>
                    <strong id="dailyGoalText" style="font-family: 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; font-size: 13px; font-weight: 600; color: var(--text-main);">0 / 5 задач</strong>
                </div>
                <div class="progress-track">
                    <div class="progress-fill" id="dailyGoalFill" style="width: 0%; background: var(--success);"></div>
                </div>
                <button type="button" class="btn btn-primary btn-full btn-streak-bg" onclick="startWeakSpotsTraining()">
                    <span>🔥 Зажечь серию</span>
                </button>
            </div>

            <!-- HEATMAP SECTION -->
            <div class="card">
                <div class="card-header" style="margin-bottom: 0;">
                    <span class="card-title">Задания №1–19</span>
                </div>
                <div class="heatmap-filter-row" id="heatmapFilterRow">
                    <button type="button" class="heatmap-filter-btn active" data-hm-filter="all" onclick="setHeatmapFilter('all')">Все</button>
                    <button type="button" class="heatmap-filter-btn" data-hm-filter="in_progress" onclick="setHeatmapFilter('in_progress')">В процессе</button>
                    <button type="button" class="heatmap-filter-btn" data-hm-filter="done" onclick="setHeatmapFilter('done')"><span class="status-dot dot-good"></span> ≥80%</button>
                    <button type="button" class="heatmap-filter-btn" data-hm-filter="zero" onclick="setHeatmapFilter('zero')">0%</button>
                </div>
                <div class="heatmap-grid" id="dashHeatmap"></div>
            </div>
        </section>

        <!-- TAB 2: TASKS PRACTICE -->
        <section id="tasks" class="section">
            <div class="card" style="padding: 16px;">
                <div class="task-search-wrap">
                    <span class="task-search-icon">
                        <svg class="ui-icon" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
                    </span>
                    <input type="text" id="taskSearchInput" class="task-search-input"
                        placeholder="Поиск по 1022 заданиям (тема, слово или код)"
                        oninput="handleTaskSearchInput(this.value)" />
                    <button type="button" id="taskSearchClear" class="task-search-clear" onclick="clearTaskSearch()" title="Очистить поиск" aria-label="Очистить">
                        <svg class="ui-icon" viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                    </button>
                </div>
                <div class="num-strip" id="numStrip"></div>
            </div>
            <div id="taskList"></div>
        </section>

        <!-- TAB 3: BLITZ SPRINT 1-12 -->
        <section id="sprint" class="section">
            <div id="sprintStartBox" class="card">
                <div class="card-header">
                    <span class="card-title">Спринт первой части (№1–12)</span>
                </div>

                <div class="sprint-modes-wrapper">
                    <div class="sprint-modes-grid">
                        <label class="sprint-mode-card selected" onclick="selectSprintMode(this)">
                            <input type="radio" name="sprintTimeSelect" value="1800" checked>
                            <div class="sprint-mode-body">
                                <div class="sprint-mode-top">
                                    <span class="sprint-mode-time">30 минут</span>
                                    <span class="sprint-mode-badge-rec">Стандарт</span>
                                </div>
                                <div class="sprint-mode-sub">~2.5 мин / задача</div>
                            </div>
                        </label>
                        <label class="sprint-mode-card" onclick="selectSprintMode(this)">
                            <input type="radio" name="sprintTimeSelect" value="1500">
                            <div class="sprint-mode-body">
                                <div class="sprint-mode-top">
                                    <span class="sprint-mode-time">25 минут</span>
                                    <span class="sprint-mode-badge-hard">Хардкор</span>
                                </div>
                                <div class="sprint-mode-sub">~2 мин / задача</div>
                            </div>
                        </label>
                    </div>
                </div>

                <div id="sprintCooldownBanner" class="glass-inner" style="display: none; padding: 12px 14px; margin-bottom: 12px; font-size: 13px; color: var(--text-sub); border-left: 3px solid var(--accent);"></div>

                <button type="button" class="btn btn-sprint btn-full btn-sprint-bg" onclick="startSprintSession()">
                    Начать спринт
                </button>

                <div id="sprintHistoryBox" style="margin-top: 20px; display: none;">
                    <h4 style="font-size: 13px; font-weight: 600; margin-bottom: 10px; color: var(--text-sub);">История попыток</h4>
                    <div id="sprintHistoryList"></div>
                </div>
            </div>

            <!-- ACTIVE SPRINT INTERFACE -->
            <div id="sprintActiveBox" style="display: none;">
                <div class="card sprint-timer-card">
                    <div>
                        <div style="font-size: 11px; color: var(--text-muted); font-weight: 600; letter-spacing: 0.04em;">ОСТАЛОСЬ ВРЕМЕНИ</div>
                        <div class="sprint-clock" id="sprintGlobalTimer">30:00</div>
                    </div>
                    <div style="text-align: right;">
                        <div style="font-size: 11.5px; color: var(--text-muted);">Текущая задача</div>
                        <div style="font-size: 18px; font-weight: 600; font-family: 'JetBrains Mono', monospace; color: var(--warning);" id="sprintQuestionTimer">00:00</div>
                        <div id="sprintPaceWarning" style="display: none;" class="sprint-pace-badge">Больше 2 минут на задачу</div>
                    </div>
                    <button type="button" class="btn btn-danger" onclick="finishSprintEarly()">Завершить</button>
                </div>

                <div class="sprint-stepper" id="sprintStepper"></div>

                <div class="card" id="sprintTaskCard">
                    <!-- Dynamic Sprint Task rendered here -->
                </div>
            </div>

            <!-- FINISHED SPRINT REPORT -->
            <div id="sprintReportBox" class="card" style="display: none;">
                <!-- Sprint Analytics report rendered here -->
            </div>
        </section>

        <!-- TAB 4: REAL EXAM SIMULATOR (235 MIN) -->
        <section id="variant" class="section">
            <div class="card">
                <div class="card-header">
                    <div>
                        <span class="card-title">Полный вариант КИМ ЕГЭ 2026</span>
                        <p id="activeVariantSubtitle" style="font-size: 12.5px; color: var(--text-muted); margin-top: 3px;">Вариант №1 — Тренировочный вариант TERMIT</p>
                    </div>
                    <div id="variantTimerDisplay" class="variant-timer-badge">
                        03:55:00
                    </div>
                </div>

                <div class="variant-presets-grid" id="variantPresetsGrid"></div>

                <div style="display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 14px;">
                    <button type="button" class="btn" id="btnGenNewVariant" onclick="buildFullVariant('random')">Случайный вариант</button>
                    <button type="button" class="btn" id="btnToggleVariantTimer" onclick="toggleVariantTimer()">Старт таймера</button>
                    <button type="button" class="btn btn-danger" id="btnFinishVariant" onclick="finishVariantSummary()">Завершить экзамен</button>
                </div>

                <div class="sprint-stepper" id="variantStepper"></div>
                <div id="variantTaskContainer"></div>
                <div id="variantSummaryBox" style="display:none; margin-top: 18px;"></div>
            </div>
        </section>

        <!-- TAB 5: SRS REVIEWS -->
        <section id="srs" class="section">
            <div class="card">
                <div class="card-header">
                    <span class="card-title">Повторение ошибок</span>
                </div>
                <div id="srsList"></div>
            </div>
        </section>

        <!-- TAB 6: OFFICIAL CONVERTER 2026 -->
        <section id="converter" class="section">
            <!-- PREDICTED SCORE & GOAL -->
            <div class="card score-forecast-card">
                <div class="card-header">
                    <span class="card-title" style="background: #FFFFFF; border: 1px solid #D5E0F0; color: #0F172A; border-radius: var(--radius-md); padding: 6px 12px; display: inline-flex; align-items: center;">Прогноз и цель баллов</span>
                    <span class="badge" id="dashScoreStatus" style="background: #FFFFFF; border: 1px solid #D5E0F0; color: #0F172A;">Базовый уровень</span>
                </div>

                <div class="big-metric-box">
                    <div id="dashScore" class="big-metric">0</div>
                    <span class="big-metric-sub">из 100 баллов</span>
                </div>

                <div class="progress-track">
                    <div id="goalProgress" class="progress-fill" style="width: 0%;"></div>
                </div>

                <div class="score-breakdown-grid">
                    <div class="score-breakdown-item">
                        <div class="label">Часть 1 (1–12)</div>
                        <div id="bdPart1" class="val">0 / 12</div>
                    </div>
                    <div class="score-breakdown-item">
                        <div class="label">Джентльмен (13,15,16)</div>
                        <div id="bdGentleman" class="val">0 / 6</div>
                    </div>
                    <div class="score-breakdown-item">
                        <div class="label">Сложные (14,17–19)</div>
                        <div id="bdAdvanced" class="val">0 / 14</div>
                    </div>
                </div>
            </div>

            <div class="card">
                <div class="card-header">
                    <span class="card-title">Шкала перевода баллов 2026</span>
                </div>

                <div id="converterPresets" style="display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 14px;">
                    <button type="button" class="btn" data-preset="pass" onclick="applyScorePreset('pass')">Порог (27 б.)</button>
                    <button type="button" class="btn" data-preset="budget" onclick="applyScorePreset('budget')">Бюджет (72 б.)</button>
                    <button type="button" class="btn" data-preset="gentleman" onclick="applyScorePreset('gentleman')">Джентльмен (82 б.)</button>
                    <button type="button" class="btn" data-preset="target84" onclick="applyScorePreset('target84')">Топ-ВУЗ (84 б.)</button>
                    <button type="button" class="btn" data-preset="max" onclick="applyScorePreset('max')">Сотка (100 б.)</button>
                </div>

                <div id="converterGrid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 8px; margin-bottom: 16px;"></div>

                <div class="glass-inner" style="padding: 16px; text-align: center;">
                    <div class="big-metric" id="calcScoreFinal">82</div>
                    <div style="font-size: 13px; color: var(--text-muted); margin-top: 4px; font-family: 'JetBrains Mono', monospace;" id="calcRawFinal">18 первичных баллов из 32</div>
                </div>
            </div>
        </section>
    </div>

    <!-- UNIFIED QUICK-TOOLS CAPSULE -->
    <div class="floating-tools-dock" id="floatingToolsDock">
        <button type="button" class="scroll-fab" id="btnTasksScrollToggle" onclick="handleTasksScrollToggle()" title="Наверх" aria-label="Наверх" style="display: none;">
            <svg viewBox="0 0 24 24"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>
        </button>
        <div class="floating-dock-divider" id="tasksScrollDivider" style="display: none;"></div>
        <button type="button" class="calc-fab" id="btnOpenFloatingCalc" onclick="toggleCalculator()" title="Калькулятор" aria-label="Открыть калькулятор">
            <svg viewBox="0 0 24 24"><rect x="4" y="2" width="16" height="20" rx="2"/><line x1="8" y1="6" x2="16" y2="6"/><line x1="8" y1="10" x2="8" y2="10.01"/><line x1="12" y1="10" x2="12" y2="10.01"/><line x1="16" y1="10" x2="16" y2="10.01"/><line x1="8" y1="14" x2="8" y2="14.01"/><line x1="12" y1="14" x2="12" y2="14.01"/><line x1="16" y1="14" x2="16" y2="14.01"/><line x1="8" y1="18" x2="12" y2="18"/><line x1="16" y1="18" x2="16" y2="18.01"/></svg>
        </button>
        <div class="floating-dock-divider"></div>
        <button type="button" class="scratchpad-fab" id="btnOpenFloatingPad" title="Черновик" aria-label="Открыть черновик">
            <svg viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
        </button>
    </div>

    <div class="scratchpad-panel" id="scratchpadPanel">
        <div class="scratchpad-header">
            <div style="display: flex; align-items: center; gap: 8px;">
                <strong style="font-size: 13.5px; font-weight: 600; color: var(--text-main);">Черновик</strong>
            </div>
            <div style="display: flex; gap: 6px; align-items: center;">
                <button type="button" class="icon-btn" id="btnPadCalc" onclick="toggleCalculator()" title="Калькулятор" aria-label="Открыть калькулятор" style="width: 28px; height: 28px;">
                    <svg viewBox="0 0 24 24"><rect x="4" y="2" width="16" height="20" rx="2"/><line x1="8" y1="6" x2="16" y2="6"/><line x1="8" y1="10" x2="8" y2="10.01"/><line x1="12" y1="10" x2="12" y2="10.01"/><line x1="16" y1="10" x2="16" y2="10.01"/><line x1="8" y1="14" x2="8" y2="14.01"/><line x1="12" y1="14" x2="12" y2="14.01"/><line x1="16" y1="14" x2="16" y2="14.01"/><line x1="8" y1="18" x2="12" y2="18"/><line x1="16" y1="18" x2="16" y2="18.01"/></svg>
                </button>
                <button type="button" class="icon-btn" id="btnPadFullscreen" onclick="toggleScratchpadFullscreen()" title="Развернуть во весь экран" aria-label="На весь экран" style="width: 28px; height: 28px;">
                    <svg viewBox="0 0 24 24"><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></svg>
                </button>
                <button type="button" class="icon-btn" onclick="toggleScratchpad()" aria-label="Закрыть" style="width: 28px; height: 28px;">
                    <svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
            </div>
        </div>

        <div class="scratchpad-tools">
            <button type="button" class="tool-color-btn active" id="padSwatchPrimary" data-color="#1D63ED" style="background:#1D63ED;" title="Синий"></button>
            <button type="button" class="tool-color-btn" id="padSwatchInk" data-color="#0F172A" style="background:#0F172A;" title="Графит"></button>
            <button type="button" class="tool-color-btn" id="padSwatchAmber" data-color="#0D9488" style="background:#0D9488;" title="Бирюзовый"></button>
            <button type="button" class="tool-color-btn" id="padSwatchRed" data-color="#C97A04" style="background:#C97A04;" title="Янтарный"></button>
            <div class="scratchpad-divider"></div>
            <button type="button" class="btn" id="btnPadPen" style="height: 26px; padding: 3px 8px; font-size: 11.5px;" title="Перо">Перо</button>
            <button type="button" class="btn" id="btnPadEraser" style="height: 26px; padding: 3px 8px; font-size: 11.5px;" title="Ластик">Ластик</button>
            <button type="button" class="btn" id="btnPadPan" onclick="togglePadPanMode()" style="height: 26px; padding: 3px 8px; font-size: 11.5px;" title="Рука">Рука</button>
            <div style="flex-basis: 100%; height: 0;"></div>
            <button type="button" class="btn" onclick="padZoomOut()" title="Уменьшить" style="height: 26px; padding: 3px 8px; font-size: 12px;">−</button>
            <span id="padZoomIndicator" style="font-size: 11.5px; font-family: 'JetBrains Mono', monospace; min-width: 36px; text-align: center; color: var(--text-main);">100%</span>
            <button type="button" class="btn" onclick="padZoomIn()" title="Увеличить" style="height: 26px; padding: 3px 8px; font-size: 12px;">+</button>
            <button type="button" class="btn" onclick="padResetZoom()" title="Масштаб 1:1" style="height: 26px; padding: 3px 8px; font-size: 11.5px;">1:1</button>
            <div class="scratchpad-divider"></div>
            <button type="button" class="btn" id="btnPadGrid" style="height: 26px; padding: 3px 8px; font-size: 11.5px;">Сетка</button>
            <button type="button" class="btn" id="btnPadUndo" style="height: 26px; padding: 3px 8px; font-size: 11.5px;">Назад</button>
            <button type="button" class="btn btn-danger" id="btnPadClear" style="height: 26px; padding: 3px 8px; font-size: 11.5px;">Очистить</button>
        </div>

        <div class="scratchpad-canvas-wrap grid-cells" id="scratchCanvasWrap">
            <canvas id="scratchCanvas"></canvas>
        </div>
    </div>

    <!-- CALCULATOR MODAL (WITH EXAM AUTO-LOCK) -->
    <div class="modal-overlay" id="calcOverlay">
        <div class="calc-modal" id="calcModal">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
            <span style="font-size: 13.5px; font-weight: 600; color: var(--text-main);">Калькулятор</span>
            <button type="button" class="icon-btn" onclick="toggleCalculator()" aria-label="Закрыть" style="width: 28px; height: 28px;">
                <svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            </button>
        </div>
        <div class="calc-display" id="calcDisplay">0</div>
        <div class="calc-keys">
            <button type="button" class="calc-btn clear" onclick="calcInput(\'C\')" title="Очистить всё">C</button>
            <button type="button" class="calc-btn op" onclick="calcInput(\'(\')">(</button>
            <button type="button" class="calc-btn op" onclick="calcInput(\')\')">)</button>
            <button type="button" class="calc-btn op" onclick="calcInput(\'DEL\')" title="Стереть">⌫</button>

            <button type="button" class="calc-btn" onclick="calcInput(\'7\')">7</button>
            <button type="button" class="calc-btn" onclick="calcInput(\'8\')">8</button>
            <button type="button" class="calc-btn" onclick="calcInput(\'9\')">9</button>
            <button type="button" class="calc-btn op" onclick="calcInput(\'/\')">/</button>

            <button type="button" class="calc-btn" onclick="calcInput(\'4\')">4</button>
            <button type="button" class="calc-btn" onclick="calcInput(\'5\')">5</button>
            <button type="button" class="calc-btn" onclick="calcInput(\'6\')">6</button>
            <button type="button" class="calc-btn op" onclick="calcInput(\'*\')">×</button>

            <button type="button" class="calc-btn" onclick="calcInput(\'1\')">1</button>
            <button type="button" class="calc-btn" onclick="calcInput(\'2\')">2</button>
            <button type="button" class="calc-btn" onclick="calcInput(\'3\')">3</button>
            <button type="button" class="calc-btn op" onclick="calcInput(\'-\')">−</button>

            <button type="button" class="calc-btn" onclick="calcInput(\'0\')">0</button>
            <button type="button" class="calc-btn" onclick="calcInput(\'.\')">.</button>
            <button type="button" class="calc-btn op" onclick="calcInput(\'sqrt\')">√</button>
            <button type="button" class="calc-btn op" onclick="calcInput(\'+\')">+</button>

            <button type="button" class="calc-btn op" style="grid-column: span 2;" onclick="calcInput(\'sqr\')">x²</button>
            <button type="button" class="calc-btn eq" style="grid-column: span 2;" onclick="calcInput(\'=\')">=</button>
        </div>
        <div style="font-size: 11px; color: var(--text-muted); margin-top: 10px; text-align: center;">
            В режимах «Спринт» и «Экзамен» калькулятор блокируется по регламенту ЕГЭ.
        </div>
    </div>
</div>

    <!-- FORMULA CHEAT SHEET MODAL -->
    <div class="modal-overlay" id="formulaModal">
        <div class="modal-glass">
            <div class="modal-header">
                <h3 style="font-size: 15px; font-weight: 600; display:flex; align-items:center; gap:8px;">
                    Справочник формул ФИПИ
                </h3>
                <button type="button" class="icon-btn" id="btnCloseFormulaModal" aria-label="Закрыть" style="width: 28px; height: 28px;">
                    <svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
            </div>
            <div class="formula-tabs">
                <button type="button" class="formula-tab-btn active" data-ftab="f-trig">Тригонометрия</button>
                <button type="button" class="formula-tab-btn" data-ftab="f-geom">Геометрия & Стереометрия</button>
                <button type="button" class="formula-tab-btn" data-ftab="f-deriv">Производные & Интегралы</button>
                <button type="button" class="formula-tab-btn" data-ftab="f-log">Логарифмы & Степени</button>
                <button type="button" class="formula-tab-btn" data-ftab="f-econ">Финансовая математика (№16)</button>
            </div>
            <div class="formula-content" id="formulaContent">
                <!-- Tab Trig -->
                <div id="f-trig" class="formula-pane">
                    <div class="formula-grid">
                        <div class="formula-card">
                            <h4>Основные тождества</h4>
                            <div class="formula-code"><span class="formula-math">sin²α + cos²α = 1</span></div>
                            <div class="formula-code"><span class="formula-math">tg α = <span class="mfrac"><span class="mfrac-num">sin α</span><span class="mfrac-den">cos α</span></span></span></div>
                            <div class="formula-code"><span class="formula-math">ctg α = <span class="mfrac"><span class="mfrac-num">cos α</span><span class="mfrac-den">sin α</span></span></span></div>
                            <div class="formula-code"><span class="formula-math">tg α · ctg α = 1</span></div>
                            <div class="formula-code"><span class="formula-math">1 + tg²α = <span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">cos²α</span></span></span></div>
                            <div class="formula-code"><span class="formula-math">1 + ctg²α = <span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">sin²α</span></span></span></div>
                        </div>
                        <div class="formula-card">
                            <h4>Формулы двойного угла</h4>
                            <div class="formula-code"><span class="formula-math">sin 2α = 2 sin α · cos α</span></div>
                            <div class="formula-code"><span class="formula-math">cos 2α = cos²α − sin²α</span></div>
                            <div class="formula-code"><span class="formula-math">cos 2α = 2 cos²α − 1</span></div>
                            <div class="formula-code"><span class="formula-math">cos 2α = 1 − 2 sin²α</span></div>
                            <div class="formula-code"><span class="formula-math">tg 2α = <span class="mfrac"><span class="mfrac-num">2 tg α</span><span class="mfrac-den">1 − tg²α</span></span></span></div>
                        </div>
                    </div>
                    <div class="formula-grid">
                        <div class="formula-card">
                            <h4>Формулы приведения</h4>
                            <p style="font-size: 13px; color: var(--text-sub); margin-bottom: 8px; line-height: 1.45;">
                                Если в угле <b>π/2</b> или <b>3π/2</b> — функция <b>меняется</b> на кофункцию.<br>
                                Если <b>π</b> или <b>2π</b> — <b>не меняется</b>. Знак берём по исходной четверти.
                            </p>
                            <div class="formula-code"><span class="formula-math">sin(π − α) = sin α</span></div>
                            <div class="formula-code"><span class="formula-math">cos(π − α) = −cos α</span></div>
                            <div class="formula-code"><span class="formula-math">sin(<span class="mfrac"><span class="mfrac-num">π</span><span class="mfrac-den">2</span></span> − α) = cos α</span></div>
                            <div class="formula-code"><span class="formula-math">cos(<span class="mfrac"><span class="mfrac-num">π</span><span class="mfrac-den">2</span></span> − α) = sin α</span></div>
                            <div class="formula-code"><span class="formula-math">tg(π + α) = tg α</span></div>
                        </div>
                        <div class="formula-card">
                            <h4>Табличные значения</h4>
                            <table class="formula-table">
                                <thead>
                                    <tr><th>Угол</th><th>sin</th><th>cos</th><th>tg</th></tr>
                                </thead>
                                <tbody>
                                    <tr>
                                        <td>30°</td>
                                        <td><span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">2</span></span></td>
                                        <td><span class="mfrac"><span class="mfrac-num">√3</span><span class="mfrac-den">2</span></span></td>
                                        <td><span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">√3</span></span></td>
                                    </tr>
                                    <tr>
                                        <td>45°</td>
                                        <td><span class="mfrac"><span class="mfrac-num">√2</span><span class="mfrac-den">2</span></span></td>
                                        <td><span class="mfrac"><span class="mfrac-num">√2</span><span class="mfrac-den">2</span></span></td>
                                        <td>1</td>
                                    </tr>
                                    <tr>
                                        <td>60°</td>
                                        <td><span class="mfrac"><span class="mfrac-num">√3</span><span class="mfrac-den">2</span></span></td>
                                        <td><span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">2</span></span></td>
                                        <td>√3</td>
                                    </tr>
                                    <tr>
                                        <td>90°</td>
                                        <td>1</td>
                                        <td>0</td>
                                        <td>—</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                <!-- Tab Geom -->
                <div id="f-geom" class="formula-pane" style="display:none;">
                    <div class="formula-grid">
                        <div class="formula-card">
                            <h4>Площади треугольника</h4>
                            <div class="formula-code"><span class="formula-math">S = <span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">2</span></span> · a · h<sub>a</sub></span><span class="formula-note">через высоту</span></div>
                            <div class="formula-code"><span class="formula-math">S = <span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">2</span></span> · a · b · sin γ</span><span class="formula-note">через угол</span></div>
                            <div class="formula-code"><span class="formula-math">S = √(p(p − a)(p − b)(p − c))</span><span class="formula-note">p = (a+b+c)/2</span></div>
                            <div class="formula-code"><span class="formula-math">S = p · r</span><span class="formula-note">вписанная окр.</span></div>
                            <div class="formula-code"><span class="formula-math">S = <span class="mfrac"><span class="mfrac-num">a · b · c</span><span class="mfrac-den">4R</span></span></span><span class="formula-note">описанная окр.</span></div>
                        </div>
                        <div class="formula-card">
                            <h4>Теоремы синусов и косинусов</h4>
                            <div class="formula-code"><span class="formula-math"><span class="mfrac"><span class="mfrac-num">a</span><span class="mfrac-den">sin A</span></span> = <span class="mfrac"><span class="mfrac-num">b</span><span class="mfrac-den">sin B</span></span> = <span class="mfrac"><span class="mfrac-num">c</span><span class="mfrac-den">sin C</span></span> = 2R</span></div>
                            <div class="formula-code"><span class="formula-math">a² = b² + c² − 2bc · cos A</span></div>
                            <div class="formula-code"><span class="formula-math">cos A = <span class="mfrac"><span class="mfrac-num">b² + c² − a²</span><span class="mfrac-den">2bc</span></span></span></div>
                        </div>
                    </div>
                    <div class="formula-grid">
                        <div class="formula-card">
                            <h4>Стереометрия: объёмы и площади</h4>
                            <div class="formula-code"><span class="formula-math">V = S<sub>осн</sub> · h</span><span class="formula-note">призма, цилиндр</span></div>
                            <div class="formula-code"><span class="formula-math">V = <span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">3</span></span> · S<sub>осн</sub> · h</span><span class="formula-note">пирамида, конус</span></div>
                            <div class="formula-code"><span class="formula-math">V<sub>шар</sub> = <span class="mfrac"><span class="mfrac-num">4</span><span class="mfrac-den">3</span></span> πR³</span><span class="formula-note">S<sub>сф</sub> = 4πR²</span></div>
                            <div class="formula-code"><span class="formula-math">S<sub>бок</sub> = πRl</span><span class="formula-note">конус</span></div>
                            <div class="formula-code"><span class="formula-math">S<sub>бок</sub> = 2πRh</span><span class="formula-note">цилиндр</span></div>
                        </div>
                        <div class="formula-card">
                            <h4>Векторы на плоскости (№2)</h4>
                            <div class="formula-code"><span class="formula-math"><span class="mvec">a</span> · <span class="mvec">b</span> = x₁x₂ + y₁y₂</span><span class="formula-note">скалярное произв.</span></div>
                            <div class="formula-code"><span class="formula-math">|<span class="mvec">a</span>| = √(x² + y²)</span><span class="formula-note">длина вектора</span></div>
                            <div class="formula-code"><span class="formula-math">cos θ = <span class="mfrac"><span class="mfrac-num">x₁x₂ + y₁y₂</span><span class="mfrac-den">|<span class="mvec">a</span>| · |<span class="mvec">b</span>|</span></span></span><span class="formula-note">угол</span></div>
                            <div class="formula-code"><span class="formula-math"><span class="mvec">a</span> ⊥ <span class="mvec">b</span> → x₁x₂ + y₁y₂ = 0</span><span class="formula-note">перпендикуляр</span></div>
                        </div>
                    </div>
                </div>

                <!-- Tab Deriv -->
                <div id="f-deriv" class="formula-pane" style="display:none;">
                    <div class="formula-grid">
                        <div class="formula-card">
                            <h4>Таблица производных</h4>
                            <div class="formula-code"><span class="formula-math">(x<sup>n</sup>)' = n · x<sup>n−1</sup></span><span class="formula-note">(c)' = 0</span></div>
                            <div class="formula-code"><span class="formula-math">(√x)' = <span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">2√x</span></span></span></div>
                            <div class="formula-code"><span class="formula-math">(e<sup>x</sup>)' = e<sup>x</sup></span><span class="formula-note">(a<sup>x</sup>)' = a<sup>x</sup> · ln a</span></div>
                            <div class="formula-code"><span class="formula-math">(ln x)' = <span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">x</span></span></span><span class="formula-note">(log<sub>a</sub> x)' = 1 / (x ln a)</span></div>
                            <div class="formula-code"><span class="formula-math">(sin x)' = cos x</span><span class="formula-note">(cos x)' = −sin x</span></div>
                            <div class="formula-code"><span class="formula-math">(tg x)' = <span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">cos²x</span></span></span></div>
                        </div>
                        <div class="formula-card">
                            <h4>Правила дифференцирования</h4>
                            <div class="formula-code"><span class="formula-math">(u ± v)' = u' ± v'</span></div>
                            <div class="formula-code"><span class="formula-math">(u · v)' = u'v + uv'</span></div>
                            <div class="formula-code"><span class="formula-math">(<span class="mfrac"><span class="mfrac-num">u</span><span class="mfrac-den">v</span></span>)' = <span class="mfrac"><span class="mfrac-num">u'v − uv'</span><span class="mfrac-den">v²</span></span></span></div>
                            <div class="formula-code"><span class="formula-math">(c · u)' = c · u'</span></div>
                            <div class="formula-code"><span class="formula-math">(f(g(x)))' = f'(g(x)) · g'(x)</span></div>
                        </div>
                    </div>
                    <div class="formula-grid">
                        <div class="formula-card">
                            <h4>Геометрический и физический смысл</h4>
                            <div class="formula-code"><span class="formula-math">k = f'(x₀) = tg α</span><span class="formula-note">наклон касательной</span></div>
                            <div class="formula-code"><span class="formula-math">y = f(x₀) + f'(x₀)(x − x₀)</span><span class="formula-note">касательная</span></div>
                            <div class="formula-code"><span class="formula-math">v(t) = x'(t)</span><span class="formula-note">скорость</span></div>
                            <div class="formula-code"><span class="formula-math">a(t) = v'(t) = x''(t)</span><span class="formula-note">ускорение</span></div>
                        </div>
                        <div class="formula-card">
                            <h4>Исследование функций и интеграл</h4>
                            <div class="formula-code"><span class="formula-math">f'(x) &gt; 0 → возрастает</span></div>
                            <div class="formula-code"><span class="formula-math">f'(x) &lt; 0 → убывает</span></div>
                            <div class="formula-code"><span class="formula-math">+ → − → максимум</span><span class="formula-note">− → + → минимум</span></div>
                            <div class="formula-code"><span class="formula-math">S = ∫<sub>a</sub><sup>b</sup> f(x) dx = F(b) − F(a)</span></div>
                        </div>
                    </div>
                </div>

                <!-- Tab Log -->
                <div id="f-log" class="formula-pane" style="display:none;">
                    <div class="formula-grid">
                        <div class="formula-card">
                            <h4>Свойства степеней</h4>
                            <div class="formula-code"><span class="formula-math">a<sup>x</sup> · a<sup>y</sup> = a<sup>x+y</sup></span></div>
                            <div class="formula-code"><span class="formula-math"><span class="mfrac"><span class="mfrac-num">a<sup>x</sup></span><span class="mfrac-den">a<sup>y</sup></span></span> = a<sup>x−y</sup></span></div>
                            <div class="formula-code"><span class="formula-math">(a<sup>x</sup>)<sup>y</sup> = a<sup>xy</sup></span><span class="formula-note">(ab)<sup>x</sup> = a<sup>x</sup> · b<sup>x</sup></span></div>
                            <div class="formula-code"><span class="formula-math">a<sup>−x</sup> = <span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">a<sup>x</sup></span></span></span></div>
                            <div class="formula-code"><span class="formula-math">a<sup>m/n</sup> = <sup>n</sup>√(a<sup>m</sup>)</span></div>
                        </div>
                        <div class="formula-card">
                            <h4>Свойства логарифмов</h4>
                            <div class="formula-code"><span class="formula-math">log<sub>a</sub>(x · y) = log<sub>a</sub> x + log<sub>a</sub> y</span></div>
                            <div class="formula-code"><span class="formula-math">log<sub>a</sub>(<span class="mfrac"><span class="mfrac-num">x</span><span class="mfrac-den">y</span></span>) = log<sub>a</sub> x − log<sub>a</sub> y</span></div>
                            <div class="formula-code"><span class="formula-math">log<sub>a</sub>(x<sup>k</sup>) = k · log<sub>a</sub> x</span></div>
                            <div class="formula-code"><span class="formula-math">log<sub>a<sup>m</sup></sub> x = <span class="mfrac"><span class="mfrac-num">1</span><span class="mfrac-den">m</span></span> · log<sub>a</sub> x</span></div>
                            <div class="formula-code"><span class="formula-math">log<sub>a</sub> b = <span class="mfrac"><span class="mfrac-num">log<sub>c</sub> b</span><span class="mfrac-den">log<sub>c</sub> a</span></span></span></div>
                        </div>
                    </div>
                    <div class="formula-card">
                        <h4>Метод рационализации (№15)</h4>
                        <p style="font-size: 13px; color: var(--text-sub); margin-bottom: 8px;">
                            На ОДЗ (f &gt; 0, g &gt; 0, a &gt; 0, a ≠ 1) разность заменяется на произведение:
                        </p>
                        <div class="formula-code"><span class="formula-math">log<sub>a</sub> f − log<sub>a</sub> g ↔ (a − 1)(f − g)</span></div>
                        <div class="formula-code"><span class="formula-math">log<sub>a</sub> f ↔ (a − 1)(f − 1)</span></div>
                        <div class="formula-code"><span class="formula-math">a<sup>f</sup> − a<sup>g</sup> ↔ (a − 1)(f − g)</span></div>
                        <div class="formula-code"><span class="formula-math">|f| − |g| ↔ (f − g)(f + g)</span></div>
                    </div>
                </div>

                <!-- Tab Econ -->
                <div id="f-econ" class="formula-pane" style="display:none;">
                    <div class="formula-grid">
                        <div class="formula-card">
                            <h4>Аннуитетный платёж (равные платежи)</h4>
                            <div class="formula-code"><span class="formula-math">k = 1 + <span class="mfrac"><span class="mfrac-num">r</span><span class="mfrac-den">100</span></span></span><span class="formula-note">множитель роста</span></div>
                            <div class="formula-code"><span class="formula-math">X = S · <span class="mfrac"><span class="mfrac-num">kⁿ · (k − 1)</span><span class="mfrac-den">kⁿ − 1</span></span></span><span class="formula-note">платёж</span></div>
                            <div class="formula-code"><span class="formula-math">Переплата = n · X − S</span></div>
                        </div>
                        <div class="formula-card">
                            <h4>Дифференцированный платёж</h4>
                            <div class="formula-code"><span class="formula-math">ΔS = <span class="mfrac"><span class="mfrac-num">S</span><span class="mfrac-den">n</span></span></span><span class="formula-note">уменьшение долга в год</span></div>
                            <div class="formula-code"><span class="formula-math">Переплата = <span class="mfrac"><span class="mfrac-num">r</span><span class="mfrac-den">100</span></span> · S · <span class="mfrac"><span class="mfrac-num">n + 1</span><span class="mfrac-den">2</span></span></span></div>
                            <div class="formula-code"><span class="formula-math">Всего выплат = S + Переплата</span></div>
                        </div>
                    </div>
                    <div class="formula-card">
                        <h4>Табличная модель долга</h4>
                        <p style="font-size: 13px; color: var(--text-sub); margin-bottom: 8px;">
                            Каждый период: <b>Платёж = Снижение долга + Проценты на текущий остаток</b>.
                        </p>
                        <div class="formula-code"><span class="formula-math">Долг → Долг · (1 + r/100) → Минус платёж X<sub>k</sub> → Остаток</span></div>
                        <div class="formula-code"><span class="formula-math">X<sub>k</sub> = (D<sub>k−1</sub> − D<sub>k</sub>) + D<sub>k−1</sub> · <span class="mfrac"><span class="mfrac-num">r</span><span class="mfrac-den">100</span></span></span></div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- AI TUTOR MODAL -->
    <div class="modal-overlay" id="aiModal">
        <div class="modal-glass" style="max-width: 520px; overflow: hidden;">
            <div class="ai-hero-head">
                <img class="ai-mascot-img" src="data:image/png;base64,__AI_MASCOT_B64__" alt="Термит" />
                <div style="flex: 1; min-width: 0;">
                    <div class="ai-greet-bubble">Привет! Давай разберём задачу?</div>
                    <h3 style="font-size: 14px; font-weight: 700; margin: 0; color: var(--text-main); line-height: 1.25;">ИИ-репетитор Термит</h3>
                    <span class="ai-quota-pill" id="aiQuotaBadge" onclick="openAiProOffer()" style="cursor: pointer;">Базовый: 2 в день (в PRO безлимит)</span>
                </div>
                <button type="button" class="icon-btn" onclick="closeAiTutor()" aria-label="Закрыть" style="width: 28px; height: 28px; flex-shrink: 0;">
                    <svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
            </div>
            <div style="padding: 11px 14px 13px; overflow-y: auto; max-height: 74vh;">
                <div class="ai-task-card">
                    <div style="flex: 1; min-width: 0;">
                        <span class="ai-task-badge" id="aiTaskNumBadge">Задача</span>
                        <div id="aiTaskPreview" style="font-size: 12px; color: var(--text-main); line-height: 1.38; display: -webkit-box; -webkit-line-clamp: 4; -webkit-box-orient: vertical; overflow: hidden;"></div>
                    </div>
                    <div class="ai-task-fig-mini" id="aiTaskFigWrap">
                        <div id="aiTaskFigInner"></div>
                        <span style="font-size: 9.5px; color: var(--text-muted);">Эскиз к задаче</span>
                    </div>
                </div>
                <div class="ai-preset-row">
                    <button type="button" class="btn btn-primary" onclick="requestAiExplain('simple')">✨ Объяснить с нуля</button>
                    <button type="button" class="btn" onclick="requestAiExplain('why_step')">💡 Откуда шаги?</button>
                    <button type="button" class="btn ai-btn-warn" onclick="requestAiExplain('traps')">⚠️ Где ловушка?</button>
                    <button type="button" class="btn ai-btn-hint" onclick="showAiTaskHint()">📐 Подсказка</button>
                </div>
                <div class="ai-chat-row">
                    <img class="ai-chat-avatar" src="data:image/png;base64,__AI_MASCOT_B64__" alt="Термит" />
                    <div class="ai-response-box" id="aiResponseBox">Выбери кнопку выше или задай свой вопрос — разберу решение максимально простым языком!</div>
                </div>
                <div id="aiLimitCta" style="display: none; margin-top: 10px;">
                    <button type="button" class="btn btn-primary btn-full" onclick="openAiProOffer()">Открыть безлимитный ИИ в PRO</button>
                </div>
                <div class="ai-ask-row">
                    <input type="text" id="aiQuestionInput" maxlength="400" placeholder="Спроси о задаче..." onkeydown="if(event.key==='Enter') submitAiQuestion()" />
                    <button type="button" class="btn btn-primary" onclick="submitAiQuestion()" style="height: 36px; padding: 0 12px; font-size: 12.5px; flex-shrink: 0;">Спросить ✨</button>
                </div>
            </div>
        </div>
    </div>

    <!-- APPLICATION LOGIC SCRIPT -->
    <script>
        (function() {
            // DATABASE INJECTION
            const FIPI_TASKS = __TASKS_JSON__;
            const FIGURES = __FIGURES_JSON__;

            const SCORE_SCALE = {
                0: 0, 1: 6, 2: 11, 3: 17, 4: 22, 5: 27, 6: 34, 7: 40, 8: 46, 9: 52, 10: 58,
                11: 64, 12: 70, 13: 72, 14: 74, 15: 76, 16: 78, 17: 80, 18: 82, 19: 84,
                20: 86, 21: 88, 22: 90, 23: 92, 24: 94, 25: 95, 26: 96, 27: 97, 28: 98,
                29: 99, 30: 100, 31: 100, 32: 100
            };

            const MAX_POINTS = {
                1:1, 2:1, 3:1, 4:1, 5:1, 6:1, 7:1, 8:1, 9:1, 10:1, 11:1, 12:1,
                13:2, 14:3, 15:2, 16:2, 17:3, 18:4, 19:4
            };

            const TOPIC_NAMES = {
                1: 'Планиметрия', 2: 'Векторы', 3: 'Стереометрия', 4: 'Простая теорвер',
                5: 'Сложная теорвер', 6: 'Уравнения', 7: 'Вычисления', 8: 'Производная',
                9: 'Прикладные формулы', 10: 'Текстовые задачи', 11: 'Графики функций',
                12: 'Экстремумы функции', 13: 'Уравнение (2б)', 14: 'Стереометрия (3б)',
                15: 'Неравенство (2б)', 16: 'Экономика (2б)', 17: 'Планиметрия (3б)',
                18: 'Параметр (4б)', 19: 'Теория чисел (4б)'
            };

            // ==================== TELEGRAM MINI APP (TMA) ENGINE ====================
            const tg = (typeof window !== 'undefined' && window.Telegram && window.Telegram.WebApp) ? window.Telegram.WebApp : null;
            const isTMA = !!(tg && (tg.initData || tg.platform));

            if (tg) {
                try {
                    tg.ready();
                    tg.expand();
                    if (tg.enableClosingConfirmation) tg.enableClosingConfirmation();
                    if (tg.setHeaderColor) tg.setHeaderColor('#F5F8FC');
                    if (tg.setBackgroundColor) tg.setBackgroundColor('#F5F8FC');
                } catch(e) {
                    console.warn('TMA init warning:', e);
                }
            }

            // NATIVE HAPTIC FEEDBACK ENGINE (TELEGRAM + NAVIGATOR FALLBACK)
            function triggerHaptic(type) {
                if (tg && tg.HapticFeedback) {
                    try {
                        if (type === 'success') { tg.HapticFeedback.notificationOccurred('success'); return; }
                        if (type === 'error') { tg.HapticFeedback.notificationOccurred('error'); return; }
                        if (type === 'warning') { tg.HapticFeedback.notificationOccurred('warning'); return; }
                        if (type === 'light') { tg.HapticFeedback.impactOccurred('light'); return; }
                        if (type === 'medium') { tg.HapticFeedback.impactOccurred('medium'); return; }
                        if (type === 'heavy') { tg.HapticFeedback.impactOccurred('heavy'); return; }
                        if (type === 'selection') { tg.HapticFeedback.selectionChanged(); return; }
                    } catch(e) {}
                }
                if (typeof navigator !== 'undefined' && navigator.vibrate) {
                    try {
                        if (type === 'success') navigator.vibrate([30, 45, 30]);
                        else if (type === 'error') navigator.vibrate([70, 40, 70]);
                        else if (type === 'light') navigator.vibrate(12);
                        else if (type === 'medium') navigator.vibrate(28);
                        else if (type === 'heavy') navigator.vibrate([40, 50, 40]);
                    } catch(e) {}
                }
            }

            // NATIVE TELEGRAM BACKBUTTON MANAGER
            function updateTelegramBackButton(tabId) {
                if (!tg || !tg.BackButton) return;
                try {
                    if (tabId === 'dashboard') {
                        tg.BackButton.hide();
                    } else {
                        tg.BackButton.show();
                    }
                } catch(e) {}
            }

            if (tg && tg.BackButton) {
                try {
                    tg.BackButton.onClick(function() {
                        // Close open modals first
                        const calcOverlay = document.getElementById('calcOverlay');
                        if (calcOverlay && calcOverlay.classList.contains('open')) {
                            calcOverlay.classList.remove('open');
                            triggerHaptic('light');
                            return;
                        }
                        const formulaModal = document.getElementById('formulaModal');
                        if (formulaModal && formulaModal.classList.contains('open')) {
                            formulaModal.classList.remove('open');
                            triggerHaptic('light');
                            return;
                        }
                        const imgZoom = document.getElementById('imgZoomModal');
                        if (imgZoom && imgZoom.classList.contains('open')) {
                            closeImageZoom();
                            triggerHaptic('light');
                            return;
                        }
                        const scratchPanel = document.getElementById('scratchpadPanel');
                        if (scratchPanel && scratchPanel.classList.contains('open')) {
                            scratchPanel.classList.remove('open');
                            triggerHaptic('light');
                            return;
                        }
                        // Return to dashboard
                        const activeSec = document.querySelector('.section.active');
                        if (activeSec && activeSec.id !== 'dashboard') {
                            switchTab('dashboard');
                            triggerHaptic('light');
                        }
                    });
                } catch(e) {}
            }

            // TELEGRAM SHARING ACTIONS
            window.shareScoreToTelegram = function() {
                triggerHaptic('medium');
                const score = document.getElementById('dashScore')?.textContent || '78';
                const solved = (state && state.solvedIds) ? state.solvedIds.length : 0;
                const shareText = `🎯 Мой прогнозируемый балл ЕГЭ по профильной математике: ${score} из 100!\n🔥 Решено прототипов ФИПИ: ${solved}\n⚡ Готовлюсь в TERMIT ЕГЭ. Попробуй побить мой темп в Спринте 1–12!`;
                const shareUrl = "https://t.me/share/url?url=" + encodeURIComponent("https://t.me/termit_ege_bot") + "&text=" + encodeURIComponent(shareText);
                if (tg && tg.openTelegramLink) {
                    tg.openTelegramLink(shareUrl);
                } else {
                    window.open(shareUrl, '_blank');
                }
                showToast("Открываем Telegram");
            };

            window.shareSprintResultToTelegram = function(score, total, timeStr, paceStr) {
                triggerHaptic('medium');
                const shareText = `⚡ Я прошёл Спринт 1–12 в TERMIT ЕГЭ!\n🎯 Точность: ${score} из ${total} верных задач\n⏱️ Время: ${timeStr} (темп ${paceStr}/задача)\n🔥 Попробуй решить быстрее без ошибок:`;
                const shareUrl = "https://t.me/share/url?url=" + encodeURIComponent("https://t.me/termit_ege_bot") + "&text=" + encodeURIComponent(shareText);
                if (tg && tg.openTelegramLink) {
                    tg.openTelegramLink(shareUrl);
                } else {
                    window.open(shareUrl, '_blank');
                }
                showToast("Открываем Telegram");
            };

            // AUDIO DISABLED (HAPTIC ONLY)
            function playClickSound() {
                triggerHaptic('light');
            }
            function playSuccessSound() {
                triggerHaptic('success');
            }
            function playErrorSound() {
                triggerHaptic('error');
            }



            // TOAST SYSTEM
            let toastTimer = null;
            function showToast(msg, duration = 3000) {
                const el = document.getElementById('toastNotification');
                if (!el) return;
                el.textContent = msg;
                el.classList.add('show');
                clearTimeout(toastTimer);
                toastTimer = setTimeout(() => {
                    el.classList.remove('show');
                }, duration);
            }

            // STATE MANAGEMENT
            const memoryStorage = {};
            function storageGet(k) { try { return window.localStorage.getItem(k); } catch(e) { return memoryStorage[k] || null; } }
            function storageSet(k, v) { try { window.localStorage.setItem(k, v); } catch(e) { memoryStorage[k] = v; } }

            const DEFAULT_STATE = {
                solvedIds: [],
                taskAttempts: {},   // { taskId: { attempts: 2, solved: true, lastTryDate: ts } }
                srsQueue: {},       // { taskId: { stage: 1, nextReview: ts, errorCount: 1 } }
                expertScores: {},   // { taskId: points }
                sprintHistory: [],  // [ { date, duration, score, pace, bottleneckNum } ]
                variantBestScores: {}, // { presetId: { testScore, raw, date } }
                selectedNum: 0,
                selectedFilter: 'all',
                streak: { count: 0, lastDate: '' },
                dailySolved: { date: '', count: 0 },
                theme: 'light',
                converterScores: {1:1,2:1,3:1,4:1,5:1,6:1,7:1,8:1,9:1,10:1,11:1,12:1, 13:2, 14:0, 15:2, 16:2, 17:0, 18:0, 19:0}
            };

            let state;
            try {
                const saved = JSON.parse(storageGet('termit_ege_liquid_state_v2'));
                state = saved ? Object.assign({}, DEFAULT_STATE, saved) : Object.assign({}, DEFAULT_STATE);
                if (!storageGet('termit_swiss_theme_v1')) {
                    state.theme = 'light';
                    storageSet('termit_swiss_theme_v1', '1');
                }
                if (!Array.isArray(state.solvedIds)) state.solvedIds = [];
                if (!state.taskAttempts || typeof state.taskAttempts !== 'object') state.taskAttempts = {};
                if (!state.srsQueue || typeof state.srsQueue !== 'object') state.srsQueue = {};
                if (!state.expertScores || typeof state.expertScores !== 'object') state.expertScores = {};
                if (!Array.isArray(state.sprintHistory)) state.sprintHistory = [];
                if (!state.variantBestScores || typeof state.variantBestScores !== 'object') state.variantBestScores = {};
                if (!state.converterScores || typeof state.converterScores !== 'object') state.converterScores = Object.assign({}, DEFAULT_STATE.converterScores);
                // Ephemeral filter UI state should always start fresh on app open
                state.selectedNum = 0;
                state.selectedFilter = 'all';
            } catch(e) {
                state = Object.assign({}, DEFAULT_STATE);
            }

            const PROGRESS_API_URL = 'https://termit-ege-bot.termit-ege-2026.workers.dev/api/progress';
            let serverSyncTimer = null;

            function syncProgressToServer(immediate = false) {
                if (!tg || !tg.initData) return;
                const doSend = () => {
                    try {
                        fetch(PROGRESS_API_URL, {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                                'X-Tg-Init-Data': tg.initData
                            },
                            body: JSON.stringify({ state }),
                            keepalive: true
                        }).catch(() => {});
                    } catch(e) {}
                };
                if (immediate) {
                    if (serverSyncTimer) { clearTimeout(serverSyncTimer); serverSyncTimer = null; }
                    doSend();
                } else {
                    if (serverSyncTimer) clearTimeout(serverSyncTimer);
                    serverSyncTimer = setTimeout(doSend, 500);
                }
            }

            function mergeCloudState(cloudData) {
                if (!cloudData || typeof cloudData !== 'object') return false;
                let changed = false;
                if (Array.isArray(cloudData.solvedIds)) {
                    const merged = Array.from(new Set([...(state.solvedIds || []), ...cloudData.solvedIds]));
                    if (merged.length !== (state.solvedIds || []).length) changed = true;
                    state.solvedIds = merged;
                }
                if (cloudData.taskAttempts && typeof cloudData.taskAttempts === 'object') {
                    state.taskAttempts = Object.assign({}, cloudData.taskAttempts, state.taskAttempts || {});
                    changed = true;
                }
                if (cloudData.srsQueue && typeof cloudData.srsQueue === 'object') {
                    state.srsQueue = Object.assign({}, cloudData.srsQueue, state.srsQueue || {});
                }
                if (cloudData.expertScores && typeof cloudData.expertScores === 'object') {
                    state.expertScores = Object.assign({}, cloudData.expertScores, state.expertScores || {});
                }
                if (cloudData.variantBestScores && typeof cloudData.variantBestScores === 'object') {
                    state.variantBestScores = Object.assign({}, cloudData.variantBestScores, state.variantBestScores || {});
                }
                if (Array.isArray(cloudData.sprintHistory) && cloudData.sprintHistory.length > (state.sprintHistory || []).length) {
                    state.sprintHistory = cloudData.sprintHistory;
                }
                if (cloudData.converterScores && typeof cloudData.converterScores === 'object' && !converterTouchedLocally) {
                    state.converterScores = Object.assign({}, state.converterScores, cloudData.converterScores);
                    try { renderConverter(); } catch(e) {}
                }
                if (changed) {
                    storageSet('termit_ege_liquid_state_v2', JSON.stringify(state));
                    updateDashboard();
                    try { renderNumStrip(); } catch(e) {}
                    try { renderTasks(); } catch(e) {}
                }
                return changed;
            }

            function saveState() {
                const serialized = JSON.stringify(state);
                storageSet('termit_ege_liquid_state_v2', serialized);
                if (tg && tg.CloudStorage && tg.CloudStorage.setItem && tg.isVersionAtLeast && tg.isVersionAtLeast('6.9')) {
                    try {
                        if (serialized.length < 4000) {
                            tg.CloudStorage.setItem('termit_state_v2', serialized, () => {});
                        } else {
                            const compact = JSON.stringify({
                                solvedIds: state.solvedIds,
                                expertScores: state.expertScores,
                                converterScores: state.converterScores,
                                sprintHistory: (state.sprintHistory || []).slice(-5)
                            });
                            if (compact.length < 4000) {
                                tg.CloudStorage.setItem('termit_core_state_v2', compact, () => {});
                            }
                        }
                    } catch(e) {
                        console.warn('CloudStorage save error:', e);
                    }
                }
                syncProgressToServer(false);
                updateDashboard();
            }

            document.addEventListener('visibilitychange', () => {
                if (document.visibilityState === 'hidden') syncProgressToServer(true);
            });
            window.addEventListener('pagehide', () => syncProgressToServer(true));

            // EXPORT & IMPORT PROGRESS
            window.exportProgressJSON = function() {
                const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(state, null, 2));
                const a = document.createElement('a');
                a.setAttribute("href", dataStr);
                a.setAttribute("download", `termit_ege_backup_${new Date().toISOString().slice(0,10)}.json`);
                document.body.appendChild(a);
                a.click();
                a.remove();
                playSuccessSound();
                showToast("Прогресс сохранён в файл бэкапа");
            };

            window.importProgressFile = function(file) {
                if (!file) return;
                const reader = new FileReader();
                reader.onload = function(e) {
                    try {
                        const imported = JSON.parse(e.target.result);
                        if (imported && (Array.isArray(imported.solvedIds) || imported.converterScores)) {
                            const allowedKeys = Object.keys(DEFAULT_STATE);
                            const cleanState = Object.assign({}, DEFAULT_STATE);
                            for (const k of allowedKeys) {
                                if (Object.prototype.hasOwnProperty.call(imported, k) && k !== '__proto__' && k !== 'constructor' && k !== 'prototype') {
                                    cleanState[k] = imported[k];
                                }
                            }
                            if (!Array.isArray(cleanState.solvedIds)) cleanState.solvedIds = [];
                            if (!Array.isArray(cleanState.sprintHistory)) cleanState.sprintHistory = [];
                            state = cleanState;
                            saveState();
                            playSuccessSound();
                            launchConfetti();
                            showToast("Прогресс успешно импортирован");
                            updateDashboard();
                            switchTab('dashboard');
                        } else {
                            throw new Error("Неверная структура данных бэкапа.");
                        }
                    } catch(err) {
                        playErrorSound();
                        showToast("Ошибка импорта: " + err.message);
                    }
                };
                reader.readAsText(file);
            };

            window.resetProgressConfirm = function() {
                if (confirm("Вы действительно хотите сбросить весь прогресс решения и статистику? Это действие необратимо.")) {
                    state = Object.assign({}, DEFAULT_STATE);
                    saveState();
                    showToast("Прогресс сброшен");
                    updateDashboard();
                }
            };

            // SLIDER NAV PILL
            function updateNavPill() {
                const nav = document.getElementById('mainNav');
                const pill = document.getElementById('navPill');
                const activeBtn = nav ? nav.querySelector('.nav-tab-btn.active') : null;
                if (!nav || !pill || !activeBtn) return;
                pill.style.width = `${activeBtn.offsetWidth}px`;
                pill.style.height = `${activeBtn.offsetHeight}px`;
                pill.style.transform = `translate3d(${activeBtn.offsetLeft}px, ${activeBtn.offsetTop}px, 0)`;
            }
            window.addEventListener('resize', updateNavPill, { passive: true });
            requestAnimationFrame(updateNavPill);

            // TASKS SCROLL-TO-TOP & RETURN-TO-POSITION BUTTON
            let savedTasksScrollY = 0;
            let tasksScrollAnimating = false;
            let tasksScrollAnimTimer = null;

            function updateTasksScrollBtn() {
                const btn = document.getElementById('btnTasksScrollToggle');
                const div = document.getElementById('tasksScrollDivider');
                const tasksSection = document.getElementById('tasks');
                if (!btn || !div || !tasksSection) return;
                const isTasksActive = tasksSection.classList.contains('active');
                if (!isTasksActive) {
                    btn.style.display = 'none';
                    div.style.display = 'none';
                    return;
                }
                if (tasksScrollAnimating) return;

                if (window.scrollY > 260) {
                    btn.style.display = 'flex';
                    div.style.display = 'block';
                    btn.classList.remove('is-return');
                    btn.title = 'Наверх';
                    btn.setAttribute('aria-label', 'Наверх');
                    btn.innerHTML = '<svg viewBox="0 0 24 24"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>';
                } else if (savedTasksScrollY > 0) {
                    btn.style.display = 'flex';
                    div.style.display = 'block';
                    btn.classList.add('is-return');
                    btn.title = 'Вернуться к месту';
                    btn.setAttribute('aria-label', 'Вернуться к месту');
                    btn.innerHTML = '<svg viewBox="0 0 24 24"><line x1="12" y1="5" x2="12" y2="19"/><polyline points="19 12 12 19 5 12"/></svg>';
                } else {
                    btn.style.display = 'none';
                    div.style.display = 'none';
                }
            }

            window.handleTasksScrollToggle = function() {
                const btn = document.getElementById('btnTasksScrollToggle');
                const div = document.getElementById('tasksScrollDivider');
                if (tasksScrollAnimTimer) { clearTimeout(tasksScrollAnimTimer); tasksScrollAnimTimer = null; }
                if (window.scrollY > 260) {
                    savedTasksScrollY = window.scrollY;
                    tasksScrollAnimating = true;
                    if (btn && div) {
                        btn.style.display = 'flex';
                        div.style.display = 'block';
                        btn.classList.add('is-return');
                        btn.title = 'Вернуться к месту';
                        btn.setAttribute('aria-label', 'Вернуться к месту');
                        btn.innerHTML = '<svg viewBox="0 0 24 24"><line x1="12" y1="5" x2="12" y2="19"/><polyline points="19 12 12 19 5 12"/></svg>';
                    }
                    window.scrollTo({ top: 0, behavior: 'smooth' });
                    tasksScrollAnimTimer = setTimeout(() => { tasksScrollAnimating = false; updateTasksScrollBtn(); }, 650);
                } else if (savedTasksScrollY > 0) {
                    const targetY = savedTasksScrollY;
                    savedTasksScrollY = 0;
                    tasksScrollAnimating = true;
                    window.scrollTo({ top: targetY, behavior: 'smooth' });
                    tasksScrollAnimTimer = setTimeout(() => { tasksScrollAnimating = false; updateTasksScrollBtn(); }, 650);
                }
            };

            window.addEventListener('scroll', updateTasksScrollBtn, { passive: true });

            // FRAME-RATE INDEPENDENT CONFETTI CANNON (60Hz / 120Hz ProMotion smooth)
            function launchConfetti() {
                if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
                const canvas = document.getElementById('confettiCanvas');
                if (!canvas) return;
                const ctx = canvas.getContext('2d');
                canvas.width = window.innerWidth;
                canvas.height = window.innerHeight;
                
                const count = window.innerWidth <= 680 ? 45 : 70;
                const particles = [];
                const colors = ['#1E3A8A', '#2563EB', '#15803D', '#B45309', '#B91C1C'];

                for (let i = 0; i < count; i++) {
                    particles.push({
                        x: canvas.width / 2,
                        y: canvas.height * 0.45,
                        vx: (Math.random() - 0.5) * 15,
                        vy: (Math.random() - 0.9) * 13,
                        size: Math.random() * 7 + 4,
                        color: colors[Math.floor(Math.random() * colors.length)],
                        rotation: Math.random() * Math.PI * 2,
                        rotSpeed: (Math.random() - 0.5) * 0.16,
                        life: 1
                    });
                }

                let animId;
                let lastTime = performance.now();
                function tick(now) {
                    const dt = Math.min((now - lastTime) / 16.666, 2.5);
                    lastTime = now;

                    ctx.clearRect(0, 0, canvas.width, canvas.height);
                    let active = 0;
                    for (let i = 0; i < particles.length; i++) {
                        const p = particles[i];
                        if (p.life > 0) {
                            active++;
                            p.x += p.vx * dt;
                            p.y += p.vy * dt;
                            p.vy += 0.42 * dt;
                            p.rotation += p.rotSpeed * dt;
                            p.life -= 0.016 * dt;

                            ctx.save();
                            ctx.translate(p.x, p.y);
                            ctx.rotate(p.rotation);
                            ctx.fillStyle = p.color;
                            ctx.globalAlpha = Math.max(0, p.life);
                            ctx.fillRect(-p.size * 0.5, -p.size * 0.3, p.size, p.size * 0.6);
                            ctx.restore();
                        }
                    }
                    if (active > 0) {
                        animId = requestAnimationFrame(tick);
                    } else {
                        cancelAnimationFrame(animId);
                        ctx.clearRect(0, 0, canvas.width, canvas.height);
                    }
                }
                animId = requestAnimationFrame(tick);
            }

            function animateCounter(el, target, duration = 450) {
                if (!el) return;
                const start = parseInt(el.textContent, 10) || 0;
                if (start === target) return;
                const startTime = performance.now();
                function step(currentTime) {
                    const elapsed = currentTime - startTime;
                    const progress = Math.min(elapsed / duration, 1);
                    const eased = 1 - Math.pow(1 - progress, 3);
                    el.textContent = Math.round(start + (target - start) * eased);
                    if (progress < 1) requestAnimationFrame(step);
                }
                requestAnimationFrame(step);
            }

            // NAVIGATION SWITCHER
            window.switchTab = function(tabId) {
                playClickSound();
                updateTelegramBackButton(tabId);
                document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
                let activeBtn = null;
                document.querySelectorAll('.nav-tab-btn').forEach(b => {
                    const isAct = b.getAttribute('data-tab') === tabId;
                    b.classList.toggle('active', isAct);
                    if (isAct) activeBtn = b;
                });
                const target = document.getElementById(tabId);
                if (target) target.classList.add('active');

                updateNavPill();
                requestAnimationFrame(() => {
                    updateNavPill();
                    if (activeBtn && activeBtn.scrollIntoView) {
                        activeBtn.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' });
                    }
                });
                window.scrollTo({ top: 0, behavior: 'smooth' });

                if (tabId === 'dashboard') updateDashboard();
                if (tabId === 'tasks') {
                    if (typeof reshuffleTasksOrder === 'function') reshuffleTasksOrder(false);
                    document.querySelectorAll('.filter-tag-btn').forEach(b => {
                        b.classList.toggle('active', b.getAttribute('data-filter') === state.selectedFilter);
                    });
                    renderNumStrip();
                    renderTasks();
                }
                if (tabId === 'sprint') renderSprintTab();
                if (tabId === 'variant') {
                    renderVariantPresets();
                    if (currentVariantTasks.length === 0) buildFullVariant('v1');
                }
                if (tabId === 'srs') renderSRS();
                if (tabId === 'converter') renderConverter();
                if (tabId !== 'tasks') savedTasksScrollY = 0;
                updateTasksScrollBtn();
            };

            // ==================== ADAPTIVE LEARNING & PREDICTED SCORE ====================
            function calculatePredictedScore() {
                let part1Raw = 0;
                for (let num = 1; num <= 12; num++) {
                    const tasksForNum = FIPI_TASKS.filter(t => t.num === num);
                    const solvedForNum = tasksForNum.filter(t => state.solvedIds.includes(t.id)).length;
                    if (solvedForNum > 0) part1Raw += 1;
                }

                // Gentleman Set (13, 15, 16)
                let gentlemanRaw = 0;
                [13, 15, 16].forEach(num => {
                    const maxPts = MAX_POINTS[num];
                    const tasksForNum = FIPI_TASKS.filter(t => t.num === num);
                    let bestForNum = 0;
                    tasksForNum.forEach(t => {
                        if (state.expertScores && state.expertScores[t.id] !== undefined) {
                            bestForNum = Math.max(bestForNum, state.expertScores[t.id]);
                        } else if (state.solvedIds.includes(t.id)) {
                            bestForNum = maxPts;
                        }
                    });
                    gentlemanRaw += Math.min(maxPts, bestForNum);
                });

                // Advanced Set (14, 17, 18, 19)
                let advancedRaw = 0;
                [14, 17, 18, 19].forEach(num => {
                    const maxPts = MAX_POINTS[num];
                    const tasksForNum = FIPI_TASKS.filter(t => t.num === num);
                    let bestForNum = 0;
                    tasksForNum.forEach(t => {
                        if (state.expertScores && state.expertScores[t.id] !== undefined) {
                            bestForNum = Math.max(bestForNum, state.expertScores[t.id]);
                        } else if (state.solvedIds.includes(t.id)) {
                            bestForNum = Math.max(bestForNum, 1);
                        }
                    });
                    advancedRaw += Math.min(maxPts, bestForNum);
                });

                const totalRaw = Math.min(32, part1Raw + gentlemanRaw + advancedRaw);
                const testScore = SCORE_SCALE[totalRaw] || 0;

                return {
                    testScore,
                    totalRaw,
                    part1Raw,
                    gentlemanRaw,
                    advancedRaw
                };
            }

            // ==================== DASHBOARD & HEATMAP ====================
            function updateDashboard() {
                const srsCount = Object.keys(state.srsQueue).length;
                const solvedEl = document.getElementById('solvedCount');
                if (solvedEl) solvedEl.textContent = state.solvedIds.length;
                const solvedMob = document.getElementById('solvedCountMob');
                if (solvedMob) solvedMob.textContent = state.solvedIds.length;
                const dashSolvedEl = document.getElementById('dashSolvedTotal');
                if (dashSolvedEl) dashSolvedEl.textContent = state.solvedIds.length;
                const srsDueEl = document.getElementById('srsDueCount');
                if (srsDueEl) srsDueEl.textContent = srsCount;
                
                const srsBadge = document.getElementById('navSrsBadge');
                if (srsBadge) {
                    srsBadge.textContent = srsCount;
                    srsBadge.classList.toggle('visible', srsCount > 0);
                }

                const totalTasksEl = document.getElementById('totalTasksCount');
                if (totalTasksEl) totalTasksEl.textContent = String(FIPI_TASKS.length);

                // Predicted score calculation
                const pred = calculatePredictedScore();
                animateCounter(document.getElementById('dashScore'), pred.testScore);
                
                const headerScore = document.getElementById('headerScoreVal');
                if (headerScore) headerScore.textContent = pred.testScore;
                const headerScoreMob = document.getElementById('headerScoreValMob');
                if (headerScoreMob) headerScoreMob.textContent = pred.testScore;

                const progressEl = document.getElementById('goalProgress');
                if (progressEl) progressEl.style.width = `${Math.min(100, pred.testScore)}%`;

                // Breakdown elements
                const bd1 = document.getElementById('bdPart1');
                if (bd1) bd1.textContent = `${pred.part1Raw} / 12`;
                const bdG = document.getElementById('bdGentleman');
                if (bdG) bdG.textContent = `${pred.gentlemanRaw} / 6`;
                const bdA = document.getElementById('bdAdvanced');
                if (bdA) bdA.textContent = `${pred.advancedRaw} / 14`;

                // Status tag & advice
                const statusTag = document.getElementById('dashScoreStatus');
                const adviceText = document.getElementById('dashAdviceText');
                if (statusTag) {
                    if (pred.testScore >= 84) {
                        statusTag.textContent = 'Топ-ВУЗ (84+)';
                        statusTag.style.color = 'var(--success)';
                        if (adviceText) adviceText.innerHTML = `Великолепно! Прогноз: <strong>${pred.testScore} баллов</strong>. Отработайте пункт 19(в) и параметры №18 до совершенства.`;
                    } else if (pred.testScore >= 78) {
                        statusTag.textContent = 'Джентльмен (82 б.)';
                        statusTag.style.color = 'var(--accent-text)';
                        if (adviceText) adviceText.innerHTML = `Прогноз: <strong>${pred.testScore} баллов</strong>. До заветных 84+ осталось взять +1 балл в №14(а) или №19(а)!`;
                    } else if (pred.testScore >= 70) {
                        statusTag.textContent = 'Часть 1 закрыта';
                        statusTag.style.color = 'var(--warning)';
                        if (adviceText) adviceText.innerHTML = `Прогноз: <strong>${pred.testScore} баллов</strong>. Подключайте джентльменский набор: №13 (уравнения), №15 (неравенства), №16 (экономику)!`;
                    } else {
                        statusTag.textContent = 'Базовый уровень';
                        statusTag.style.color = 'var(--text-sub)';
                        if (adviceText) adviceText.innerHTML = `Прогноз: <strong>${pred.testScore} баллов</strong>. Сфокусируйтесь на ликвидации ошибок в номерах 1–12 через Спринт!`;
                    }
                }

                // Accuracy calculation
                let totalAttempts = 0;
                let solvedAttempts = 0;
                Object.values(state.taskAttempts).forEach(att => {
                    totalAttempts += (att.attempts || 1);
                    if (att.solved) solvedAttempts++;
                });
                const acc = totalAttempts > 0 ? Math.round((solvedAttempts / totalAttempts) * 100) : 100;
                const accEl = document.getElementById('accuracyStat');
                if (accEl) accEl.textContent = `${acc}%`;

                // Sprint average pace
                const paceEl = document.getElementById('sprintAvgPace');
                if (paceEl) {
                    if (state.sprintHistory.length > 0) {
                        const last = state.sprintHistory[state.sprintHistory.length - 1];
                        paceEl.textContent = `${last.pace} / зад (${last.score}/12)`;
                    } else {
                        paceEl.textContent = 'Ещё не пройден';
                    }
                }

                // Render Heatmap
                renderHeatmap();
                updateStreakUI();
            }

            function getTodayISO() {
                return new Date().toISOString().slice(0, 10);
            }

            function getYesterdayISO() {
                return new Date(Date.now() - 86400000).toISOString().slice(0, 10);
            }

            function recordDailySolveProgress() {
                const today = getTodayISO();
                const yesterday = getYesterdayISO();
                if (!state.dailySolved || state.dailySolved.date !== today) {
                    state.dailySolved = { date: today, count: 0 };
                }
                state.dailySolved.count += 1;

                if (!state.streak) state.streak = { count: 0, lastDate: '' };
                if (state.streak.lastDate !== today) {
                    if (state.streak.lastDate === yesterday) {
                        state.streak.count = (state.streak.count || 0) + 1;
                    } else {
                        state.streak.count = 1;
                    }
                    state.streak.lastDate = today;
                }
            }

            function updateStreakUI() {
                const today = getTodayISO();
                const yesterday = getYesterdayISO();
                const badge = document.getElementById('streakBadge');
                const goalTxt = document.getElementById('dailyGoalText');
                const goalFill = document.getElementById('dailyGoalFill');
                let streakCount = (state.streak && state.streak.count) ? state.streak.count : 0;
                if (state.streak && state.streak.lastDate && state.streak.lastDate !== today && state.streak.lastDate !== yesterday) {
                    streakCount = 0;
                }
                const doneToday = (state.dailySolved && state.dailySolved.date === today) ? state.dailySolved.count : 0;
                if (badge) badge.textContent = `${streakCount} дн.`;
                const hStreak = document.getElementById('headerStreakVal');
                if (hStreak) hStreak.textContent = `${streakCount} дн.`;
                if (goalTxt) goalTxt.textContent = `${doneToday} / 5 задач`;
                if (goalFill) goalFill.style.width = `${Math.min(100, Math.round((doneToday / 5) * 100))}%`;
            }

            window.toggleAppTheme = function() {
                const cur = state.theme === 'dark' ? 'dark' : 'light';
                state.theme = cur === 'light' ? 'dark' : 'light';
                applyAppTheme();
                saveState();
                playClickSound();
            };

            function applyAppTheme() {
                const isLight = state.theme !== 'dark';
                document.documentElement.setAttribute('data-theme', isLight ? 'light' : 'dark');
                const meta = document.getElementById('metaThemeColor');
                if (meta) meta.setAttribute('content', isLight ? '#F5F8FC' : '#0D111A');
                if (tg) {
                    try {
                        if (tg.setHeaderColor) tg.setHeaderColor(isLight ? '#F5F8FC' : '#0D111A');
                        if (tg.setBackgroundColor) tg.setBackgroundColor(isLight ? '#F5F8FC' : '#0D111A');
                    } catch(e) {}
                }
                const icon = document.getElementById('themeIcon');
                if (icon) {
                    icon.innerHTML = isLight
                        ? '<svg class="ui-icon" viewBox="0 0 24 24"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>'
                        : '<svg class="ui-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>';
                }
                if (typeof syncScratchpadTheme === 'function') syncScratchpadTheme(isLight);
            }

            window.openImageZoom = function(el) {
                const modal = document.getElementById('imgZoomModal');
                const body = document.getElementById('imgZoomBody');
                if (!modal || !body || !el) return;
                body.innerHTML = el.outerHTML;
                modal.classList.add('open');
                triggerHaptic('light');
            };

            window.closeImageZoom = function() {
                const modal = document.getElementById('imgZoomModal');
                if (modal) modal.classList.remove('open');
            };

            document.addEventListener('click', (e) => {
                const figTarget = e.target.closest('.figure-box svg, .figure-box img');
                if (figTarget && !e.target.closest('.img-zoom-overlay')) {
                    openImageZoom(figTarget);
                }
            });

            let myReferralLink = '';
            let userHasPro = false;
            let freeSprintsUsed = 0;
            let nextFreeSprintAt = 0;
            try {
                const lastSp = Number(storageGet('termit_last_free_sprint_ms') || 0);
                if (lastSp > 0) nextFreeSprintAt = lastSp + 48 * 3600 * 1000;
            } catch(e) {}

            window.trackAnalyticsEvent = function(event, meta = '') {
                if (!tg || !tg.initData) return;
                try {
                    fetch('https://termit-ege-bot.termit-ege-2026.workers.dev/api/analytics/event', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-Tg-Init-Data': tg.initData
                        },
                        body: JSON.stringify({ event, meta }),
                        keepalive: true
                    }).catch(() => {});
                } catch(e) {}
            }

            const FREE_TASK_IDS = new Set();
            const freeDayIndex = Math.floor(Date.now() / 86400000);
            for (let num = 1; num <= 19; num++) {
                const sortedForNum = FIPI_TASKS.filter(t => t.num === num).sort((a, b) => a.id - b.id);
                if (sortedForNum.length === 0) continue;
                if (num <= 12) {
                    // 10 rotating tasks per day for Part 1 (updates every 24h)
                    const count = Math.min(10, sortedForNum.length);
                    const startIdx = (freeDayIndex * 10) % sortedForNum.length;
                    for (let k = 0; k < count; k++) {
                        FREE_TASK_IDS.add(sortedForNum[(startIdx + k) % sortedForNum.length].id);
                    }
                } else {
                    // 3 fixed tasks for Part 2 (never rotate)
                    sortedForNum.slice(0, 3).forEach(t => FREE_TASK_IDS.add(t.id));
                }
            }

            function formatSprintCooldownMsg() {
                const remMs = Math.max(0, nextFreeSprintAt - Date.now());
                if (remMs <= 0) return '';
                const remHours = Math.ceil(remMs / 3600000);
                let timeLabel = '2 дня';
                if (remHours >= 36) timeLabel = '2 дня';
                else if (remHours >= 24) timeLabel = `1 дн. ${remHours - 24} ч`;
                else if (remHours >= 1) timeLabel = `${remHours} ч`;
                else timeLabel = `${Math.max(1, Math.ceil(remMs / 60000))} мин`;
                return `Следующий бесплатный спринт через ${timeLabel} или прямо сейчас в PRO`;
            }
            window.formatSprintCooldownMsg = formatSprintCooldownMsg;

            window.openProModal = function(reason = '', gateName = '') {
                const modal = document.getElementById('proModal');
                const rEl = document.getElementById('proModalReason');
                if (rEl) {
                    rEl.textContent = reason || 'На базовом уровне открыты 10 задач 1-й части в день, 3 задачи 2-й части и Спринт раз в 2 дня. Подсказки и разборы — в PRO.';
                }
                if (modal) modal.classList.add('open');
                triggerHaptic('medium');
                trackAnalyticsEvent('pro_modal_open', gateName || 'manual');
            };

            window.closeProModal = function() {
                const modal = document.getElementById('proModal');
                if (modal) modal.classList.remove('open');
            };

            window.openBotForPro = function() {
                trackAnalyticsEvent('pro_cta_click', 'modal_bot_btn');
                const botUrl = 'https://t.me/Terrmitege_bot';
                if (tg && tg.openTelegramLink) tg.openTelegramLink(botUrl);
                else window.open(botUrl, '_blank');
                if (tg && tg.close) {
                    try { tg.close(); } catch(e) {}
                }
            };

            function verifiedReferralLink(value) {
                try {
                    const url = new URL(value);
                    const bot = url.pathname.split('/').filter(Boolean)[0];
                    const token = url.searchParams.get('start') || url.searchParams.get('startapp');
                    return url.protocol === 'https:' && url.hostname === 't.me' &&
                        bot?.toLowerCase() === 'terrmitege_bot' && token?.trim() ? url.href : '';
                } catch (e) { return ''; }
            }
            let referralLoading = false;
            window.shareReferralInvite = async function() {
                triggerHaptic('medium');
                if (!tg?.initData) {
                    showToast('Персональная ссылка доступна при открытии приложения в Telegram.');
                    return;
                }
                if (!myReferralLink) {
                    if (referralLoading) { showToast('Загружаем персональную ссылку…'); return; }
                    referralLoading = true;
                    showToast('Загружаем персональную ссылку…');
                    const controller = new AbortController();
                    const timer = setTimeout(() => controller.abort(), 12000);
                    try {
                        const response = await fetch(PROGRESS_API_URL, {
                            headers: { 'X-Tg-Init-Data': tg.initData }, cache: 'no-store', signal: controller.signal
                        });
                        if (!response.ok) throw new Error('Referral unavailable');
                        const data = await response.json();
                        myReferralLink = verifiedReferralLink(data?.subscription?.ref_link) || myReferralLink;
                        if (!myReferralLink) throw new Error('Referral missing');
                        showToast('Ссылка готова. Нажмите «Пригласить» ещё раз.');
                    } catch (e) {
                        showToast(myReferralLink ? 'Ссылка готова. Нажмите «Пригласить» ещё раз.' : 'Не удалось получить ссылку. Попробуйте ещё раз.');
                    } finally { clearTimeout(timer); referralLoading = false; }
                    return;
                }
                const txt = 'Готовься к профильному ЕГЭ по математике в TERMIT ЕГЭ — 1224 задания!';
                const shareUrl = `https://t.me/share/url?url=${encodeURIComponent(myReferralLink)}&text=${encodeURIComponent(txt)}`;
                if (tg.openTelegramLink) tg.openTelegramLink(shareUrl);
                else window.open(shareUrl, '_blank', 'noopener,noreferrer');
            };

            window.loadLeaderboard = function(manual = false) {
                const listEl = document.getElementById('leaderboardList');
                if (!listEl) return;
                if (manual) listEl.innerHTML = '<div class="lb-empty">Обновляю рейтинг...</div>';
                const hdrs = (tg && tg.initData) ? { 'X-Tg-Init-Data': tg.initData } : {};
                fetch('https://termit-ege-bot.termit-ege-2026.workers.dev/api/leaderboard', { headers: hdrs })
                    .then(r => r.ok ? r.json() : { ok: false, status: r.status })
                    .then(res => {
                        if (!res || !res.ok || !Array.isArray(res.top) || res.top.length === 0) {
                            const emptyMsg = (res && res.status === 401)
                                ? 'Рейтинг участников доступен при открытии приложения внутри Telegram.'
                                : (res?.ok && Array.isArray(res.top) && res.top.length === 0)
                                    ? 'Пока нет участников в рейтинге — решите первую задачу.'
                                    : 'Не удалось загрузить рейтинг. Попробуйте ещё раз.';
                            listEl.innerHTML = `<div class="lb-empty">${emptyMsg}</div>`;
                            return;
                        }
                        let html = res.top.map(u => {
                            const rankStr = String(u.rank).padStart(2, '0');
                            return `
                            <div class="lb-row ${u.is_me ? 'me' : ''}">
                                <div style="display:flex; align-items:center; gap:8px; min-width:0;">
                                    <span class="lb-rank ${u.rank <= 3 ? 'top' : ''}">${rankStr}</span>
                                    <strong style="color:var(--text-main); font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escapeHTML(u.name)}${u.is_me ? ' (вы)' : ''}</strong>
                                </div>
                                <div style="display:flex; align-items:center; gap:10px; font-family:'JetBrains Mono', monospace; font-size:12px; flex-shrink:0;">
                                    ${u.streak > 0 ? `<span style="color:var(--warning);">${u.streak} дн.</span>` : ''}
                                    <span style="color:var(--accent-text); font-weight:600;">${u.solved} зад.</span>
                                </div>
                            </div>
                        `;
                        }).join('');
                        if (res.me && res.me.rank > 10) {
                            html += `<div class="lb-row me" style="margin-top:6px;"><div style="display:flex; align-items:center; gap:8px;"><span class="lb-rank top">${String(res.me.rank).padStart(2, '0')}</span><strong style="color:var(--text-main); font-weight:600;">${escapeHTML(res.me.name)} (вы)</strong></div><span style="font-family:'JetBrains Mono', monospace; color:var(--accent-text); font-weight:600; font-size:12px;">${res.me.solved} зад.</span></div>`;
                        }
                        listEl.innerHTML = html;
                    })
                    .catch(() => {
                        listEl.innerHTML = '<div class="lb-empty">Не удалось загрузить рейтинг. Проверьте подключение.</div>';
                    });
            };

            let heatmapFilter = 'all';

            window.setHeatmapFilter = function(filterKey) {
                heatmapFilter = filterKey || 'all';
                document.querySelectorAll('#heatmapFilterRow .heatmap-filter-btn').forEach(btn => {
                    btn.classList.toggle('active', btn.getAttribute('data-hm-filter') === heatmapFilter);
                });
                renderHeatmap();
            };

            function renderHeatmap() {
                const container = document.getElementById('dashHeatmap');
                if (!container) return;

                let html = '';
                for (let num = 1; num <= 19; num++) {
                    const tasksForNum = FIPI_TASKS.filter(t => t.num === num);
                    const totalCount = tasksForNum.length;
                    const solvedCount = tasksForNum.filter(t => state.solvedIds.includes(t.id)).length;
                    const pct = totalCount > 0 ? Math.round((solvedCount / totalCount) * 100) : 0;

                    if (heatmapFilter === 'in_progress' && (pct <= 0 || pct >= 80)) continue;
                    if (heatmapFilter === 'done' && pct < 80) continue;
                    if (heatmapFilter === 'zero' && pct !== 0) continue;

                    const barColor = pct >= 80 ? 'var(--success)' : pct >= 30 ? 'var(--warning)' : 'var(--accent)';
                    const pctHtml = pct >= 80
                        ? `<span style="color: var(--success); font-weight: 700;">✓ ${pct}%</span>`
                        : `<span style="color: var(--text-sub);">${pct}%</span>`;

                    const ptsBadge = num <= 12 ? '1 б.' : `${MAX_POINTS[num]} б.`;
                    const topicShort = TOPIC_NAMES[num] || `Задание ${num}`;

                    html += `
                        <div class="heatmap-tile" onclick="openTasksForNumber(${num})" title="Нажмите, чтобы тренировать №${num}">
                            <div>
                                <div class="heatmap-top">
                                    <span class="heatmap-num">№${num}</span>
                                    <span class="heatmap-pts">${ptsBadge}</span>
                                </div>
                                <div class="heatmap-topic">${topicShort}</div>
                            </div>
                            <div>
                                <div class="heatmap-stat">
                                    <span>${solvedCount} / ${totalCount}</span>
                                    ${pctHtml}
                                </div>
                                <div class="heatmap-bar-track">
                                    <div class="heatmap-bar-fill" style="width: ${pct}%; background: ${barColor};"></div>
                                </div>
                            </div>
                        </div>
                    `;
                }
                if (!html) {
                    html = `<div style="grid-column: 1 / -1; text-align: center; padding: 18px 10px; font-size: 13px; color: var(--text-sub);">Пока нет номеров в этой категории</div>`;
                }
                container.innerHTML = html;
            }

            let tasksVisibleLimit = 25;
            let taskSearchQuery = '';
            let weakSpotsNums = null;

            window.handleTaskSearchInput = function(val) {
                taskSearchQuery = String(val || '').trim().toLowerCase();
                const clr = document.getElementById('taskSearchClear');
                if (clr) clr.style.display = taskSearchQuery ? 'block' : 'none';
                tasksVisibleLimit = 25;
                renderTasks();
            };

            window.clearTaskSearch = function() {
                const inp = document.getElementById('taskSearchInput');
                if (inp) inp.value = '';
                handleTaskSearchInput('');
            };

            window.startWeakSpotsTraining = function() {
                const stats = [];
                for (let num = 1; num <= 19; num++) {
                    const arr = FIPI_TASKS.filter(t => t.num === num);
                    const solved = arr.filter(t => state.solvedIds.includes(t.id)).length;
                    const pct = arr.length > 0 ? solved / arr.length : 1;
                    stats.push({ num, pct });
                }
                stats.sort((a, b) => a.pct - b.pct);
                weakSpotsNums = stats.slice(0, 3).map(x => x.num);
                state.selectedNum = 0;
                state.selectedFilter = 'unsolved';
                document.querySelectorAll('.filter-tag-btn').forEach(b => {
                    b.classList.toggle('active', b.getAttribute('data-filter') === 'unsolved');
                });
                tasksVisibleLimit = 25;
                switchTab('tasks');
                showToast(`Подобраны слабые номера: №${weakSpotsNums.join(', №')}`);
            };

            window.openTasksForNumber = function(num) {
                weakSpotsNums = null;
                taskSearchQuery = '';
                const sInp = document.getElementById('taskSearchInput');
                if (sInp) sInp.value = '';
                const sClr = document.getElementById('taskSearchClear');
                if (sClr) sClr.style.display = 'none';
                state.selectedNum = num;
                if (['part1', 'gentleman', 'hard'].includes(state.selectedFilter)) {
                    state.selectedFilter = 'all';
                }
                document.querySelectorAll('.filter-tag-btn').forEach(b => {
                    b.classList.toggle('active', b.getAttribute('data-filter') === state.selectedFilter);
                });
                tasksVisibleLimit = 25;
                switchTab('tasks');
            };

            // ==================== TASKS TAB ====================
            function renderNumStrip() {
                const strip = document.getElementById('numStrip');
                if (!strip) return;
                let html = `<button type="button" class="num-btn ${state.selectedNum === 0 ? 'active' : ''}" onclick="selectTaskNumber(0)">Все (${FIPI_TASKS.length})</button>`;
                for (let i = 1; i <= 19; i++) {
                    const count = FIPI_TASKS.filter(t => t.num === i).length;
                    const solved = FIPI_TASKS.filter(t => t.num === i && state.solvedIds.includes(t.id)).length;
                    html += `
                        <button type="button" class="num-btn ${state.selectedNum === i ? 'active' : ''}" onclick="selectTaskNumber(${i})">
                            №${i} ${solved > 0 ? `(${solved}/${count})` : `(${count})`}
                        </button>
                    `;
                }
                strip.innerHTML = html;
                if (state.selectedNum > 0) {
                    const activeNumBtn = strip.querySelector('.num-btn.active');
                    if (activeNumBtn && activeNumBtn.scrollIntoView) {
                        requestAnimationFrame(() => activeNumBtn.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' }));
                    }
                }
            }

            window.selectTaskNumber = function(num) {
                weakSpotsNums = null;
                state.selectedNum = num;
                if (num > 0) {
                    const f = state.selectedFilter;
                    const mismatch =
                        (f === 'part1' && num > 12) ||
                        (f === 'gentleman' && ![13, 15, 16].includes(num)) ||
                        (f === 'hard' && ![14, 17, 18, 19].includes(num));
                    if (mismatch) {
                        state.selectedFilter = 'all';
                        document.querySelectorAll('.filter-tag-btn').forEach(b => {
                            b.classList.toggle('active', b.getAttribute('data-filter') === 'all');
                        });
                    }
                }
                tasksVisibleLimit = 25;
                renderNumStrip();
                renderTasks();
            };

            // Filter tags
            document.querySelectorAll('.filter-tag-btn').forEach(btn => {
                btn.addEventListener('click', () => {
                    weakSpotsNums = null;
                    document.querySelectorAll('.filter-tag-btn').forEach(b => b.classList.remove('active'));
                    btn.classList.add('active');
                    state.selectedFilter = btn.getAttribute('data-filter');
                    if (state.selectedNum > 0) {
                        const f = state.selectedFilter;
                        const mismatch =
                            (f === 'part1' && state.selectedNum > 12) ||
                            (f === 'gentleman' && ![13, 15, 16].includes(state.selectedNum)) ||
                            (f === 'hard' && ![14, 17, 18, 19].includes(state.selectedNum));
                        if (mismatch) {
                            state.selectedNum = 0;
                            renderNumStrip();
                        }
                    }
                    tasksVisibleLimit = 25;
                    renderTasks();
                });
            });

            window.resetTaskFilters = function() {
                weakSpotsNums = null;
                taskSearchQuery = '';
                const sInp = document.getElementById('taskSearchInput');
                if (sInp) sInp.value = '';
                const sClr = document.getElementById('taskSearchClear');
                if (sClr) sClr.style.display = 'none';
                state.selectedNum = 0;
                state.selectedFilter = 'all';
                document.querySelectorAll('.filter-tag-btn').forEach(b => {
                    b.classList.toggle('active', b.getAttribute('data-filter') === 'all');
                });
                tasksVisibleLimit = 25;
                renderNumStrip();
                renderTasks();
            };

            let sessionTaskOrder = {};
            let lastTaskShuffleMs = 0;
            function reshuffleTasksOrder(force = false) {
                const now = Date.now();
                if (!force && lastTaskShuffleMs && (now - lastTaskShuffleMs < 60000)) return;
                lastTaskShuffleMs = now;
                sessionTaskOrder = {};
                FIPI_TASKS.forEach(t => { sessionTaskOrder[t.id] = Math.random(); });
            }
            reshuffleTasksOrder(true);

            function renderTasks() {
                const list = document.getElementById('taskList');
                if (!list) return;

                let filtered = FIPI_TASKS.slice();

                if (weakSpotsNums && weakSpotsNums.length > 0) {
                    filtered = filtered.filter(t => weakSpotsNums.includes(t.num));
                } else if (state.selectedNum > 0) {
                    filtered = filtered.filter(t => t.num === state.selectedNum);
                }

                if (taskSearchQuery) {
                    filtered = filtered.filter(t =>
                        (t.text && t.text.toLowerCase().includes(taskSearchQuery)) ||
                        (t.topic && t.topic.toLowerCase().includes(taskSearchQuery)) ||
                        (t.solution && t.solution.toLowerCase().includes(taskSearchQuery)) ||
                        String(t.id).includes(taskSearchQuery)
                    );
                }

                if (state.selectedFilter === 'part1') {
                    filtered = filtered.filter(t => t.part === 1);
                } else if (state.selectedFilter === 'gentleman') {
                    filtered = filtered.filter(t => [13, 15, 16].includes(t.num));
                } else if (state.selectedFilter === 'hard') {
                    filtered = filtered.filter(t => [14, 17, 18, 19].includes(t.num));
                } else if (state.selectedFilter === 'unsolved') {
                    filtered = filtered.filter(t => !state.solvedIds.includes(t.id));
                }

                if (filtered.length === 0) {
                    const isUnsolvedOnly = state.selectedFilter === 'unsolved' && !taskSearchQuery;
                    list.innerHTML = `
                        <div class="card" style="text-align: center; padding: 32px 20px;">
                            <div style="display:inline-flex; align-items:center; justify-content:center; width:40px; height:40px; border-radius:4px; background:var(--success-bg); border:1px solid var(--success-border); color:var(--success); margin-bottom:12px;">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>
                            </div>
                            <h3 style="font-size: 16px; font-weight: 600; color: var(--text-main); margin-bottom: 6px;">${isUnsolvedOnly ? 'Все задачи этого раздела решены' : 'По этому фильтру задач нет'}</h3>
                            <p style="color: var(--text-muted); font-size: 13.5px; margin-bottom: 14px;">${isUnsolvedOnly ? 'Выберите другой номер или посмотрите решённые задания.' : 'Нажмите ниже, чтобы сбросить фильтр и показать доступные задания.'}</p>
                            <button type="button" class="btn btn-primary" onclick="resetTaskFilters()">Показать все задания</button>
                        </div>
                    `;
                    return;
                }

                // Keep free tasks first for Base, unsolved before solved, and shuffle within each group
                const solvedSet = new Set(state.solvedIds || []);
                filtered.sort((a, b) => {
                    if (!userHasPro) {
                        const aFree = FREE_TASK_IDS.has(a.id) ? 0 : 1;
                        const bFree = FREE_TASK_IDS.has(b.id) ? 0 : 1;
                        if (aFree !== bFree) return aFree - bFree;
                    }
                    const aSolved = solvedSet.has(a.id) ? 1 : 0;
                    const bSolved = solvedSet.has(b.id) ? 1 : 0;
                    if (aSolved !== bSolved) return aSolved - bSolved;
                    return (sessionTaskOrder[a.id] ?? 0) - (sessionTaskOrder[b.id] ?? 0);
                });

                const visibleTasks = filtered.slice(0, tasksVisibleLimit);
                let html = visibleTasks.map(t => createTaskHTML(t)).join('');
                if (filtered.length > visibleTasks.length) {
                    const remaining = filtered.length - visibleTasks.length;
                    const step = Math.min(25, remaining);
                    html += `
                        <div style="text-align: center; padding: 14px 0 24px;">
                            <button type="button" class="btn btn-primary" onclick="loadMoreTasks()" style="width: 100%; max-width: 360px; padding: 12px 18px;">
                                Показать ещё ${step} (показано ${visibleTasks.length} из ${filtered.length})
                            </button>
                        </div>
                    `;
                }
                list.innerHTML = html;
            }

            window.loadMoreTasks = function() {
                tasksVisibleLimit += 25;
                renderTasks();
            };

            // GLOBAL VARIANT SESSION TRACKING
            let variantAnswers = {};
            let variantPart2Answers = {};
            let variantPart2Scores = {};
            let variantStartTime = null;

            function wrapFigureSVG(figSVG, extraClass = 'task-svg') {
                if (!figSVG) return '';
                const trimmed = figSVG.trim();
                if (trimmed.startsWith('<div') || trimmed.startsWith('<img')) {
                    return trimmed;
                }
                if (trimmed.startsWith('<svg')) {
                    if (/class="/.test(trimmed)) {
                        return trimmed.replace(/class="([^"]*)"/, `class="$1 ${extraClass} grid-graph-svg"`);
                    }
                    return trimmed.replace('<svg', `<svg class="${extraClass} grid-graph-svg"`);
                }
                return `<svg viewBox="0 0 320 180" class="${extraClass}">${trimmed}</svg>`;
            }

            /** Renders task diagram/image box with scratchpad transfer control when task has a figure. */
            function renderTaskFigureHTML(taskId, boxId = '') {
                const figSVG = FIGURES[taskId] || '';
                if (!figSVG) return '';
                const idAttr = boxId ? ` id="${boxId}"` : '';
                return `
                    <div class="figure-box"${idAttr}>
                        ${wrapFigureSVG(figSVG, 'task-svg')}
                        <div class="figure-controls">
                            <button type="button" class="btn-fig-tool btn-transfer-fig" onclick="transferFigureToScratchpad(${taskId})">Перенести в черновик</button>
                        </div>
                    </div>
                `;
            }

            function createTaskHTML(t) {
                const isLocked = !userHasPro && !FREE_TASK_IDS.has(t.id);
                if (isLocked) {
                    const plainPreview = String(t.text || '').replace(/<[^>]+>/g, ' ').replace(/\\s+/g, ' ').trim().slice(0, 95);
                    const lockReason = t.part === 1
                        ? 'На базовом уровне открыты 10 задач каждого номера на 24 часа (обновляются ежедневно). С PRO доступны все 1022 задания ФИПИ.'
                        : 'На базовом уровне открыты 3 фиксированные задачи каждого номера 2-й части. Все задания 2-й части доступны в PRO.';
                    const gateTag = t.part === 1 ? 'part1_daily_10' : 'part2_limit_3';
                    return `
                        <div class="task-card" id="taskCard-${t.id}">
                            <div class="task-meta">
                                <span class="tag ${t.part === 2 ? 'tag-part2' : ''}">№${t.num} — ${t.topic}</span>
                                <span class="tag tag-part2">
                                    <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                                    PRO
                                </span>
                            </div>
                            <div class="task-text" style="color: var(--text-muted); margin-bottom: 12px;">
                                ${escapeHTML(plainPreview)}...
                            </div>
                            <button type="button" class="btn btn-primary btn-full" onclick="trackAnalyticsEvent('limit_hit','${gateTag}'); openProModal('${lockReason}', '${gateTag}')">
                                Открыть в PRO
                            </button>
                        </div>
                    `;
                }
                const isSolved = state.solvedIds.includes(t.id);
                const figHTML = renderTaskFigureHTML(t.id, `figbox-${t.id}`);

                // Step-by-Step Solver steps (sequential real steps + final answer)
                const rawSteps = Array.isArray(t.steps) && t.steps.length
                    ? t.steps.slice()
                    : (t.solution ? t.solution.split(/<\/p>\s*<p>|<br\s*\/?>/i).map(s => s.replace(/<\/?p>/gi, '').trim()).filter(Boolean) : []);
                const stepBodies = rawSteps.slice();
                stepBodies.push(`<strong>Эталонный ответ ФИПИ:</strong> <strong>${t.answer}</strong>`);
                const stepsHtmlItems = stepBodies.map((body, idx) => {
                    const hasStepPrefix = /^\s*(?:<b>)?Шаг\s*\d+/i.test(body);
                    const isLast = idx === stepBodies.length - 1;
                    const title = isLast
                        ? `Шаг ${idx + 1}: Ответ и проверка`
                        : (hasStepPrefix ? `Шаг ${idx + 1}` : `Шаг ${idx + 1}: Решение`);
                    return `
                        <div class="step-item${idx === 0 ? ' visible' : ''}" id="step-${t.id}-${idx + 1}">
                            <div class="step-title">${title}</div>
                            <div class="step-body">${body}</div>
                        </div>`;
                }).join('');
                const hasMoreSteps = stepBodies.length > 1;
                const stepSolverHTML = `
                    <div class="step-solver-box" id="stepbox-${t.id}">
                        <div class="step-solver-header">
                            <span>Пошаговое решение (${stepBodies.length} шага)</span>
                            <button type="button" class="icon-btn" onclick="toggleStepSolver(${t.id})" aria-label="Закрыть" style="width:24px; height:24px;">
                                <svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                            </button>
                        </div>
                        ${stepsHtmlItems}
                        ${hasMoreSteps ? `
                        <div class="step-actions" style="display:flex; gap:8px; flex-wrap:wrap;">
                            <button type="button" class="btn btn-primary" id="btnNextStep-${t.id}" onclick="advanceStepSolver(${t.id})">Следующий шаг →</button>
                            <button type="button" class="btn btn-ghost" id="btnAllSteps-${t.id}" onclick="revealAllSteps(${t.id})">Показать все</button>
                        </div>` : ''}
                    </div>
                `;

                const antiTrapHTML = t.trap ? `
                    <div class="expert-trap-card">
                        <div class="expert-trap-title">На что обратить внимание</div>
                        <div class="expert-trap-body">${t.trap}</div>
                    </div>
                ` : '';

                let interactionHTML = '';
                if (t.part === 1) {
                    const curP1Val = variantAnswers[t.id] || '';
                    interactionHTML = `
                        <div class="answer-box">
                            <div class="answer-input-group">
                                <button type="button" class="btn-minus-chip" onmousedown="event.preventDefault()" onclick="toggleAnswerMinus('ans-${t.id}')" title="Поставить / убрать знак минус (−)">−</button>
                                <input type="text" inputmode="decimal" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false"
                                    id="ans-${t.id}" value="${escapeHTML(curP1Val)}"
                                    placeholder="Ответ (напр. -5 или 2,5)"
                                    oninput="handlePart1Input(${t.id}, this.value)"
                                    onkeydown="if(event.key==='Enter') checkTaskAnswer(${t.id})" />
                                <button type="button" class="btn-kbd-toggle" onmousedown="event.preventDefault()" onclick="toggleInputKeyboardMode('ans-${t.id}', this)" title="Переключить клавиатуру: Цифры / Текст" aria-label="Клавиатура">
                                    <svg class="ui-icon" viewBox="0 0 24 24"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="M6 8h.01M10 8h.01M14 8h.01M18 8h.01M8 12h.01M12 12h.01M16 12h.01M7 16h10"/></svg>
                                </button>
                            </div>
                            <button type="button" class="btn btn-primary btn-check-bg" onclick="checkTaskAnswer(${t.id})">Проверить</button>
                        </div>
                    `;
                } else {
                    const maxPts = MAX_POINTS[t.num] || 2;
                    const curScore = (variantPart2Scores[t.id] !== undefined) ? variantPart2Scores[t.id] : (state.expertScores[t.id] || 0);
                    const curP2Val = variantPart2Answers[t.id] || variantAnswers[t.id] || '';

                    const criteriaDescriptions = {
                        13: { 0: '0 б. — Решение неверно / нет уравнения', 1: '1 б. — Верно решен пункт (а) ИЛИ обоснованный отбор корней (б)', 2: '2 б. — Полное верное решение пунктов (а) и (б)' },
                        14: { 0: '0 б. — Нет чертежа / необоснованно', 1: '1 б. — Доказан пункт (а) ИЛИ построен угол/расстояние', 2: '2 б. — Обоснованно получен ответ в (б) с мелким недочетом', 3: '3 б. — Полное доказательство (а) и расчет (б)' },
                        15: { 0: '0 б. — Решение неверно / потеряно ОДЗ', 1: '1 б. — Верно найдены граничные точки, нестрогий знак с огрехом', 2: '2 б. — Полное верное обоснованное решение' },
                        16: { 0: '0 б. — Модель не построена', 1: '1 б. — Верно составлена математическая модель, но ошибка в вычислениях', 2: '2 б. — Верная модель и безошибочный числовой расчет' },
                        17: { 0: '0 б. — Продвижения нет', 1: '1 б. — Доказан пункт (а) ИЛИ найдено ключевое подобие/свойство', 2: '2 б. — Обоснованно получен ответ в (б), либо огрех знака', 3: '3 б. — Полное строгое геометрическое решение' },
                        18: { 0: '0 б. — Решение не соответствует критериям', 1: '1 б. — Верно найдена часть граничных значений a / модель', 2: '2 б. — Найдено верное множество с невключением/включением концов', 3: '3 б. — Получен верный ответ с небольшим логическим недочетом', 4: '4 б. — Полное безупречное решение задачи с параметром' },
                        19: { 0: '0 б. — Ответы без обоснования', 1: '1 б. — Верно решен пункт (а)', 2: '2 б. — Верно решены пункты (а) и (б)', 3: '3 б. — Решены (а), (б) и получена оценка в (в)', 4: '4 б. — Полное верное решение всех пунктов (а, б, в)' }
                    };

                    let radioButtons = '';
                    for (let p = 0; p <= maxPts; p++) {
                        const desc = (criteriaDescriptions[t.num] && criteriaDescriptions[t.num][p]) 
                            ? criteriaDescriptions[t.num][p] 
                            : (p === 0 ? '0 б. — Неверно' : p === maxPts ? `${p} б. — Полное верное решение` : `${p} б. — Продвижение`);
                        radioButtons += `
                            <label class="criteria-item">
                                <input type="radio" name="crit-${t.id}" value="${p}" ${curScore === p ? 'checked' : ''} onchange="handlePart2CriteriaSelect(${t.id}, ${p})">
                                <span class="criteria-text">${desc}</span>
                            </label>
                        `;
                    }

                    interactionHTML = `
                        <div class="part2-workspace-box">
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                                <span style="font-size: 12.5px; font-weight: 600; color: var(--text-sub);">
                                    Решение и ответ (для ИИ-проверки по критериям ЕГЭ)
                                </span>
                                <span style="font-size: 11.5px; font-weight: 600; color: var(--text-muted); font-family: 'JetBrains Mono', monospace;">
                                    до ${maxPts} б.
                                </span>
                            </div>
                            <textarea class="part2-ans-input" id="ans-${t.id}" rows="3" 
                                placeholder="Распишите решение по шагам и ответ (например: ОДЗ x > 0; а) x = ±π/3 + 2πk; б) 5π/3)"
                                oninput="handlePart2AnswerChange(${t.id}, this.value)">${escapeHTML(curP2Val)}</textarea>
                            <div class="part2-math-chips">
                                <button type="button" class="math-chip-btn" onmousedown="event.preventDefault()" onclick="insertMathChar('ans-${t.id}', '−')">−</button>
                                <button type="button" class="math-chip-btn" onmousedown="event.preventDefault()" onclick="insertMathChar('ans-${t.id}', '±')">±</button>
                                <button type="button" class="math-chip-btn" onmousedown="event.preventDefault()" onclick="insertMathChar('ans-${t.id}', 'π')">π</button>
                                <button type="button" class="math-chip-btn" onmousedown="event.preventDefault()" onclick="insertMathChar('ans-${t.id}', '√')">√</button>
                                <button type="button" class="math-chip-btn" onmousedown="event.preventDefault()" onclick="insertMathChar('ans-${t.id}', '∞')">∞</button>
                                <button type="button" class="math-chip-btn" onmousedown="event.preventDefault()" onclick="insertMathChar('ans-${t.id}', '∪')">∪</button>
                                <button type="button" class="math-chip-btn" onmousedown="event.preventDefault()" onclick="insertMathChar('ans-${t.id}', '[')">[</button>
                                <button type="button" class="math-chip-btn" onmousedown="event.preventDefault()" onclick="insertMathChar('ans-${t.id}', ']')">]</button>
                            </div>
                            
                            <div style="display: flex; gap: 8px; margin-top: 10px; flex-wrap: wrap; align-items: center;">
                                <button type="button" class="btn btn-primary btn-check-bg" onclick="verifyPart2Answer(${t.id})">
                                    Сверить ответ с эталоном
                                </button>
                                <button type="button" class="btn" id="aiCheckBtn-${t.id}" style="border-color: var(--accent); color: var(--accent); font-weight: 600;" onclick="checkPart2WithAi(${t.id})">
                                    ${userHasPro ? '✨ Проверить ИИ (ЕГЭ)' : '🔒 ИИ-проверка (PRO)'}
                                </button>
                                <button type="button" class="btn" onclick="toggleHint(${t.id})">Подсказка</button>
                                <button type="button" class="btn" onclick="toggleSolution(${t.id})">Решение</button>
                                <button type="button" class="btn" onclick="toggleStepSolver(${t.id})">По шагам</button>
                                <button type="button" class="btn" onclick="openAiTutor(${t.id})">✨ ИИ-разбор</button>
                            </div>

                            <div id="part2VerifyResult-${t.id}" class="part2-verify-result"></div>

                            <div class="expert-criteria-box">
                                <div style="font-size: 12px; font-weight: 600; color: var(--text-muted); margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.03em;">
                                    Самооценка по критериям ФИПИ
                                </div>
                                ${radioButtons}
                                <div style="display: flex; gap: 8px; margin-top: 8px; flex-wrap: wrap;">
                                    <button type="button" class="btn btn-success" id="markPart2Btn-${t.id}" onclick="markPart2Solved(${t.id})">
                                        Зафиксировать (${curScore} б.)
                                    </button>
                                    <button type="button" class="btn" onclick="addCurrentToSRS(${t.id})">В повтор</button>
                                </div>
                            </div>
                        </div>
                    `;
                }

                return `
                    <div class="task-card glass" id="taskCard-${t.id}">
                        <div class="task-meta">
                            <span class="tag ${t.part === 2 ? 'tag-part2' : ''}">№${t.num} · ${t.topic}</span>
                            <div style="display: flex; gap: 6px;">
                                <span class="tag">${t.part === 1 ? '1 балл' : `${MAX_POINTS[t.num]} балла`}</span>
                                ${isSolved ? '<span class="tag tag-solved">Решено</span>' : ''}
                            </div>
                        </div>

                        <div class="task-text">${t.text}</div>

                        ${figHTML}
                        ${antiTrapHTML}
                        ${interactionHTML}

                        ${t.part === 1 ? `
                        <div class="task-actions-group">
                            <button type="button" class="btn" onclick="toggleStepSolver(${t.id})">По шагам</button>
                            <button type="button" class="btn" onclick="toggleHint(${t.id})">Подсказка</button>
                            <button type="button" class="btn" onclick="toggleSolution(${t.id})">Решение</button>
                            <button type="button" class="btn" onclick="openAiTutor(${t.id})">✨ ИИ-разбор</button>
                            <button type="button" class="btn" onclick="addCurrentToSRS(${t.id})">В повтор</button>
                            ${t.yt ? `<a href="${t.yt}" target="_blank" rel="noopener" class="btn">Видеоразбор</a>` : ''}
                        </div>` : ''}

                        ${stepSolverHTML}

                        <div class="collapsible-box" id="hintbox-${t.id}">
                            <strong style="color: var(--text-main);">Подсказка к первому шагу</strong><br>
                            ${t.hint}
                        </div>

                        <div class="collapsible-box" id="solbox-${t.id}">
                            <strong style="color: var(--text-main);">Математическое решение ФИПИ</strong><br>
                            ${t.solution}<br><br>
                            <strong>Эталонный ответ:</strong> <span style="font-family:'JetBrains Mono', monospace; font-weight:600; color:var(--success);">${t.answer}</span>
                        </div>

                        <div id="statusAlert-${t.id}" style="margin-top: 12px; display: none;"></div>
                    </div>
                `;
            }

            function normalizeAnswer(str) {
                return String(str || '')
                    .trim()
                    .toLowerCase()
                    .replace(/[\u2212\u2013\u2014]/g, '-')
                    .replace(/,/g, '.')
                    .replace(/\s+/g, '');
            }

            window.toggleAnswerMinus = function(inputId) {
                const inp = document.getElementById(inputId);
                if (!inp) return;
                playClickSound();
                const val = inp.value;
                if (val.startsWith('-') || val.startsWith('−') || val.startsWith('–')) {
                    inp.value = val.slice(1);
                } else {
                    inp.value = '-' + val;
                }
                inp.dispatchEvent(new Event('input', { bubbles: true }));
                if (document.activeElement !== inp) inp.focus();
            };

            window.toggleInputKeyboardMode = function(inputId, btn) {
                const inp = document.getElementById(inputId);
                if (!inp) return;
                playClickSound();
                const curMode = inp.getAttribute('inputmode') || 'decimal';
                const nextMode = (curMode === 'decimal') ? 'text' : 'decimal';
                inp.setAttribute('inputmode', nextMode);
                if (btn) btn.classList.toggle('active', nextMode === 'text');
                inp.focus();
                showToast(nextMode === 'text' ? 'Включена полная клавиатура' : 'Включена цифровая клавиатура');
            };

            window.insertMathChar = function(inputId, ch) {
                const el = document.getElementById(inputId);
                if (!el) return;
                playClickSound();
                const start = el.selectionStart || el.value.length;
                const end = el.selectionEnd || el.value.length;
                el.value = el.value.slice(0, start) + ch + el.value.slice(end);
                const newPos = start + ch.length;
                if (el.setSelectionRange) el.setSelectionRange(newPos, newPos);
                el.dispatchEvent(new Event('input', { bubbles: true }));
                el.focus();
            };

            // PART 1 & 2 INTERACTIVE HANDLERS
            window.handlePart1Input = function(taskId, val) {
                variantAnswers[taskId] = val;
                renderVariantStepper();
            };

            window.handlePart2AnswerChange = function(taskId, val) {
                variantAnswers[taskId] = val;
                variantPart2Answers[taskId] = val;
                renderVariantStepper();
            };

            window.handlePart2CriteriaSelect = function(taskId, pts) {
                setPart2Score(taskId, pts);
                variantPart2Scores[taskId] = pts;
                const markBtn = document.getElementById(`markPart2Btn-${taskId}`);
                if (markBtn) markBtn.textContent = `Зафиксировать (${pts} б.)`;
                renderVariantStepper();
                showToast(`Оценка за №${taskId}: ${pts} б.`);
            };

            window.verifyPart2Answer = function(taskId) {
                playClickSound();
                const t = FIPI_TASKS.find(x => x.id === taskId);
                if (!t) return;
                const input = document.getElementById(`ans-${taskId}`);
                const resBox = document.getElementById(`part2VerifyResult-${taskId}`);
                const userAns = input ? input.value.trim() : (variantPart2Answers[taskId] || '');
                
                variantAnswers[taskId] = userAns;
                variantPart2Answers[taskId] = userAns;
                
                if (resBox) {
                    resBox.style.display = 'block';
                    resBox.innerHTML = `
                        <div style="margin-bottom: 6px; font-weight: 600; color: var(--text-main);">
                            Сверка с эталоном ФИПИ — №${t.num}
                        </div>
                        <div style="margin-bottom: 4px;">
                            <span style="color: var(--text-muted);">Ваш ответ:</span> 
                            <strong style="color: var(--text-main); font-family: 'JetBrains Mono', monospace;">${escapeHTML(userAns) || 'не вписан'}</strong>
                        </div>
                        <div style="margin-bottom: 8px;">
                            <span style="color: var(--text-muted);">Эталонный ответ ФИПИ:</span> 
                            <strong style="color: var(--success); font-family: 'JetBrains Mono', monospace;">${escapeHTML(t.answer)}</strong>
                        </div>
                        <div style="font-size: 12px; color: var(--text-sub); border-top: 1px solid var(--border); padding-top: 8px;">
                            ${userHasPro
                                ? `Ниже открыто подробное решение. Сравните шаги и выберите балл самооценки (0–${MAX_POINTS[t.num]} б.).`
                                : `Подробный разбор и пошаговое решение доступны в PRO. <button type="button" class="btn" style="height:26px; padding:2px 8px; font-size:11.5px; margin-left:6px;" onclick="trackAnalyticsEvent('limit_hit','solution_pro_gate'); openProModal('Подробные решения и пошаговые разборы доступны только в PRO.', 'solution_pro_gate')">Открыть в PRO</button>`}
                        </div>
                    `;
                }
                
                if (userHasPro) {
                    const solBox = document.getElementById(`solbox-${taskId}`);
                    if (solBox) solBox.classList.add('open');
                }
                
                renderVariantStepper();
            };

            function escapeHTML(str) {
                if (!str) return '';
                return String(str)
                    .replace(/&/g, '&amp;')
                    .replace(/</g, '&lt;')
                    .replace(/>/g, '&gt;')
                    .replace(/"/g, '&quot;');
            }
            // FIGURE HIGHLIGHT TOGGLE
            window.toggleFigureHighlight = function(taskId) {
                const box = document.getElementById(`figbox-${taskId}`);
                if (!box) return;
                box.classList.toggle('highlighted');
                playClickSound();
            };

            // STEP-BY-STEP SOLVER CONTROLLER (PRO ONLY)
            window.toggleStepSolver = function(taskId) {
                playClickSound();
                if (!userHasPro) {
                    trackAnalyticsEvent('limit_hit', 'steps_pro_gate');
                    openProModal('Пошаговые разборы задач доступны только по подписке PRO.', 'steps_pro_gate');
                    return;
                }
                const box = document.getElementById(`stepbox-${taskId}`);
                if (!box) return;
                box.classList.toggle('open');
            };

            window.advanceStepSolver = function(taskId) {
                playClickSound();
                const box = document.getElementById(`stepbox-${taskId}`);
                if (!box) return;
                const items = Array.from(box.querySelectorAll('.step-item'));
                for (let i = 0; i < items.length; i++) {
                    if (!items[i].classList.contains('visible')) {
                        items[i].classList.add('visible');
                        if (i === items.length - 1) {
                            const btn = document.getElementById(`btnNextStep-${taskId}`);
                            const btnAll = document.getElementById(`btnAllSteps-${taskId}`);
                            if (btn) btn.style.display = 'none';
                            if (btnAll) btnAll.style.display = 'none';
                        }
                        return;
                    }
                }
            };
            window.revealAllSteps = function(taskId) {
                playClickSound();
                const box = document.getElementById(`stepbox-${taskId}`);
                if (!box) return;
                box.querySelectorAll('.step-item').forEach(el => el.classList.add('visible'));
                const btn = document.getElementById(`btnNextStep-${taskId}`);
                const btnAll = document.getElementById(`btnAllSteps-${taskId}`);
                if (btn) btn.style.display = 'none';
                if (btnAll) btnAll.style.display = 'none';
            };

            window.toggleHint = function(id) {
                playClickSound();
                if (!userHasPro) {
                    trackAnalyticsEvent('limit_hit', 'hint_pro_gate');
                    openProModal('Подсказки к задачам доступны только по подписке PRO.', 'hint_pro_gate');
                    return;
                }
                const el = document.getElementById(`hintbox-${id}`);
                if (el) el.classList.toggle('open');
            };

            window.toggleSolution = function(id) {
                playClickSound();
                if (!userHasPro) {
                    trackAnalyticsEvent('limit_hit', 'solution_pro_gate');
                    openProModal('Подробные математические решения доступны только по подписке PRO.', 'solution_pro_gate');
                    return;
                }
                const el = document.getElementById(`solbox-${id}`);
                if (el) el.classList.toggle('open');
            };

            // ANSWER CHECKER FOR PART 1
            window.checkTaskAnswer = function(id) {
                const t = FIPI_TASKS.find(x => x.id === id);
                const input = document.getElementById(`ans-${id}`);
                const alertEl = document.getElementById(`statusAlert-${id}`);
                if (!t || !input || !alertEl) return;

                const userVal = input.value.trim().toLowerCase().replace(',', '.').replace(/\\s+/g, '');
                const expected = String(t.answer).trim().toLowerCase().replace(',', '.').replace(/\\s+/g, '');

                if (!state.taskAttempts[id]) {
                    state.taskAttempts[id] = { attempts: 0, solved: false, lastDate: Date.now() };
                }
                state.taskAttempts[id].attempts++;

                if (userVal === expected) {
                    state.taskAttempts[id].solved = true;
                    if (!state.solvedIds.includes(id)) {
                        state.solvedIds.push(id);
                    }
                    trackAnalyticsEvent('task_solved', String(t.num));
                    recordDailySolveProgress();
                    // Remove from SRS if solved
                    delete state.srsQueue[id];
                    saveState();

                    playSuccessSound();
                    triggerHaptic('success');
                    launchConfetti();

                    alertEl.style.display = 'block';
                    alertEl.innerHTML = `
                        <div style="padding: 10px 14px; border-radius: var(--radius-md); background: var(--success-bg); border: 1px solid var(--success-border); color: var(--success); font-weight: 600; font-size: 13.5px;">
                            Верно. Ответ ${t.answer} совпадает с эталоном ФИПИ.
                        </div>
                    `;
                } else {
                    triggerHaptic('error');
                    playErrorSound();

                    // Add to SRS queue
                    if (!state.srsQueue[id]) {
                        state.srsQueue[id] = { stage: 1, nextReview: Date.now() + 86400000, errorCount: 1 };
                    } else {
                        state.srsQueue[id].errorCount++;
                    }
                    saveState();

                    alertEl.style.display = 'block';
                    alertEl.innerHTML = `
                        <div style="padding: 10px 14px; border-radius: var(--radius-md); background: var(--danger-bg); border: 1px solid var(--danger-border); color: var(--danger); font-weight: 600; font-size: 13.5px;">
                            Неверно. Проверьте вычисления или откройте подсказку.
                        </div>
                    `;
                }
            };

            window.setPart2Score = function(taskId, pts) {
                state.expertScores[taskId] = pts;
                saveState();
            };

            window.markPart2Solved = function(taskId) {
                if (!(Number(state.expertScores[taskId]) > 0)) {
                    saveState();
                    showToast('Оценка 0 б. сохранена. Задача не засчитана как решённая.');
                    return;
                }
                if (!state.solvedIds.includes(taskId)) {
                    state.solvedIds.push(taskId);
                }
                playSuccessSound();
                triggerHaptic('success');
                saveState();
                showToast("Задание второй части отмечено решённым");
                renderTasks();
            };

            window.addCurrentToSRS = function(id) {
                state.srsQueue[id] = { stage: 1, nextReview: Date.now() + 86400000, errorCount: 1 };
                saveState();
                playClickSound();
                showToast("Задача добавлена в очередь повторений");
            };

            // ==================== BLITZ SPRINT 1-12 ====================
            let sprintTasks = [];
            let sprintCurrentIdx = 0;
            let sprintGlobalDuration = 1800; // 30 min default
            let sprintTimeRemaining = 1800;
            let sprintGlobalTimerId = null;
            let sprintQuestionTimerId = null;
            let sprintQuestionElapsed = 0;
            let sprintTimes = {}; // { taskNum: seconds }
            let sprintAnswers = {}; // { taskId: { given, correct, isRight, timeSec } }

            window.selectSprintMode = function(el) {
                if (typeof playClickSound === 'function') playClickSound();
                if (typeof triggerHaptic === 'function') triggerHaptic('light');
                document.querySelectorAll('.sprint-mode-card').forEach(c => c.classList.remove('selected'));
                if (el) {
                    el.classList.add('selected');
                    const radio = el.querySelector('input[type="radio"]');
                    if (radio) {
                        radio.checked = true;
                    }
                }
            };

            window.startSprintSession = async function() {
                playClickSound();
                if (!userHasPro) {
                    if (nextFreeSprintAt > Date.now()) {
                        const msg = formatSprintCooldownMsg() || 'Следующий бесплатный спринт через 2 дня или прямо сейчас в PRO';
                        trackAnalyticsEvent('limit_hit', 'sprint_cooldown');
                        openProModal(msg, 'sprint_cooldown');
                        renderSprintTab();
                        return;
                    }
                    if (tg && tg.initData) {
                        try {
                            const resp = await fetch('https://termit-ege-bot.termit-ege-2026.workers.dev/api/sprint/start', {
                                method: 'POST',
                                headers: { 'X-Tg-Init-Data': tg.initData }
                            });
                            const data = await resp.json();
                            if (!data || !data.allowed) {
                                if (data && data.next_free_sprint_at) {
                                    nextFreeSprintAt = Date.parse(data.next_free_sprint_at) || (Date.now() + 48 * 3600 * 1000);
                                } else {
                                    nextFreeSprintAt = Date.now() + 48 * 3600 * 1000;
                                }
                                const msg = formatSprintCooldownMsg() || 'Следующий бесплатный спринт через 2 дня или прямо сейчас в PRO';
                                trackAnalyticsEvent('limit_hit', 'sprint_cooldown');
                                openProModal(msg, 'sprint_cooldown');
                                renderSprintTab();
                                return;
                            }
                            userHasPro = Boolean(data.pro);
                            freeSprintsUsed = Number(data.free_sprints_used || 1);
                            if (data.next_free_sprint_at) {
                                nextFreeSprintAt = Date.parse(data.next_free_sprint_at) || (Date.now() + 48 * 3600 * 1000);
                            } else {
                                nextFreeSprintAt = Date.now() + 48 * 3600 * 1000;
                            }
                            storageSet('termit_last_free_sprint_ms', String(Date.now()));
                        } catch(e) {}
                    } else {
                        nextFreeSprintAt = Date.now() + 48 * 3600 * 1000;
                        storageSet('termit_last_free_sprint_ms', String(Date.now()));
                    }
                    renderSprintTab();
                }
                switchTab('sprint');

                const timeSel = document.querySelector('input[name="sprintTimeSelect"]:checked');
                sprintGlobalDuration = timeSel ? parseInt(timeSel.value, 10) : 1800;
                sprintTimeRemaining = sprintGlobalDuration;

                // Pick 1 task for each number 1..12 (deterministic fixed set for free tier)
                sprintTasks = [];
                for (let num = 1; num <= 12; num++) {
                    const pool = FIPI_TASKS.filter(t => t.num === num).sort((a, b) => a.id - b.id);
                    if (pool.length > 0) {
                        const picked = userHasPro ? pool[Math.floor(Math.random() * pool.length)] : pool[0];
                        sprintTasks.push(picked);
                    }
                }

                sprintCurrentIdx = 0;
                sprintTimes = {};
                sprintAnswers = {};
                sprintQuestionElapsed = 0;

                document.getElementById('sprintStartBox').style.display = 'none';
                document.getElementById('sprintReportBox').style.display = 'none';
                document.getElementById('sprintActiveBox').style.display = 'block';

                startSprintTimers();
                renderSprintActiveTask();
            };

            function startSprintTimers() {
                clearInterval(sprintGlobalTimerId);
                clearInterval(sprintQuestionTimerId);

                // Global countdown
                sprintGlobalTimerId = setInterval(() => {
                    sprintTimeRemaining--;
                    updateSprintClockUI();
                    if (sprintTimeRemaining <= 0) {
                        finishSprintSession();
                    }
                }, 1000);

                // Question stopwatch
                sprintQuestionElapsed = 0;
                sprintQuestionTimerId = setInterval(() => {
                    sprintQuestionElapsed++;
                    const qClock = document.getElementById('sprintQuestionTimer');
                    const warning = document.getElementById('sprintPaceWarning');
                    if (qClock) {
                        const m = String(Math.floor(sprintQuestionElapsed / 60)).padStart(2, '0');
                        const s = String(sprintQuestionElapsed % 60).padStart(2, '0');
                        qClock.textContent = `${m}:${s}`;
                    }
                    if (warning) {
                        warning.style.display = sprintQuestionElapsed > 120 ? 'inline-flex' : 'none';
                    }
                }, 1000);
            }

            function updateSprintClockUI() {
                const el = document.getElementById('sprintGlobalTimer');
                if (!el) return;
                const m = String(Math.floor(sprintTimeRemaining / 60)).padStart(2, '0');
                const s = String(sprintTimeRemaining % 60).padStart(2, '0');
                el.textContent = `${m}:${s}`;
                el.classList.toggle('urgent', sprintTimeRemaining < 300);
            }

            function renderSprintActiveTask() {
                const t = sprintTasks[sprintCurrentIdx];
                if (!t) { finishSprintSession(); return; }

                // Stepper
                const stepper = document.getElementById('sprintStepper');
                if (stepper) {
                    stepper.innerHTML = sprintTasks.map((st, idx) => {
                        let cls = '';
                        if (idx === sprintCurrentIdx) cls = 'current';
                        else if (sprintAnswers[st.id]) {
                            cls = sprintAnswers[st.id].isRight ? 'correct' : 'incorrect';
                        }
                        return `<button type="button" class="sprint-step-btn ${cls}" onclick="jumpToSprintTask(${idx})">${st.num}</button>`;
                    }).join('');
                }

                // Task view
                const card = document.getElementById('sprintTaskCard');
                if (!card) return;

                const figHTML = renderTaskFigureHTML(t.id);

                card.innerHTML = `
                    <div class="task-meta">
                        <span class="tag">№${t.num} — ${t.topic}</span>
                        <span class="tag">Вопрос ${sprintCurrentIdx + 1} из 12</span>
                    </div>
                    <div class="task-text">${t.text}</div>
                    ${figHTML}
                    <div class="answer-box">
                        <div class="answer-input-group">
                            <button type="button" class="btn-minus-chip" onmousedown="event.preventDefault()" onclick="toggleAnswerMinus('sprintAnsInput')" title="Поставить / убрать знак минус (−)">−</button>
                            <input type="text" inputmode="decimal" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" id="sprintAnsInput" placeholder="Ответ на задание №${t.num}" autofocus onkeydown="if(event.key==='Enter') submitSprintTaskAnswer()" />
                            <button type="button" class="btn-kbd-toggle" onmousedown="event.preventDefault()" onclick="toggleInputKeyboardMode('sprintAnsInput', this)" title="Переключить клавиатуру: Цифры / Текст" aria-label="Клавиатура">
                                <svg class="ui-icon" viewBox="0 0 24 24"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="M6 8h.01M10 8h.01M14 8h.01M18 8h.01M8 12h.01M12 12h.01M16 12h.01M7 16h10"/></svg>
                            </button>
                        </div>
                        <button type="button" class="btn btn-primary" onclick="submitSprintTaskAnswer()">Ответить и далее ↵</button>
                        <button type="button" class="btn" onclick="skipSprintTask()">Пропустить</button>
                    </div>
                `;

                // Reset question stopwatch
                sprintQuestionElapsed = 0;
            }

            window.jumpToSprintTask = function(idx) {
                if (idx >= 0 && idx < sprintTasks.length) {
                    sprintCurrentIdx = idx;
                    renderSprintActiveTask();
                }
            };

            window.submitSprintTaskAnswer = function() {
                const t = sprintTasks[sprintCurrentIdx];
                const input = document.getElementById('sprintAnsInput');
                if (!t || !input) return;

                const given = input.value.trim().toLowerCase().replace(',', '.').replace(/\\s+/g, '');
                const expected = String(t.answer).trim().toLowerCase().replace(',', '.').replace(/\\s+/g, '');
                const isRight = given === expected && given !== '';

                sprintTimes[t.num] = sprintQuestionElapsed;
                sprintAnswers[t.id] = {
                    num: t.num,
                    given: input.value.trim() || '—',
                    correct: t.answer,
                    isRight,
                    timeSec: sprintQuestionElapsed
                };

                if (isRight) {
                    playSuccessSound();
                    triggerHaptic('success');
                    if (!state.solvedIds.includes(t.id)) state.solvedIds.push(t.id);
                } else {
                    playErrorSound();
                    triggerHaptic('error');
                    state.srsQueue[t.id] = { stage: 1, nextReview: Date.now() + 86400000, errorCount: 1 };
                }

                // Advance to next or finish
                if (sprintCurrentIdx < sprintTasks.length - 1) {
                    sprintCurrentIdx++;
                    renderSprintActiveTask();
                } else {
                    finishSprintSession();
                }
            };

            window.skipSprintTask = function() {
                if (sprintCurrentIdx < sprintTasks.length - 1) {
                    sprintCurrentIdx++;
                    renderSprintActiveTask();
                } else {
                    finishSprintSession();
                }
            };

            window.finishSprintEarly = function() {
                if (confirm("Вы уверены, что хотите завершить спринт досрочно?")) {
                    finishSprintSession();
                }
            };

            function finishSprintSession() {
                clearInterval(sprintGlobalTimerId);
                clearInterval(sprintQuestionTimerId);

                const totalUsedTime = sprintGlobalDuration - sprintTimeRemaining;
                const mUsed = Math.floor(totalUsedTime / 60);
                const sUsed = totalUsedTime % 60;

                let score = 0;
                let slowestNum = 1;
                let slowestTime = 0;
                let fastestNum = 1;
                let fastestTime = 99999;

                Object.values(sprintAnswers).forEach(ans => {
                    if (ans.isRight) score++;
                    if (ans.timeSec > slowestTime) {
                        slowestTime = ans.timeSec;
                        slowestNum = ans.num;
                    }
                    if (ans.timeSec < fastestTime && ans.timeSec > 0) {
                        fastestTime = ans.timeSec;
                        fastestNum = ans.num;
                    }
                });

                const avgSec = sprintTasks.length > 0 ? Math.round(totalUsedTime / sprintTasks.length) : 0;
                const paceStr = `${Math.floor(avgSec / 60)}м ${avgSec % 60}с`;

                // Save to history
                state.sprintHistory.push({
                    date: new Date().toLocaleDateString('ru-RU'),
                    duration: `${mUsed}м ${sUsed}с`,
                    score,
                    pace: paceStr,
                    bottleneckNum: slowestNum
                });
                saveState();

                // UI Display
                document.getElementById('sprintActiveBox').style.display = 'none';
                const report = document.getElementById('sprintReportBox');
                report.style.display = 'block';

                if (score >= 10) {
                    playSuccessSound();
                    launchConfetti();
                }

                let rows = '';
                sprintTasks.forEach(st => {
                    const ans = sprintAnswers[st.id] || { given: '—', correct: st.answer, isRight: false, timeSec: 0 };
                    rows += `
                        <tr>
                            <td><strong>№${st.num}</strong></td>
                            <td>${TOPIC_NAMES[st.num] || ''}</td>
                            <td>${ans.timeSec} сек</td>
                            <td>${ans.given}</td>
                            <td style="color:var(--success); font-family:'JetBrains Mono', monospace;">${ans.correct}</td>
                            <td>${ans.isRight ? '<span style="color:var(--success); font-weight:600;">Верно</span>' : '<span style="color:var(--danger); font-weight:600;">Ошибка</span>'}</td>
                        </tr>
                    `;
                });

                const wrongIds = sprintTasks
                    .filter(st => !(sprintAnswers[st.id] && sprintAnswers[st.id].isRight))
                    .map(st => st.id);

                report.innerHTML = `
                    <div class="card-header">
                        <span class="card-title">Аналитический отчёт спринта</span>
                        <span class="tag ${score >= 10 ? 'tag-solved' : 'tag-part2'}">${score} / 12 первичных баллов</span>
                    </div>

                    <div class="grid-2">
                        <div class="glass-inner" style="padding: 16px; border-radius: var(--radius-lg);">
                            <div style="font-size: 13px; color: var(--text-muted);">Итоговый темп:</div>
                            <div style="font-size: 26px; font-weight: 800; font-family: JetBrains Mono; color: var(--text-main); margin: 4px 0;">${mUsed} мин ${sUsed} сек</div>
                            <div style="font-size: 13px; color: var(--text-sub);">Среднее время: <strong>${paceStr} на задачу</strong></div>
                        </div>
                        <div class="glass-inner" style="padding: 16px; border-radius: var(--radius-lg);">
                            <div style="font-size: 13px; color: var(--text-muted);">Бутылочное горлышко (зависание):</div>
                            <div style="font-size: 24px; font-weight: 700; font-family: 'JetBrains Mono', monospace; color: var(--warning); margin: 4px 0;">№${slowestNum} (${slowestTime} сек)</div>
                            <div style="font-size: 13px; color: var(--text-sub);">Самый быстрый номер: <strong>№${fastestNum} (${fastestTime} сек)</strong></div>
                        </div>
                    </div>

                    <table class="analytics-table">
                        <thead>
                            <tr>
                                <th>№</th>
                                <th>Тема</th>
                                <th>Время</th>
                                <th>Ваш ответ</th>
                                <th>Эталон</th>
                                <th>Статус</th>
                            </tr>
                        </thead>
                        <tbody>${rows}</tbody>
                    </table>

                    <div style="display: flex; gap: 10px; margin-top: 20px; flex-wrap: wrap;">
                        ${wrongIds.length > 0 ? `<button type="button" class="btn btn-primary" onclick="addBatchErrorsToSRS(${JSON.stringify(wrongIds)})">В Повтор все ошибки (${wrongIds.length})</button>` : ''}
                        <button type="button" class="btn btn-primary" onclick="startSprintSession()">Пройти новый Спринт</button>
                        <button type="button" class="btn" onclick="switchTab('dashboard')">Вернуться на Главную</button>
                    </div>
                `;
            }

            function renderSprintTab() {
                const startBox = document.getElementById('sprintStartBox');
                const historyBox = document.getElementById('sprintHistoryBox');
                const historyList = document.getElementById('sprintHistoryList');
                const cdBanner = document.getElementById('sprintCooldownBanner');

                if (startBox) startBox.style.display = 'block';
                if (cdBanner) {
                    if (!userHasPro && nextFreeSprintAt > Date.now()) {
                        cdBanner.style.display = 'flex';
                        cdBanner.style.alignItems = 'center';
                        cdBanner.style.justifyContent = 'space-between';
                        cdBanner.style.gap = '10px';
                        cdBanner.style.flexWrap = 'wrap';
                        cdBanner.innerHTML = `
                            <span>${formatSprintCooldownMsg()}</span>
                            <button type="button" class="btn btn-primary" style="height:30px; padding:4px 10px; font-size:12px;" onclick="openProModal(formatSprintCooldownMsg(), 'sprint_banner')">Открыть PRO</button>
                        `;
                    } else {
                        cdBanner.style.display = 'none';
                    }
                }
                if (historyBox && state.sprintHistory.length > 0) {
                    historyBox.style.display = 'block';
                    historyList.innerHTML = state.sprintHistory.slice(-5).reverse().map(h => `
                        <div class="glass-inner" style="padding: 10px 14px; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; font-size: 13px;">
                            <span>${escapeHTML(h.date)} — ${escapeHTML(h.duration)}</span>
                            <span>Баллы: <strong style="color:var(--accent-text); font-family:'JetBrains Mono', monospace;">${escapeHTML(h.score)}/12</strong></span>
                            <span>Темп: ${escapeHTML(h.pace)}</span>
                            <span>Зависание: <strong style="color:var(--warning); font-family:'JetBrains Mono', monospace;">№${escapeHTML(h.bottleneckNum)}</strong></span>
                        </div>
                    `).join('');
                }
            }

            // ==================== REAL EXAM SIMULATOR (235 MIN) ====================
            const CURATED_VARIANTS = [
                { id: 'v1', name: 'Вариант №1', desc: 'Тренировочный вариант TERMIT', offset: 0, stride: 1 },
                { id: 'v2', name: 'Вариант №2', desc: 'Тренировочный вариант TERMIT', offset: 1, stride: 1 },
                { id: 'v3', name: 'Вариант №3', desc: 'Тренировочный вариант TERMIT', offset: 2, stride: 1 },
                { id: 'v4', name: 'Вариант №4', desc: 'Тренировочный вариант TERMIT', offset: 3, stride: 1 },
                { id: 'v5', name: 'Вариант №5', desc: 'Тренировочный вариант TERMIT', offset: 4, stride: 1 },
                { id: 'v6', name: 'Вариант №6', desc: 'Тренировочный вариант TERMIT', offset: 5, stride: 1 },
                { id: 'v7', name: 'Вариант №7', desc: 'Джентльмен 80+ фокус', offset: 6, stride: 1 },
                { id: 'v8', name: 'Вариант №8', desc: 'Профи Максимум 90+', offset: 7, stride: 1 },
                { id: 'v9', name: 'Вариант №9', desc: 'Тренировочный сборник', offset: 8, stride: 1 },
                { id: 'v10', name: 'Вариант №10', desc: 'Итоговая проверка КИМ', offset: 9, stride: 1 }
            ];

            let currentVariantTasks = [];
            let activeVariantId = 'v1';
            let variantTimerRemaining = 235 * 60;
            let variantTimerId = null;
            let variantCurrentIdx = 0;

            function renderVariantPresets() {
                const grid = document.getElementById('variantPresetsGrid');
                if (!grid) return;
                const bestScores = (state && state.variantBestScores) ? state.variantBestScores : {};
                grid.innerHTML = CURATED_VARIANTS.map(v => {
                    const isLocked = !userHasPro && v.id !== 'v1';
                    const isActive = (activeVariantId === v.id);
                    const rec = bestScores[v.id];
                    const scoreStr = isLocked ? 'Только PRO' : (rec ? `Лучший: ${rec.testScore} б.` : v.desc);
                    return `
                        <button type="button" class="variant-preset-chip ${isActive ? 'active' : ''}" onclick="buildFullVariant('${v.id}')" style="${isLocked ? 'opacity:0.7;' : ''}">
                            <span>${v.name}</span>
                            <span class="variant-preset-sub" style="${rec && !isLocked ? 'color:var(--success);' : ''}">${scoreStr}</span>
                        </button>
                    `;
                }).join('') + `
                    <button type="button" class="variant-preset-chip ${activeVariantId === 'random' ? 'active' : ''}" onclick="buildFullVariant('random')" style="${!userHasPro ? 'opacity:0.7;' : ''}">
                        <span>Случайный КИМ</span>
                        <span class="variant-preset-sub">${!userHasPro ? 'Только PRO' : `Из всех ${FIPI_TASKS.length} задач`}</span>
                    </button>
                `;
            }

            window.buildFullVariant = function(presetId = 'random') {
                const targetPreset = presetId || 'random';
                if (!userHasPro && targetPreset !== 'v1') {
                    openProModal('На базовом уровне доступен только фиксированный Вариант №1. Остальные варианты и случайная генерация открываются в PRO!');
                    return;
                }
                activeVariantId = targetPreset;
                currentVariantTasks = [];
                variantAnswers = {};
                variantPart2Answers = {};
                variantPart2Scores = {};
                variantStartTime = Date.now();
                variantTimerRemaining = 235 * 60;
                clearInterval(variantTimerId);
                variantTimerId = null;
                updateVariantTimerUI();
                const timerBtn = document.getElementById('btnToggleVariantTimer');
                if (timerBtn) timerBtn.textContent = 'Старт таймера';

                const preset = CURATED_VARIANTS.find(v => v.id === activeVariantId);
                for (let num = 1; num <= 19; num++) {
                    const pool = FIPI_TASKS.filter(t => t.num === num);
                    if (pool.length > 0) {
                        if (preset) {
                            const idx = (preset.offset + (num * preset.stride)) % pool.length;
                            currentVariantTasks.push(pool[idx]);
                        } else {
                            currentVariantTasks.push(pool[Math.floor(Math.random() * pool.length)]);
                        }
                    }
                }
                variantCurrentIdx = 0;

                const subEl = document.getElementById('activeVariantSubtitle');
                if (subEl) {
                    subEl.innerHTML = preset
                        ? `Открыт <strong style="color: var(--text-main);">${preset.name} (${preset.desc})</strong> — 19 заданий из банка TERMIT`
                        : `Собран <strong style="color: var(--text-main);">Случайный вариант КИМ</strong> — 19 уникальных прототипов из ${FIPI_TASKS.length}`;
                }

                const sumBox = document.getElementById('variantSummaryBox');
                if (sumBox) sumBox.style.display = 'none';

                renderVariantPresets();
                renderVariantStepper();
                renderVariantTask();
                showToast(preset ? `Загружен ${preset.name}: ${preset.desc}` : "Собран случайный вариант КИМ");
            };

            window.toggleVariantTimer = function() {
                const btn = document.getElementById('btnToggleVariantTimer');
                if (variantTimerId) {
                    clearInterval(variantTimerId);
                    variantTimerId = null;
                    if (btn) btn.textContent = 'Продолжить';
                    showToast("Таймер экзамена на паузе");
                } else {
                    variantTimerId = setInterval(() => {
                        variantTimerRemaining--;
                        updateVariantTimerUI();
                        if (variantTimerRemaining <= 0) {
                            clearInterval(variantTimerId);
                            finishVariantSummary();
                        }
                    }, 1000);
                    if (btn) btn.textContent = 'Пауза';
                    showToast("Таймер экзамена запущен (235 мин)");
                }
            };

            function updateVariantTimerUI() {
                const el = document.getElementById('variantTimerDisplay');
                if (!el) return;
                const h = String(Math.floor(variantTimerRemaining / 3600)).padStart(2, '0');
                const m = String(Math.floor((variantTimerRemaining % 3600) / 60)).padStart(2, '0');
                const s = String(variantTimerRemaining % 60).padStart(2, '0');
                el.textContent = `${h}:${m}:${s}`;
            }

            function saveCurrentVariantTaskInput() {
                if (!currentVariantTasks || currentVariantTasks.length === 0) return;
                const t = currentVariantTasks[variantCurrentIdx];
                if (!t) return;
                const inp = document.getElementById(`ans-${t.id}`);
                if (inp) {
                    variantAnswers[t.id] = inp.value;
                    if (t.part === 2) variantPart2Answers[t.id] = inp.value;
                }
            }

            function renderVariantStepper() {
                const st = document.getElementById('variantStepper');
                if (!st || !currentVariantTasks || currentVariantTasks.length === 0) return;
                st.innerHTML = currentVariantTasks.map((t, idx) => {
                    const isCurrent = (idx === variantCurrentIdx);
                    let isAnswered = false;
                    if (t.num <= 12) {
                        isAnswered = !!(variantAnswers[t.id] && variantAnswers[t.id].trim() !== '');
                    } else {
                        isAnswered = (variantPart2Scores[t.id] !== undefined) || !!(variantPart2Answers[t.id] && variantPart2Answers[t.id].trim() !== '');
                    }
                    return `
                        <button type="button" class="sprint-step-btn ${isCurrent ? 'current' : ''} ${isAnswered ? 'answered' : ''}" 
                            onclick="selectVariantTask(${idx})" title="Задание №${t.num} (${t.topic})">
                            ${t.num}
                        </button>
                    `;
                }).join('');
            }

            window.selectVariantTask = function(idx) {
                saveCurrentVariantTaskInput();
                variantCurrentIdx = idx;
                renderVariantStepper();
                renderVariantTask();
            };

            window.prevVariantTask = function() {
                saveCurrentVariantTaskInput();
                if (variantCurrentIdx > 0) {
                    variantCurrentIdx--;
                    renderVariantStepper();
                    renderVariantTask();
                }
            };

            window.nextVariantTask = function() {
                saveCurrentVariantTaskInput();
                if (variantCurrentIdx < currentVariantTasks.length - 1) {
                    variantCurrentIdx++;
                    renderVariantStepper();
                    renderVariantTask();
                }
            };

            function renderVariantTask() {
                const box = document.getElementById('variantTaskContainer');
                const t = currentVariantTasks[variantCurrentIdx];
                if (!box || !t) return;
                
                const navBarHTML = `
                    <div class="variant-nav-bar">
                        <button type="button" class="btn" onclick="prevVariantTask()" ${variantCurrentIdx === 0 ? 'disabled style="opacity:0.4; cursor:not-allowed;"' : ''}>
                            ← Предыдущее (№${variantCurrentIdx > 0 ? currentVariantTasks[variantCurrentIdx-1].num : ''})
                        </button>
                        <div style="text-align: center;">
                            <strong style="color: var(--text-main); font-size: 13.5px;">Задание ${variantCurrentIdx + 1} из 19</strong>
                            <div style="font-size: 11.5px; color: var(--text-sub);">№${t.num} — ${t.topic}</div>
                        </div>
                        <button type="button" class="btn btn-primary" onclick="nextVariantTask()" ${variantCurrentIdx === currentVariantTasks.length - 1 ? 'disabled style="opacity:0.4; cursor:not-allowed;"' : ''}>
                            Следующее (№${variantCurrentIdx < currentVariantTasks.length - 1 ? currentVariantTasks[variantCurrentIdx+1].num : ''}) →
                        </button>
                    </div>
                `;
                
                box.innerHTML = createTaskHTML(t) + navBarHTML;
            }

            window.finishVariantSummary = function() {
                clearInterval(variantTimerId);
                variantTimerId = null;
                const btn = document.getElementById('btnToggleVariantTimer');
                if (btn) btn.textContent = 'Старт';

                saveCurrentVariantTaskInput();

                const sumBox = document.getElementById('variantSummaryBox');
                if (!sumBox) return;
                sumBox.style.display = 'block';

                let part1Raw = 0;
                let part2Raw = 0;
                const taskBreakdown = [];

                currentVariantTasks.forEach(t => {
                    const num = t.num;
                    if (num <= 12) {
                        const uAns = (variantAnswers[t.id] || '').trim();
                        const cleanUser = normalizeAnswer(uAns);
                        const cleanExp = normalizeAnswer(t.answer);
                        const isCorrect = (cleanUser !== '') && (cleanUser === cleanExp);
                        const pts = isCorrect ? 1 : 0;
                        part1Raw += pts;
                        taskBreakdown.push({
                            num, id: t.id, topic: t.topic, userAns: uAns || '—', correctAns: t.answer,
                            pts, maxPts: 1, status: isCorrect ? 'correct' : 'wrong'
                        });
                        if (isCorrect && !state.solvedIds.includes(t.id)) {
                            state.solvedIds.push(t.id);
                            state.xp += 15;
                        }
                    } else {
                        const uAns = (variantPart2Answers[t.id] || variantAnswers[t.id] || '').trim();
                        const maxPts = MAX_POINTS[num] || 2;
                        const pts = (variantPart2Scores[t.id] !== undefined) ? variantPart2Scores[t.id] : 0;
                        part2Raw += pts;
                        const status = (pts === maxPts) ? 'correct' : (pts > 0 ? 'partial' : 'wrong');
                        taskBreakdown.push({
                            num, id: t.id, topic: t.topic, userAns: uAns || '—', correctAns: t.answer,
                            pts, maxPts, status
                        });
                        if (pts > 0 && !state.solvedIds.includes(t.id)) {
                            state.solvedIds.push(t.id);
                            state.xp += pts * 20;
                        }
                    }
                });

                const totalRaw = part1Raw + part2Raw;
                const testScore = SCORE_SCALE[totalRaw] || 0;

                // Record to variant history & per-variant best score
                if (!state.variantHistory) state.variantHistory = [];
                state.variantHistory.push({
                    variantId: activeVariantId,
                    date: Date.now(),
                    testScore,
                    totalRaw,
                    part1Raw,
                    part2Raw
                });
                if (activeVariantId && activeVariantId !== 'random') {
                    if (!state.variantBestScores) state.variantBestScores = {};
                    const prev = state.variantBestScores[activeVariantId];
                    if (!prev || testScore >= prev.testScore) {
                        state.variantBestScores[activeVariantId] = { testScore, raw: totalRaw, date: Date.now() };
                    }
                }
                state.totalSolved = state.solvedIds.length;
                saveState();
                renderVariantPresets();
                updateDashboard();

                playSuccessSound();
                triggerHaptic('success');
                launchConfetti();

                const elapsedSeconds = (235 * 60) - variantTimerRemaining;
                const elH = Math.floor(elapsedSeconds / 3600);
                const elM = Math.floor((elapsedSeconds % 3600) / 60);
                const elS = elapsedSeconds % 60;
                const timeFormatted = elH > 0 ? `${elH} ч ${elM} мин` : `${elM} мин ${elS} сек`;

                let rowsHTML = taskBreakdown.map(r => `
                    <tr>
                        <td style="font-weight: 700; color: var(--text-main);">№${r.num}</td>
                        <td style="color: var(--text-sub);">${r.topic}</td>
                        <td style="font-family: 'JetBrains Mono';">${escapeHTML(r.userAns)}</td>
                        <td style="font-family: 'JetBrains Mono', monospace; color: var(--success); font-weight: 600;">${escapeHTML(r.correctAns)}</td>
                        <td style="font-weight: 800; font-family: 'JetBrains Mono'; text-align: center;">${r.pts} / ${r.maxPts}</td>
                        <td>
                            <span class="tag ${r.status === 'correct' ? 'tag-solved' : r.status === 'partial' ? 'tag-part2' : 'tag-danger'}" style="font-size: 11px;">
                                ${r.status === 'correct' ? 'Верно' : r.status === 'partial' ? 'Частично' : 'Неверно'}
                            </span>
                        </td>
                        <td>
                            <button type="button" class="btn" style="padding: 3px 8px; font-size: 11px;" onclick="jumpToVariantTask(${r.num - 1})">
                                Разбор
                            </button>
                        </td>
                    </tr>
                `).join('');

                const varWrongIds = taskBreakdown.filter(r => r.status !== 'correct').map(r => r.id);
                sumBox.innerHTML = `
                    <div class="card glass" style="padding: 24px; margin-bottom: 20px;">
                        <div style="text-align: center; margin-bottom: 20px;">
                            <h2 style="font-size: 20px; font-weight: 700; color: var(--text-main); margin: 4px 0;">Протокол полного экзамена КИМ</h2>
                            <div style="font-size: 48px; font-weight: 800; font-family: 'JetBrains Mono'; color: var(--text-main); margin: 8px 0;">
                                ${testScore} <span style="font-size: 24px; color: var(--text-sub);">из 100 баллов</span>
                            </div>
                            <div style="display: flex; justify-content: center; gap: 14px; flex-wrap: wrap; margin-top: 10px;">
                                <span class="tag" style="font-size: 13px; padding: 6px 14px;">
                                    Первичный балл: <strong>${totalRaw} из 32</strong>
                                </span>
                                <span class="tag" style="font-size: 13px; padding: 6px 14px;">
                                    Часть 1: <strong>${part1Raw} из 12 б.</strong>
                                </span>
                                <span class="tag tag-part2" style="font-size: 13px; padding: 6px 14px;">
                                    Часть 2: <strong>${part2Raw} из 20 б.</strong>
                                </span>
                                <span class="tag" style="font-size: 13px; padding: 6px 14px;">
                                    Время: <strong>${timeFormatted}</strong>
                                </span>
                            </div>
                        </div>
                        
                        <div style="overflow-x: auto;">
                            <table class="variant-summary-table">
                                <thead>
                                    <tr>
                                        <th>№</th>
                                        <th>Тема прототипа</th>
                                        <th>Ваш ответ</th>
                                        <th>Эталон ФИПИ</th>
                                        <th style="text-align: center;">Баллы</th>
                                        <th>Статус</th>
                                        <th>Действие</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${rowsHTML}
                                </tbody>
                            </table>
                        </div>
                        
                        <div style="display: flex; gap: 10px; margin-top: 20px; justify-content: center; flex-wrap: wrap;">
                            ${varWrongIds.length > 0 ? `<button type="button" class="btn btn-primary" onclick="addBatchErrorsToSRS(${JSON.stringify(varWrongIds)})">В Повтор все ошибки (${varWrongIds.length})</button>` : ''}
                            <button type="button" class="btn btn-primary" onclick="buildFullVariant()">
                                Новый случайный вариант
                            </button>
                            <button type="button" class="btn" onclick="window.scrollTo({top: 0, behavior: 'smooth'})">
                                Наверх
                            </button>
                        </div>
                    </div>
                `;

                sumBox.scrollIntoView({ behavior: 'smooth' });
            };

            window.jumpToVariantTask = function(idx) {
                selectVariantTask(idx);
                const box = document.getElementById('variantTaskContainer');
                if (box) box.scrollIntoView({ behavior: 'smooth' });
            };
            // ==================== SRS 2.0 ====================
            function renderSRS() {
                const container = document.getElementById('srsList');
                if (!container) return;

                const entries = Object.entries(state.srsQueue);
                if (entries.length === 0) {
                    container.innerHTML = `
                        <div style="text-align: center; padding: 36px 20px;">
                            <div style="display:inline-flex; align-items:center; justify-content:center; width:40px; height:40px; border-radius:4px; background:var(--success-bg); border:1px solid var(--success-border); color:var(--success); margin-bottom:12px;">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>
                            </div>
                            <h3 style="color:var(--text-main); font-size:16px; font-weight:600;">Очередь повторений пуста</h3>
                            <p style="color:var(--text-muted); font-size:13px; margin:4px 0 14px;">Ошибочные задачи появятся здесь для закрепления.</p>
                            <button type="button" class="btn btn-primary" onclick="switchTab('tasks')">Перейти к заданиям</button>
                        </div>
                    `;
                    return;
                }

                container.innerHTML = entries.map(([tidStr, srs]) => {
                    const tid = parseInt(tidStr, 10);
                    const t = FIPI_TASKS.find(x => x.id === tid);
                    if (!t) return '';
                    const figHTML = renderTaskFigureHTML(t.id);
                    const isPart2 = t.part === 2;
                    const solveUI = isPart2 ? `
                        <textarea class="part2-ans-input" id="srs-ans-${t.id}" rows="2" placeholder="Ваш ответ для сверки с эталоном"></textarea>
                        <div style="display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px;">
                            <button type="button" class="btn btn-primary btn-check-bg" style="flex: 1 1 140px;" onclick="verifySRSPart2(${t.id})">Сверить с эталоном</button>
                            <button type="button" class="btn btn-success" style="flex: 1 1 140px;" onclick="completeSRSTask(${t.id})">Засчитать решённым</button>
                        </div>
                    ` : `
                        <div class="answer-box" style="margin-top: 12px;">
                            <div class="answer-input-group">
                                <button type="button" class="btn-minus-chip" onmousedown="event.preventDefault()" onclick="toggleAnswerMinus('srs-ans-${t.id}')" title="Поставить / убрать знак минус (−)">−</button>
                                <input type="text" inputmode="decimal" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false"
                                    id="srs-ans-${t.id}" placeholder="Ответ (напр. -5 или 2,5)"
                                    onkeydown="if(event.key==='Enter') checkSRSAnswer(${t.id})" />
                                <button type="button" class="btn-kbd-toggle" onmousedown="event.preventDefault()" onclick="toggleInputKeyboardMode('srs-ans-${t.id}', this)" title="Переключить клавиатуру: Цифры / Текст" aria-label="Клавиатура">
                                    <svg class="ui-icon" viewBox="0 0 24 24"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="M6 8h.01M10 8h.01M14 8h.01M18 8h.01M8 12h.01M12 12h.01M16 12h.01M7 16h10"/></svg>
                                </button>
                            </div>
                            <button type="button" class="btn btn-primary btn-check-bg" onclick="checkSRSAnswer(${t.id})">Проверить</button>
                        </div>
                    `;
                    return `
                        <div class="card glass" style="margin-bottom: 12px; padding: 14px; overflow: hidden;">
                            <div class="task-meta" style="display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px;">
                                <span class="tag">№${t.num} — Ошибка повторена ${srs.errorCount} раз</span>
                                <span class="tag tag-part2">Интервал: этап ${srs.stage}</span>
                            </div>
                            <div class="task-text" style="font-size: 14px; overflow-wrap: anywhere; word-break: break-word;">${t.text}</div>
                            ${figHTML}
                            ${solveUI}
                            <div id="srs-status-${t.id}" style="margin-top: 10px; display: none;"></div>
                            <div style="display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px;">
                                <button type="button" class="btn" style="flex: 1 1 130px; white-space: normal;" onclick="openSpecificTaskInTrainer(${t.id})">Открыть в задачах</button>
                                <button type="button" class="btn" style="flex: 1 1 140px; white-space: normal;" onclick="removeFromSRS(${t.id})">Удалить из очереди</button>
                            </div>
                        </div>
                    `;
                }).join('');
            }

            window.checkSRSAnswer = function(id) {
                const t = FIPI_TASKS.find(x => x.id === id);
                const input = document.getElementById(`srs-ans-${id}`);
                const alertEl = document.getElementById(`srs-status-${id}`);
                if (!t || !input || !alertEl) return;

                const userVal = input.value.trim().toLowerCase().replace(',', '.').replace(/\\s+/g, '');
                const expected = String(t.answer).trim().toLowerCase().replace(',', '.').replace(/\\s+/g, '');

                if (!state.taskAttempts[id]) {
                    state.taskAttempts[id] = { attempts: 0, solved: false, lastDate: Date.now() };
                }
                state.taskAttempts[id].attempts++;

                if (userVal === expected) {
                    state.taskAttempts[id].solved = true;
                    if (!state.solvedIds.includes(id)) {
                        state.solvedIds.push(id);
                    }
                    trackAnalyticsEvent('task_solved', String(t.num));
                    recordDailySolveProgress();
                    delete state.srsQueue[id];
                    saveState();
                    updateDashboard();
                    renderNumStrip();

                    playSuccessSound();
                    triggerHaptic('success');
                    launchConfetti();

                    alertEl.style.display = 'block';
                    alertEl.innerHTML = `
                        <div style="padding: 10px 14px; border-radius: var(--radius-md); background: var(--success-bg); border: 1px solid var(--success-border); color: var(--success); font-weight: 600; font-size: 13.5px;">
                            Верно. Ответ ${t.answer} — задача закреплена и убрана из очереди.
                        </div>
                    `;
                    setTimeout(() => { renderSRS(); }, 1100);
                } else {
                    triggerHaptic('error');
                    playErrorSound();
                    if (state.srsQueue[id]) {
                        state.srsQueue[id].errorCount++;
                    } else {
                        state.srsQueue[id] = { stage: 1, nextReview: Date.now() + 86400000, errorCount: 1 };
                    }
                    saveState();
                    updateDashboard();

                    alertEl.style.display = 'block';
                    alertEl.innerHTML = `
                        <div style="padding: 10px 14px; border-radius: var(--radius-md); background: var(--danger-bg); border: 1px solid var(--danger-border); color: var(--danger); font-weight: 600; font-size: 13.5px;">
                            Неверно. Проверьте решение и попробуйте снова.
                        </div>
                    `;
                }
            };

            window.verifySRSPart2 = function(id) {
                const t = FIPI_TASKS.find(x => x.id === id);
                const inp = document.getElementById(`srs-ans-${id}`);
                const alertEl = document.getElementById(`srs-status-${id}`);
                if (!t || !alertEl) return;
                const userAns = inp ? inp.value.trim() : '';
                alertEl.style.display = 'block';
                alertEl.innerHTML = `
                    <div style="padding: 10px 12px; border-radius: var(--radius-md); background: var(--bg-subtle); border: 1px solid var(--border); font-size: 13px;">
                        <div style="margin-bottom: 4px;">Ваш ответ: <strong style="font-family: 'JetBrains Mono', monospace;">${escapeHTML(userAns) || 'не вписан'}</strong></div>
                        <div>Эталон ФИПИ: <strong style="color: var(--success); font-family: 'JetBrains Mono', monospace;">${escapeHTML(t.answer)}</strong></div>
                    </div>
                `;
            };

            window.completeSRSTask = function(id) {
                if (!state.solvedIds.includes(id)) {
                    state.solvedIds.push(id);
                }
                delete state.srsQueue[id];
                saveState();
                updateDashboard();
                renderNumStrip();
                playSuccessSound();
                triggerHaptic('success');
                renderSRS();
                showToast("Задание второй части закреплено");
            };

            window.openSpecificTaskInTrainer = function(id) {
                const t = FIPI_TASKS.find(x => x.id === id);
                if (!t) return;
                weakSpotsNums = null;
                taskSearchQuery = '';
                const sInp = document.getElementById('taskSearchInput');
                if (sInp) sInp.value = '';
                const sClr = document.getElementById('taskSearchClear');
                if (sClr) sClr.style.display = 'none';
                state.selectedNum = t.num;
                state.selectedFilter = 'all';
                document.querySelectorAll('.filter-tag-btn').forEach(b => {
                    b.classList.toggle('active', b.getAttribute('data-filter') === 'all');
                });
                tasksVisibleLimit = 200;
                switchTab('tasks');
                setTimeout(() => {
                    const cardEl = document.getElementById(`ans-${id}`)?.closest('.task-card');
                    if (cardEl && cardEl.scrollIntoView) {
                        cardEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    }
                }, 120);
            };

            window.removeFromSRS = function(id) {
                delete state.srsQueue[id];
                saveState();
                updateDashboard();
                renderSRS();
                showToast("Задача удалена из повторений");
            };

            // ==================== CONVERTER 2026 ====================
            const SCORE_PRESETS = {
                pass:      {1:1,2:1,3:1,4:1,5:1,6:0,7:0,8:0,9:0,10:0,11:0,12:0,13:0,14:0,15:0,16:0,17:0,18:0,19:0},
                budget:    {1:1,2:1,3:1,4:1,5:1,6:1,7:1,8:1,9:1,10:1,11:1,12:1,13:1,14:0,15:0,16:0,17:0,18:0,19:0},
                gentleman: {1:1,2:1,3:1,4:1,5:1,6:1,7:1,8:1,9:1,10:1,11:1,12:1,13:2,14:0,15:2,16:2,17:0,18:0,19:0},
                target84:  {1:1,2:1,3:1,4:1,5:1,6:1,7:1,8:1,9:1,10:1,11:1,12:1,13:2,14:1,15:2,16:2,17:0,18:0,19:0},
                max:       {1:1,2:1,3:1,4:1,5:1,6:1,7:1,8:1,9:1,10:1,11:1,12:1,13:2,14:3,15:2,16:2,17:3,18:4,19:4}
            };
            let converterTouchedLocally = false;

            function getActiveScorePreset() {
                for (const [key, map] of Object.entries(SCORE_PRESETS)) {
                    let match = true;
                    for (let i = 1; i <= 19; i++) {
                        if ((Number(state.converterScores[i]) || 0) !== (map[i] || 0)) {
                            match = false;
                            break;
                        }
                    }
                    if (match) return key;
                }
                return null;
            }

            function updateConverterPresetHighlight(explicitPreset = null) {
                const activeKey = explicitPreset !== null ? explicitPreset : getActiveScorePreset();
                document.querySelectorAll('#converterPresets [data-preset]').forEach(btn => {
                    btn.classList.toggle('btn-primary', btn.getAttribute('data-preset') === activeKey);
                });
            }

            function renderConverter() {
                const grid = document.getElementById('converterGrid');
                if (!grid) return;

                let html = '';
                for (let num = 1; num <= 19; num++) {
                    const maxPts = MAX_POINTS[num];
                    const curPts = Number(state.converterScores[num]) || 0;
                    let segButtons = '';
                    for (let p = 0; p <= maxPts; p++) {
                        segButtons += `<button type="button" class="conv-seg-btn ${curPts === p ? 'active' : ''}" onclick="updateConverterTaskScore(${num}, ${p})">${p}</button>`;
                    }
                    html += `
                        <div class="glass-inner conv-row-card" id="convRow-${num}">
                            <strong style="font-size: 14px; font-weight: 600; color: var(--text-main); min-width: 0; line-height: 1.25;">№${num} — ${TOPIC_NAMES[num]}</strong>
                            <div class="conv-seg-group" role="group" aria-label="Баллы за задание №${num}">
                                ${segButtons}
                            </div>
                        </div>
                    `;
                }
                grid.innerHTML = html;
                updateConverterDisplay();
                updateConverterPresetHighlight();
            }

            window.updateConverterTaskScore = function(num, val) {
                playClickSound();
                converterTouchedLocally = true;
                const pts = Math.max(0, Math.min(MAX_POINTS[num] || 1, parseInt(val, 10) || 0));
                state.converterScores[num] = pts;
                const row = document.getElementById(`convRow-${num}`);
                if (row) {
                    row.querySelectorAll('.conv-seg-btn').forEach((btn, idx) => {
                        btn.classList.toggle('active', idx === pts);
                    });
                }
                saveState();
                updateConverterDisplay();
                updateConverterPresetHighlight();
            };

            function updateConverterDisplay() {
                let sum = 0;
                for (let i = 1; i <= 19; i++) sum += (Number(state.converterScores[i]) || 0);
                const test = SCORE_SCALE[sum] || 0;
                const scoreEl = document.getElementById('calcScoreFinal');
                const rawEl = document.getElementById('calcRawFinal');
                if (scoreEl) scoreEl.textContent = test;
                if (rawEl) rawEl.textContent = `${sum} первичных баллов из 32`;
            }

            window.applyScorePreset = function(preset) {
                playClickSound();
                converterTouchedLocally = true;
                const map = SCORE_PRESETS[preset];
                if (!map) return;
                state.converterScores = Object.assign({}, map);
                if (preset === 'max') launchConfetti();
                saveState();
                renderConverter();
                updateConverterPresetHighlight(preset);
            };

            // ==================== FLOATING SMART SCRATCHPAD 2.0 ====================
            const padFab = document.getElementById('btnOpenFloatingPad');
            const padPanel = document.getElementById('scratchpadPanel');
            const canvas = document.getElementById('scratchCanvas');
            let padCtx = null;
            let isDrawing = false;
            let padErasing = false;
            let padColor = '#1E3A8A';
            let padLineWidth = 2.8;
            let padHistory = [];
            let activeStroke = null;
            const VIRTUAL_CANVAS_SIZE = 2400;

            window.syncScratchpadTheme = function(isLight) {
                const swP = document.getElementById('padSwatchPrimary');
                const swI = document.getElementById('padSwatchInk');
                const swA = document.getElementById('padSwatchAmber');
                const swR = document.getElementById('padSwatchRed');
                const palette = isLight
                    ? ['#1D63ED', '#0F172A', '#0D9488', '#C97A04']
                    : ['#60A5FA', '#F1F5F9', '#2DD4BF', '#FBBF24'];
                [swP, swI, swA, swR].forEach((sw, idx) => {
                    if (!sw) return;
                    sw.setAttribute('data-color', palette[idx]);
                    sw.style.background = palette[idx];
                    if (sw.classList.contains('active') && !padErasing) {
                        padColor = palette[idx];
                    }
                });
                if (!document.querySelector('.tool-color-btn.active')) {
                    padColor = palette[0];
                }
                if (canvas) {
                    const bgImg = canvas.style.backgroundImage || '';
                    if (bgImg.includes('radial-gradient')) {
                        canvas.style.backgroundImage = isLight
                            ? 'radial-gradient(rgba(20, 20, 19, 0.18) 1.5px, transparent 1.5px)'
                            : 'radial-gradient(rgba(255, 255, 255, 0.16) 1.5px, transparent 1.5px)';
                    } else if (bgImg && bgImg !== 'none') {
                        canvas.style.backgroundImage = '';
                    }
                }
            };

            // SMOOTH ZOOM & PAN ENGINE
            let padZoom = 1.0;
            let padPanX = 0;
            let padPanY = 0;
            let padPanMode = false;
            let padIsPanning = false;
            let padPanStartX = 0;
            let padPanStartY = 0;

            // MULTI-TOUCH PINCH & GESTURE TRACKING
            let isPinching = false;
            let pinchStartDist = 0;
            let pinchStartCenter = { x: 0, y: 0 };
            let pinchStartZoom = 1.0;
            let pinchStartPanX = 0;
            let pinchStartPanY = 0;
            let gestureCooldown = 0;

            window.toggleScratchpad = function() {
                playClickSound();
                if (!padPanel) return;
                const isOpen = padPanel.classList.toggle('open');
                if (isOpen) {
                    setTimeout(() => {
                        initScratchCanvas();
                    }, 40);
                }
            };
            if (padFab) padFab.addEventListener('click', toggleScratchpad);

            function initScratchCanvas() {
                if (!canvas) return;
                const wrap = document.getElementById('scratchCanvasWrap');
                if (!wrap) return;

                // Fixed generous backing buffer resolution (2400x2400)
                if (canvas.width !== VIRTUAL_CANVAS_SIZE || canvas.height !== VIRTUAL_CANVAS_SIZE) {
                    canvas.width = VIRTUAL_CANVAS_SIZE;
                    canvas.height = VIRTUAL_CANVAS_SIZE;
                    padCtx = canvas.getContext('2d');
                    padCtx.lineCap = 'round';
                    padCtx.lineJoin = 'round';

                    // Center the virtual canvas inside the viewport initially
                    padZoom = Math.min(1.0, Math.max(0.55, (wrap.clientWidth * 0.9) / 800));
                    padPanX = (wrap.clientWidth - VIRTUAL_CANVAS_SIZE * padZoom) / 2;
                    padPanY = (wrap.clientHeight - VIRTUAL_CANVAS_SIZE * padZoom) / 2;
                } else if (!padCtx) {
                    padCtx = canvas.getContext('2d');
                    padCtx.lineCap = 'round';
                    padCtx.lineJoin = 'round';
                }

                applyPadTransform();
                updatePadZoomIndicator();
            }

            function applyPadTransform() {
                if (!canvas) return;
                canvas.style.transform = `translate3d(${padPanX}px, ${padPanY}px, 0px) scale(${padZoom})`;
                canvas.style.transformOrigin = '0 0';
            }

            function updatePadZoomIndicator() {
                const el = document.getElementById('padZoomIndicator');
                if (el) el.textContent = `${Math.round(padZoom * 100)}%`;
            }

            function zoomAroundPoint(centerX, centerY, factor) {
                const oldZoom = padZoom;
                const newZoom = Math.min(5.0, Math.max(0.35, padZoom * factor));
                
                // Keep the canvas point under (centerX, centerY) invariant
                const canvasX = (centerX - padPanX) / oldZoom;
                const canvasY = (centerY - padPanY) / oldZoom;
                
                padPanX = centerX - canvasX * newZoom;
                padPanY = centerY - canvasY * newZoom;
                padZoom = Math.round(newZoom * 100) / 100;
                
                applyPadTransform();
                updatePadZoomIndicator();
            }

            window.padZoomIn = function() {
                const wrap = document.getElementById('scratchCanvasWrap');
                const cx = wrap ? wrap.clientWidth / 2 : 240;
                const cy = wrap ? wrap.clientHeight / 2 : 280;
                zoomAroundPoint(cx, cy, 1.25);
            };

            window.padZoomOut = function() {
                const wrap = document.getElementById('scratchCanvasWrap');
                const cx = wrap ? wrap.clientWidth / 2 : 240;
                const cy = wrap ? wrap.clientHeight / 2 : 280;
                zoomAroundPoint(cx, cy, 0.8);
            };

            window.padResetZoom = function() {
                const wrap = document.getElementById('scratchCanvasWrap');
                if (!wrap) return;
                padZoom = Math.min(1.0, Math.max(0.55, (wrap.clientWidth * 0.9) / 800));
                padPanX = (wrap.clientWidth - VIRTUAL_CANVAS_SIZE * padZoom) / 2;
                padPanY = (wrap.clientHeight - VIRTUAL_CANVAS_SIZE * padZoom) / 2;
                applyPadTransform();
                updatePadZoomIndicator();
                showToast("Черновик отцентрирован 1:1");
            };

            window.togglePadPanMode = function() {
                padPanMode = !padPanMode;
                const btn = document.getElementById('btnPadPan');
                if (btn) {
                    if (padPanMode) {
                        btn.classList.add('active');
                        btn.style.background = 'var(--accent-soft)';
                        btn.style.borderColor = 'var(--accent)';
                        btn.style.color = 'var(--accent-text)';
                        showToast("Режим перемещения листа");
                        if (canvas) canvas.style.cursor = 'grab';
                    } else {
                        btn.classList.remove('active');
                        btn.style.background = '';
                        btn.style.borderColor = '';
                        btn.style.color = '';
                        showToast("Режим пера (масштаб — двумя пальцами)");
                        if (canvas) canvas.style.cursor = 'crosshair';
                    }
                }
            };

            window.toggleScratchpadFullscreen = function() {
                if (!padPanel) return;
                const isFull = padPanel.classList.toggle('fullscreen');
                const btn = document.getElementById('btnPadFullscreen');
                if (btn) {
                    btn.innerHTML = isFull
                        ? '<svg viewBox="0 0 24 24"><polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/></svg>'
                        : '<svg viewBox="0 0 24 24"><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></svg>';
                }
                
                setTimeout(() => {
                    const wrap = document.getElementById('scratchCanvasWrap');
                    if (wrap && isFull) {
                        padPanX = (wrap.clientWidth - VIRTUAL_CANVAS_SIZE * padZoom) / 2;
                        padPanY = (wrap.clientHeight - VIRTUAL_CANVAS_SIZE * padZoom) / 2;
                        applyPadTransform();
                    }
                }, 80);
            };

            window.transferFigureToScratchpad = function(taskId) {
                playClickSound();
                const svgContent = FIGURES[taskId];
                if (!svgContent) {
                    showToast("У этого задания нет чертежа для переноса");
                    return;
                }
                
                if (!padPanel.classList.contains('open')) {
                    toggleScratchpad();
                }

                const isLight = state.theme !== 'dark';
                let vbW = 320, vbH = 180;
                const trimmedSvg = svgContent.trim();
                let imgSrcUrl = null;
                let blobUrlToRevoke = null;

                if (/<img\b/i.test(trimmedSvg)) {
                    const srcMatch = trimmedSvg.match(/<img[^>]+src=["']([^"']+)["']/i);
                    if (srcMatch) imgSrcUrl = srcMatch[1];
                }

                if (!imgSrcUrl) {
                    let fullSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 180" width="320" height="180">${trimmedSvg}</svg>`;
                    if (trimmedSvg.startsWith('<svg')) {
                        const vbMatch = trimmedSvg.match(/viewBox="0\\s+0\\s+(\\d+(?:\\.\\d+)?)\\s+(\\d+(?:\\.\\d+)?)"/i);
                        if (vbMatch) {
                            vbW = parseFloat(vbMatch[1]);
                            vbH = parseFloat(vbMatch[2]);
                        }
                        fullSvg = trimmedSvg.includes('xmlns=')
                            ? trimmedSvg.replace('<svg', `<svg width="${vbW}" height="${vbH}"`)
                            : trimmedSvg.replace('<svg', `<svg xmlns="http://www.w3.org/2000/svg" width="${vbW}" height="${vbH}"`);
                    }
                    if (isLight) {
                        fullSvg = fullSvg
                            .replace(/#0c0f17/gi, '#F7F7F5')
                            .replace(/#262e3d/gi, '#D6D6D0')
                            .replace(/#f8fafc/gi, '#141413')
                            .replace(/#f1f5f9/gi, '#141413')
                            .replace(/#cbd5e1/gi, '#575752')
                            .replace(/#94a3b8/gi, '#6B6B68')
                            .replace(/#38bdf8/gi, '#1E3A8A')
                            .replace(/#7dd3fc/gi, '#1E3A8A')
                            .replace(/#fbbf24/gi, '#B45309')
                            .replace(/#fde68a/gi, '#B45309')
                            .replace(/#34d399/gi, '#15803D')
                            .replace(/#f43f5e/gi, '#B91C1C');
                    }
                    const blob = new Blob([fullSvg], { type: 'image/svg+xml;charset=utf-8' });
                    blobUrlToRevoke = URL.createObjectURL(blob);
                    imgSrcUrl = blobUrlToRevoke;
                }

                const img = new Image();
                img.onload = function() {
                    if (!padCtx || !canvas) initScratchCanvas();

                    const wrap = document.getElementById('scratchCanvasWrap');
                    const viewWidth = wrap ? wrap.clientWidth : 480;
                    const viewHeight = wrap ? wrap.clientHeight : 560;
                    const canvasCenterX = (-padPanX + viewWidth / 2) / padZoom;
                    const canvasCenterY = (-padPanY + viewHeight / 2) / padZoom;

                    const naturalRatio = (img.naturalWidth && img.naturalHeight) ? (img.naturalHeight / img.naturalWidth) : (vbH / vbW);
                    const w = 480;
                    const h = Math.round(w * naturalRatio);
                    const x = Math.max(50, Math.min(VIRTUAL_CANVAS_SIZE - w - 50, canvasCenterX - w / 2));
                    const y = Math.max(50, Math.min(VIRTUAL_CANVAS_SIZE - h - 50, canvasCenterY - h / 2));

                    const figAction = { type: 'figure', img, x, y, w, h, isLight };
                    padHistory.push(figAction);
                    if (padHistory.length > 200) padHistory.shift();
                    drawPadAction(figAction);
                    if (blobUrlToRevoke) URL.revokeObjectURL(blobUrlToRevoke);

                    playSuccessSound();
                    triggerHaptic('success');
                    showToast("Чертёж перенесён в черновик");
                };
                img.src = imgSrcUrl;
            };

            // COORDINATE TRANSFORMATION
            function getCanvasPos(clientX, clientY) {
                const rect = canvas.getBoundingClientRect();
                return {
                    x: (clientX - rect.left) / padZoom,
                    y: (clientY - rect.top) / padZoom
                };
            }

            if (canvas) {
                // MOUSE DRAWING & PANNING
                let isMouseDown = false;

                canvas.addEventListener('mousedown', (e) => {
                    if (padPanMode || e.button === 1 || e.altKey) {
                        padIsPanning = true;
                        padPanStartX = e.clientX - padPanX;
                        padPanStartY = e.clientY - padPanY;
                        canvas.style.cursor = 'grabbing';
                        return;
                    }
                    if (e.button === 0) {
                        if (!padCtx) initScratchCanvas();
                        isMouseDown = true;
                        isDrawing = true;
                        const pos = getCanvasPos(e.clientX, e.clientY);
                        const strokeW = padLineWidth / Math.min(1.5, Math.max(0.7, padZoom * 0.7));
                        activeStroke = {
                            type: 'stroke',
                            color: padColor,
                            lineWidth: strokeW,
                            composite: padErasing ? 'destination-out' : 'source-over',
                            points: [pos]
                        };
                        padCtx.globalCompositeOperation = activeStroke.composite;
                        padCtx.strokeStyle = activeStroke.color;
                        padCtx.lineWidth = activeStroke.lineWidth;
                        padCtx.beginPath();
                        padCtx.moveTo(pos.x, pos.y);
                    }
                });

                window.addEventListener('mousemove', (e) => {
                    if (padIsPanning) {
                        padPanX = e.clientX - padPanStartX;
                        padPanY = e.clientY - padPanStartY;
                        applyPadTransform();
                        return;
                    }
                    if (!isDrawing || !isMouseDown || !activeStroke) return;
                    const pos = getCanvasPos(e.clientX, e.clientY);
                    activeStroke.points.push(pos);
                    padCtx.strokeStyle = activeStroke.color;
                    padCtx.lineWidth = activeStroke.lineWidth;
                    padCtx.lineTo(pos.x, pos.y);
                    padCtx.stroke();
                });

                window.addEventListener('mouseup', () => {
                    isMouseDown = false;
                    if (isDrawing) {
                        isDrawing = false;
                        commitActiveStroke();
                    }
                    if (padIsPanning) {
                        padIsPanning = false;
                        if (canvas) canvas.style.cursor = padPanMode ? 'grab' : 'crosshair';
                    }
                });

                // SMOOTH MULTI-TOUCH ENGINE ON STATIC WRAPPER (NO PINCH JITTER)
                const canvasWrap = document.getElementById('scratchCanvasWrap');
                const touchTarget = canvasWrap || canvas;

                touchTarget.addEventListener('touchstart', (e) => {
                    if (!canvasWrap) return;

                    if (e.touches.length === 1) {
                        if (Date.now() < gestureCooldown || isPinching) return;
                        if (padPanMode) {
                            padIsPanning = true;
                            padPanStartX = e.touches[0].clientX - padPanX;
                            padPanStartY = e.touches[0].clientY - padPanY;
                            return;
                        }
                        if (!padCtx) initScratchCanvas();
                        isDrawing = true;
                        const pos = getCanvasPos(e.touches[0].clientX, e.touches[0].clientY);
                        const strokeW = padLineWidth / Math.min(1.5, Math.max(0.7, padZoom * 0.7));
                        activeStroke = {
                            type: 'stroke',
                            color: padColor,
                            lineWidth: strokeW,
                            composite: padErasing ? 'destination-out' : 'source-over',
                            points: [pos]
                        };
                        padCtx.globalCompositeOperation = activeStroke.composite;
                        padCtx.strokeStyle = activeStroke.color;
                        padCtx.lineWidth = activeStroke.lineWidth;
                        padCtx.beginPath();
                        padCtx.moveTo(pos.x, pos.y);
                    } else if (e.touches.length >= 2) {
                        e.preventDefault();
                        if (activeStroke) {
                            if (activeStroke.points.length > 3) {
                                commitActiveStroke();
                            } else {
                                activeStroke = null;
                                redrawPadHistory();
                            }
                        }
                        isDrawing = false;
                        padIsPanning = false;
                        isPinching = true;

                        const t1 = e.touches[0];
                        const t2 = e.touches[1];
                        pinchStartDist = Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY);
                        pinchStartCenter = {
                            x: (t1.clientX + t2.clientX) / 2,
                            y: (t1.clientY + t2.clientY) / 2
                        };
                        pinchStartZoom = padZoom;
                        pinchStartPanX = padPanX;
                        pinchStartPanY = padPanY;
                    }
                }, { passive: false });

                touchTarget.addEventListener('touchmove', (e) => {
                    if (!canvasWrap) return;

                    if (e.touches.length >= 2) {
                        e.preventDefault();
                        isDrawing = false;
                        padIsPanning = false;

                        const t1 = e.touches[0];
                        const t2 = e.touches[1];
                        const currentDist = Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY);
                        const currentCenter = {
                            x: (t1.clientX + t2.clientX) / 2,
                            y: (t1.clientY + t2.clientY) / 2
                        };

                        if (!isPinching) {
                            isPinching = true;
                            pinchStartDist = currentDist;
                            pinchStartCenter = currentCenter;
                            pinchStartZoom = padZoom;
                            pinchStartPanX = padPanX;
                            pinchStartPanY = padPanY;
                            return;
                        }

                        if (pinchStartDist > 12) {
                            const scaleRatio = currentDist / pinchStartDist;
                            const newZoom = Math.min(5.0, Math.max(0.35, pinchStartZoom * scaleRatio));

                            const wrapRect = canvasWrap.getBoundingClientRect();
                            const relStartX = pinchStartCenter.x - wrapRect.left;
                            const relStartY = pinchStartCenter.y - wrapRect.top;
                            const relCurX = currentCenter.x - wrapRect.left;
                            const relCurY = currentCenter.y - wrapRect.top;

                            const canvasPointX = (relStartX - pinchStartPanX) / pinchStartZoom;
                            const canvasPointY = (relStartY - pinchStartPanY) / pinchStartZoom;

                            padPanX = relCurX - canvasPointX * newZoom;
                            padPanY = relCurY - canvasPointY * newZoom;
                            padZoom = newZoom;

                            applyPadTransform();
                            updatePadZoomIndicator();
                        }
                    } else if (e.touches.length === 1) {
                        if (isPinching) return;
                        if (padPanMode && padIsPanning) {
                            e.preventDefault();
                            padPanX = e.touches[0].clientX - padPanStartX;
                            padPanY = e.touches[0].clientY - padPanStartY;
                            applyPadTransform();
                            return;
                        }
                        if (!isDrawing || !activeStroke) return;
                        e.preventDefault();
                        const pos = getCanvasPos(e.touches[0].clientX, e.touches[0].clientY);
                        activeStroke.points.push(pos);
                        padCtx.strokeStyle = activeStroke.color;
                        padCtx.lineWidth = activeStroke.lineWidth;
                        padCtx.lineTo(pos.x, pos.y);
                        padCtx.stroke();
                    }
                }, { passive: false });

                const endTouchHandler = (e) => {
                    if (e.touches.length === 0) {
                        if (isDrawing) {
                            isDrawing = false;
                            commitActiveStroke();
                        }
                        isPinching = false;
                        padIsPanning = false;
                        gestureCooldown = Date.now() + 120;
                    } else if (e.touches.length === 1) {
                        if (isDrawing) {
                            isDrawing = false;
                            commitActiveStroke();
                        }
                        gestureCooldown = Date.now() + 150;
                    }
                };

                touchTarget.addEventListener('touchend', endTouchHandler);
                touchTarget.addEventListener('touchcancel', endTouchHandler);

                // MOUSE WHEEL & TRACKPAD PINCH ZOOM
                if (canvasWrap) {
                    canvasWrap.addEventListener('wheel', (e) => {
                        e.preventDefault();
                        const wrapRect = canvasWrap.getBoundingClientRect();
                        const mouseX = e.clientX - wrapRect.left;
                        const mouseY = e.clientY - wrapRect.top;
                        const factor = e.deltaY < 0 ? 1.15 : 0.87;
                        zoomAroundPoint(mouseX, mouseY, factor);
                    }, { passive: false });
                }
            }

            function drawPadAction(action) {
                if (!padCtx || !action) return;
                if (action.type === 'stroke') {
                    const pts = action.points;
                    if (!pts || pts.length === 0) return;
                    padCtx.save();
                    padCtx.globalCompositeOperation = action.composite || 'source-over';
                    padCtx.strokeStyle = action.color;
                    padCtx.fillStyle = action.color;
                    padCtx.lineWidth = action.lineWidth;
                    padCtx.lineCap = 'round';
                    padCtx.lineJoin = 'round';
                    if (pts.length === 1) {
                        padCtx.beginPath();
                        padCtx.arc(pts[0].x, pts[0].y, Math.max(1, action.lineWidth / 2), 0, Math.PI * 2);
                        padCtx.fill();
                    } else {
                        padCtx.beginPath();
                        padCtx.moveTo(pts[0].x, pts[0].y);
                        for (let i = 1; i < pts.length; i++) {
                            padCtx.lineTo(pts[i].x, pts[i].y);
                        }
                        padCtx.stroke();
                    }
                    padCtx.restore();
                } else if (action.type === 'figure' && action.img) {
                    padCtx.save();
                    padCtx.globalCompositeOperation = 'source-over';
                    padCtx.fillStyle = action.isLight ? '#F7F7F5' : '#1B1B1A';
                    if (padCtx.roundRect) {
                        padCtx.beginPath();
                        padCtx.roundRect(action.x - 10, action.y - 10, action.w + 20, action.h + 20, 6);
                        padCtx.fill();
                    } else {
                        padCtx.fillRect(action.x - 10, action.y - 10, action.w + 20, action.h + 20);
                    }
                    padCtx.strokeStyle = action.isLight ? '#E5E5E0' : '#2C2C29';
                    padCtx.lineWidth = 1.5;
                    padCtx.stroke();
                    padCtx.drawImage(action.img, action.x, action.y, action.w, action.h);
                    padCtx.restore();
                }
            }

            function redrawPadHistory() {
                if (!canvas || !padCtx) return;
                padCtx.clearRect(0, 0, canvas.width, canvas.height);
                let startIdx = 0;
                for (let i = padHistory.length - 1; i >= 0; i--) {
                    if (padHistory[i].type === 'clear') {
                        startIdx = i + 1;
                        break;
                    }
                }
                for (let i = startIdx; i < padHistory.length; i++) {
                    drawPadAction(padHistory[i]);
                }
            }

            function commitActiveStroke() {
                if (!activeStroke) return;
                if (activeStroke.points && activeStroke.points.length === 1) {
                    drawPadAction(activeStroke);
                }
                if (activeStroke.points && activeStroke.points.length > 0) {
                    padHistory.push(activeStroke);
                    if (padHistory.length > 200) padHistory.shift();
                }
                activeStroke = null;
            }

            function exitPadPanIfActive() {
                if (padPanMode) {
                    padPanMode = false;
                    const panBtn = document.getElementById('btnPadPan');
                    if (panBtn) {
                        panBtn.classList.remove('active');
                        panBtn.style.background = '';
                        panBtn.style.borderColor = '';
                        panBtn.style.color = '';
                    }
                    if (canvas) canvas.style.cursor = 'crosshair';
                }
            }

            document.querySelectorAll('.tool-color-btn').forEach(btn => {
                btn.addEventListener('click', () => {
                    document.querySelectorAll('.tool-color-btn').forEach(b => b.classList.remove('active'));
                    btn.classList.add('active');
                    exitPadPanIfActive();
                    padErasing = false;
                    padColor = btn.getAttribute('data-color');
                    padLineWidth = 2.8;
                });
            });

            const btnEraser = document.getElementById('btnPadEraser');
            if (btnEraser) {
                btnEraser.addEventListener('click', () => {
                    exitPadPanIfActive();
                    padErasing = true;
                    padLineWidth = 24;
                    showToast("Ластик");
                });
            }

            const btnPen = document.getElementById('btnPadPen');
            if (btnPen) {
                btnPen.addEventListener('click', () => {
                    exitPadPanIfActive();
                    padErasing = false;
                    const activeSw = document.querySelector('.tool-color-btn.active');
                    padColor = activeSw ? activeSw.getAttribute('data-color') : (state.theme === 'dark' ? '#60A5FA' : '#1E3A8A');
                    padLineWidth = 2.8;
                });
            }

            const btnGrid = document.getElementById('btnPadGrid');
            if (btnGrid) {
                btnGrid.addEventListener('click', () => {
                    if (!canvas) return;
                    const isLight = state.theme !== 'dark';
                    const bgImg = canvas.style.backgroundImage || '';
                    if (!bgImg || bgImg.includes('linear-gradient')) {
                        canvas.style.backgroundImage = isLight
                            ? 'radial-gradient(rgba(20, 20, 19, 0.18) 1.5px, transparent 1.5px)'
                            : 'radial-gradient(rgba(255, 255, 255, 0.16) 1.5px, transparent 1.5px)';
                        canvas.style.backgroundSize = '24px 24px';
                        showToast("Сетка: точки");
                    } else if (bgImg.includes('radial-gradient')) {
                        canvas.style.backgroundImage = 'none';
                        showToast("Сетка: чистый лист");
                    } else {
                        canvas.style.backgroundImage = '';
                        canvas.style.backgroundSize = '24px 24px';
                        showToast("Сетка: клетки");
                    }
                });
            }

            const btnClear = document.getElementById('btnPadClear');
            if (btnClear) {
                btnClear.addEventListener('click', () => {
                    if (padCtx && canvas) {
                        if (padHistory.length > 0 && padHistory[padHistory.length - 1].type !== 'clear') {
                            padHistory.push({ type: 'clear' });
                            if (padHistory.length > 200) padHistory.shift();
                        }
                        padCtx.clearRect(0, 0, canvas.width, canvas.height);
                        showToast("Черновик очищен");
                    }
                });
            }

            const btnUndo = document.getElementById('btnPadUndo');
            if (btnUndo) {
                btnUndo.addEventListener('click', () => {
                    if (!padCtx || !canvas) return;
                    if (activeStroke) activeStroke = null;
                    if (padHistory.length === 0) {
                        showToast("Нечего отменять");
                        return;
                    }
                    padHistory.pop();
                    redrawPadHistory();
                });
            }
            // ==================== CALCULATOR WITH EXAM AUTO-LOCK ====================
            const calcOverlay = document.getElementById('calcOverlay');
            let calcExpr = '';

            window.toggleCalculator = function() {
                playClickSound();
                // Check exam or sprint mode lock
                const sprintActiveEl = document.getElementById('sprintActiveBox');
                const isSprintRunning = sprintActiveEl && sprintActiveEl.style.display === 'block';
                const isVariantRunning = variantTimerId !== null;

                if (isSprintRunning || isVariantRunning) {
                    playErrorSound();
                    triggerHaptic('error');
                    showToast("Калькулятор заблокирован на время экзамена по правилам ЕГЭ");
                    return;
                }

                if (calcOverlay) {
                    calcOverlay.classList.toggle('open');
                }
            };

            const btnCalc = document.getElementById('btnOpenCalc');
            if (btnCalc) btnCalc.addEventListener('click', toggleCalculator);

            if (calcOverlay) {
                calcOverlay.addEventListener('click', (e) => {
                    if (e.target === calcOverlay) toggleCalculator();
                });
            }

            
            // Keyboard shortcuts for calculator
            document.addEventListener('keydown', function(e) {
                const overlay = document.getElementById('calcOverlay');
                if (overlay && overlay.classList.contains('open')) {
                    if (e.key === 'Backspace') {
                        e.preventDefault();
                        calcInput('DEL');
                    } else if (e.key === 'Escape') {
                        overlay.classList.remove('open');
                    } else if (e.key === 'Enter' || e.key === '=') {
                        e.preventDefault();
                        calcInput('=');
                    } else if ('0123456789+-*/.()'.includes(e.key)) {
                        calcInput(e.key);
                    } else if (e.key.toLowerCase() === 'c') {
                        calcInput('C');
                    }
                }
            });

            // Parse decimal arithmetic explicitly; never execute calculator text as code.
            function evaluateCalcExpression(raw) {
                const text = String(raw).replace(/×/g, '*').replace(/−/g, '-').replace(/,/g, '.');
                if (!text || text.length > 256) throw new Error('Invalid expression');
                let pos = 0;
                const fail = () => { throw new Error('Invalid expression'); };
                function atom() {
                    const c = text[pos];
                    if (c === '+' || c === '-') { pos++; const val = atom(); return c === '-' ? -val : val; }
                    if (c === '(') { pos++; const val = sum(); if (text[pos++] !== ')') fail(); return val; }
                    const m = /^(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?/.exec(text.slice(pos));
                    if (!m) fail();
                    pos += m[0].length;
                    const val = Number(m[0]);
                    if (!Number.isFinite(val)) fail();
                    return val;
                }
                function product() {
                    let val = atom();
                    while (text[pos] === '*' || text[pos] === '/') {
                        const op = text[pos++], right = atom();
                        if (op === '/' && right === 0) fail();
                        val = op === '*' ? val * right : val / right;
                        if (!Number.isFinite(val)) fail();
                    }
                    return val;
                }
                function sum() {
                    let val = product();
                    while (text[pos] === '+' || text[pos] === '-') {
                        const op = text[pos++], right = product();
                        val = op === '+' ? val + right : val - right;
                        if (!Number.isFinite(val)) fail();
                    }
                    return val;
                }
                const result = sum();
                if (pos !== text.length || !Number.isFinite(result)) fail();
                return result;
            }

            window.calcInput = function(key) {
                playClickSound();
                const disp = document.getElementById('calcDisplay');
                if (!disp) return;
                if (key === 'C') {
                    calcExpr = '';
                    disp.textContent = '0';
                    return;
                }
                if (key === 'DEL' || key === 'BACKSPACE') {
                    calcExpr = calcExpr.slice(0, -1);
                    disp.textContent = calcExpr || '0';
                    return;
                }
                if (key === '=' || key === 'sqrt' || key === 'sqr') {
                    try {
                        let result = evaluateCalcExpression(calcExpr || '0');
                        if (key === 'sqrt') result = Math.sqrt(result);
                        if (key === 'sqr') result *= result;
                        if (!Number.isFinite(result)) throw new Error('Invalid result');
                        // Preserve useful significant digits, including very small numbers.
                        calcExpr = String(Number(result.toPrecision(14)));
                        disp.textContent = calcExpr;
                    } catch (e) {
                        calcExpr = '';
                        disp.textContent = 'Ошибка';
                    }
                    return;
                }
                if (/^[0-9.+−×*/()\-]$/.test(key) && calcExpr.length < 256) {
                    calcExpr += key;
                    disp.textContent = calcExpr;
                }
            };

            // ==================== FORMULA CHEAT SHEET MODAL ====================
            const formulaModal = document.getElementById('formulaModal');
            const btnOpenFormula = document.getElementById('btnOpenFormulaModal');
            const btnCloseFormula = document.getElementById('btnCloseFormulaModal');

            if (btnOpenFormula) {
                btnOpenFormula.addEventListener('click', () => {
                    playClickSound();
                    if (formulaModal) formulaModal.classList.add('open');
                });
            }

            if (btnCloseFormula) {
                btnCloseFormula.addEventListener('click', () => {
                    playClickSound();
                    if (formulaModal) formulaModal.classList.remove('open');
                });
            }

            if (formulaModal) {
                formulaModal.addEventListener('click', (e) => {
                    if (e.target === formulaModal) formulaModal.classList.remove('open');
                });
            }

            document.querySelectorAll('[data-ftab]').forEach(tabBtn => {
                tabBtn.addEventListener('click', () => {
                    playClickSound();
                    document.querySelectorAll('.formula-tab-btn').forEach(b => b.classList.remove('active'));
                    tabBtn.classList.add('active');
                    const targetId = tabBtn.getAttribute('data-ftab');
                    document.querySelectorAll('.formula-pane').forEach(p => {
                        p.style.display = p.id === targetId ? 'block' : 'none';
                    });
                });
            });

            // ==================== AI TUTOR (CLOUDFLARE WORKERS AI + D1 CACHE) ====================
            const AI_EXPLAIN_URL = 'https://termit-ege-bot.termit-ege-2026.workers.dev/api/ai/explain';
            const AI_CHECK_PART2_URL = 'https://termit-ege-bot.termit-ege-2026.workers.dev/api/ai/check-part2';
            const AI_STATUS_URL = 'https://termit-ege-bot.termit-ege-2026.workers.dev/api/ai/status';
            let currentAiTaskId = null;
            let aiBusy = false;
            const aiSessionCache = {};

            // Preserve semantic math when converting task HTML to AI plain text.
            function taskMathToText(value) {
                const spans = [];
                const mathSpans = {
                    'mfrac': ['(', ')'],
                    'mfrac-num': ['(', ')'],
                    'mfrac-den': ['/(', ')'],
                    'mvec': ['vec(', ')'],
                };
                return String(value ?? '').replace(/<\\/?(?:span|sup|sub|br|p|b|strong|code)(?:\\s+[^<>]*?)?\\s*\\/?>/gi, tag => {
                    if (/^<span\\b/i.test(tag)) {
                        const cls = tag.match(/\\bclass\\s*=\\s*["']([^"']+)["']/i)?.[1];
                        const pair = mathSpans[cls] || ['', ''];
                        spans.push(pair[1]);
                        return pair[0];
                    }
                    if (/^<\\/span\\s*>$/i.test(tag)) return spans.pop() || '';
                    if (/^<sup\\b/i.test(tag)) return '^(';
                    if (/^<sub\\b/i.test(tag)) return '_(';
                    if (/^<\\/(?:sup|sub)\\s*>$/i.test(tag)) return ')';
                    if (/^<br\\b|^<\\/p\\s*>$/i.test(tag)) return '\\n';
                    return '';
                }).replace(/&(?:lt|gt|amp|nbsp);/g, entity => ({'&lt;':'<','&gt;':'>','&amp;':'&','&nbsp;':' '})[entity]).trim();
            }

            function formatPart2CheckHtml(rawText) {
                let safe = escapeHTML(String(rawText || '').trim());
                safe = safe.replace(/\\*\\*(.+?)\\*\\*/g, '<strong>$1</strong>');
                safe = safe.replace(/^(Оценка по критериям ЕГЭ:.*|Вердикт:.*|Разбор по критериям:|Как добрать до \\d+ баллов:)/gm, '<strong>$1</strong>');
                return safe.replace(/\\n/g, '<br>');
            }

            window.checkPart2WithAi = async function(taskId) {
                playClickSound();
                if (!userHasPro) {
                    trackAnalyticsEvent('limit_hit', 'part2_ai_check_pro_gate');
                    openProModal('Проверка заданий второй части строго по критериям ЕГЭ ФИПИ доступна только с подпиской PRO.', 'part2_ai_check_pro_gate');
                    return;
                }
                const t = FIPI_TASKS.find(x => x.id === taskId);
                if (!t) return;
                const input = document.getElementById(`ans-${taskId}`);
                const resBox = document.getElementById(`part2VerifyResult-${taskId}`);
                const btn = document.getElementById(`aiCheckBtn-${taskId}`);
                const userSolution = input ? input.value.trim() : (variantPart2Answers[taskId] || '').trim();

                if (!userSolution) {
                    showToast('Запишите решение или ответ перед проверкой');
                    if (input) input.focus();
                    return;
                }

                variantAnswers[taskId] = userSolution;
                variantPart2Answers[taskId] = userSolution;

                const tgInit = (typeof tg !== 'undefined' && tg && tg.initData) ? tg.initData : '';
                if (!tgInit) {
                    if (resBox) {
                        resBox.style.display = 'block';
                        resBox.innerHTML = 'ИИ-проверка работает при запуске приложения внутри Telegram-бота <strong>@Terrmitege_bot</strong>.';
                    }
                    return;
                }

                if (btn) {
                    btn.disabled = true;
                    btn.textContent = 'Проверяю...';
                }
                if (resBox) {
                    resBox.style.display = 'block';
                    resBox.innerHTML = '<strong>Эксперт ИИ проверяет решение по критериям ЕГЭ…</strong>';
                }

                try {
                    const res = await fetch(AI_CHECK_PART2_URL, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-Tg-Init-Data': tgInit,
                        },
                        body: JSON.stringify({
                            userSolution,
                            task: {
                                id: t.id,
                                num: t.num,
                                topic: t.topic,
                                text: taskMathToText(t.text),
                                solution: taskMathToText(t.solution),
                                answer: t.answer,
                            },
                        }),
                    });
                    const data = await res.json();
                    if (!res.ok || !data.ok) {
                        if (data.error === 'pro_required') {
                            openProModal(data.message || 'ИИ-проверка второй части доступна только в PRO.', 'part2_ai_check_pro_gate');
                            if (resBox) resBox.style.display = 'none';
                            return;
                        }
                        if (resBox) {
                            resBox.innerHTML = `<span style="color:var(--danger); font-weight:600;">${escapeHTML(data.message || 'Не удалось выполнить проверку.')}</span>`;
                        }
                        return;
                    }

                    const score = typeof data.score === 'number' ? data.score : null;
                    const maxPts = data.maxPoints || MAX_POINTS[t.num] || 2;
                    let badgeColor = 'var(--text-main)';
                    if (score !== null) {
                        badgeColor = score === maxPts ? 'var(--success)' : score > 0 ? '#D97706' : 'var(--danger)';
                        setPart2Score(taskId, score);
                        variantPart2Scores[taskId] = score;
                        const radio = document.querySelector(`input[name="crit-${taskId}"][value="${score}"]`);
                        if (radio) radio.checked = true;
                        const markBtn = document.getElementById(`markPart2Btn-${taskId}`);
                        if (markBtn) markBtn.textContent = `Зафиксировать (${score} б.)`;
                        renderVariantStepper();
                        showToast(`ИИ-проверка: ${score} из ${maxPts} б.`);
                    }

                    if (resBox) {
                        resBox.innerHTML = `
                            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px; padding-bottom:6px; border-bottom:1px solid var(--border);">
                                <span style="font-weight:700; color:var(--text-main);">ИИ-проверка по критериям ЕГЭ (№${t.num})</span>
                                ${score !== null ? `<span style="font-family:'JetBrains Mono', monospace; font-weight:700; color:${badgeColor};">${score} / ${maxPts} б.</span>` : ''}
                            </div>
                            <div style="line-height:1.5; color:var(--text-main);">${formatPart2CheckHtml(data.analysis)}</div>
                        `;
                    }
                } catch {
                    if (resBox) {
                        resBox.innerHTML = '<span style="color:var(--danger);">Ошибка соединения с сервером. Попробуйте ещё раз.</span>';
                    }
                } finally {
                    if (btn) {
                        btn.disabled = false;
                        btn.textContent = userHasPro ? '✨ Проверить ИИ (ЕГЭ)' : '🔒 ИИ-проверка (PRO)';
                    }
                }
            };

            let aiQuotaPro = false;
            window.openAiProOffer = function() {
                if (userHasPro || aiQuotaPro) return;
                window.closeAiTutor();
                window.openProModal('Безлимитные ИИ-разборы доступны по подписке PRO.', 'ai_limit');
            };
            function updateAiQuotaBadge(pro, remaining) {
                aiQuotaPro = Boolean(pro || userHasPro);
                const badge = document.getElementById('aiQuotaBadge');
                if (!badge) return;
                if (aiQuotaPro) {
                    badge.textContent = '✨ PRO — Безлимит';
                    badge.style.cursor = 'default';
                } else if (typeof remaining === 'number') {
                    badge.textContent = `Осталось: ${remaining} из 2 (в PRO безлимит)`;
                    badge.style.cursor = 'pointer';
                } else {
                    badge.textContent = 'Базовый: 2 в день (в PRO безлимит)';
                    badge.style.cursor = 'pointer';
                }
            }

            window.showAiTaskHint = function() {
                if (!currentAiTaskId) return;
                const t = FIPI_TASKS.find(x => x.id === currentAiTaskId);
                const box = document.getElementById('aiResponseBox');
                if (!t || !box) return;
                box.innerHTML = `<strong>Подсказка к задаче №${t.num}:</strong><br>${escapeHTML(taskMathToText(t.hint || 'Внимательно выпиши все данные из условия и проверь формулы.'))}`;
            };

            function formatAiResponseHtml(rawText) {
                let safe = escapeHTML(String(rawText || '').trim());
                safe = safe.replace(/\\*\\*(.+?)\\*\\*/g, '<strong>$1</strong>');
                safe = safe.replace(/^(Суть задачи:|Пошаговое решение:|На что обратить внимание:|Ответ:)/gm, '<strong>$1</strong>');
                return safe.replace(/\\n/g, '<br>');
            }

            window.openAiTutor = function(taskId) {
                playClickSound();
                const t = FIPI_TASKS.find(x => x.id === taskId);
                if (!t) return;
                currentAiTaskId = taskId;

                const numBadge = document.getElementById('aiTaskNumBadge');
                if (numBadge) numBadge.textContent = `Задача №${t.num}`;
                const preview = document.getElementById('aiTaskPreview');
                if (preview) {
                    const shortText = taskMathToText(t.text);
                    preview.textContent = `№${t.num}: ${shortText.length > 150 ? shortText.slice(0, 150) + '…' : shortText}`;
                }
                const figWrap = document.getElementById('aiTaskFigWrap');
                const figInner = document.getElementById('aiTaskFigInner');
                if (figWrap && figInner) {
                    let rawFig = FIGURES[t.id];
                    if (rawFig) {
                        const tr = rawFig.trim();
                        if (!tr.startsWith('<svg') && !/<img\b/i.test(tr)) {
                            rawFig = `<svg viewBox="0 0 320 180" style="width:96px; height:54px; display:block;">${tr}</svg>`;
                        }
                        if (state.theme !== 'dark') {
                            rawFig = rawFig
                                .replace(/#0c0f17/gi, '#F7F7F5')
                                .replace(/#f8fafc/gi, '#141413')
                                .replace(/#38bdf8/gi, '#1E3A8A')
                                .replace(/#fbbf24/gi, '#B45309')
                                .replace(/#34d399/gi, '#15803D');
                        }
                        figInner.innerHTML = rawFig;
                        figWrap.style.display = 'flex';
                    } else {
                        figInner.innerHTML = '';
                        figWrap.style.display = 'none';
                    }
                }
                const limitCta = document.getElementById('aiLimitCta');
                if (limitCta) limitCta.style.display = 'none';
                const inp = document.getElementById('aiQuestionInput');
                if (inp) inp.value = '';

                const cachedSimple = aiSessionCache[`${taskId}:simple`];
                const box = document.getElementById('aiResponseBox');
                if (box) {
                    box.innerHTML = cachedSimple
                        ? formatAiResponseHtml(cachedSimple)
                        : 'Выбери кнопку выше или задай свой вопрос — разберу решение максимально простым языком!';
                }
                updateAiQuotaBadge(userHasPro, null);

                const modal = document.getElementById('aiModal');
                if (modal) modal.classList.add('open');

                const tgInit = (typeof tg !== 'undefined' && tg && tg.initData) ? tg.initData : '';
                if (tgInit) {
                    fetch(AI_STATUS_URL, { headers: { 'X-Tg-Init-Data': tgInit } })
                        .then(r => r.json())
                        .then(d => {
                            if (d && d.ok) updateAiQuotaBadge(d.pro, d.remaining);
                        })
                        .catch(() => {});
                }
            };

            window.closeAiTutor = function() {
                const modal = document.getElementById('aiModal');
                if (modal) modal.classList.remove('open');
            };

            const aiModalEl = document.getElementById('aiModal');
            if (aiModalEl) {
                aiModalEl.addEventListener('click', (e) => {
                    if (e.target === aiModalEl) closeAiTutor();
                });
            }

            window.submitAiQuestion = function() {
                const inp = document.getElementById('aiQuestionInput');
                const q = inp ? inp.value.trim() : '';
                if (!q) {
                    showToast('Введите вопрос по задаче');
                    return;
                }
                requestAiExplain('simple', q);
            };

            window.requestAiExplain = async function(mode = 'simple', customQuestion = '') {
                if (aiBusy || !currentAiTaskId) return;
                const t = FIPI_TASKS.find(x => x.id === currentAiTaskId);
                if (!t) return;

                const cacheKey = !customQuestion ? `${t.id}:${mode}` : '';
                const box = document.getElementById('aiResponseBox');
                const limitCta = document.getElementById('aiLimitCta');
                if (limitCta) limitCta.style.display = 'none';

                if (cacheKey && aiSessionCache[cacheKey]) {
                    if (box) box.innerHTML = formatAiResponseHtml(aiSessionCache[cacheKey]);
                    return;
                }

                const tgInit = (typeof tg !== 'undefined' && tg && tg.initData) ? tg.initData : '';
                if (!tgInit) {
                    if (box) box.innerHTML = 'ИИ-репетитор работает при запуске приложения внутри Telegram-бота <strong>@Terrmitege_bot</strong>.';
                    return;
                }

                aiBusy = true;
                if (box) box.innerHTML = 'Готовлю простое и подробное объяснение…';

                try {
                    const res = await fetch(AI_EXPLAIN_URL, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-Tg-Init-Data': tgInit,
                        },
                        body: JSON.stringify({
                            mode,
                            question: customQuestion,
                            task: {
                                id: t.id,
                                num: t.num,
                                topic: t.topic,
                                text: taskMathToText(t.text),
                                hint: taskMathToText(t.hint),
                                trap: taskMathToText(t.trap),
                                solution: taskMathToText(t.solution),
                                answer: t.answer,
                            },
                        }),
                    });
                    const data = await res.json();
                    if (!res.ok || !data.ok) {
                        if (data.error === 'base_limit') {
                            updateAiQuotaBadge(false, 0);
                            if (box) box.innerHTML = escapeHTML(data.message || 'Дневной лимит (2 разбора) исчерпан.');
                            if (limitCta) limitCta.style.display = 'block';
                        } else {
                            if (box) box.innerHTML = escapeHTML(data.message || 'Не удалось получить разбор. Попробуйте ещё раз.');
                        }
                        return;
                    }
                    if (cacheKey) aiSessionCache[cacheKey] = data.answer;
                    if (box) box.innerHTML = formatAiResponseHtml(data.answer);
                    updateAiQuotaBadge(data.pro, data.remaining);
                    if (customQuestion) {
                        const inp = document.getElementById('aiQuestionInput');
                        if (inp) inp.value = '';
                    }
                } catch (e) {
                    if (box) box.innerHTML = 'Ошибка соединения с сервером. Проверьте интернет и попробуйте снова.';
                } finally {
                    aiBusy = false;
                }
            };

            // Listeners for bottom navigation dock
            document.querySelectorAll('.nav-tab-btn').forEach(btn => {
                btn.addEventListener('click', function(e) {
                    e.preventDefault();
                    const tab = this.getAttribute('data-tab');
                    if (tab) switchTab(tab);
                });
            });

            document.addEventListener('click', function(e) {
                const navBtn = e.target.closest('.nav-tab-btn');
                if (navBtn) {
                    e.preventDefault();
                    const tab = navBtn.getAttribute('data-tab');
                    if (tab) switchTab(tab);
                    return;
                }
                const goTabBtn = e.target.closest('[data-go-tab]');
                if (goTabBtn) {
                    e.preventDefault();
                    const tab = goTabBtn.getAttribute('data-go-tab');
                    if (tab) switchTab(tab);
                    return;
                }
            });

            // INITIALIZATION
            // Telegram User Personalization
            if (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) {
                const u = tg.initDataUnsafe.user;
                const name = u.first_name || u.username || 'Ученик';
                const dashUserName = document.getElementById('dashUserName');
                if (dashUserName) dashUserName.textContent = name;
                const userPill = document.getElementById('tgUserPill');
                const userNameEl = document.getElementById('tgUserName');
                if (userPill && userNameEl) {
                    userNameEl.textContent = name;
                    userPill.style.display = 'inline-flex';
                }
            }

            // Telegram CloudStorage Auto-Restore (both full and compact keys)
            if (tg && tg.CloudStorage && tg.CloudStorage.getItem && tg.isVersionAtLeast && tg.isVersionAtLeast('6.9')) {
                try {
                    const restoreKey = (key) => {
                        tg.CloudStorage.getItem(key, function(err, val) {
                            if (!err && val) {
                                try {
                                    const cloudData = JSON.parse(val);
                                    mergeCloudState(cloudData);
                                } catch(e) {}
                            }
                        });
                    };
                    restoreKey('termit_state_v2');
                    restoreKey('termit_core_state_v2');
                } catch(e) {}
            }

            // Server-side Cloudflare D1 Auto-Restore & Subscription status
            if (tg && tg.initData) {
                try {
                    fetch(PROGRESS_API_URL, {
                        method: 'GET',
                        headers: { 'X-Tg-Init-Data': tg.initData }
                    })
                    .then(r => r.ok ? r.json() : null)
                    .then(res => {
                        if (res && res.ok) {
                            if (res.subscription) {
                                const sub = res.subscription;
                                userHasPro = Boolean(sub.active);
                                freeSprintsUsed = Number(sub.free_sprints_used || 0);
                                if (sub.next_free_sprint_at) {
                                    const nMs = Date.parse(sub.next_free_sprint_at);
                                    if (!Number.isNaN(nMs)) nextFreeSprintAt = nMs;
                                }
                                myReferralLink = verifiedReferralLink(sub.ref_link) || myReferralLink;
                                const badge = document.getElementById('subStatusBadge');
                                const desc = document.getElementById('subStatusDesc');
                                if (badge) {
                                    if (sub.active) {
                                        let badgeLabel = 'PRO (бессрочно)';
                                        if (sub.until) {
                                            const todayStr = new Date().toISOString().slice(0, 10);
                                            const diffDays = Math.round((Date.parse(sub.until + 'T00:00:00Z') - Date.parse(todayStr + 'T00:00:00Z')) / 86400000);
                                            if (Number.isNaN(diffDays)) {
                                                badgeLabel = `PRO до ${sub.until}`;
                                            } else if (diffDays <= 0) {
                                                badgeLabel = 'PRO (последний день)';
                                            } else {
                                                badgeLabel = `PRO (${diffDays} дн.)`;
                                            }
                                        }
                                        badge.textContent = badgeLabel;
                                        badge.className = 'tag tag-solved';
                                    } else {
                                        badge.textContent = 'Базовый';
                                        badge.className = 'tag tag-part2';
                                    }
                                }
                                if (desc) {
                                    const cnt = sub.referrals_count || 0;
                                    const mod = cnt % 3;
                                    desc.textContent = `${mod} из 3`;
                                    const refFill = document.getElementById('refProgressFill');
                                    if (refFill) refFill.style.width = `${Math.round((mod / 3) * 100)}%`;
                                }
                                try { renderTasks(); } catch(e) {}
                                try { renderVariantPresets(); } catch(e) {}
                            }
                            if (res.state) {
                                const hadNew = mergeCloudState(res.state);
                                applyAppTheme();
                                if (hadNew) {
                                    showToast('Прогресс восстановлен с сервера');
                                }
                            } else if ((state.solvedIds || []).length > 0) {
                                syncProgressToServer(true);
                            }
                        }
                    })
                    .catch(() => {});
                } catch(e) {}
            }

            window.addBatchErrorsToSRS = function(ids) {
                if (!Array.isArray(ids) || ids.length === 0) return;
                const now = Date.now();
                let added = 0;
                ids.forEach(id => {
                    if (!state.srsQueue[id]) added++;
                    state.srsQueue[id] = { stage: 0, nextReview: now, errorCount: ((state.srsQueue[id] && state.srsQueue[id].errorCount) || 0) + 1 };
                });
                saveState();
                playSuccessSound();
                showToast(`Добавлено в «Повтор»: ${ids.length} зад. (новых: ${added})`);
            };

            applyAppTheme();
            updateDashboard();
            renderNumStrip();
            renderVariantPresets();
            loadLeaderboard(false);
            trackAnalyticsEvent('session_open', String((state.solvedIds || []).length));
        })();
    </script>
</body>
</html>
"""

# Perform exact replacement of tasks and figures JSON
with open(os.path.join(SCRIPT_DIR, "btn_streak_bg.png"), "rb") as _f:
    btn_streak_b64 = base64.b64encode(_f.read()).decode("ascii")
with open(os.path.join(SCRIPT_DIR, "btn_check_bg.jpg"), "rb") as _f:
    btn_check_b64 = base64.b64encode(_f.read()).decode("ascii")
with open(os.path.join(SCRIPT_DIR, "score_card_bg.jpg"), "rb") as _f:
    score_card_b64 = base64.b64encode(_f.read()).decode("ascii")
with open(os.path.join(SCRIPT_DIR, "header_bg.png"), "rb") as _f:
    header_bg_b64 = base64.b64encode(_f.read()).decode("ascii")
with open(os.path.join(SCRIPT_DIR, "btn_sprint_bg.jpg"), "rb") as _f:
    btn_sprint_b64 = base64.b64encode(_f.read()).decode("ascii")
with open(os.path.join(SCRIPT_DIR, "avatar.jpg"), "rb") as _f:
    avatar_b64 = base64.b64encode(_f.read()).decode("ascii")

with open(os.path.join(SCRIPT_DIR, "ai_termit_mascot.png"), "rb") as _f:
    ai_mascot_b64 = base64.b64encode(_f.read()).decode("ascii")

final_html = (
    HTML_CONTENT
    .replace("__TASKS_JSON__", tasks_json)
    .replace("__FIGURES_JSON__", figures_json)
    .replace("__BTN_STREAK_B64__", btn_streak_b64)
    .replace("__BTN_CHECK_B64__", btn_check_b64)
    .replace("__SCORE_CARD_B64__", score_card_b64)
    .replace("__HEADER_BG_B64__", header_bg_b64)
    .replace("__BTN_SPRINT_B64__", btn_sprint_b64)
    .replace("__AVATAR_B64__", avatar_b64)
    .replace("__AI_MASCOT_B64__", ai_mascot_b64)
)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

# Export compact authentic task bank for Cloudflare Worker (prevents AI cache poisoning & client tampering)
_worker_bank_path = os.path.join(SCRIPT_DIR, "cf_worker", "src", "tasks_bank.json")
with open(_worker_bank_path, "w", encoding="utf-8") as _bf:
    json.dump(_worker_bank_payload, _bf, ensure_ascii=False, separators=(",", ":"))

print(f"Successfully generated complete Tier-1 index.html: {OUTPUT_FILE} (size: {len(final_html)} bytes)")
