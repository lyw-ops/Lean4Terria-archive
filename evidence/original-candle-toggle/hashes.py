"""Write evidence-sha256.json: every kept evidence file of this directory plus the production sources it was run against."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


out = {}
for pattern in ("*.py", "*.lean", "*.cs", "*.md", "mutation-results.json", "mutants.out", "il/*", "final/*",
                "facts-*/*", "sweep-*/*", "run-*/*", "build/production/*.lean", "build/production/*.json",
                "build/production/build.log", "build/*/OriginalCandlePlacement.lean", "build/*/build.log",
                "build/*/run-*.log", "build/*/source-sha256.json"):
    for path in sorted(HERE.glob(pattern)):
        if path.is_file() and path.name != "evidence-sha256.json":
            out[str(path.relative_to(HERE))] = sha(path)
for name in ("Lean4Terria/OriginalCandlePlacement.lean", "Lean4Terria/OriginalSession.lean",
             "Lean4Terria/OriginalHeldItemLight.lean", "Lean4Terria/OriginalPlacement.lean",
             "Lean4Terria/OriginalTileRules.lean", "Lean4Terria/OriginalMining.lean",
             "Lean4Terria/OriginalPlatformFraming.lean", "Lean4Terria/OriginalItemUse.lean"):
    out["repo:" + name] = sha(REPO / name)
(HERE / "evidence-sha256.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
print(len(out), "files")
