"""arm64 / x86_64 native capture of the two cavern-enemy probes on leafkit's private Mono host (Steam's own Mono 6.13 on a clone of the
unmodified Terraria.exe 1.4.5.8, sandbox-exec, isolated HOME, write jail, installed binaries and real saves hashed before/after).

The probes keep their single-file `UndergroundProbe` shape and their `native.json` corpus (the Lean drivers read exactly that), so this
driver replaces `lk capture` for them: it only differs from kit.host.capture in the compiled sources (mono/<Probe>Mono.cs + MonoCompat.cs
instead of ProbeHost/Fixtures/Probe), the output name (native.json) and the argument list.
Usage: python3 -I capture_mono.py NAME ARCH      (NAME: bat-mixed ... granite-focus; ARCH: arm64|x86_64)
       python3 -I capture_mono.py --list
Writes captures/NAME-ARCH-<stamp>/{native.json, capture.json, input-integrity.json, native.log, Probe.cs, MonoCompat.cs, ...}."""
import json, shutil, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "leafkit"))
from kit.common import disk_gate, sha, snapshot, dump, rel, ensure_local, RESOURCES
from kit import host

TEX_BAT = ["NPC_49=44x160", "Gore_82=14x12"]
TEX_GR = ["NPC_483=60x1320"]
POOLS_GR = "pools=4036,3086,6167,3109,4400"
CAPTURES = {   # name: (probe, [types, count, textures..., options...], note)
    "bat-mixed":       ("EnemyProbeMono.cs",   ["49", "60", *TEX_BAT], "capture-2x5zce8o"),
    "bat-flight":      ("EnemyProbeMono.cs",   ["49", "300", *TEX_BAT, "mode=flight"], "capture-g0w7cfdn"),
    "bat-loot":        ("EnemyProbeMono.cs",   ["49", "6000", *TEX_BAT, "mode=loot"], "capture-iqmethh0"),
    "granite-natural": ("GraniteProbeMono.cs", ["483", "1000", *TEX_GR, "mode=natural", POOLS_GR,
                                                "world=@natural-input/world.wld", "scenario=@natural-input/A-native.json",
                                                "hits=-;300:7:-1,600:7:1,900:k:-1;120:12:1,450:k:1"], "capture-0xwqjwxz"),
    "granite-mixed":   ("GraniteProbeMono.cs", ["483", "80", *TEX_GR, "mode=mixed", POOLS_GR], "capture-6s24x0bx"),
    "granite-flight":  ("GraniteProbeMono.cs", ["483", "300", *TEX_GR, "mode=flight", POOLS_GR], "capture-s1mhfl0u"),
    "granite-loot":    ("GraniteProbeMono.cs", ["483", "6000", *TEX_GR, "mode=loot", POOLS_GR], "capture-m8idl6dd"),
    "granite-expert":  ("GraniteProbeMono.cs", ["483", "120", *TEX_GR, "mode=expert", POOLS_GR], "capture-z2_bf7sh"),
    "granite-focus":   ("GraniteProbeMono.cs", ["483", "100", *TEX_GR, "mode=focus"], "capture-gtegmpz8"),
}


def run(name, arch):
    assert arch in ("arm64", "x86_64")
    probe, args, legacy = CAPTURES[name]
    disk_gate("capture")
    cap = HERE / "captures" / f"{name}-{arch}-{time.strftime('%Y%m%d-%H%M%S')}"
    cap.mkdir(parents=True)
    before = snapshot()
    app = cap / "host/LeafProbe.app"
    hostman = host.clone_vanilla(app)
    macos, res = app / "Contents/MacOS", app / "Contents/Resources"
    srcs = [HERE / "mono" / probe, HERE / "mono" / "MonoCompat.cs"]
    ensure_local(srcs)
    shutil.copyfile(srcs[0], cap / "Probe.cs"); shutil.copyfile(srcs[1], cap / "MonoCompat.cs")
    refs = [res / n for n in ("mscorlib.dll", "System.dll", "System.Core.dll", "System.Runtime.Serialization.dll", "System.Xml.dll", "FNA.dll", "Terraria.exe")]
    host.csc(cap, [cap / "Probe.cs", cap / "MonoCompat.cs"], res / "LeafProbe.exe", refs)
    natural = [HERE / "natural-input/world.wld", HERE / "natural-input/A-native.json"]
    for n in natural:                    # the natural inputs live outside the write jail's run dir: copy them next to the probe
        if name == "granite-natural":
            shutil.copyfile(n, cap / n.name)
    args = [a.replace("@natural-input/", str(cap) + "/") for a in args]
    out = cap / "native.json"
    meta = {"leaf": rel(HERE), "capture": name, "arch": arch, "legacyCorpus": legacy, "vanillaTerrariaExeSha256": hostman["Terraria.exe"],
            "hostClone": hostman, "probeSourceSha256": sha(cap / "Probe.cs"), "monoCompatSha256": sha(cap / "MonoCompat.cs"),
            "probeExeSha256": sha(res / "LeafProbe.exe"), "harness": "capture_mono.py (leaf-local, kit.host plumbing)", "probeArgs": args[:]}
    cmd = ["/usr/bin/sandbox-exec", "-f", str(host._profile(cap, True)), "/usr/bin/arch", "-" + arch,
           str(macos / "LeafProbe.bin.osx"), str(out), meta["vanillaTerrariaExeSha256"], *args]
    env = host._env(cap, "mono-home"); env["DYLD_LIBRARY_PATH"] = "./osx/"
    t0 = time.time()
    p = subprocess.run(cmd, cwd=macos, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=7200)
    (cap / "native.log").write_bytes(p.stdout + p.stderr)
    after = snapshot()
    dump(cap / "input-integrity.json", {"before": before, "after": after, "unchanged": before == after})
    meta.update(command=cmd, exitCode=p.returncode, seconds=round(time.time() - t0, 1), integrityUnchanged=before == after,
                launcherLipo=subprocess.run(["/usr/bin/lipo", "-info", str(macos / "LeafProbe.bin.osx")], capture_output=True, text=True).stdout.strip())
    if p.returncode == 0 and out.exists():
        meta.update(corpusSha256=sha(out), corpusFile="native.json", corpusBytes=out.stat().st_size)
    shutil.rmtree(cap / "host")
    meta["hostRemoved"] = True
    dump(cap / "capture.json", meta)
    print(json.dumps({k: meta.get(k) for k in ("capture", "arch", "exitCode", "seconds", "corpusSha256", "corpusBytes", "integrityUnchanged")}), flush=True)
    if before != after:
        raise SystemExit("an installed binary or a real save changed during the run")
    if p.returncode:
        raise SystemExit(f"probe exited {p.returncode}; see {cap / 'native.log'}\n" + (p.stdout + p.stderr).decode(errors="replace")[-2500:])
    return cap


if __name__ == "__main__":
    if sys.argv[1] == "--list":
        print("\n".join(CAPTURES))
    else:
        run(sys.argv[1], sys.argv[2])
