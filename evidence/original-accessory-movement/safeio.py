"""Private run directories, sandbox profile and installed-binary / real-save integrity guards.

TileLightSources copy of ../original-lightmap-mono/safeio.py; originally copied from ../original-lightmap/safeio.py (released, frozen) for the Mono gate; the guarded set adds
the shipped Mono launchers and the bundled managed framework used by the private host."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile

ROOT = Path(os.path.abspath(__file__)).parent
STEAM = Path.home() / "Library/Application Support/Steam"
INSTALL = STEAM / "steamapps/common/Terraria/Terraria.app"
RESOURCES = INSTALL / "Contents/Resources"
DOTNET = STEAM / "steamapps/common/tModLoader/dotnet"
RUNTIME = DOTNET / "shared/Microsoft.NETCore.App/8.0.0"
TOOL = ROOT.parent / "original-forest-sky"  # .lake/original-forest-sky (read-only toolchain)
SAVES = [Path.home() / "Library/Application Support/Terraria", Path.home() / "Documents/My Games/Terraria"]
MACOS = INSTALL / "Contents/MacOS"
INSTALLED = ([RESOURCES / n for n in ("Terraria.exe", "TerrariaServer.exe", "FNA.dll", "FNA.dll.config", "mscorlib.dll", "System.dll", "System.Core.dll", "monoconfig", "monomachineconfig")]
             + [MACOS / n for n in ("Terraria", "Terraria.bin.osx", "TerrariaServer.bin.osx")])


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
        out.write(data if isinstance(data, bytes) else data.encode())
    return path


def sha(path):
    with regular(path).open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
        return digest.hexdigest()


def save_tree_hash():
    """Aggregate hash of the real save trees (Players/Worlds/config), read outside the sandbox."""
    out = {}
    for base in SAVES:
        if not base.exists():
            out[str(base)] = "absent"
            continue
        h = hashlib.sha256()
        for p in sorted(base.rglob("*")):
            if "tModLoader" in p.relative_to(base).parts[:1]:
                continue
            if p.is_file() and not p.is_symlink():
                h.update(str(p.relative_to(base)).encode() + b"\0" + sha(p).encode() + b"\n")
        out[str(base)] = h.hexdigest()
    return out


def snapshot():
    return {"installed": {str(p): sha(p) for p in INSTALLED}, "saves": save_tree_hash()}


def physical_copy(source, dest):
    """Physical byte copy (no clone/link): read then exclusive-create."""
    exclusive(dest, regular(source).read_bytes())
    if os.stat(dest).st_ino == os.stat(source).st_ino:
        raise RuntimeError("copy aliases its source")
    return dest


def clone_copy(source, dest):
    """APFS clone (`cp -c -p`, Root 2026-11-19 disk policy): copy-on-write, distinct inode, byte-identical
    (verified by hash); writes to either side never reach the other."""
    if dest.exists():
        raise RuntimeError(f"refusing to overwrite {dest}")
    subprocess.run(["/bin/cp", "-c", "-p", str(regular(source)), str(dest)], check=True)
    if os.stat(dest).st_ino == os.stat(source).st_ino or sha(dest) != sha(source):
        raise RuntimeError("clone aliases or differs from its source")
    return dest


RUNTIMECONFIG_SHA256 = "e901732d7fe3233b12b977db2c99839339624e6260b1908df9b4afbfcefb5e19"  # all 26 earlier run copies agree
RUNTIMECONFIG_MIRROR = ROOT.parent / "original-potion-buffs" / "dump-gwjzq6ip" / "DumpBits.runtimeconfig.json"


def runtimeconfig():
    """The shared toolchain file, or (when the file provider evicted it to `dataless`, so reading it blocks) an
    earlier run's physical copy with the same hash."""
    shared = TOOL / "runtime/Probe.runtimeconfig.json"
    if os.stat(shared).st_flags & 0x40000000 == 0:
        return shared
    if sha(RUNTIMECONFIG_MIRROR) != RUNTIMECONFIG_SHA256:
        raise RuntimeError("runtimeconfig mirror hash changed")
    return RUNTIMECONFIG_MIRROR


def profile(run, deny_steam=False, name="jail.sb"):
    blocked = "\n".join(f"(deny file-read* (subpath {json.dumps(str(p))}))" for p in SAVES + ([STEAM] if deny_steam else []))
    return exclusive(run / name, f'(version 1)\n(allow default)\n(deny file-write*)\n'
                     f'(allow file-write* (subpath {json.dumps(str(run))}) (literal "/dev/null"))\n{blocked}\n')


def jailed(run, *args, timeout=900, stdout=None):
    home = run / "home"
    home.mkdir(exist_ok=True)
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(home), "DOTNET_CLI_HOME": str(home),
           "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_EnableDiagnostics": "0",
           "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
    p = subprocess.run(["/usr/bin/sandbox-exec", "-f", str(run / "jail.sb"), str(DOTNET / "dotnet"), *map(str, args)],
                       cwd=run, env=env, timeout=timeout, stdin=subprocess.DEVNULL, stdout=stdout)
    if p.returncode:
        raise RuntimeError(f"jailed dotnet {Path(str(args[0])).name} exited {p.returncode}")
    return p


def csc(run, name, refs, nostd_only=False):
    """Roslyn csc (run by the tModLoader dotnet only as a compiler). nostd_only: reference ONLY `refs`
    (e.g. the copied Mono mscorlib), no .NET 8 reference assemblies."""
    compiler = regular(TOOL / "toolchain/tasks/netcore/bincore/csc.dll")
    rc = runtimeconfig()
    dest = run / (name + ".runtimeconfig.json")
    if rc == RUNTIMECONFIG_MIRROR:
        clone_copy(rc, dest)  # Root 2026-11-20: bypass copies are APFS clones, source + sha256 recorded
    else:
        physical_copy(rc, dest)
    exclusive(run / "runtimeconfig-source.json", json.dumps({"from": str(rc), "mirror": rc == RUNTIMECONFIG_MIRROR,
        "sha256": sha(dest), "expectedSha256": RUNTIMECONFIG_SHA256}, indent=2) + "\n")
    if sha(dest) != RUNTIMECONFIG_SHA256:
        raise RuntimeError("runtimeconfig hash changed")
    physical_copy(ROOT / (name + ".cs"), run / (name + ".cs"))
    jailed(run, compiler, "-nologo", "-noconfig", "-nostdlib", "-optimize+", "-target:exe", f"-out:{run / (name + '.dll')}",
           *[f"-r:{r}" for r in refs], *([] if nostd_only else [f"-r:{regular(p)}" for p in sorted(RUNTIME.glob('*.dll'))]), run / (name + ".cs"))


@contextmanager
def private_run(phase):
    checked(ROOT)
    run = Path(tempfile.mkdtemp(prefix=phase + "-", dir=ROOT))
    before = snapshot()
    try:
        profile(run)
        yield run
    finally:
        after = snapshot()
        exclusive(run / "input-integrity.json", json.dumps({"before": before, "after": after}, indent=2) + "\n")
        if after != before:
            raise RuntimeError("an installed binary or real save hash changed during the run")
