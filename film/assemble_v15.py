# v15 (10/20): adds the opening (OP, ~3 s) and end title (ED, ~3 s) distributed by the course organisers before and after the submitted film.
#   To fit the "within 3 minutes" rule, the last 1.5 s of the main part (fade from the copyright screen to blank and the blank hold) are removed,
#   OP→main and main (copyright screen)→ED are joined with 0.5 s crossfades each. OP and ED are silent, so the music is placed only over the main part,
#   and in place of the removed 1.5 s the sound fades out over the last 1.5 s of the main part. OP and ED are converted to 2560×1440, 20 fps to match.
#   Usage: python assemble_v15.py <OP.mp4> <main v14.mp4> <ED.mp4> <output mp4> [encoder preset (default slow)]
import sys, json, subprocess
OP, MAIN, ED, OUT = sys.argv[1:5]; PRESET = sys.argv[5] if len(sys.argv) > 5 else "slow"
W, H, FPS, X, CUT = 2560, 1440, 20, 0.5, 1.5        # resolution, fps, crossfade seconds, seconds removed from the end of the main part
dur = lambda p: float(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", p],
                                                capture_output=True, text=True).stdout)["format"]["duration"])
LO, LM, LE = 3.0, round(dur(MAIN) - CUT, 2), 2.95  # trim the still ends of OP and ED slightly to even out their lengths
T = LO + LM + LE - 2*X; AD = LO - X                 # total length / start time of the music
print(f"main {LM:.2f} s ({CUT} s removed from the end of {dur(MAIN):.2f} s) | total {T:.2f} s | within 3 min: {'OK' if T <= 180 else 'NG'}")
norm = f"scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS},format=yuv420p,settb=1/{FPS}"
fc = (f"[0:v]{norm},trim=duration={LO},setpts=PTS-STARTPTS[op];"
      f"[1:v]setsar=1,fps={FPS},format=yuv420p,settb=1/{FPS},trim=duration={LM},setpts=PTS-STARTPTS[m];"
      f"[2:v]{norm},trim=duration={LE},setpts=PTS-STARTPTS[ed];"
      f"[op][m]xfade=transition=fade:duration={X}:offset={LO - X}[a];"
      f"[a][ed]xfade=transition=fade:duration={X}:offset={LO + LM - 2*X},format=yuv420p[v];"
      f"[1:a]atrim=duration={LM},asetpts=PTS-STARTPTS,afade=t=out:st={LM - CUT}:d={CUT},"
      f"adelay={int(AD*1000)}:all=1,apad,atrim=duration={T}[au]")
cmd = ["ffmpeg", "-y", "-v", "error", "-stats", "-i", OP, "-i", MAIN, "-i", ED, "-filter_complex", fc, "-map", "[v]", "-map", "[au]",
       "-r", str(FPS), "-c:v", "libx264", "-preset", PRESET, "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
       "-map_metadata", "-1", "-metadata", "title=螺旋体　静かに立ち上がる / Helicoid, Quietly Rising",
       "-metadata", "copyright=All rights reserved.", "-metadata", "date=2026", "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True); print("DONE_V15", f"{dur(OUT):.2f} s")
