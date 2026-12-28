"""Private build of a replay driver: every Lean4Terria dependency from the frozen copies in frozen-src/
(cp -c -p of the workspace files on 2026-11-20, hashes in frozen-src-sha256.txt), the formal
OriginalCavernEnemies.lean from the repository.  usage: python3 -I run_build.py OUT DRIVER"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder
FORMAL = {"Lean4Terria.OriginalCavernEnemies": builder.REPO / "Lean4Terria/OriginalCavernEnemies.lean"}
if __name__ == "__main__":
    print(builder.build(HERE / sys.argv[1], sys.argv[2], replacements=FORMAL, roots=("Lean4Terria.OriginalCavernEnemies",),
                        source_root=HERE / "frozen-src", jobs=4))
