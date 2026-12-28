"""Probe.cs = leafkit worldgen-pass host + this leaf's ProbeLeaf.cs. Run after EVERY edit of ProbeLeaf.cs (python3 make_probe.py):
`leafkit capture` compiles exactly ProbeHost.cs, Fixtures.cs and <leaf>/Probe.cs, so the generic host is concatenated into Probe.cs."""
from pathlib import Path
here = Path(__file__).resolve().parent
gen = (here / '../leafkit/templates/WorldGenPass.cs').read_text()
leaf = (here / "ProbeLeaf.cs").read_text()
(here / "Probe.cs").write_text(gen + "\n" + leaf)
print("Probe.cs", len(gen) + len(leaf), "bytes")
