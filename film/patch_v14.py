# v14 (10/19): replaces only the text of the ending copyright screen, to remove the name and account name from the submission.
#   old (copyright with the account name, given as the 3rd argument) → new "All rights reserved." (same font, position and fade)
#   Method: the ending is "title still → copyright screen (crossfade) → hold → blank (fade)", so every frame is
#         a×(title still) + b×(copyright still) + c×(final blank). All three reference frames are taken from the source video
#         by measurement (colour, background pattern and old glyph shapes match the source exactly), and a, b, c are solved per frame by least squares,
#         b×(new copyright screen − old copyright screen) is added. The old text disappears and the new text appears at the same density. Nothing outside the box changes.
#   Usage: python patch_v14.py <v13 720p mp4> <output folder> "<old copyright text>" → writes the replaced frames as PNG and prints the start frame number
import sys, os, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
W, HH, FPS = 1280, 720, 20
BG, GREY = np.array((239, 237, 232), float), (128, 124, 118)   # colour as drawn (shifts slightly in the actual video through colour conversion)
FONT = os.environ.get("MONO_FONT", "/content/fonts_mono/JetBrainsMono.ttf")
OLD, NEW = None, "All rights reserved."  # OLD is given as the 3rd argument
T0, TP = 167.0, 169.0  # read only after T0 / TP = time when the ending title is still

def screen(text):
    f = ImageFont.truetype(FONT, 16)
    try: f.set_variation_by_axes([400])
    except Exception: pass
    im = Image.new("RGB", (W, HH), tuple(int(v) for v in BG)); ImageDraw.Draw(im).text((W/2, HH/2), text, font=f, fill=GREY, anchor="mm")
    return np.asarray(im, float)

def frames(path, t0):  # read everything from the start and discard frames before t0 (avoids seek rounding errors)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); k = 0
    while True:
        b = p.stdout.read(W*HH*3)
        if len(b) < W*HH*3: break
        if k >= int(round(t0*FPS)): yield np.frombuffer(b, np.uint8).reshape(HH, W, 3).copy()  # kept as uint8 (to save memory)
        k += 1

def dark(a, mask):  # mean colour of the darkest 1% of the text (per channel)
    v = a[mask]; k = max(1, len(v)//100); return np.sort(v, 0)[:k].mean(0)

def patch(src, outdir):
    os.makedirs(outdir, exist_ok=True)
    c_old, c_new = screen(OLD), screen(NEW)
    m = (np.abs(c_old - BG).max(2) > 2) | (np.abs(c_new - BG).max(2) > 2)
    ys, xs = np.where(m); y0, y1, x0, x1 = ys.min() - 8, ys.max() + 9, xs.min() - 60, xs.max() + 61  # wide, allowing for font differences
    box = lambda f: f[y0:y1, x0:x1].astype(float)
    fs = list(frames(src, T0)); n0 = int(round(T0*FPS))
    avg = lambda a, b: np.mean([box(f) for f in fs[a:b]], 0)                      # mean of consecutive frames (reduces compression noise)
    ip = int(round((TP - T0)*FPS)); P, Z = avg(ip - 8, ip + 8), avg(len(fs) - 8, len(fs))  # title still / final blank (measured)
    gray = lambda a: np.abs(a - Z).sum(2)
    c0 = next(i for i in range(ip, len(fs)) if np.abs(box(fs[i]) - P).mean() > 1.0)  # start of the fade from title to copyright screen
    h = c0 + int(1.5*FPS) + int(0.75*FPS)                                          # middle of the 1.5 s hold after the 1.5 s fade
    C = avg(h - 10, h + 10)                                                        # old copyright screen (mean of 20 still frames)
    # new copyright screen: draw the new text on the measured blank in the measured text colour
    tm = np.abs(c_old - BG)[y0:y1, x0:x1].max(2) > 2; Zm = Z.mean((0, 1))
    gn, ga = dark(c_old[y0:y1, x0:x1], tm), dark(C, gray(C) > 6)
    full = Zm + (ga - Zm)*(BG - GREY_ARR)/np.maximum(BG - gn, 1e-6)                # measured "text colour" (colour at 100% coverage)
    cov = ((BG - c_new[y0:y1, x0:x1])/np.maximum(BG - GREY_ARR, 1e-6)).mean(2, keepdims=True)  # coverage of the new text (0–1)
    Cn = Z + cov*(full - Zm)
    from scipy.ndimage import binary_dilation
    M = binary_dilation((gray(C) > 4) | (cov[..., 0] > 0.02), iterations=4)          # around the old and new text
    print(f"still check: frame difference on the copyright screen {np.abs(box(fs[h]) - box(fs[h + 1])).mean():.2f} (still if 1 or less)")
    A = np.stack([P.ravel(), C.ravel(), Z.ravel()], 1); coef, resid = [], 0.0
    for f in fs:
        d = box(f).ravel(); x = np.linalg.lstsq(A, d, rcond=None)[0]; coef.append(x); resid = max(resid, np.abs(d - A @ x).mean())
    bs = np.array([c[1] for c in coef]); first = int(np.argmax(bs > 0.02))
    print(f"box y{y0}-{y1} x{x0}-{x1} | text appears at frame {n0 + first} ({(n0 + first)/FPS:.2f}s) | copyright screen still at frame {n0 + h} | max b {bs.max():.3f}")
    print(f"check: mean fitting error of the blend {resid:.2f} (good if at compression-noise level, 1.5 or less) | measured text colour {np.round(full)} background {np.round(Z.mean((0, 1)))}")
    for i, (f, (_, b, _)) in enumerate(zip(fs[first:], coef[first:])):
        g = f.astype(float); a_, b_, c_ = coef[first + i]; gb = g[y0:y1, x0:x1] + min(max(b, 0), 1)*(Cn - C)
        gb[M] = (a_*P + b_*Cn + c_*Z)[M]   # around the old and new text, redraw with the compositing formula (leaves no trace of the old text's compression noise)
        g[y0:y1, x0:x1] = gb
        Image.fromarray(np.clip(np.round(g), 0, 255).astype(np.uint8)).save(f"{outdir}/{i:04d}.png")
    print("written", len(fs) - first, "frames")
    return n0 + first

GREY_ARR = np.array(GREY, float)
if __name__ == "__main__":
    OLD = sys.argv[3]
    print("START_FRAME", patch(sys.argv[1], sys.argv[2]))
