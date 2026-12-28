#!/usr/bin/env python3
"""Vanilla essScale / GlobalTimeWrappedHourly from Cecil slices of the original CIL, run in the game's own Mono.

1. A fresh private run directory clocks/run-*/ (nothing is written elsewhere; the Steam install and the grid round's
   probe are only read). A regular copy of the grid probe host (Probe.app: Mono kickstart, Probe.exe, ReLogic, FNA,
   the runtime assemblies) is made there file by file, links resolved to regular copies.
2. SlicePatch.cs is compiled with tModLoader's bundled .NET 8 csc and run under sandbox-exec (writes only into the run
   directory, the real Terraria save folders unreadable): it adds ProbeEssScaleStep (DoDraw IL_139d..IL_13f8) and
   ProbeGlobalTime(ref GameTime) (DoUpdate IL_0066..IL_008c) to a copy of the host's TerrariaServer.exe.
3. The Mono host runs: the first values of Main.essScale / essDir / GlobalTimeWrappedHourly / GlobalTimerPaused; 600
   ProbeEssScaleStep calls with Main.gamePaused set per step; ProbeGlobalTime with GameTimes whose TotalGameTime is
   TimeSpan.Parse of chosen tick counts (the game's own mscorlib TimeSpan), and once with GlobalTimerPaused = true.
Outputs: run-*/clocks.json, ../cases/clocks-draw.txt, ../cases/clocks-time.txt."""
import sys, os, json, shutil, stat, hashlib, subprocess, tempfile
from pathlib import Path

HERE = Path(os.path.abspath(__file__)).parent
CP = HERE.parent
GRID_PROBE = (CP.parent / "probe").resolve()
LAKE = CP.parent.parent.parent
STEAM = Path.home() / "Library/Application Support/Steam/steamapps/common"
RESOURCES = STEAM / "Terraria/Terraria.app/Contents/Resources"
DOTNET = STEAM / "tModLoader/dotnet"
TOOLCHAIN = LAKE / "original-forest-sky"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def regular(p):
    p = Path(p)
    if p.is_symlink() or not stat.S_ISREG(p.stat().st_mode): raise RuntimeError("expected a regular file: %s" % p)
    return p

def fresh_copy(src, dest):
    """copy the bytes of src (links followed for reading) into a new regular file dest inside the run directory"""
    dest = Path(dest)
    assert str(dest.resolve()).startswith(str(HERE.resolve())), dest
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o755)
    with os.fdopen(fd, "wb") as out, open(Path(src).resolve(), "rb") as inp: shutil.copyfileobj(inp, out)

STEPS = 600
PAUSED = set(range(120, 170)) | {400, 401}
# tick counts of GameTime.TotalGameTime: fixed-step (166667 ticks per update), around the 3600 s wrap, and wall-clock
FIXED = [k * 166667 for k in (0, 1, 2, 3, 59, 60, 61, 600, 3600, 36000, 215990, 215999, 216000, 216001, 216002,
                              431999, 432000, 1000000, 5184000)]
WALL = [1, 9999999, 10000000, 12345678901, 35999999999, 36000000000, 36000000001, 36000000123, 71999999999,
        864001234567, 123456789012345,
        # TotalGameTime values where Mono's ticks * 1e-07 and .NET's ticks / 1e7 give different floats (none occurs
        # in 3,000,000 fixed-step updates; these are wall-clock totals of 50 … 115 days)
        99180455142231, 89748000028431, 57996156200881, 99578723669281, 82944000528520, 61812009629471,
        44532127795825, 68796962464180]
# seeded essScale states (not on vanilla's own trajectory): 0.71f with essDir -1 steps to exactly 0.7f, where the IL's
# double comparison (conv.r8, ldc.r8 0.7) turns and a float comparison would not
SEEDS = [(1060487823, -1), (1065353216, 1), (1060320051, -1)]

def ticks_str(t):
    days, rem = divmod(t, 864000000000)
    h, rem = divmod(rem, 36000000000); m, rem = divmod(rem, 600000000); s, f = divmod(rem, 10000000)
    return "%d.%02d:%02d:%02d.%07d" % (days, h, m, s, f)

