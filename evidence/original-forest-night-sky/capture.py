"""Copy the original assemblies, patch private FNA Draw and run the headless desktop probe."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile

ROOT = Path(os.path.abspath(__file__)).parent
LAKE = ROOT.parent
STEAM = Path.home() / "Library/Application Support/Steam"
COMMON = STEAM / "steamapps/common"
GAME = COMMON / "Terraria/Terraria.app/Contents/Resources"
TMOD = COMMON / "tModLoader"
SKY = LAKE / "original-forest-sky"
DUSK = LAKE / "original-forest-resident-night/world/dusk-y83gc67k/native.json"
DAWN = LAKE / "original-forest-resident-night/world/dawn-hiqbuldc/native.json"


def checked(path, file=False):
    if path.resolve(strict=True) != path or any(p.is_symlink() for p in (path, *path.parents)):
        raise RuntimeError(f"refusing aliased path: {path}")
    if file and not path.is_file():
        raise RuntimeError(f"expected file: {path}")
    return path


def destination(path):
    if not path.is_relative_to(ROOT) or path == ROOT:
        raise RuntimeError(f"refusing output outside fixture: {path}")
    checked(path.parent)
    if path.exists() or path.is_symlink():
        raise RuntimeError(f"refusing existing output: {path}")
    return path


def write(path, content):
    with destination(path).open("xb") as stream:
        stream.write(content)
    return path


def copy(source, path):
    with checked(source, file=True).open("rb") as source_stream, destination(path).open("xb") as target:
        shutil.copyfileobj(source_stream, target)
    return path


def digest(path):
    with checked(path, file=True).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def capture(run):
    root = run / "runtime"
    home = run / "home"
    tmp = run / "tmp"
    save = run / "save"
    pristine = run / "pristine"
    for folder in (root, home, tmp, save, pristine):
        destination(folder).mkdir()
    game = copy(GAME / "Terraria.exe", root / "Terraria.exe")
    fna = copy(GAME / "FNA.dll", pristine / "FNA.dll")
    for source in sorted((SKY / "runtime").glob("*.dll")):
        if source.name not in ("FNA.dll", "Probe.dll"):
            copy(source, root / source.name)
    cecil = copy(SKY / "compiler/Mono.Cecil.dll", run / "Mono.Cecil.dll")
    for name, folder in (("PatchDraw", run), ("Probe", root)):
        copy(SKY / "runtime/Probe.runtimeconfig.json", folder / (name + ".runtimeconfig.json"))
    xnb = copy(ROOT / "xnb.txt", run / "xnb.txt")
    dusk, dawn = [copy(src, run / (phase + ".json")) for src, phase in ((DUSK, "dusk"), (DAWN, "dawn"))]

    paths = (GAME.parent.parent, STEAM / "userdata",
             Path.home() / "Library/Application Support/Terraria", Path.home() / "Documents/My Games")
    denied = "".join(f"(deny file-read* (subpath {json.dumps(str(path), ensure_ascii=False)}))\n" for path in paths)
    allowed = json.dumps(str(run), ensure_ascii=False)
    profile = write(run / "worker.sb", (f'(version 1)\n(allow default)\n(deny file-write*)\n'
                   f'(allow file-write* (subpath {allowed}) (literal "/dev/null"))\n{denied}').encode())
    dotnet = checked(TMOD / "dotnet/dotnet", file=True)
    framework = checked(TMOD / "dotnet/shared/Microsoft.NETCore.App/8.0.0")
    compiler = checked(SKY / "toolchain/tasks/netcore/bincore/csc.dll", file=True)
    refs = [f"-r:{path}" for path in sorted(framework.glob("*.dll"))]
    env = dict(PATH="/usr/bin:/bin", HOME=str(home), TMPDIR=str(tmp), DOTNET_CLI_HOME=str(home),
               DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1", DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_EnableDiagnostics="0", XDG_CONFIG_HOME=str(home), XDG_CACHE_HOME=str(tmp))

    def invoke(*args):
        subprocess.run(["/usr/bin/sandbox-exec", "-f", str(profile), str(dotnet), *map(str, args)],
                       check=True, cwd=run, env=env, timeout=120, stdin=subprocess.DEVNULL)

    def build(name, ref, folder):
        output = destination(folder / (name + ".dll"))
        invoke(compiler, "-nologo", "-noconfig", "-nostdlib", "-target:exe", "-optimize+",
               f"-out:{output}", f"-r:{ref}", *refs, checked(ROOT / (name + ".cs"), file=True))
        return checked(output, file=True)

    patch = build("PatchDraw", cecil, run)
    probe = build("Probe", fna, root)
    invoke(patch, fna, probe, destination(root / "FNA.dll"))
    out = destination(run / "native.json")
    invoke(probe, out, save, xnb, dusk, dawn)
    return checked(out, file=True), digest(game), digest(fna)


if __name__ == "__main__":
    checked(ROOT)
    source = [GAME / name for name in ("Terraria.exe", "TerrariaServer.exe", "FNA.dll")]
    run = Path(tempfile.mkdtemp(prefix="capture-", dir=ROOT))
    assert stat.S_IMODE(run.stat().st_mode) == 0o700
    print(run, flush=True)
    before = {p.name: digest(p) for p in source}
    try:
        output, game_copy, fna_copy = capture(run)
        assert game_copy == before["Terraria.exe"] and fna_copy == before["FNA.dll"]
        print(output)
    finally:
        after = {p.name: digest(p) for p in source}
        write(run / "input-integrity.json", (json.dumps({"before": before, "after": after}, indent=2) + "\n").encode())
        if after != before:
            raise RuntimeError("original Steam assembly changed")
