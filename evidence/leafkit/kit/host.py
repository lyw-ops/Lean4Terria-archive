"""Vanilla clone + private Mono host: csc (tModLoader dotnet as compiler only), optional Cecil patch, sandboxed
capture on the SHIPPED macOS Mono (arm64 native or x86_64 under Rosetta), ndjson corpus out."""
import json, os, re, shutil, subprocess, time
from pathlib import Path
from .common import (disk_gate, gzip_file, KIT, REPO, INSTALL, RESOURCES, MACOS, DOTNET, NETCORE, SAVES, STEAM, VANILLA_EXE_SHA,
                     sha, clone, snapshot, dump, rel, ensure_local, ensure_tree_local)

TC = KIT / "toolchain"
TC_SOURCE = REPO / ".lake/original-forest-sky"          # read-only origin of csc/Cecil (cloned once by `setup`)
SKIP_RES = {"TerrariaServer.exe", "Terraria.icns", "steam_appid.txt"}


def setup():
    """Clone csc (Roslyn bincore), Mono.Cecil.dll and the .NET 8 runtimeconfig into leafkit/toolchain once."""
    if (TC / "manifest.json").exists():
        man = json.loads((TC / "manifest.json").read_text())
        bad = [k for k, v in man["files"].items() if sha(TC / k) != v]
        if bad:
            raise SystemExit(f"toolchain drift: {bad[:5]}")
        return man
    bincore = TC_SOURCE / "toolchain/tasks/netcore/bincore"
    files = {}
    for src in sorted(bincore.iterdir()):           # top level only: no satellite resource dirs, no VB compiler
        if src.is_file() and not src.name.startswith(("vbc", "Microsoft.CodeAnalysis.VisualBasic")):
            files["bincore/" + src.name] = clone(src, TC / "bincore" / src.name)
    files["Mono.Cecil.dll"] = clone(TC_SOURCE / "compiler/Mono.Cecil.dll", TC / "Mono.Cecil.dll")
    files["net8.runtimeconfig.json"] = clone(TC_SOURCE / "runtime/Probe.runtimeconfig.json", TC / "net8.runtimeconfig.json")
    man = {"origin": rel(TC_SOURCE), "dotnet": str(DOTNET / "dotnet"), "dotnetSha256": sha(DOTNET / "dotnet"), "files": files}
    dump(TC / "manifest.json", man)
    return man


def clone_vanilla(app):
    """Private host tree: <app>/Contents/{MacOS/<name>.bin.osx, MacOS/osx/*, Resources/*} as APFS clones of the
    Steam install, every file sha256-checked before/after. Returns the per-file manifest."""
    app = Path(app); name = app.stem
    if sha(RESOURCES / "Terraria.exe") != VANILLA_EXE_SHA:
        raise SystemExit("installed Terraria.exe is not 1.4.5.8 (d52c7e...); refusing")
    macos, res = app / "Contents/MacOS", app / "Contents/Resources"
    man = {"launcher": clone(MACOS / "Terraria.bin.osx", macos / f"{name}.bin.osx")}
    (macos / f"{name}.bin.osx").chmod(0o700)
    for p in sorted((MACOS / "osx").iterdir()):
        man["osx/" + p.name] = clone(p, macos / "osx" / p.name)
    for p in sorted(RESOURCES.iterdir()):
        if p.is_file() and not p.is_symlink() and p.name not in SKIP_RES:
            man[p.name] = clone(p, res / p.name)
    return man


def _profile(run, deny_steam):
    deny = [*SAVES, *([STEAM] if deny_steam else [])]
    rules = "\n".join(f"(deny file-read* (subpath {json.dumps(str(p))}))" for p in deny)
    text = ("(version 1)\n(allow default)\n(deny network*)\n(deny file-write*)\n"
            f"(allow file-write* (subpath {json.dumps(str(run))}) (literal \"/dev/null\") (subpath \"/private/var/folders\"))\n{rules}\n")
    p = run / ("mono.sb" if deny_steam else "dotnet.sb"); p.write_text(text); return p


