import os, subprocess, glob, json, shutil, datetime, numpy as np
from zoneinfo import ZoneInfo
W, M, PY = os.path.dirname(os.path.abspath(__file__)), "/content/mk7", "/content/ev310/bin/python"; DRV = os.path.join(os.environ.get("HELICOID_DRIVE", "drive_out"), "bc_v7")  # W = this folder (learning/), DRV = where results are saved (environment variable HELICOID_DRIVE)
NW = max(1, (os.cpu_count() or 2) - 1); ts = lambda: datetime.datetime.now(ZoneInfo("Asia/Tokyo")).strftime("%H:%M:%S")
dirs = [f"{M}/dagger_r{i}" for i in range(6)] + [f"{M}/dagger_eval4"]

# ---- added 2026-11-12: restores a step missing at publication, and checks the training data before training ----
# In the experiment (2026-10-04), the notebook cell that started r5 gave eval_r4 (the record of the pol_r4 evaluation) the alias dagger_eval4 (a symlink) before training.
# train_bc.py uses failed episodes only from folders whose name contains "dagger", so the alias is needed. That line was missing at publication and is restored here.
# train_bc.py also skips missing folders silently, so training stops beforehand if any data are missing.
def stop(msg):
    print(f"[{ts()}] stopped: {msg}", flush=True); print("R5_DONE", flush=True); raise SystemExit(1)
def ep_names(d): return sorted(os.path.basename(f) for f in glob.glob(f"{d}/ep*.npz"))
def prepare_eval_alias():
    src, dst = f"{M}/eval_r4", f"{M}/dagger_eval4"
    if os.path.islink(dst):
        if not os.path.exists(dst): stop(f"{dst} is an alias, but its target {os.readlink(dst)} does not exist. Run learning/eval_r4.py first.")
        if os.path.realpath(dst) != os.path.realpath(src):
            stop(f"{dst} points to {os.readlink(dst)}. The correct location is {src}. Remove the alias and run again.")
        print(f"[{ts()}] checked: {dst} → {src} (the existing alias points to the correct location)", flush=True)
    elif os.path.isdir(dst):                                     # a real folder, not an alias (e.g. restored from saved data)
        if os.path.isdir(src):
            a, b = ep_names(src), ep_names(dst)
            if a != b or any(open(f"{src}/{n}", "rb").read() != open(f"{dst}/{n}", "rb").read() for n in a):
                stop(f"the contents of {dst} do not match {src}. Check which is the correct evaluation record.")
            print(f"[{ts()}] checked: {dst} is a real folder with the same contents as {src}", flush=True)
        else: print(f"[{ts()}] note: {dst} is a real folder (not compared, because {src} does not exist)", flush=True)
    elif os.path.exists(dst): stop(f"{dst} is not a folder. Remove it and run again.")
    else:
        if not ep_names(src): stop(f"{src} has no evaluation records (ep*.npz). Run learning/eval_r4.py first.")
        os.symlink(src, dst); print(f"[{ts()}] alias created: {dst} → {src} (as in the experiment)", flush=True)
