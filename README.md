# Helicoid, Quietly Rising

*English edition of [helicoid-quietly-rising](https://github.com/wintermute-HC/helicoid-quietly-rising). Code comments, docstrings and console messages are in English; the work's own Japanese text (subtitles, the prompt given to Claude, the composition record) is kept as it was used, with translations noted below. This edition also contains `film_en/`, which builds the English film.*

A single line of words becomes a sculpture. Claude composes the "sequence of rotations" of a five-stone tower; a policy trained by imitation learning then drives a robot arm that carries each stone from outside a ring and stacks it, quietly, inside.

1. **Words** — e.g. "a quietly rising spiral" (静かに立ち上がる螺旋)
2. **Composition** — Claude proposes the rotation of each tier, draws and looks at its own rendered preview, and revises until the five-tier composition is adopted
3. **Assembly** — the trained policy (the student) drives a simulated robot (Panda) to grasp the stones outside the ring one by one, carry them over the ring and stack them as composed
4. **Film** — the composition process and the assembly are filmed and edited, with subtitles and music, into one film

## Film

- **Helicoid, Quietly Rising (2026)** — https://www.youtube.com/watch?v=MnFYD8VXgho (English version, 3:14)

Author: Hiroshi Chitose (Sculptor and Landscape Architect), Interscale Inc.

## Layout

```
.
├── sim/        environment, perception, control
│   ├── tower_env.py      stacking environment with ring and pedestal (robosuite / MuJoCo)
│   ├── ring_env.py       environment for carrying over the ring
│   ├── twist_env.py      base environment for stacking with rotation, geometry utilities
│   ├── geo.py            geometry
│   ├── perception.py     detection of stones and ring from the overhead camera
│   ├── expert.py         scripted pick-and-place control (basic)
│   ├── ring_expert.py    scripted control with a carrying height that clears the ring
│   ├── seeing_expert.py  control that finds and stacks stones by perception (the teacher)
│   ├── tower_expert.py   tower assembly control and judging the result
│   └── verify.py         fast check of a composition (margin against toppling, standing in physics)
├── learning/   imitation learning (behaviour cloning + DAgger)
│   ├── markov_teacher.py  teacher that decides its action from the state alone
│   ├── learn_common.py    common parts: features, small policy (NumPy inference), etc.
│   ├── test_markov.py     runner that builds the tower with the teacher or the student
│   ├── mk_worker.py       worker for parallel data collection and evaluation
│   ├── train_bc.py        behaviour-cloning training (PyTorch)
│   ├── dagger.py          one DAgger round
│   ├── pipeline3.py       DAgger data collection (r0–r5) and training of policies pol_r0–pol_r4
│   ├── eval_r4.py         evaluation of pol_r4
│   ├── r5.py              training and evaluation of the final policy pol_r5
│   └── diag_1004.py       diagnosis of failure scenes
├── compose/    composing AI
│   ├── composer.py   words → loop of composition and self-revision by Claude
│   ├── perform.py    one-shot run from composition to filming
│   ├── preview.py    drawing the preview
│   └── run02/        the composition record used in the film (run02.json and the previews iter01–05.png)
├── film/       filming and the (Japanese) film
│   ├── film2.py             filming the assembly (teacher or student)
│   ├── build_seisho.py      builds the film from subtitles, composition record and footage
│   ├── build_v9.py          film assembly (10/5 version, about 3:47)
│   ├── build_v11.py         film assembly (10/9 version, 178.2 s; one sentence per draft, stones 2–4 at 2×)
│   ├── build_v12.py         final film assembly (10/10 version, 175.2 s; adds the concept screen and the 2×2 sheet of drafts I–IV to build_v11, shortens the orbit)
│   ├── patch_v13.py         v13 (10/11): replaces only the subtitle of the v12 orbit scene (length and music as in v12)
│   ├── patch_v14.py         v14 (10/19): replaces the text of the ending copyright screen with "All rights reserved." (otherwise as v13)
│   ├── assemble_v15.py      v15 (10/20, submitted version): adds the course's opening and end titles (about 3 s each, not included) and fits it within 3 minutes
│   ├── helix_concept_video.py  the figure "the tower as a cycle" for the film (figure 4 of the report redrawn for the display size)
│   ├── marks1009.py         finds the 2× sections (moments when the stone changes) by re-simulation
│   ├── opening_type.py      typing of the opening text
│   ├── screens.json         subtitle text (Japanese and English)
│   ├── bgm_synth_1005c.py   music synthesis (10/5 version)
│   ├── bgm_synth_1009.py    music synthesis (10/9 version, sections of 178.2 s)
│   └── bgm_synth_1010.py    music synthesis (final, fitted to the sections of 175.2 s)
├── film_en/    the English film (12/2)
│   ├── make_en_kit.py           copies film/ to a working folder, writes English-only screens.json and replaces the on-screen Japanese elements
│   ├── en_overrides.py          English title font and faster typing for English text
│   ├── build_en.py              builds the English main film (1280×720) with build_v12
│   ├── bgm_en.py                re-times bgm_synth_1010.py to the sections of the English film
│   ├── helix_concept_video_en.py  English version of the concept figure
│   └── get_fonts.sh             fetches the fonts (not bundled): TeX Gyre Heros and Workbench
├── policy/pol_r5.npz   final policy (the student)
└── archive/    trials and earlier versions (kept for reference; setup_env.sh is also here)
```

The scripts in each folder add `sim/ learning/ compose/ film/ archive/` to the import path at the top (checked by syntax only).

## Results

- Acting alone (without the teacher), the final policy `policy/pol_r5.npz` **built the five-tier tower in 43 of 44 unseen scenes** not used in training (evaluated by `learning/r5.py`).

## Evaluation seeds

The 44 scenes (seeds 70000–71003) used to evaluate the final policy `pol_r5`. None was used in training (training seeds: 0–51001 and 60000–61003). Half of the scenes are perturbed, and the teacher never intervenes. Result: 43/44 (clean 21/22, perturbed 22/22).

- The previous policy pol_r4 scored 38/44 on a separate set (seeds 60000–61003); its corrections were added to train pol_r5.
- All scenes share the same environment and task (5 stones, 1 ring, same camera and physics).

○ success　× failure (stalled at the first grasp)　🎬 used in the film

| | | | |
|---|---|---|---|
| 70000 ○ | 70001 ○ | 70002 × | 70003 ○ |
| 70100 ○ | 70101 ○ | 70102 ○ | 70103 ○ |
| 70200 ○ | 70201 ○ | 70202 ○ | 70203 ○ |
| 70300 ○ 🎬 | 70301 ○ | 70302 ○ | 70303 ○ |
| 70400 ○ | 70401 ○ | 70402 ○ | 70403 ○ |
| 70500 ○ | 70501 ○ | 70502 ○ | 70503 ○ |
| 70600 ○ | 70601 ○ | 70602 ○ | 70603 ○ |
| 70700 ○ | 70701 ○ | 70702 ○ | 70703 ○ |
| 70800 ○ | 70801 ○ | 70802 ○ | 70803 ○ |
| 70900 ○ | 70901 ○ | 70902 ○ | 70903 ○ |
| 71000 ○ | 71001 ○ | 71002 ○ | 71003 ○ |

## Reproduction

Tested on **Google Colab (GPU: L4)** with **Python 3.10**, `mujoco==2.3.7`, `robosuite==1.4.1` and `numpy<2`.

```bash
# 1. Get the code
git clone <this repository> /content/helicoid && cd /content/helicoid

# 2. Create a Python 3.10 virtual environment (/content/ev310) and install the dependencies
#    (numpy<2, mujoco==2.3.7, robosuite==1.4.1, pillow, scipy)
bash archive/setup_env.sh && tail -n 2 /content/setup_env.log

# 3. Where to save results (optional). To keep them on Google Drive, give a mounted folder
export HELICOID_DRIVE=/content/drive/MyDrive/<any folder>   # default: ./drive_out
export MUJOCO_GL=egl

# 4. Imitation learning (work area /content/mk7; train_bc.py runs with a python3 that has torch)
python3 learning/pipeline3.py      # DAgger data collection (r0–r5) and training of pol_r0–pol_r4
python3 learning/eval_r4.py        # evaluation of pol_r4 (its results are also training data for r5; saved to /content/mk7/eval_r4)
R5_CHECK_ONLY=1 python3 learning/r5.py   # checks the training data only (no training); added 2026-11-12, see "Correction to the reproduction steps"
python3 learning/r5.py             # training of the final policy pol_r5 and evaluation on unseen scenes (reads eval_r4 as dagger_eval4)

# 5. Filming with the student alone (to skip training, use the bundled policy/pol_r5.npz)
#    REL and SEED below are the run used in the film.
#    The adopted composition (run02.json) is Claude's integer sequence 0,22,23,22,23 (90° in total);
#    for filming, the same 90° was executed in equal steps of 22.5°.
ACTOR=student POL=policy/pol_r5.npz REL=0,22.5,22.5,22.5,22.5 SEED=70300 OUT=out/film \
  /content/ev310/bin/python film/film2.py

# 6. Composition (uses the Claude API: set ANTHROPIC_API_KEY and pip install anthropic)
/content/ev310/bin/python compose/perform.py --words "静かに立ち上がる螺旋" --out out/perf
#    Note: the full run of perform.py uses the earlier filming (archive/film.py, the teacher's control). Filming by the student is step 5.

# 7. The Japanese film (ffmpeg and the fonts Noto Serif CJK JP, Lora, M PLUS 1 Code and JetBrains Mono are needed)
#    Use the composition record used in the film, compose/run02, as the composition record folder.
/content/ev310/bin/python film/marks1009.py    # finds the 2× sections (marks1009.json; checks the step count 1,897)
mkdir -p figs
python3 film/helix_concept_video.py figs/helix_cycle_concept_video.png    # the tower figure for the film
#    Also put in figs/ the photo of the original figure kawamoto1993_p46_fig_crop.png
#    (Hideo Kawamoto, Gendai Shisō, Sept. 1993, p. 46; copyrighted, not included)
MARKS=marks1009.json HELICOID_FIG=figs /content/ev310/bin/python film/build_v12.py <footage folder> compose/run02 out/helicoid.mp4
python3 film/bgm_synth_1010.py    # synthesizes the music (full.wav)

# 8. The English film (12/2)
bash film_en/get_fonts.sh                                             # TeX Gyre Heros and Workbench into film_en/fonts
/content/ev310/bin/python film_en/make_en_kit.py film work_en           # English working copy of film/
python3 work_en/helix_concept_video_en.py figs/helix_cycle_concept_video.png   # English figure (replaces the Japanese one)
MUJOCO_GL=egl MARKS=marks1009.json HELICOID_FIG=figs COPYRIGHT_PNG=<closing copyright image> \
  /content/ev310/bin/python -u work_en/build_en.py <footage folder> compose/run02 out/main_en.mp4 | tee out/build_en.log
python3 film_en/bgm_en.py film/bgm_synth_1010.py out/build_en.log out/full_en.wav   # music re-timed to the English film
#    The published film adds a title card (2 s + 1 s crossfade) in front, then muxes out/full_en.wav delayed by 2 s.
#    For a version under 3 minutes, run build_en.py with SPEED24=6 (stones 2–4 at 6× instead of 2×).
#    The title card and the closing copyright image are not included.
```

Notes:
- No secrets such as API keys are included. To use the Claude API, set `ANTHROPIC_API_KEY` in your own environment.
- Font paths (`/usr/share/fonts/...`, `/content/fonts_mono`) assume the Colab layout.
- The Japanese text kept in the code is part of the work: subtitles and on-screen elements of the Japanese film (`film/screens.json`, draft numbers 第N稿, the seal 定), the prompt given to Claude (`compose/composer.py`, translated in a comment there), test data, and the composition record `compose/run02/` (Claude's own output, kept as recorded).
- Earlier versions of the film: v13 replaced only the orbit subtitle of v12 (`film/patch_v13.py`); the submitted v14 replaced only the text of the closing copyright screen (`film/patch_v14.py`) and was upscaled to 2560×1440; the submitted v15 added the course's opening and end titles (`film/assemble_v15.py`, 178.65 s).

### Correction to the reproduction steps (fix written 2026-11-12, published 2026-12-02)

One step used in the experiment was missing at publication (2026-10-05) and has been restored. Because it is a correction after the submission deadline, it was published after the course's final evaluation (2026-12-02). The trained policy (`policy/pol_r5.npz`), the earlier results (43/44, etc.) and the evaluation conditions (seeds, perturbations, number of scenes) are unchanged.

- **The missing step**: in the experiment (2026-10-04), the notebook cell that started `r5.py` gave the record of the `eval_r4.py` evaluation, `/content/mk7/eval_r4`, the alias `dagger_eval4` (a symlink) before training. `train_bc.py` also uses failed episodes only from folders whose name contains "dagger", so this alias is needed. The published `r5.py` lacked this step: following the steps as written, `dagger_eval4` was not found and training ran without the additional data (`train_bc.py` skips missing folders silently).
- **The fix** (`learning/r5.py`, `learning/train_bc.py`)
  - Before training, `r5.py` creates the alias `dagger_eval4 → eval_r4`. If an alias already exists, it checks that it points to the right location; if a real folder exists, it checks that its contents match `eval_r4`.
  - If any data are missing, it reports what is missing and which script makes it, and stops before training.
  - With `R5_CHECK_ONLY=1` it only checks the data and does not train. `train_bc.py` gained `CHECK_ONLY=1`, which only checks loading (normal training is unchanged).
- **Number of episodes**: the counts depend on the number of workers NW (= CPUs − 1): r0 has 4×NW, r1–r5 have 2×NW each and the evaluation 4×NW, 18×NW in total. The experiment used NW = 11, **198 episodes in total** (r0 44, r1–r5 22 each, dagger_eval4 44). 198 corresponds to that configuration (44 evaluation scenes); on a machine with a different number of CPUs the counts change, and `r5.py` checks that they are consistent for that machine.
- **Reference values**: the training log of the experiment (`train_r5.log`) reads `episodes 198 / used(ok) 198`, with 294,153 training samples. These are reference values for the data saved at the time; whether regenerated data give the same values has not been checked.

## Rights

- **Code (`*.py`, `*.sh`, etc.) and trained policies (`policy/`)**: Copyright (c) 2026 Hiroshi Chitose + Interscale Inc. Licensed only to academic users (students, faculty, researchers and staff of universities, research institutes and other non-profit research or educational institutions) for non-commercial research and teaching, including use, copying, modification and distribution (see `LICENSE`). Any commercial or other use requires written permission: contact@interscale-inc.com
- **Film, images, subtitle text (`film/screens.json`, etc.), music and composition record (`compose/run02/`)**: © 2026 Hiroshi Chitose + Interscale Inc. All rights reserved. No reproduction or distribution.
- The Niklas Luhmann epigraph (English translation by J. Bednarz, Jr.) and the figure by Hideo Kawamoto shown in the film remain with their respective rights holders.
