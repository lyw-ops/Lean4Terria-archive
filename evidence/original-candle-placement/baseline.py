"""Run the production evidence binaries (`build/production`) over every native run and keep the logs in `final/`.

Zero tolerance everywhere: the replay stops at the first difference. `EXPECTED_DIFFERENCE` lists the probe
scenarios whose first difference is a reported finding outside this module; they are run and recorded too.
usage: baseline.py [build-name]
"""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
MUST_PASS = ("shadow_surfaces", "water_hold", "peace_last_scan", "switch_while_held", "tap_then_move", "x_candle_use",
             # root, after the cursor-stack fix and candle breaking (2026-11-18)
             "cursor_candle", "cursor_candle_shift3", "y_pick_candle", "y_support_removed",
             "z_bench_candles", "z_off_and_neighbour", "z_hammer_platform")
EXPECTED_DIFFERENCE = ("y_right_click",)


def one(pattern):
    runs = sorted(HERE.glob(pattern))
    assert len(runs) == 1, (pattern, runs)
    return runs[0]


if __name__ == "__main__":
    build = HERE / "build" / (sys.argv[1] if len(sys.argv) > 1 else "production")
    out = HERE / "final"
    out.mkdir(exist_ok=True)
    sweep, facts = one("sweep-*"), one("facts-*")
    jobs = [("sweep", [build / "candle-sweep", sweep / "world.wld", sweep / "sweep.json", facts / "facts.json"])]
    for name in MUST_PASS + EXPECTED_DIFFERENCE:
        run = one(f"run-{name}-*")
        jobs.append((name, [build / "candle-replay", run / "world.wld", run / "native.json"]))
    summary = {}
    for name, args in jobs:
        result = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=900)
        text = result.stdout + result.stderr
        (out / f"{name}.log").write_text(text)
        lines = [line[:500] for line in text.splitlines() if line.startswith(("PASS", "uncaught exception"))]
        summary[name] = dict(exit=result.returncode, line=lines[0] if lines else "",
                             kind="expected-difference probe" if name in EXPECTED_DIFFERENCE else "must pass")
        print(name, result.returncode, summary[name]["line"][:260], flush=True)
    assert all(summary[n]["exit"] == 0 for n in ("sweep",) + MUST_PASS)
    (out / "baseline-results.json").write_text(json.dumps(summary, indent=1) + "\n")
