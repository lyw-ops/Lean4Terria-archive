"""Private capture files and read-only installed-binary integrity checks."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

ROOT = Path(os.path.abspath(__file__)).parent
STEAM = Path.home() / "Library/Application Support/Steam"
INSTALL = STEAM / "steamapps/common/Terraria/Terraria.app"
RESOURCES = INSTALL / "Contents/Resources"


def checked(path):
    if path.resolve(strict=True) != path or any(node.is_symlink() for node in (path, *path.parents)):
        raise RuntimeError(f"refusing an aliased path: {path}")
    return path


def regular(path):
    if not stat.S_ISREG(checked(path).stat().st_mode):
        raise RuntimeError(f"expected a regular file: {path}")
    return path


def exclusive(path, data, mode=0o600):
    if not path.is_relative_to(ROOT) or path == ROOT:
        raise RuntimeError(f"refusing output outside fixture: {path}")
    checked(path.parent)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as out:
        out.write(data)


def sha(path):
    with regular(path).open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
        return digest.hexdigest()


@contextmanager
def private_run(phase):
    checked(ROOT)
    run = Path(tempfile.mkdtemp(prefix=phase + "-", dir=ROOT))
    originals = [RESOURCES / name for name in ("Terraria.exe", "TerrariaServer.exe", "FNA.dll")]
    before = {str(path): sha(path) for path in originals}
    try:
        yield run, before
    finally:
        after = {str(path): sha(path) for path in originals}
        exclusive(run / "input-integrity.json", (json.dumps({"before": before, "after": after}, indent=2) + "\n").encode())
        if after != before:
            raise RuntimeError("an original source hash changed during the run")