def check_materials():
    cnt = {os.path.basename(d): len(ep_names(d)) for d in dirs}
    print(f"[{ts()}] episodes per folder: {cnt} total {sum(cnt.values())}", flush=True)
    miss = [k for k, v in cnt.items() if v == 0]
    if miss: stop(f"missing training data: {miss}. dagger_r0–r5 are made by learning/pipeline3.py, dagger_eval4 (= eval_r4) by learning/eval_r4.py.")
    # The counts depend on the number of workers NW (= CPUs − 1): r0 = 4×NW, r1–r5 = 2×NW each, evaluation = 4×NW, 18×NW in total.
    # In the experiment (2026-10-04) NW = 11, 198 in total. The total differs on machines with a different number of CPUs.
    n = cnt["dagger_r0"] // 4
    want = {"dagger_r0": 4*n, **{f"dagger_r{i}": 2*n for i in range(1, 6)}, "dagger_eval4": 4*n}
    bad = {k: (cnt[k], want[k]) for k in want if cnt[k] != want[k]}
    if cnt["dagger_r0"] % 4 or bad: stop(f"episode counts do not match (actual, expected): {bad or cnt}. A round may have stopped midway.")
    print(f"[{ts()}] data layout: equivalent to {n} workers, {18*n} episodes" + (" (same as the experiment)" if n == 11 else " (the experiment had 11 workers and 198 episodes; counts differ on this machine)"), flush=True)
    t = subprocess.run(["python3", "train_bc.py", ",".join(dirs), "/dev/null", "40"], cwd=W, capture_output=True, text=True, env={**os.environ, "CHECK_ONLY": "1"})
    L = t.stdout.splitlines(); ep = next((l for l in L if l.startswith("episodes")), ""); ck = next((l for l in L if l.startswith("check")), "")
    if t.returncode or not ep or not ck: stop(f"the loading check failed: {(t.stderr or t.stdout)[-500:]}")
    total, used = map(int, ep.replace("episodes", "").replace("used(ok)", "").split("/"))
    fail_eval = sum(1 for f in glob.glob(f"{M}/dagger_eval4/ep*.npz") if not bool(np.load(f)["ok"]))
    print(f"[{ts()}] loading check: {ep} / training samples {ck.split()[2]} / failed episodes used {ck.split()[4]} (including {fail_eval} failed evaluation episodes)", flush=True)
    if total != sum(cnt.values()) or used != total: stop(f"loaded counts do not match (episodes {total}, used {used}, data {sum(cnt.values())}). Failed episodes may have been dropped.")
prepare_eval_alias(); check_materials()
if os.environ.get("R5_CHECK_ONLY") == "1": print(f"[{ts()}] check only, finished (no training)", flush=True); print("R5_DONE", flush=True); raise SystemExit(0)
# ---- end of the 2026-11-12 addition ----
print(f"[{ts()}] training pol_r5 start", flush=True)
t = subprocess.run(["python3", "train_bc.py", ",".join(dirs), f"{M}/pol_r5.npz", "40"], cwd=W, capture_output=True, text=True)
open(f"{M}/train_r5.log", "w").write(t.stdout + t.stderr)
print(f"[{ts()}] training pol_r5: {[l for l in t.stdout.splitlines() if l.startswith('{')][-1:]} rc={t.returncode}", flush=True)
if t.returncode: print(t.stderr[-800:], flush=True); print("R5_DONE", flush=True); raise SystemExit
shutil.copy(f"{M}/pol_r5.npz", DRV); shutil.copy(f"{M}/train_r5.log", DRV)
out = f"{M}/eval_r5"; print(f"[{ts()}] evaluation start pol_r5 episodes {NW*4}", flush=True)
procs = [subprocess.Popen([PY, "-u", "mk_worker.py", f"{M}/pol_r5.npz", "0.0", "0.05", out,
         ",".join(str(70000 + 100*w + i) for i in range(4))], cwd=W, stdout=open(f"{M}/ev5_w{w}.log", "w"), stderr=subprocess.STDOUT) for w in range(NW)]
for p in procs: p.wait()
E = {int(f[-9:-4]): bool(np.load(f)["ok"]) for f in sorted(glob.glob(f"{out}/ep*.npz"))}
c = [v for s, v in E.items() if s % 2 == 0]; n = [v for s, v in E.items() if s % 2 == 1]
S = dict(policy="pol_r5", total=f"{sum(E.values())}/{len(E)}", clean=f"{sum(c)}/{len(c)}", noisy=f"{sum(n)}/{len(n)}")
json.dump(S, open(f"{M}/eval_r5_summary.json", "w"), ensure_ascii=False); shutil.copy(f"{M}/eval_r5_summary.json", DRV)
for f in glob.glob(f"{M}/ev5_w*.log"): shutil.copy(f, DRV)
print(f"[{ts()}] evaluation done {S}", flush=True); print("R5_DONE", flush=True)
