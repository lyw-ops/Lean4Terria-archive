import subprocess, sys
from pathlib import Path
b, sh, sp, un, s2, ca = sys.argv[1:7]
args = [b, f"{sh}/shop-scenarios.json", f"{sh}/native.json", f"{sp}/spawn-scenarios.json", f"{sp}/native.json", f"{un}/unspawn-scenarios.json", f"{un}/native.json", f"{s2}/spawn2-scenarios.json", f"{s2}/native.json", f"{ca}/canadd-scenarios.json", f"{ca}/native.json"]
r = subprocess.run(args, capture_output=True, text=True); text = r.stdout + r.stderr
if len(sys.argv) > 7: Path(sys.argv[7]).write_text(text)
print(text[-1500:], end=""); sys.exit(r.returncode)
