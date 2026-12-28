"""Private copies and a write-restricted native process for the world fixture."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile

ROOT = Path(os.path.abspath(__file__)).parent
LAKE = ROOT.parent
TEMPLATE = LAKE / "original-forest-spawn/1.4.5.8/probe"
WORLD = TEMPLATE / "source/seed42_small.wld"
STEAM = Path.home() / "Library/Application Support/Steam"
INSTALL = STEAM / "steamapps/common/Terraria/Terraria.app"
RESOURCES = INSTALL / "Contents/Resources"
OSX = INSTALL / "Contents/MacOS/osx"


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


def copy_tree(source, target, *, template=False):
    checked(source)
    if not target.is_relative_to(ROOT) or target == ROOT:
        raise RuntimeError(f"refusing output outside fixture: {target}")
    checked(target.parent)
    target.mkdir()
    for item in source.iterdir():
        destination = target / item.name
        if item.is_symlink():
            expected = RESOURCES / item.name
            if not template or item.resolve(strict=True) != checked(expected):
                raise RuntimeError(f"unexpected template link: {item}")
            item = expected
        if item.is_dir():
            copy_tree(item, destination, template=template)
        else:
            regular(item)
            exclusive(destination, item.read_bytes(), stat.S_IMODE(item.stat().st_mode) & 0o700)


@contextmanager
def private_run(phase):
    checked(ROOT)
    run = Path(tempfile.mkdtemp(prefix=phase + "-", dir=ROOT))
    installed = [RESOURCES / name for name in ("Terraria.exe", "TerrariaServer.exe")]
    originals = installed + [WORLD]
    before = {str(path): sha(path) for path in originals}
    try:
        yield run, before
    finally:
        after = {str(path): sha(path) for path in originals}
        exclusive(run / "input-integrity.json", (json.dumps({"before": before, "after": after}, indent=2) + "\n").encode())
        if after != before:
            raise RuntimeError("an original source hash changed during the run")


def native_process(host, run, commands):
    checked(run)
    if not run.is_relative_to(ROOT) or host.parent != run:
        raise RuntimeError("native host and output must share a private run")
    save, home, tmp = (run / name for name in ("save", "home", "tmp"))
    for folder in (save, save / "Players", save / "Worlds", home, tmp):
        folder.mkdir()
    osx = run / "osx"
    copy_tree(OSX, osx)
    # Map the physical official fnalibs explicitly. macOS SIP can strip DYLD
    # variables when launching the system sandbox wrapper.
    fna_config=host/"Probe.app/Contents/Resources/FNA.dll.config"
    config=regular(fna_config).read_text()
    for name in ("libSDL3.0.dylib","libFNA3D.0.dylib","libFAudio.0.dylib","libnfd.dylib"):
        config=config.replace('target="'+name+'"','target="'+str(osx/name)+'"')
    fna_config.write_text(config)
    cmd, result, profile = (run / name for name in ("commands.bin", "result.bin", "private.sb"))
    exclusive(cmd, commands)
    # The native process can only write into this private run. Its executable,
    # managed assemblies and dynamic libraries are private physical copies.
    private_path = json.dumps(str(run), ensure_ascii=False)
    blocked = (STEAM, Path.home() / "Library/Application Support/Terraria", Path.home() / "Documents/My Games")
    deny_reads = "\n".join(f"(deny file-read* (subpath {json.dumps(str(path), ensure_ascii=False)}))" for path in blocked)
    exclusive(profile, (f'(version 1)\n(allow default)\n(deny file-write*)\n'
                        f'(allow file-write* (subpath {private_path}) (literal "/dev/null"))\n'
                        f'{deny_reads}\n').encode())
    macos = host / "Probe.app/Contents/MacOS"
    launcher = regular(macos / "Probe.bin.osx")
    env = dict(PATH="/usr/bin:/bin", DYLD_LIBRARY_PATH=str(osx), HOME=str(home), TMPDIR=str(tmp),
               SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", XDG_CONFIG_HOME=str(home), XDG_DATA_HOME=str(home), XDG_CACHE_HOME=str(tmp))
    proc = subprocess.run(["/usr/bin/sandbox-exec", "-f", str(profile), str(launcher),
                           str(cmd), str(result), str(save)], cwd=macos, env=env,
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=900)
    log = proc.stdout + proc.stderr
    exclusive(run / "trace.txt", log)
    if proc.returncode != 0 or not result.is_file():
        raise RuntimeError(f"native process returned {proc.returncode}\n{log[-5000:].decode(errors='replace')}")
    return regular(result).read_bytes(), log.decode("utf-8", "replace")
