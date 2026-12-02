# bgm_en.py (2026-12-02): music for the English version. Synthesizes bgm_synth_1010.py (music of the Japanese version) with its section times replaced by the MARKs of the English main film.
#   Piece, timbre and structure are as in the Japanese version; section changes move later by as much as the English text screens are longer.
#   Usage: python bgm_en.py <bgm_synth_1010.py> <build log of the main film (MARK and DONE lines)> <output wav>
import sys, re, os
SRC, LOG, OUT = sys.argv[1:4]
s = open(SRC, encoding='utf-8').read(); log = open(LOG, encoding='utf-8').read()
M = {k: float(v) for k, v in re.findall(r'^MARK (\w+) ([\d.]+)', log, re.M)}
T = float(re.findall(r'^DONE \S+ ([\d.]+)s', log, re.M)[-1])
dr, d5, C, Mn, O, E = M['drafts'], M['d5'], M['carry'], M['main'], M['orbit'], M['ending']
k = dr / 42.3                                   # stretch factor of the opening (title, epigraph, instruction)
f = lambda x: f'{x:.2f}'
R = [('if s<20:', f'if s<{f(20*k)}:'), ('if s<31:', f'if s<{f(31*k)}:'),
     ('110.79<=s<153.45', f'{f(Mn + (110.79 - 66.5)*(O - Mn)/86.95)}<=s<{f(O)}'),
     ('s<60.10', f's<{f(C)}'), ('s<66.50', f's<{f(Mn)}'), ('if s<153.45', f'if s<{f(O)}'),
     ('(s-66.50)/86.95', f'(s-{f(Mn)})/{f(O - Mn)}'),
     ('int(165.45/bar)', f'int({f(E)}/bar)'), ('50.85<=s<53.85', f'{f(d5 - 3)}<=s<{f(d5)}'),
     ('int(sr*175.20)', f'int(sr*{f(T)})'), ("wf.write('full.wav'", f"wf.write({OUT!r}")]
for a, b in R:
    n = s.count(a); assert n >= 1, ('replacement target not found', a); s = s.replace(a, b)
assert T < 82*60/84*4, 'main film is longer than the maximum music length'
print('BGM_MARKS', {k_: round(v, 2) for k_, v in M.items()}, 'TOTAL', T, flush=True)
if os.environ.get('BGM_DRY'): print(s); sys.exit()
exec(compile(s, 'bgm_en_generated', 'exec'), {'__name__': '__main__'})
