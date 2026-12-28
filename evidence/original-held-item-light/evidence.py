"""Write evidence-sha256.json: hashes of the module, drivers, native data and result logs of this directory.

usage: evidence.py <native-run-dir>
"""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def rel(path):
    return str(path.relative_to(REPO))


if __name__ == "__main__":
    run = (HERE / sys.argv[1]).resolve()
    files = [REPO / "Lean4Terria/OriginalHeldItemLight.lean", REPO / "Lean4Terria/OriginalSession.lean",
             REPO / "Lean4Terria/OriginalCombat/Dust.lean", REPO / "Lean4Terria/OriginalDarkCasterEffects.lean"]
    files += [HERE / name for name in ("Replay.lean", "HeldProbe.cs", "HeldPatch.cs", "capture.py", "scenarios.py",
                                       "build.py", "mutations.py", "integration.py", "coverage.py", "safeio.py",
                                       "xnb_size.py", "replay-baseline.log", "coverage.log", "mutation-results.json",
                                       "mutations.log", "integration.log", "integration/results.json",
                                       "build/replay", "build/source-sha256.txt")]
    files += [run / name for name in ("native.json", "request.json", "summary.json", "input-integrity.json",
                                      "private-files-sha256.json", "vanilla-Terraria.exe", "Terraria.exe")]
    files += sorted((run / "native").glob("*.json"))
    files += sorted((HERE / "session-host").glob("run-*/native.json"))
    files += sorted((HERE / "session-host").glob("run-*/scenario.json"))
    files += sorted((HERE / "session-host").glob("run-*/input-integrity.json"))
    files += sorted((HERE / "integration").glob("*/source-sha256.txt"))
    files += sorted((HERE / "integration").glob("*/OriginalSession.lean"))
    files += sorted((REPO / ".lake/client-caller-integration").glob("run-*/native.json"))
    out = {rel(path): sha(path) for path in files if path.is_file()}
    missing = [rel(path) for path in files if not path.is_file()]
    (HERE / "evidence-sha256.json").write_text(json.dumps(dict(files=out, missing=missing), indent=1) + "\n")
    print(len(out), "files hashed;", len(missing), "missing", missing)
