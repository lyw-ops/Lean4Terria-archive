"""Record hashes of a run's private executables, then drop the bulky private copies.

Kept per run: scenario.json, native.json, world.wld, commands.bin, result.bin, trace.txt, input-integrity.json,
the sandbox profiles, Patch.dll and private-binaries-sha256.json (written here before anything is removed).
usage: prune.py RUN_DIR...
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


for arg in sys.argv[1:]:
    run = Path(arg).resolve()
    assert run.parent in (HERE, HERE / "superseded") and run.name.startswith(("run-", "facts-", "sweep-")), run
    record = run / "private-binaries-sha256.json"
    if not record.exists():
        files = {}
        for folder in ("host", "osx"):
            base = run / folder
            if base.is_dir():
                for path in sorted(base.rglob("*")):
                    if path.is_file() and not path.is_symlink() and path.suffix in (".exe", ".dll", ".dylib", ".osx", ""):
                        files[str(path.relative_to(run))] = sha(path)
        for name in ("Patch.dll", "Mono.Cecil.dll", "commands.bin", "result.bin", "native.json", "sweep.json", "facts.json", "world.wld"):
            if (run / name).is_file():
                files[name] = sha(run / name)
        record.write_text(json.dumps(files, indent=1) + "\n")
    for name in ("host", "osx", "home", "tmp", "save", "compiler-home"):
        target = run / name
        if target.is_dir() and not target.is_symlink():
            shutil.rmtree(target)
    for name in ("Mono.Cecil.dll",):
        target = run / name
        if target.is_file() and not target.is_symlink():
            target.unlink()
    print("pruned", run.name)
