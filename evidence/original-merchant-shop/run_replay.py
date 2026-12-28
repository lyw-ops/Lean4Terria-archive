import subprocess, sys
from pathlib import Path
b, s, st, ad, pr, bu, se, mo, ni, co, so = sys.argv[1:12]
args = [b, f"{s}/native.json", f"{st}/stock-scenarios.json", f"{st}/native.json", f"{ad}/add-scenarios.json", f"{ad}/native.json", f"{pr}/price-scenarios.json", f"{pr}/native.json", f"{bu}/buy-scenarios.json", f"{bu}/native.json", f"{se}/sell-scenarios.json", f"{se}/native.json", f"{mo}/mood-scenarios.json", f"{mo}/native.json", f"{ni}/native.json", f"{co}/coins-scenarios.json", f"{co}/native.json", f"{so}/sort-scenarios.json", f"{so}/native.json"]
r = subprocess.run(args, capture_output=True, text=True); text = r.stdout + r.stderr
if len(sys.argv) > 12: Path(sys.argv[12]).write_text(text)
print(text[-2500:], end=""); sys.exit(r.returncode)
