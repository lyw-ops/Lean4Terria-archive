"""Run the real world-generation plan code inside the SHIPPED macOS Mono runtime (pattern and guards from
../../original-lightmap-mono/capture_mono.py): physical byte copies of the installed Terraria.bin.osx
(MonoKickstart + bundled Mono 6.13), renamed WorldGenMono.bin.osx so the kickstart loads WorldGenMono.exe, the
installed Contents/Resources managed framework (Terraria.exe unmodified) and MacOS/osx native libraries.
sandbox-exec: writes only inside the run directory, Steam tree + real save trees unreadable, cleared env.
Installed binaries + real saves hashed before/after (safeio.private_run).

    python3 -I capture_mono.py ARCH          ARCH = arm64 | x86_64 (Rosetta)
"""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from safeio import INSTALL, RESOURCES, csc, exclusive, physical_copy, private_run, profile, regular, sha

arch = sys.argv[1]
assert arch in ("arm64", "x86_64")
with private_run(f"mono-{arch}") as run:
    app = run / "host/WorldGenMono.app/Contents"
    macos, res = app / "MacOS", app / "Resources"
    (macos / "osx").mkdir(parents=True)
    res.mkdir()
    launcher = physical_copy(INSTALL / "Contents/MacOS/Terraria.bin.osx", macos / "WorldGenMono.bin.osx")
    launcher.chmod(0o700)
    for p in sorted((INSTALL / "Contents/MacOS/osx").iterdir()):
        physical_copy(p, macos / "osx" / p.name)
    copied = {}
    for p in sorted(RESOURCES.iterdir()):
        if p.is_file() and not p.is_symlink() and p.name not in ("TerrariaServer.exe", "Terraria.icns", "steam_appid.txt"):
            copied[p.name] = sha(physical_copy(p, res / p.name))
    refs = [res / n for n in ("mscorlib.dll", "System.dll", "System.Core.dll", "FNA.dll", "Terraria.exe")]
    csc(run, "WorldGenProbe", refs, nostd_only=True)
    regular(run / "WorldGenProbe.dll").rename(res / "WorldGenMono.exe")
    profile(run, deny_steam=True, name="mono.sb")
    home, tmp = run / "mono-home", run / "mono-tmp"
    home.mkdir(); tmp.mkdir()
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(tmp), "DYLD_LIBRARY_PATH": "./osx/",
           "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
    corpus = run / "corpus.txt"
    cmd = ["/usr/bin/sandbox-exec", "-f", str(run / "mono.sb"), "/usr/bin/arch", "-" + arch, str(launcher), str(corpus)]
    p = subprocess.run(cmd, cwd=macos, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=3600)
    exclusive(run / "native.log", p.stdout + p.stderr)
    lipo = subprocess.run(["/usr/bin/lipo", "-info", str(launcher)], capture_output=True, text=True).stdout.strip()
    meta = {"arch": arch, "command": cmd, "cwd": str(macos), "env": env, "exitCode": p.returncode,
            "stdout": p.stdout.decode(errors="replace")[-2000:],
            "launcherSha256": sha(launcher), "installedTerrariaBinOsxSha256": sha(INSTALL / "Contents/MacOS/Terraria.bin.osx"),
            "launcherLipo": lipo, "copiedResourcesSha256": copied,
            "osxLibsSha256": {q.name: sha(q) for q in sorted((macos / "osx").iterdir())},
            "probeSourceSha256": sha(run / "WorldGenProbe.cs"), "probeExeSha256": sha(res / "WorldGenMono.exe")}
    if p.returncode == 0 and corpus.exists():
        meta["corpusSha256"] = sha(corpus)
    exclusive(run / "capture.json", json.dumps(meta, indent=2) + "\n")
    print(run, p.returncode)
    print(p.stdout.decode(errors="replace")[-600:], p.stderr.decode(errors="replace")[-3000:])
