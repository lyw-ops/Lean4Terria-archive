"""Native observation and private original-desktop host setup."""
import json
from pathlib import Path
import subprocess

from capture_opening import CStream, LOAD_SEED, MARK_MAX, MARK_RANGE, RESOURCES, WHO, client_init, clock, make_host, player_reg, scan, sets
from safeio import ROOT, checked, exclusive, regular

FIELDS = ("whoAmI", "type", "netID", "aiStyle", "active", "width", "height", "target", "oldTarget",
          "direction", "directionY", "oldDirection", "oldDirectionY", "spriteDirection", "life", "lifeMax",
          "damage", "defDamage", "defense", "timeLeft", "collideX", "collideY", "noTileCollide", "noGravity",
          "wet", "justHit", "netUpdate", "stairFall", "soundDelay", "aiAction", "despawnEncouraged",
          "scale", "rotation", "stepSpeed", "gfxOffY", "npcSlots", "friendlyRegen")

VECTORS = ("position", "velocity", "oldPosition", "oldVelocity")

RECTS = ("targetRect", "frame")

PLAYER = dict(active="bool", dead="bool", ghost="bool", position="vec2", width="i32", height="i32",
              velocity="vec2", aggro="i32", itemAnimation="i32")

GROUPS = { -420000: "before", -420001: "after", -420010: "beforeAI", -420011: "afterAI",
           -420030: "beforeCollision", -420031: "afterCollision",
           -420032: "beforeSlopes", -420033: "afterSlopes" }

def object_at(flat, prefix, fields):
    return {name: flat[f'{prefix}.{name}'] for name in fields}

def add_instrumentation(run, host, direct=False):
    sky = ROOT.parent / "original-forest-sky"
    installed = Path.home() / "Library/Application Support/Steam/steamapps/common"
    dotnet = regular(installed / "tModLoader/dotnet/dotnet")
    runtime = installed / "tModLoader/dotnet/shared/Microsoft.NETCore.App/8.0.0"
    compiler = regular(sky / "toolchain/tasks/netcore/bincore/csc.dll")
    cecil = run / "Mono.Cecil.dll"
    exclusive(cecil, regular(sky / "compiler/Mono.Cecil.dll").read_bytes())
    runtimeconfig = regular(sky / "runtime/Probe.runtimeconfig.json").read_bytes()
    exclusive(run / "Patch.runtimeconfig.json", runtimeconfig)
    home = run / "compiler-home"
    home.mkdir()
    profile = run / "compiler.sb"
    location = json.dumps(str(run), ensure_ascii=False)
    exclusive(profile, (f'(version 1)\n(allow default)\n(deny file-write*)\n'
                        f'(allow file-write* (subpath {location}) (literal "/dev/null"))\n').encode())
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(home), "DOTNET_CLI_HOME": str(home),
           "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_EnableDiagnostics": "0"}

    def call(*args):
        subprocess.run(["/usr/bin/sandbox-exec", "-f", str(profile), str(dotnet), *map(str, args)],
                       cwd=run, env=env, check=True, timeout=120, stdin=subprocess.DEVNULL)

    resources=host / RESOURCES
    rename=run/"Rename.dll"
    exclusive(run/"Rename.runtimeconfig.json",runtimeconfig)
    call(compiler,"-nologo","-noconfig","-nostdlib","-target:exe",f"-out:{rename}",f"-r:{cecil}",*(f"-r:{p}" for p in sorted(checked(runtime).glob("*.dll"))),regular(run/"source/Rename.cs"))
    call(rename,resources/"TerrariaServer.exe",run/"renamed-desktop.exe")
    exclusive(run/"identity-renamed-source.exe",regular(run/"renamed-desktop.exe").read_bytes())
    regular(run/"renamed-desktop.exe").replace(resources/"TerrariaServer.exe")
    mono_refs=[resources/name for name in ("mscorlib.dll","System.dll","System.Core.dll","FNA.dll","ReLogic.dll","TerrariaServer.exe","Newtonsoft.Json.dll")]
    helper=resources/"ClientRecorder.dll"
    call(compiler,"-nologo","-noconfig","-nostdlib","-target:library",f"-out:{helper}",*(f"-r:{p}" for p in mono_refs),regular(run/"source/ClientRecorder.cs"),regular(run/"source/PrecedenceRecorder.cs"),regular(run/"source/InactiveDd2FilterBootstrap.cs"),regular(run/"source/CaptureCameraProjection.cs"))
    patch = run / "Patch.dll"
    call(compiler, "-nologo", "-noconfig", "-nostdlib", "-target:exe", f"-out:{patch}", f"-r:{cecil}",
         *(f"-r:{p}" for p in sorted(checked(runtime).glob("*.dll"))), regular(run/"source/Patch.cs"))
    target = host / RESOURCES / "TerrariaServer.exe"
    incoming = run / "instrumented-server.exe"
    call(regular(patch), regular(target), incoming, "direct" if direct else "continuous", helper, resources/"FNA.dll", resources/"recording-FNA.dll")
    regular(resources/"recording-FNA.dll").replace(resources/"FNA.dll")
    regular(incoming).replace(target)

def load_world(world):
    s = CStream()
    s.info()
    s.setf("Main", "dedServ", "bool", True)
    s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")
    for name, value in (("cycles", 7), ("curMaxLiquid", 25000)):
        sets(s, "Terraria.Liquid", name, "i32", value)
    s.seed(LOAD_SEED)
    s.set_world(str(world))
    s.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    s.setf("Main", "netMode", "i32", 0)
    client_init(s)
    s.new_player()
    s.register(WHO)
    s.setf("player", "active", "bool", True)
    s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    scan(s, "start")
    player_reg(s)
    s.callm2("initBiomes", "reg", "UpdateBiomes", [])
    return s

def parse_log(log):
    lines = log.splitlines()
    ticks = []
    update = None
    i = 0

    def nums(n):
        nonlocal i
        start = i
        i += n
        return list(map(int, lines[start:i]))

    def state():
        item = dict(zip(FIELDS, nums(len(FIELDS))))
        for k in VECTORS + ("ai", "localAI"):
            item[k] = [n & 0xffffffff for n in nums(2 if k in VECTORS else 4)]
        for field in RECTS:
            item[field] = nums(4)
        for field in ("scale", "rotation", "stepSpeed", "gfxOffY", "npcSlots"):
            item[field] &= 0xffffffff
        item["frameCounter"] = nums(1)[0] & 0xffffffff
        item["immune255"] = nums(1)[0]
        index, *table = nums(57)
        return item, {"index": index, "table": table}

    while i < len(lines):
        line = lines[i]
        i += 1
        if line == "-420100":
            assert update is None
            ticks.append([])
        elif line in tuple(map(str, GROUPS)):
            name = GROUPS[int(line)]
            if name == "before":
                assert update is None
                update = {"blocks": [], "rolls": []}
            assert update is not None, (name, len(ticks))
            update[name], update[name + "Rng"] = state()
            if name == "after":
                ticks[-1].append(update)
                update = None
        elif update is not None and line == "-420020":
            update["blocks"].extend(nums(1))
        elif update is not None and line == str(MARK_MAX):
            bound, value = nums(2)
            update["rolls"].append([0, bound, value])
        elif update is not None and line == str(MARK_RANGE):
            update["rolls"].append(nums(3))
    assert update is None
    return ticks
