"""Run the built production replay over the final native runs.

For every scenario two runs are kept:
  strict   : no option at all (the first production difference stops the replay);
  declared : `--entry-map-delay 2` plus the scenario's declared tolerated classes, each of which is one
             reported production difference (REPORT.md). Everything else is compared and must match.
usage: baseline.py [replay-binary] [output-dir]
"""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
# scenario -> tolerated classes of the declared run (None: the scenario is an expected-difference probe)
SCENARIOS = {
    # After the root session's fixes (entry mapDelay, AFK after a drop, use-start flag, entry scan)
    # only the held water/peace candle's UpdatePlayers draws remain a declared difference.
    "a_hotbar": [],
    "b_shadow": [],
    "c_draws": [],
    "d_mouse": [],
    "e_drop": [],
    "e2_drop_held": [],
    "e3_right_click_drop": [],
    "y_entry_order": [],
    "y_entry_blackfade": [],
    "g_respawn_far": [],
    "g_respawn_near": [],
    "b_peace_water": [],
    "f_surface": [],
    "x_candle_use": [],
}


def final_run(name):
    runs = sorted(HERE.glob(f"run-{name}-*"))
    assert len(runs) == 1, (name, runs)
    return runs[0]


def replay(binary, name, declared):
    run = final_run(name)
    args = [str(binary), str(run / "world.wld"), str(run / "native.json")]
    if declared:
        classes = SCENARIOS[name] or []
        if classes:
            args += ["--tolerate", ",".join(classes)]
    result = subprocess.run(args, capture_output=True, text=True, timeout=900)
    return result.returncode, result.stdout + result.stderr


def headline(text):
    lines = [line for line in text.splitlines() if line.startswith(("PASS", "TOLERATED", "uncaught exception"))]
    return [line[:400] for line in lines]


if __name__ == "__main__":
    binary = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "build/client-replay"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "final"
    out.mkdir(exist_ok=True)
    summary = {}
    for name in SCENARIOS:
        entry = dict(run=final_run(name).name)
        for mode in ("strict", "declared"):
            code, text = replay(binary, name, mode == "declared")
            (out / f"replay-{mode}-{name}.log").write_text(text)
            entry[mode] = dict(exit=code, lines=headline(text))
            print(name, mode, code, *headline(text), sep="\n  ", flush=True)
        summary[name] = entry
    (out / "baseline-results.json").write_text(json.dumps(summary, indent=1) + "\n")