def _env(run, sub):
    home = run / sub; home.mkdir(exist_ok=True)
    return {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(home), "LANG": "en_US.UTF-8", "LC_ALL": "en_US.UTF-8",
            "DOTNET_CLI_HOME": str(home), "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_EnableDiagnostics": "0",
            "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}


def dotnet(run, *args, log):
    p = subprocess.run(["/usr/bin/sandbox-exec", "-f", str(_profile(run, False)), str(DOTNET / "dotnet"), *map(str, args)],
                       cwd=run, env=_env(run, "dotnet-home"), stdin=subprocess.DEVNULL, capture_output=True, timeout=900)
    with open(log, "ab") as f:
        f.write(b"$ dotnet " + " ".join(map(str, args)).encode() + b"\n" + p.stdout + p.stderr)
    if p.returncode:
        raise SystemExit(f"dotnet {Path(str(args[0])).name} failed ({p.returncode}); see {log}\n{(p.stdout + p.stderr).decode(errors='replace')[-1500:]}")


def csc(run, source, out, refs, net8=False, log=None):
    sources = [Path(s).resolve() for s in (source if isinstance(source, (list, tuple)) else [source])]
    """Compile `source` to `out` (exe). net8=False: reference ONLY the given Mono assemblies (probe for Mono);
    net8=True: add the .NET 8 reference set (patcher / IL tool run under dotnet)."""
    setup()
    extra = [f"-r:{p}" for p in sorted(NETCORE.glob("*.dll"))] if net8 else []
    dotnet(run, TC / "bincore/csc.dll", "-nologo", "-noconfig", "-nostdlib", "-optimize+", "-unsafe", "-target:exe",
           f"-out:{out}", *[f"-r:{r}" for r in refs], *extra, *sources, log=log or run / "compile.log")
    if net8:
        shutil.copyfile(TC / "net8.runtimeconfig.json", Path(out).with_suffix(".runtimeconfig.json"))


def capture(leaf, spec, name, arch, keep_host=False, extra=()):
    """One capture run: leaf/captures/<name>-<arch>-<stamp>/{corpus.ndjson, capture.json, input-integrity.json, ...}."""
    assert arch in ("arm64", "x86_64")
    disk_gate("capture")                     # CRITICAL (< 5 GiB) refuses, LOW warns
    cap = next(c for c in spec["captures"] if c["name"] == name)
    run = leaf / "captures" / f"{name}-{arch}-{time.strftime('%Y%m%d-%H%M%S')}"
    run.mkdir(parents=True)
    before = snapshot()
    app = run / "host/LeafProbe.app"
    host = clone_vanilla(app)
    macos, res = app / "Contents/MacOS", app / "Contents/Resources"
    probe_src = leaf / spec.get("probe", "Probe.cs")
    ensure_local([probe_src])
    shutil.copyfile(probe_src, run / "Probe.cs")
    shutil.copyfile(KIT / "templates/ProbeHost.cs", run / "ProbeHost.cs")
    shutil.copyfile(KIT / "fixtures/Fixtures.cs", run / "Fixtures.cs")          # shared fixtures (partial class Probe)
    refs = [res / n for n in ("mscorlib.dll", "System.dll", "System.Core.dll", "System.Runtime.Serialization.dll",
                              "System.Xml.dll", "FNA.dll", "Terraria.exe") if (res / n).exists()]
    csc(run, [run / "ProbeHost.cs", run / "Fixtures.cs", run / "Probe.cs"], res / "LeafProbe.exe", refs)
    meta = {"leaf": rel(leaf), "capture": name, "arch": arch, "vanillaTerrariaExeSha256": host["Terraria.exe"],
            "hostClone": host, "probeSourceSha256": sha(run / "Probe.cs"), "probeHostSha256": sha(run / "ProbeHost.cs"), "fixturesSha256": sha(run / "Fixtures.cs"), "probeExeSha256": sha(res / "LeafProbe.exe")}
    if spec.get("patch"):
        shutil.copyfile(leaf / spec["patch"], run / "Patch.cs")
        shutil.copyfile(TC / "Mono.Cecil.dll", run / "Mono.Cecil.dll")
        csc(run, run / "Patch.cs", run / "Patch.dll", [TC / "Mono.Cecil.dll"], net8=True)
        vanilla = run / "vanilla-Terraria.exe"; os.rename(res / "Terraria.exe", vanilla)
        dotnet(run, run / "Patch.dll", vanilla, res / "Terraria.exe", res / "LeafProbe.exe", log=run / "patch.log")
        meta.update(patchSourceSha256=sha(run / "Patch.cs"), patchedTerrariaExeSha256=sha(res / "Terraria.exe"))
    cases = leaf / cap["cases"] if cap.get("cases") else None
    if cases:
        shutil.copyfile(cases, run / "cases.ndjson"); meta["casesSha256"] = sha(run / "cases.ndjson")
    out = run / "corpus.ndjson"
    cmd = ["/usr/bin/sandbox-exec", "-f", str(_profile(run, True)), "/usr/bin/arch", "-" + arch,
           str(macos / "LeafProbe.bin.osx"), str(out), str(run / "cases.ndjson") if cases else "-", *cap.get("args", []), *extra]
    env = _env(run, "mono-home"); env["DYLD_LIBRARY_PATH"] = "./osx/"
    t0 = time.time()
    p = subprocess.run(cmd, cwd=macos, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=cap.get("timeout", 3600))
    (run / "native.log").write_bytes(p.stdout + p.stderr)
    after = snapshot()
    dump(run / "input-integrity.json", {"before": before, "after": after, "unchanged": before == after})
    meta.update(command=cmd, exitCode=p.returncode, seconds=round(time.time() - t0, 1),
                launcherLipo=subprocess.run(["/usr/bin/lipo", "-info", str(macos / "LeafProbe.bin.osx")], capture_output=True, text=True).stdout.strip(),
                integrityUnchanged=before == after)
    if p.returncode == 0 and out.exists():
        meta["records"] = sum(1 for _ in out.open())
        if spec.get("compressCorpus", True):   # stored as corpus.ndjson.gz (gzip -n -9); drivers read it directly
            gz, plain, gzsha = gzip_file(out)
            meta.update(corpusSha256=plain, corpusFile=gz.name, corpusGzSha256=gzsha, corpusGzBytes=gz.stat().st_size)
        else:
            meta.update(corpusSha256=sha(out), corpusFile=out.name)
    if not keep_host:
        shutil.rmtree(run / "host")          # clones are reproducible from hostClone hashes; keep the run small
        meta["hostRemoved"] = True
    dump(run / "capture.json", meta)
    if before != after:
        raise SystemExit("an installed binary or a real save changed during the run")
    if p.returncode:
        raise SystemExit(f"probe exited {p.returncode}; see {run / 'native.log'}\n" + (p.stdout + p.stderr).decode(errors="replace")[-2000:])
    return run, meta


def il_filename(type_name, method):
    """Output file name for `il`: nested types (`Terraria.WorldGen/<>c`) and compiler-generated methods
    (`<AddPasses>b__285_1`) contain `/ < >` etc.; map every character outside [A-Za-z0-9_.+-] to '_' ('/' -> '+')."""
    safe = lambda s: re.sub(r"[^A-Za-z0-9_.+-]", "_", s.replace("/", "+"))
    return f"il-{safe(type_name)}.{safe(method)}.txt"


def il(type_name, method, out_dir=None):
    """IL listing of every overload of Type::Method from a private clone of the vanilla Terraria.exe (Cecil)."""
    work = KIT / "toolchain/il"; work.mkdir(parents=True, exist_ok=True)
    exe = work / "Terraria.exe"
    if not exe.exists():
        clone(RESOURCES / "Terraria.exe", exe)
    if sha(exe) != VANILLA_EXE_SHA:
        raise SystemExit("toolchain/il/Terraria.exe drifted")
    tool = work / "IlDump.dll"; src = KIT / "templates/IlDump.cs"
    stamp = work / "IlDump.src.sha256"
    if not tool.exists() or not stamp.exists() or stamp.read_text() != sha(src):
        shutil.copyfile(TC / "Mono.Cecil.dll", work / "Mono.Cecil.dll") if not (work / "Mono.Cecil.dll").exists() else None
        csc(work, src, tool, [TC / "Mono.Cecil.dll"], net8=True, log=work / "compile.log"); stamp.write_text(sha(src))
    out = Path(out_dir or ".").resolve() / il_filename(type_name, method)
    tmp = work / "out.txt"; tmp.unlink(missing_ok=True)
    dotnet(work, tool, exe, type_name, method, tmp, log=work / "run.log")
    shutil.move(tmp, out)
    return out
