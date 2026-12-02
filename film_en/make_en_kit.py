# make_en_kit.py (2026-12-02): prepares the set of files for building the English version of Helicoid, Quietly Rising.
#   Usage: python3 make_en_kit.py <film folder of the repository> <output folder>
#   1) copies film to the output folder and replaces screens.json with English-only text (English goes in the Japanese fields, the English fields are left empty)
#   2) replaces the Japanese elements drawn on screen (draft numbers, 2× label, the adopted seal) with English ones
#   3) English has more characters, so the typing speed and screen durations are fitted to the English text (duration = typing + reading time)
import sys, os, json, shutil, re
from PIL import ImageFont, Image, ImageDraw
SRC, DST = sys.argv[1], sys.argv[2]
if os.path.exists(DST): shutil.rmtree(DST)
shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns('__pycache__'))
S = json.load(open(f'{SRC}/screens.json', encoding='utf-8'))
# all English text is set in a Helvetica-style face (TeX Gyre Heros, GUST Font License) (artist's decision, 12/2)
shutil.copytree(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts'), f'{DST}/fonts', dirs_exist_ok=True)
HV = lambda sz, w=400: ImageFont.truetype(f'{DST}/fonts/texgyreheros-' + ('bold' if w >= 500 else 'regular') + '.otf', sz)
MJ = HV
d = ImageDraw.Draw(Image.new('RGB', (8, 8)))
def wrap(text, f, width):
    out, cur = [], ''
    for w in text.split(' '):
        t = (cur + ' ' + w).strip()
        if cur and d.textlength(t, font=f) > width: out.append(cur); cur = w
        else: cur = t
    return out + ([cur] if cur else [])
SPEED = 2.2                                   # English is typed 2.2× faster than Japanese (less information per character)
READ = 3.5                                    # reading time after typing ends (seconds)
def need(chars, cps): return chars/(cps*SPEED) + READ
E = {}
E['_note'] = 'English version (2026-12-02). Shows English only. English text is in the ja fields and the en fields are empty (screen layout as in the Japanese version)'
E['title'] = {'ja': 'Helicoid, Quietly Rising', 'en': ''}
EPI_EN = '“They constitute and maintain themselves by creating and maintaining a difference from their environment …”'
E['epigraph'] = {'de': S['epigraph']['de'], 'ja': wrap(EPI_EN, MJ(19), 600),
                 'cite': 'Niklas Luhmann, Soziale Systeme, 1984, S. 35 / Social Systems, trans. J. Bednarz, Jr., with D. Baecker, 1995, p. 17'}
E['before'] = []
for it in S['before']:
    n = {'ja': [it['en']], 'en': '', 'sec': it['sec']}
    if it.get('big'): n['big'] = True; n['ja'] = [it['en'].upper()]  # screen 04: the words of the command in capitals (12/2)
    n['sec'] = round(max(it['sec'], need(len(it['en']), 8 if it.get('big') else 18)), 1)
    E['before'].append(n)
E['carry'] = {'ja': [S['carry']['en']], 'en': '', 'sec': round(max(S['carry']['sec'], need(len(S['carry']['en']), 18)), 1)}
E['orbit'] = {'ja': S['orbit']['en'], 'en': ''}
c = S['concept']
E['concept'] = {'ja': wrap(c['en'], MJ(19), 860), 'en': '',
                'fig_left': {'ja': ['Hideo Kawamoto, “Third-Generation Systems: Autopoiesis,”', 'Gendai Shisō, Sept. 1993, p. 46'], 'en': ''},
                'fig_right': {'ja': 'Kawamoto’s cycle read as a tower (the artist’s interpretation)', 'en': ''},
                'delay': c['delay']}
E['concept']['sec'] = round(max(c['sec'], c['delay'] + need(len(c['en']), 18)), 1)
E['drafts'] = {k: [[v[0][1], '']] for k, v in S['drafts'].items()}
T = dict(S['timing']); T['epigraph'] = round(max(T['epigraph'], len(S['epigraph']['de'])/45 + need(len(EPI_EN), 18)), 1)
E['timing'] = T
for k in S:
    if k not in E and k != 'sheet_ja': E[k] = S[k]
json.dump(E, open(f'{DST}/screens.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# replace the Japanese elements drawn on screen with English ones
def patch(fn, pairs):
    p = f'{DST}/{fn}'; s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) >= 1, (fn, a); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
ROM = "['','I','II','III','IV','V'][it]"
patch('build_v11.py', [
    ('f"第{B.KAN[it]}稿", mj(24, 500), B.INK, 6)', 'f"DRAFT {' + ROM + '}", mj(24, 500), B.INK, 4)'),
    ('d.text((x0, y0 + 36), f"DRAFT_{[\'\',\'I\',\'II\',\'III\',\'IV\',\'V\'][it]}", font=me(14), fill=B.EN_C)', 'pass'),
    ('sx, sy = x0 + 118, y0 + 1', 'sx, sy = x0 + 190, y0 + 1'),
    ('d.text((sx + 14, sy + 14), "定", font=B.jp(18, "Bold"), fill=B.VERM, anchor="mm")', 'd.line([(sx + 7, sy + 15), (sx + 12, sy + 21), (sx + 22, sy + 8)], fill=B.VERM, width=3, joint="curve")'),
    ('"2×  2倍速"', 'f"{int(os.environ.get(\'SPEED24\', \'2\'))}×"'),   # Instagram version (under 3 min): SPEED24=6 plays stones 2–4 at 6× (12/2)
    ('d.text((B.W/2, B.HH - 102), o["ja"], font=mj(21), fill=B.INK + (a8,), anchor="ma")',
     'ls = B.wrap_px(d, o["ja"], mj(21), 1100); [d.text((B.W/2, B.HH - 122 + 30*i - 15*(len(ls) - 1)), l, font=mj(21), fill=B.INK + (a8,), anchor="ma") for i, l in enumerate(ls)]'),
    ('/16', '/24')])
patch('build_v12.py', [
    ('if idx % 2: continue', "if idx % int(os.environ.get('SPEED24', '2')): continue"),
    ('f"第{B.KAN[it]}稿", mj(16, 500), B.INK, 4)', 'f"DRAFT {' + ROM + '}", mj(16, 500), B.INK, 2)'),
    ('d.text((x + 84, ty + 4), f"DRAFT_{[\'\',\'I\',\'II\',\'III\',\'IV\',\'V\'][it]}", font=me(11), fill=B.EN_C)', 'pass'),
    ('OT.run(x0, 58, "".join(e["ja"]), mj(15), B.INK)', 'OT.run(x0, 58, " ".join(e["ja"]), mj(15), B.INK)'),
    ('/16', '/24')])
patch('opening_type.py', [('8 if big else 18, 12 if big else 0)', '8 if big else 18, 0)'),
    ('mj = lambda sz, w=400: var(f"{FD}/MPLUS1Code.ttf", sz, w)', '_HV = __import__("os").path.dirname(__import__("os").path.abspath(__file__)) + "/fonts/texgyreheros-"\nmj = lambda sz, w=400: ImageFont.truetype(_HV + ("bold" if w >= 500 else "regular") + ".otf", sz)'),
    ('me = lambda sz, w=400: var(f"{FD}/JetBrainsMono.ttf", sz, w)', 'me = mj\nORB = lambda sz: ImageFont.truetype(_HV.replace("texgyreheros-", "Workbench.ttf"), sz)  # screen 04, the words of the command: Workbench (Amiga style), default axes SCAN 0, BLED 0 (chosen by the artist, 12/2)\nGREEN = (24, 150, 72)'),
    ('fj = mj(36, 300) if big else mj(22)', 'fj = ORB(80) if big else mj(22)'),
    ('for x in B.wrap_px(_d, l, fj, B.LW)]', 'for x in B.wrap_px(_d, l, fj, 1060 if big else B.LW)]'),
    ('lh = 58 if big else 40', 'lh = 84 if big else 40'),
    ('R.append(run(B.LX, y, l, fj, B.INK, 8 if big else 18, 0))', 'R.append(run(B.LX, y, l, fj, GREEN if big else B.INK, 8 if big else 18, 0))')])
print('KIT_OK', DST, json.dumps({k: E[k].get('sec') for k in ['carry', 'concept']}), [b['sec'] for b in E['before']], T)
for f in ('en_overrides.py', 'helix_concept_video_en.py', 'build_en.py', 'bgm_en.py'):
    shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), f), f'{DST}/{f}')
