"""Private build of a replay driver against frozen copies of the released dependencies.
usage: python3 -I run_build.py OUT DRIVER"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder
FROZEN = {m: HERE / "frozen-deps/Lean4Terria" / (m.split(".")[-1] + ".lean")
          for m in ("Lean4Terria.OriginalForestSpawn", "Lean4Terria.OriginalCandleBuffs", "Lean4Terria.OriginalSurfaceNightSpawn", "Lean4Terria.OriginalWorld")}
if __name__ == "__main__":
    print(builder.build(HERE / sys.argv[1], sys.argv[2], replacements=FROZEN, jobs=3))
