"""(binaries are APFS clones since Root's 2026-11-19 disk policy) Run MicroProbe inside the SHIPPED macOS Mono (physical private copy of Terraria.bin.osx + the installed
managed framework + unmodified Terraria.exe), under sandbox-exec (writes only in the run dir; Steam tree and
real saves unreadable), environment cleared like the shipped launcher. Installed binaries and real saves are
hashed before/after (safeio.private_run).  Adapted from ../../original-lightmap-mono/capture_mono.py.

    python3 -I capture_sources.py ARCH SEED [PARTS]       ARCH = arm64 | x86_64 (Rosetta)
"""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from safeio import INSTALL, RESOURCES, clone_copy, csc, exclusive, physical_copy, private_run, profile, regular, sha

EXPECTED = "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0"
arch, seed = sys.argv[1], sys.argv[2]
parts = sys.argv[3] if len(sys.argv) > 3 else "400"
assert arch in ("arm64", "x86_64")
with private_run(f"micro-{arch}") as run:
    app = run / "host/MicroMono.app/Contents"
    macos, res = app / "MacOS", app / "Resources"
    (macos / "osx").mkdir(parents=True)
    res.mkdir()
    launcher = clone_copy(INSTALL / "Contents/MacOS/Terraria.bin.osx", macos / "MicroMono.bin.osx")
    launcher.chmod(0o700)
    for p in sorted((INSTALL / "Contents/MacOS/osx").iterdir()):
        clone_copy(p, macos / "osx" / p.name)
    copied = {}
    for p in sorted(RESOURCES.iterdir()):
        if p.is_file() and not p.is_symlink() and p.name not in ("TerrariaServer.exe", "Terraria.icns", "steam_appid.txt"):
            copied[p.name] = sha(clone_copy(p, res / p.name))
    if copied["Terraria.exe"] != EXPECTED:
        raise RuntimeError("original executable identity changed")
    refs = [res / n for n in ("mscorlib.dll", "System.dll", "System.Core.dll", "FNA.dll", "Terraria.exe")]
    csc(run, "MicroProbe", refs, nostd_only=True)
    clone_copy(HERE / "fonts.txt", res / "fonts.txt")
    clone_copy(HERE / "micro-input.txt", res / "micro-input.txt")
    regular(run / "MicroProbe.dll").rename(res / "MicroMono.exe")
    profile(run, deny_steam=True, name="mono.sb")
    home, tmp = run / "mono-home", run / "mono-tmp"
    home.mkdir(); tmp.mkdir()
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(tmp), "DYLD_LIBRARY_PATH": "./osx/",
           "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
    corpus = run / "corpus.txt"
    cmd = ["/usr/bin/sandbox-exec", "-f", str(run / "mono.sb"), "/usr/bin/arch", "-" + arch, str(launcher), str(corpus), seed, parts]
    p = subprocess.run(cmd, cwd=macos, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=3600)
    exclusive(run / "native.log", p.stdout + p.stderr)
    lipo = subprocess.run(["/usr/bin/lipo", "-info", str(launcher)], capture_output=True, text=True).stdout.strip()
    meta = {"arch": arch, "seed": seed, "parts": parts, "command": cmd, "cwd": str(macos), "env": env,
            "exitCode": p.returncode, "stdout": p.stdout.decode(errors="replace")[-2000:],
            "launcherSha256": sha(launcher), "installedTerrariaBinOsxSha256": sha(INSTALL / "Contents/MacOS/Terraria.bin.osx"),
            "launcherLipo": lipo, "copiedResourcesSha256": copied,
            "osxLibsSha256": {q.name: sha(q) for q in sorted((macos / "osx").iterdir())},
            "fontsTxtSha256": sha(res / "fonts.txt"), "probeSourceSha256": sha(run / "MicroProbe.cs"), "probeExeSha256": sha(res / "MicroMono.exe"),
            "runtimeconfigSource": json.loads((run / "runtimeconfig-source.json").read_text())}
    if p.returncode == 0:
        meta["corpusSha256"] = sha(corpus)
    exclusive(run / "capture.json", json.dumps(meta, indent=2) + "\n")
    print(run, p.returncode)
    print(p.stdout.decode(errors="replace")[-600:], p.stderr.decode(errors="replace")[-3000:])
