"""Build and run the probe using only checked private executable copies."""
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

source_script = Path(os.path.abspath(__file__))
root = source_script.parent
repo = root.parent.parent
steam = Path.home() / "Library/Application Support/Steam/steamapps/common"
game = steam / "Terraria/Terraria.app/Contents/Resources"
toolchain = steam / "tModLoader/dotnet"
sky = repo / ".lake/original-forest-sky"

def checked(path, regular=False):
    for entry in reversed((path, *path.parents)):
        if entry.is_symlink():
            raise RuntimeError(f"refusing symlink: {entry}")
    if path.resolve(strict=True) != path:
        raise RuntimeError(f"path resolves outside its stated location: {path}")
    if regular and (not path.is_file() or path.stat().st_nlink != 1):
        raise RuntimeError(f"expected a regular unlinked file: {path}")
    return path

def private_file(path, run, *, exists=True):
    if not path.is_relative_to(run) or path == run:
        raise RuntimeError(f"file is outside private run: {path}")
    checked(path.parent)
    if exists:
        return checked(path, regular=True)
    if path.is_symlink() or path.exists():
        raise RuntimeError(f"refusing existing output: {path}")
    return path

def copy_private(src, name, run):
    source = checked(src, regular=True)
    dest = private_file(run / name, run, exists=False)
    with source.open("rb") as reader, dest.open("xb") as writer:
        shutil.copyfileobj(reader, writer)
    return private_file(dest, run)

def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

def main():
    mode = {(): "", ("--fight",): "fight", ("--loot",): "loot", ("--boss-ui",): "boss-ui", ("--dungeon-music",): "dungeon-music", ("--guardian",): "guardian", ("--mechanic",): "mechanic"}[tuple(sys.argv[1:])]
    checked(source_script, regular=True)
    if root != repo / ".lake/original-dungeon-music":
        raise RuntimeError("unexpected fixture location")
    run = checked(Path(tempfile.mkdtemp(prefix="run-", dir=root)))
    if not stat.S_IMODE(run.stat().st_mode) == 0o700:
        raise RuntimeError("expected an owner-only private directory")
    runtime = toolchain / "shared/Microsoft.NETCore.App/8.0.0"
    compiler = sky / "toolchain/tasks/netcore/bincore/csc.dll"
    dotnet = toolchain / "dotnet"
    original = checked(game / "Terraria.exe", regular=True)
    original_hash = digest(original)
    copied = copy_private(original, "vanilla-Terraria.exe", run)
    if digest(copied) != original_hash:
        raise RuntimeError("assembly copy changed")
    fna = copy_private(game / "FNA.dll", "FNA.dll", run)
    cecil = copy_private(sky / "compiler/Mono.Cecil.dll", "Mono.Cecil.dll", run)
    for src in sorted((sky / "runtime").glob("*.dll")):
        if src.name not in ("FNA.dll", "Probe.dll"):
            copy_private(src, src.name, run)
    copy_private(steam / "tModLoader/Libraries/system.security.permissions/8.0.0/lib/net8.0/System.Security.Permissions.dll",
                 "System.Security.Permissions.dll", run)
    for name in ("Patch", "Probe"):
        copy_private(sky / "runtime/Probe.runtimeconfig.json", name + ".runtimeconfig.json", run)
    refs = [f"-r:{path}" for path in sorted(runtime.glob("*.dll"))]
    def build(name, ref):
        output = private_file(run / (name + ".dll"), run, exists=False)
        source = checked(root / (name + ".cs"), regular=True)
        subprocess.run([str(dotnet), str(compiler), "-nologo", "-nostdlib", "-target:exe", "-debug:portable",
                        f"-out:{output}", f"-r:{ref}", *refs, str(source)], cwd=run, check=True)
        return private_file(output, run)
    probe = build("Probe", fna)
    patch = build("Patch", cecil)
    patched = private_file(run / "Terraria.exe", run, exists=False)
    subprocess.run([str(dotnet), str(patch), str(run), str(copied), str(probe), str(patched), mode], cwd=run, check=True)
    private_file(patched, run)
    output = private_file(run / "native.json", run, exists=False)
    extra = [str(repo / ".lake/original-forest-guide-grid/1.4.5.8/probe/work/tex_sizes.json")] if mode == "mechanic" else []
    subprocess.run([str(dotnet), str(probe), str(output), original_hash, *([mode] if mode else []), *extra],
                   cwd=run, check=True)
    private_file(output, run)
    if digest(original) != original_hash or digest(copied) != original_hash:
        raise RuntimeError("source assembly changed")
    saved = root / (mode + "-native.json" if mode else "native.json")
    if saved.is_symlink() or (saved.exists() and (not saved.is_file() or saved.stat().st_nlink != 1)):
        raise RuntimeError(f"refusing unsafe evidence output: {saved}")
    os.replace(output, saved)
    print(f"{saved}\nDesktop assembly SHA-256 {original_hash}")

if __name__ == "__main__":
    main()
