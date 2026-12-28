"""Private build of a replay driver: dependencies from frozen-src/ (see freeze.py), the formal
OriginalEyeOfCthulhu.lean from the repository (or a replacement for negative controls).
usage: python3 -I run_build.py OUT DRIVER [MODULE_SOURCE]"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder
if __name__ == "__main__":
    src = Path(sys.argv[3]) if len(sys.argv) > 3 else builder.REPO / "Lean4Terria/OriginalEyeOfCthulhu.lean"
    print(builder.build(HERE / sys.argv[1], sys.argv[2], replacements={"Lean4Terria.OriginalEyeOfCthulhu": src},
                        roots=("Lean4Terria.OriginalEyeOfCthulhu",), source_root=HERE / "frozen-src", jobs=6))