def main():
    originals = [RESOURCES / n for n in ("Terraria.exe", "TerrariaServer.exe", "FNA.dll")]
    before = {str(p): sha(p) for p in originals}
    run = Path(tempfile.mkdtemp(prefix="run-", dir=HERE))
    # 1. private host copy (regular files only)
    app = GRID_PROBE / "host/Probe.app/Contents"
    for sub in ("MacOS", "Resources"):
        (run / "host/Probe.app/Contents" / sub).mkdir(parents=True)
        for f in sorted((app / sub).iterdir()):
            if f.name == "TerrariaServer.exe": continue
            if f.is_dir(): shutil.copytree(f, run / "host/Probe.app/Contents" / sub / f.name, symlinks=False); continue
            fresh_copy(f, run / "host/Probe.app/Contents" / sub / f.name)
    fresh_copy(regular(app / "Resources/TerrariaServer.exe"), run / "TerrariaServer.input.exe")
    for f in sorted((run / "host/Probe.app/Contents/Resources").glob("*.dll")):   # what Cecil resolves on write
        if f.name != "Mono.Cecil.dll": fresh_copy(f, run / f.name)
    # 2. Cecil slices, compiled and run in a sandbox that can write only the run directory
    fresh_copy(regular(TOOLCHAIN / "compiler/Mono.Cecil.dll"), run / "Mono.Cecil.dll")
    fresh_copy(regular(TOOLCHAIN / "runtime/Probe.runtimeconfig.json"), run / "SlicePatch.runtimeconfig.json")
    home = run / "home"; home.mkdir()
    profile = run / "sandbox.sb"
    blocked = [str(Path.home() / "Library/Application Support/Terraria"), str(Path.home() / "Documents/My Games/Terraria")]
    profile.write_text("(version 1)\n(allow default)\n(deny file-write*)\n(allow file-write* (subpath %s) (literal \"/dev/null\"))\n%s\n"
                       % (json.dumps(str(run)), "\n".join("(deny file-read* (subpath %s))" % json.dumps(b) for b in blocked)))
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(home), "DOTNET_CLI_HOME": str(home),
           "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_EnableDiagnostics": "0"}
    def dotnet(*args):
        subprocess.run(["/usr/bin/sandbox-exec", "-f", str(profile), str(regular(DOTNET / "dotnet")), *map(str, args)],
                       cwd=run, env=env, timeout=300, check=True, stdin=subprocess.DEVNULL)
    refs = ["-r:%s" % regular(p) for p in sorted((DOTNET / "shared/Microsoft.NETCore.App/8.0.0").glob("*.dll"))]
    dotnet(regular(TOOLCHAIN / "toolchain/tasks/netcore/bincore/csc.dll"), "-nologo", "-noconfig", "-nostdlib",
           "-target:exe", "-out:%s" % (run / "SlicePatch.dll"), "-r:%s" % (run / "Mono.Cecil.dll"), *refs, HERE / "SlicePatch.cs")
    dotnet(run / "SlicePatch.dll", run / "TerrariaServer.input.exe", run / "TerrariaServer.exe")
    os.rename(run / "TerrariaServer.exe", run / "host/Probe.app/Contents/Resources/TerrariaServer.exe")
    # 3. the Mono host
    sys.path.insert(0, str(GRID_PROBE)); os.chdir(GRID_PROBE)
    import plrlib, craftlib
    from minelib import OSX
    from cllib import newobj, stash, unstash, callstatic_aq
    from craftlib import sf2reg
    from meleelib import regval
    s = craftlib.CStream()
    def read(p):
        sf2reg(s, "Terraria.Main", "essScale"); regval(s, p + "essScale", "f32")
        sf2reg(s, "Terraria.Main", "essDir"); regval(s, p + "essDir", "i32")
    read("first.")
    sf2reg(s, "Terraria.Main", "GlobalTimeWrappedHourly"); regval(s, "first.global", "f32")
    sf2reg(s, "Terraria.Main", "GlobalTimerPaused"); regval(s, "first.timerPaused", "bool")
    for k in range(STEPS):
        s.setf("Main", "gamePaused", "bool", k in PAUSED)
        callstatic_aq(s, "e", "Terraria.Main, TerrariaServer", "ProbeEssScaleStep", [])
        read("e%d." % k)
    for i, (bits, d) in enumerate(SEEDS):
        s.setf("Main", "gamePaused", "bool", False)
        s.setf("Main", "essScale", "f32", __import__("struct").unpack("<f", __import__("struct").pack("<I", bits))[0])
        craftlib.sets(s, "Terraria.Main", "essDir", "i32", d)
        callstatic_aq(s, "e", "Terraria.Main, TerrariaServer", "ProbeEssScaleStep", [])
        read("seed%d." % i)
    times = FIXED + WALL
    callstatic_aq(s, "z", "System.TimeSpan, mscorlib", "Parse", [("str", ticks_str(0))], ret="reg"); stash(s, 21)
    for i, t in enumerate(times):
        callstatic_aq(s, "p", "System.TimeSpan, mscorlib", "Parse", [("str", ticks_str(t))], ret="reg"); stash(s, 20)
        newobj(s, "Microsoft.Xna.Framework.GameTime, FNA", [("slot", 20), ("slot", 21)]); stash(s, 22)
        callstatic_aq(s, "g", "Terraria.Main, TerrariaServer", "ProbeGlobalTime", [("slot", 22)])
        sf2reg(s, "Terraria.Main", "GlobalTimeWrappedHourly"); regval(s, "g%d" % i, "f32")
    craftlib.sets(s, "Terraria.Main", "GlobalTimerPaused", "bool", True)
    callstatic_aq(s, "p", "System.TimeSpan, mscorlib", "Parse", [("str", ticks_str(77777777))], ret="reg"); stash(s, 20)
    newobj(s, "Microsoft.Xna.Framework.GameTime, FNA", [("slot", 20), ("slot", 21)]); stash(s, 22)
    callstatic_aq(s, "g", "Terraria.Main, TerrariaServer", "ProbeGlobalTime", [("slot", 22)])
    sf2reg(s, "Terraria.Main", "GlobalTimeWrappedHourly"); regval(s, "paused.global", "f32")
    work = run / "work"; work.mkdir()
    data, log, ok = plrlib.run_host(str(run / "host"), OSX, str(work), "clk", s.end(), check=False)
    if not ok: raise SystemExit("host failed:\n" + log[-3000:])
    r = dict((t, v["ret"] if isinstance(v, dict) and "ret" in v else v) for t, v in s.decode(data))
    after = {str(p): sha(p) for p in originals}
    (run / "input-integrity.json").write_text(json.dumps({"before": before, "after": after}, indent=2) + "\n")
    if after != before: raise RuntimeError("an original hash changed")
    (run / "clocks.json").write_text(json.dumps(dict(r=r, paused=sorted(PAUSED), times=times, patchedSha=sha(
        run / "host/Probe.app/Contents/Resources/TerrariaServer.exe")), indent=1))
    L = ["first %d %d %d %d" % (r["first.essScale"], r["first.essDir"], r["first.global"], int(r["first.timerPaused"]))]
    L += ["e %d %d %d %d" % (k, int(k in PAUSED), r["e%d.essScale" % k], r["e%d.essDir" % k]) for k in range(STEPS)]
    L += ["seed %d %d %d %d" % (b, d, r["seed%d.essScale" % i], r["seed%d.essDir" % i]) for i, (b, d) in enumerate(SEEDS)]
    (CP / "cases/clocks-draw.txt").write_text("\n".join(L) + "\n")
    T = ["t %d %d" % (t, r["g%d" % i]) for i, t in enumerate(times)] + ["timerPaused 77777777 %d" % r["paused.global"]]
    (CP / "cases/clocks-time.txt").write_text("\n".join(T) + "\n")
    print(run, STEPS, "draw steps,", len(times), "times")

if __name__ == "__main__":
    main()
