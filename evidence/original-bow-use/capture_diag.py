"""DIAGNOSTIC ONLY variant of capture_mono.py: Terraria.exe gets an InternalSample hook. Output is never evidence."""
"""Run the local-player Wooden Arrow probe inside the SHIPPED macOS Mono runtime.

Private host = physical byte copies of the installed `Terraria.bin.osx` (MonoKickstart + bundled Mono 6.13),
renamed `BowMono.bin.osx` so the kickstart loads `BowMono.exe`, plus the installed `Contents/Resources`
managed framework (Terraria.exe UNMODIFIED, FNA.dll, mscorlib, ...) and `MacOS/osx` native libraries.
The probe is compiled by Roslyn csc (tModLoader dotnet used only as a compiler) against the copied Mono
assemblies. The native process runs under sandbox-exec: writes only inside the run directory, reads of the
Steam tree and of the real save trees denied, environment cleared. Installed binaries and real saves are
hashed before/after (safeio.private_run). Same structure as the released original-lightmap-mono gate.

    python3 -I capture_mono.py ARCH [CASE_PREFIX]       ARCH = arm64 | x86_64 (Rosetta)
"""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from safeio import INSTALL, RESOURCES, csc, exclusive, physical_copy, private_run, profile, regular, sha

arch = sys.argv[1]
only = sys.argv[2] if len(sys.argv) > 2 else ""
assert arch in ("arm64", "x86_64")
with private_run(f"diag-{arch}") as run:
    app = run / "host/BowMono.app/Contents"
    macos, res = app / "MacOS", app / "Resources"
    (macos / "osx").mkdir(parents=True)
    res.mkdir()
    launcher = physical_copy(INSTALL / "Contents/MacOS/Terraria.bin.osx", macos / "BowMono.bin.osx")
    launcher.chmod(0o700)
    for p in sorted((INSTALL / "Contents/MacOS/osx").iterdir()):
        physical_copy(p, macos / "osx" / p.name)
    copied = {}
    for p in sorted(RESOURCES.iterdir()):
        if p.is_file() and not p.is_symlink() and p.name not in ("TerrariaServer.exe", "Terraria.icns", "steam_appid.txt"):
            copied[p.name] = sha(physical_copy(p, res / p.name))
    refs = [res / n for n in ("mscorlib.dll", "System.dll", "System.Core.dll", "System.Runtime.Serialization.dll",
                              "FNA.dll", "Terraria.exe")]
    refs = [r for r in refs if r.exists()]
    csc(run, "BowProbe", refs, nostd_only=True)
    regular(run / "BowProbe.dll").rename(res / "BowMono.exe")
    # DIAGNOSTIC ONLY: patch the private Terraria.exe clone with an InternalSample hook (never evidence)
    from safeio import TOOL, jailed
    physical_copy(TOOL / "compiler/Mono.Cecil.dll", run / "Mono.Cecil.dll")
    csc(run, "DiagPatch", [run / "Mono.Cecil.dll"])
    jailed(run, run / "DiagPatch.dll", res / "Terraria.exe", res / "BowMono.exe", run / "Terraria.diag.exe")
    (res / "Terraria.exe").unlink()
    (run / "Terraria.diag.exe").rename(res / "Terraria.exe")
    profile(run, deny_steam=True, name="mono.sb")
    home, tmp = run / "mono-home", run / "mono-tmp"
    home.mkdir(); tmp.mkdir()
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(tmp), "DYLD_LIBRARY_PATH": "./osx/",
           "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
    out = run / "native.json"
    cmd = ["/usr/bin/sandbox-exec", "-f", str(run / "mono.sb"), "/usr/bin/arch", "-" + arch, str(launcher), str(out)]
    if only:
        cmd.append(only)
    p = subprocess.run(cmd, cwd=macos, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=3600)
    exclusive(run / "native.log", p.stdout + p.stderr)
    lipo = subprocess.run(["/usr/bin/lipo", "-info", str(launcher)], capture_output=True, text=True).stdout.strip()
    meta = {"arch": arch, "only": only, "command": cmd, "cwd": str(macos), "env": env,
            "exitCode": p.returncode, "stdout": p.stdout.decode(errors="replace")[-2000:],
            "launcherSha256": sha(launcher), "installedTerrariaBinOsxSha256": sha(INSTALL / "Contents/MacOS/Terraria.bin.osx"),
            "installedTerrariaExeSha256": sha(RESOURCES / "Terraria.exe"),
            "launcherLipo": lipo, "copiedResourcesSha256": copied,
            "osxLibsSha256": {q.name: sha(q) for q in sorted((macos / "osx").iterdir())},
            "probeSourceSha256": sha(run / "BowProbe.cs"), "probeExeSha256": sha(res / "BowMono.exe")}
    if p.returncode == 0 and out.exists():
        meta["nativeSha256"] = sha(out)
    exclusive(run / "capture.json", json.dumps(meta, indent=2) + "\n")
    print(run, p.returncode)
    print(p.stdout.decode(errors="replace")[-1500:], p.stderr.decode(errors="replace")[-4000:])
