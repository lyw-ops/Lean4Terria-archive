"""Copy to <leaf>/make_probe.py: Probe.cs = leafkit worldgen-pass host (templates/WorldGenPass.cs) + this leaf's ProbeLeaf.cs.
leafkit's capture compiles exactly three sources (ProbeHost.cs, Fixtures.cs, <leaf>/Probe.cs), so the generic host is concatenated into Probe.cs."""
from pathlib import Path
here = Path(__file__).resolve().parent
gen = (here.parent / "leafkit/templates/WorldGenPass.cs").read_text()
leaf = (here / "ProbeLeaf.cs").read_text()
(here / "Probe.cs").write_text(gen + "\n" + leaf)
print("Probe.cs", len(gen) + len(leaf), "bytes")
