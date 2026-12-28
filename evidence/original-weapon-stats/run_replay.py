"""Run a built replay binary against the recorded native captures and the scenario copies that were
declared to each capture (the copies inside the run directories).
usage: run_replay.py BINARY SURVEY_DIR SWEEP_DIR PREFIX_DIR STATS_DIR [LOG]"""
import subprocess, sys
from pathlib import Path
b, survey, sweep, pre, stats = sys.argv[1:6]
args = [b, f"{survey}/native.json", f"{sweep}/sweep-scenarios.json", f"{sweep}/native.json",
        f"{pre}/prefix-scenarios.json", f"{pre}/native.json", f"{stats}/stats-scenarios.json", f"{stats}/native.json"]
r = subprocess.run(args, capture_output=True, text=True)
text = r.stdout + r.stderr
if len(sys.argv) > 6:
    Path(sys.argv[6]).write_text(text)
print(text[-3000:], end="")
sys.exit(r.returncode)
