"""Probe.cs = leafkit worldgen-pass host (templates/WorldGenPass.cs) + this leaf's ProbeLeaf.cs. Run after editing either."""
from pathlib import Path
here = Path(__file__).resolve().parent
gen = (here.parent / "leafkit/templates/WorldGenPass.cs").read_text()
leaf = (here / "ProbeLeaf.cs").read_text()
(here / "Probe.cs").write_text(gen + "\n" + leaf)
print("Probe.cs", len(gen) + len(leaf), "bytes")
