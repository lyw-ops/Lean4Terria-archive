"""Remove rebuildable build products of the mutant pipelines in this directory.

Only the linked binaries, C files, objects and oleans under mutants/<name>/ and superseded/*/mutants/<name>/
are removed. Sources, build logs, replay logs and hash files stay; `mutations.py` rebuilds everything.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = ("replay", "Replay.c", "Replay.o", "Replay.olean", "OriginalHeldItemLight.c", "OriginalHeldItemLight.o",
         "OriginalHeldItemLight.olean")

removed = 0
folders = [p for p in (HERE / "mutants").iterdir()] + [p for p in (HERE / "superseded").glob("*/mutants/*")]
for folder in folders:
    if not folder.is_dir() or folder.is_symlink():
        continue
    for name in NAMES:
        path = folder / name
        if path.is_file() and not path.is_symlink():
            removed += path.stat().st_size
            path.unlink()
print(f"removed {removed / 1e9:.2f} GB of rebuildable mutant build products")
