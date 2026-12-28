"""Run the replay binary on one case and compare its trace with the expected trace line by line.
usage: python3 -I compare.py BINARY KIND CASE [OUT]   -> prints PASS lines/values or the first difference"""
import subprocess, sys
from pathlib import Path
binary, kind, case = sys.argv[1], sys.argv[2], sys.argv[3]
here = Path(__file__).resolve().parent
res = subprocess.run([binary, kind, str(here / 'cases' / f'{case}.in')], capture_output=True, text=True, timeout=3000)
got = res.stdout.splitlines()
exp = (here / 'cases' / f'{case}.expected').read_text().splitlines()
if len(sys.argv) > 4: Path(sys.argv[4]).write_text(res.stdout)
tick = None
for i, (g, e) in enumerate(zip(got, exp)):
    if e.startswith('tick '): tick = e
    if g != e:
        ge, ee = g.split(' '), e.split(' ')
        cols = [k for k in range(max(len(ge), len(ee))) if (ge[k:k+1] != ee[k:k+1])]
        print(f"FAIL {case}: line {i+1} ({tick}) first differing columns {cols[:8]}")
        print("  got:", g[:400]); print("  exp:", e[:400])
        sys.exit(1)
if len(got) != len(exp) or res.returncode:
    print(f"FAIL {case}: length got {len(got)} expected {len(exp)} rc={res.returncode} {res.stderr[-400:]}")
    sys.exit(1)
values = sum(len(l.split(' ')) for l in exp)
print(f"PASS {case}: {len(exp)} lines, {values} tokens identical")
