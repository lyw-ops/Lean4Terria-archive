#!/usr/bin/env python3
"""Re-run the grid round's 1123-frame capture (gg_capture.py / gg_data.py) with the client start-up order of
cp_order.py.  usage: cp_grid.py capture|data  (run from ../../probe; outputs probe/work/cpgg*.json)"""
import sys, os, runpy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(os.path.join(HERE, "..", "..", "probe")); sys.path.insert(0, os.getcwd())
import cp_order  # noqa: F401
if sys.argv[1] == "capture":
    sys.argv = ["gg_capture.py", "cpgg", "work/script.json"]; runpy.run_path("gg_capture.py", run_name="__main__")
else:
    sys.argv = ["gg_data.py", "cpggd", "work/cpgg.json"]; runpy.run_path("gg_data.py", run_name="__main__")
