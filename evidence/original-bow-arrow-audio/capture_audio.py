"""Run the audible bow/arrow probe (AudioProbe.cs) with the recording FNA clone (AudioPatch.cs) inside the SHIPPED macOS Mono runtime.

Private host = physical byte copies of the installed `Terraria.bin.osx` (MonoKickstart + bundled Mono 6.13),
renamed `AudioMono.bin.osx` so the kickstart loads `AudioMono.exe`, plus the installed `Contents/Resources`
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
from safeio import INSTALL, RESOURCES, TOOL, csc, exclusive, jailed, physical_copy, private_run, profile, regular, sha

arch = sys.argv[1]
only = sys.argv[2] if len(sys.argv) > 2 else ""
assert arch in ("arm64", "x86_64")
with private_run(f"mono-{arch}") as run:
    app = run / "host/AudioMono.app/Contents"
    macos, res = app / "MacOS", app / "Resources"
    (macos / "osx").mkdir(parents=True)
    res.mkdir()
    launcher = physical_copy(INSTALL / "Contents/MacOS/Terraria.bin.osx", macos / "AudioMono.bin.osx")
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
    csc(run, "AudioProbe", refs, nostd_only=True)
    # the recording sound device: AudioPatch (Mono.Cecil, run by the tModLoader dotnet) rewrites ONLY the private FNA.dll
    # clone; Terraria.exe stays byte-identical to the installed one (copiedResourcesSha256)
    physical_copy(TOOL / "compiler/Mono.Cecil.dll", run / "Mono.Cecil.dll")
    csc(run, "AudioPatch", [run / "Mono.Cecil.dll"])
    jailed(run, run / "AudioPatch.dll", run / "AudioProbe.dll", res / "FNA.dll", run / "audio-FNA.dll")
    fnaOriginal = sha(res / "FNA.dll")
    (res / "FNA.dll").rename(run / "FNA.original-clone.dll")
    (run / "audio-FNA.dll").rename(res / "FNA.dll")
    regular(run / "AudioProbe.dll").rename(res / "AudioMono.exe")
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
            "probeSourceSha256": sha(run / "AudioProbe.cs"), "probeExeSha256": sha(res / "AudioMono.exe"),
            "audioPatchSourceSha256": sha(run / "AudioPatch.cs"), "fnaCloneSha256": fnaOriginal, "fnaRecordingSha256": sha(res / "FNA.dll"),
            "terrariaExeUnmodified": sha(res / "Terraria.exe") == sha(RESOURCES / "Terraria.exe")}
    if p.returncode == 0 and out.exists():
        meta["nativeSha256"] = sha(out)
    exclusive(run / "capture.json", json.dumps(meta, indent=2) + "\n")
    print(run, p.returncode)
    print(p.stdout.decode(errors="replace")[-1500:], p.stderr.decode(errors="replace")[-4000:])
