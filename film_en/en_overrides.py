# en_overrides.py (2026-12-02): replacements for the English version. Matches the title font to the title card and speeds up the typing of English text
import os
from PIL import Image, ImageFont
import build_seisho as B, opening_type as OT, build_v11 as V
TT = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(B.__file__)), 'fonts/texgyreheros-bold.otf'), 56)
_run = OT.run
def run(x, y, text, f, fill, cps=None, track=0):       # English (mostly ASCII) text is typed 2.2× faster
    if cps and sum(ord(ch) < 0x2100 for ch in text) > 0.8*max(1, len(text)): cps *= 2.2
    return _run(x, y, text, f, fill, cps, track)
OT.run = run
def title_runs():
    S = B.S['title']; y = B.HH/2 - 40
    return [OT.run(B.LX, y, S['ja'], TT, B.INK, 10, 2)]
def title_end():
    im, d = B.canvas(); S = B.S['title']
    d.text((B.W/2, B.HH/2 - 30), S['ja'], font=TT, fill=B.INK, anchor='ma'); return im
def copyright_screen():
    return Image.open(os.environ['COPYRIGHT_PNG']).convert('RGB').resize((B.W, B.HH), Image.LANCZOS)
OT.title_runs = title_runs; V.title_end = title_end; V.copyright_screen = copyright_screen
def _nojp(*a, **k): raise RuntimeError('a Japanese or Lora font was called in the English version')   # guarantees that no Japanese font enters the English version
B.jp = B.en = B.de = _nojp
