# build_en.py (2026-12-02): builds the English main film (1280×720). Applies the en_overrides replacements, then runs build_v12
#   Usage: MARKS=… HELICOID_FIG=… COPYRIGHT_PNG=… python build_en.py <footage folder> <composition record folder> <output mp4>
import os, sys, runpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import en_overrides
runpy.run_path(os.path.join(HERE, 'build_v12.py'), run_name='__main__')
