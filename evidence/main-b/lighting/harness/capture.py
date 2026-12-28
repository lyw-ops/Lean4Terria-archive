"""Native side of the main-B lighting joint test, in the SHIPPED macOS Mono (recipe and guards of
../../../original-lighting-engine/harness/capture_mono.py): physical copies of Terraria.bin.osx + the
installed managed framework (Terraria.exe unmodified), sandbox-exec writes only inside the run dir,
Steam tree + real saves unreadable, installed binaries + real saves hashed before/after.

    python3 -I capture.py ARCH TILES SCENARIO
"""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from safeio import INSTALL, RESOURCES, csc, exclusive, physical_copy, private_run, profile, regular, sha

arch, tiles, scenario = sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
assert arch in ("arm64", "x86_64")
with private_run(f"mono-{arch}") as run:
    app = run / "host/JointMono.app/Contents"
    macos, res = app / "MacOS", app / "Resources"
    (macos / "osx").mkdir(parents=True)
    res.mkdir()
    launcher = physical_copy(INSTALL / "Contents/MacOS/Terraria.bin.osx", macos / "JointMono.bin.osx")
    launcher.chmod(0o700)
    for p in sorted((INSTALL / "Contents/MacOS/osx").iterdir()):
        physical_copy(p, macos / "osx" / p.name)
    copied = {}
    for p in sorted(RESOURCES.iterdir()):
        if p.is_file() and not p.is_symlink() and p.name not in ("TerrariaServer.exe", "Terraria.icns", "steam_appid.txt"):
            copied[p.name] = sha(physical_copy(p, res / p.name))
    refs = [res / n for n in ("mscorlib.dll", "System.dll", "System.Core.dll", "FNA.dll", "Terraria.exe")]
    csc(run, "JointProbe", refs, nostd_only=True)
    regular(run / "JointProbe.dll").rename(res / "JointMono.exe")
    tin, sin = physical_copy(tiles, run / "tiles.txt"), physical_copy(scenario, run / "scenario.txt")
    profile(run, deny_steam=True, name="mono.sb")
    home, tmp = run / "mono-home", run / "mono-tmp"
    home.mkdir(); tmp.mkdir()
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(tmp), "DYLD_LIBRARY_PATH": "./osx/",
           "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
    out = run / "native.txt"
    cmd = ["/usr/bin/sandbox-exec", "-f", str(run / "mono.sb"), "/usr/bin/arch", "-" + arch, str(launcher), str(tin), str(sin), str(out)]
    p = subprocess.run(cmd, cwd=macos, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=3600)
    exclusive(run / "native.log", p.stdout + p.stderr)
    meta = {"arch": arch, "command": cmd, "exitCode": p.returncode, "launcherSha256": sha(launcher),
            "installedTerrariaBinOsxSha256": sha(INSTALL / "Contents/MacOS/Terraria.bin.osx"),
            "copiedResourcesSha256": copied, "probeSourceSha256": sha(run / "JointProbe.cs"),
            "probeExeSha256": sha(res / "JointMono.exe"), "tilesSha256": sha(tin), "scenarioSha256": sha(sin)}
    if p.returncode == 0 and out.exists():
        meta["nativeSha256"] = sha(out)
    exclusive(run / "capture.json", json.dumps(meta, indent=2) + "\n")
    print(run, p.returncode)
    print(p.stdout.decode(errors="replace")[-600:], p.stderr.decode(errors="replace")[-3000:])
