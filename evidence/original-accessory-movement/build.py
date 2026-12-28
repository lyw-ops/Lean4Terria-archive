"""Private Lean -> olean/C -> object -> response file -> link build of OriginalAccessoryMovement (+ driver).

Same recipe as the released ../../original-tile-light-mask/build.py and Root's
../../forest-desktop-integration/claude-api-controller/private_build.py (which compiles this closure but
cannot link: its response file lacks `-L <toolchain>/lib`, so `-lgmp` fails — see ../claude-b2/build.log).

Closure: the pinned formal sources in PINS (OriginalCandleBuffs, the released OriginalHealingPotions and its
imports), then the owned `OriginalPotionBuffs`, then the driver. Every source is
physically copied into OUT/src and elaborated from that copy with LEAN_PATH = OUT/lib (no Lake, no shared
build). A receipt binds source/olean/ilean/C/object hashes, the response file and the executable.

    python3 -I build.py OUT [DRIVER.lean] [--override MODULE=PATH ...]   # override: mutated owned source
"""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PREFIX = Path("~/.elan/toolchains/leanprover--lean4---v4.35.0")
PINS = {  # closure of the owned module in elaboration order; hashes of the formal sources read 2026-11-20
    "Lean4Terria.OriginalPlayerEquipment.Model": "f12712ba02baf4a5cdd4072536f5c3f9146892d0e13c2cf763722b734583dac9",
    "Lean4Terria.OriginalPlayerEquipment.Tables": "484225e70261d949427ad1f53f14beeb86bc3b6a34fe75f4fcd5ada67a723cc6",
    "Lean4Terria.OriginalPlayerEquipment": "87c5de856606f590e0e549a8027f3bf14f7d4478d10bac18fa6030340261662d",
    "Lean4Terria.OriginalWorld": "eddd402b8da01762672564fdcdecb9bfab6fa54548d7e80ea84b39eb20043b10",
    "Lean4Terria.OriginalCollision": "30fa72c643516d00547e005b6c2608654fa096bac710b17c8fd5a4007748c466",
    "Lean4Terria.OriginalPlayerCollision": "8a649d0a8d117e1f110676f2d9b9444efb6cd05889a5b17326369a91fd223834",
    "Lean4Terria.OriginalPlayerMovement": "75bb008cd650e2ef60f72e23ba7daae5c53f900a0f17f7875671e999a6614595",
    "Lean4Terria.OriginalPlayerFall": "ee94e086a8b35afc9f6bdf9164fed488628661ddebbb248d6ba64499fd93979d",
}
OWNED = ["Lean4Terria.OriginalAccessoryMovement"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


SF_DATALESS = 0x40000000
# Hash-bound mirror for pinned formal sources that the file provider has evicted (stat flag "dataless"; reading
# them blocks). build-r1 copied every pinned source after checking its pin and re-checked it after the build.
MIRROR = HERE / "mirror-unused"  # no dataless sources expected (iCloud eviction disabled by the user)


def dataless(path):
    return bool(os.stat(path).st_flags & SF_DATALESS)


def build(out, driver=None, overrides=None, base=None):
    overrides = overrides or {}
    out = Path(out).resolve()
    if not out.is_relative_to(HERE):
        raise RuntimeError("output outside the task directory")
    src_root, lib, ir = out / "src", out / "lib", out / "ir"
    for d in (src_root, lib, ir):
        d.mkdir(parents=True, exist_ok=False)
    lean, leanc = PREFIX / "bin/lean", PREFIX / "bin/leanc"
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", ""), "LEAN_PATH": str(lib), "LEAN_CC": "/usr/bin/clang"}
    receipt = {"scope": "private closure build; correctness only via native replay", "lean": str(lean),
               "leanSha256": sha(lean), "leancSha256": sha(leanc),
               "leanVersion": subprocess.check_output([lean, "--version"], text=True).strip(),
               "toolchainLibSha256": {p.name: sha(p) for p in sorted((PREFIX / "lib/lean").glob("*.a"))},
               "overrides": {}, "units": [], "commands": []}
    units = []
    for module in [*PINS, *OWNED]:
        rel = module.replace(".", "/") + ".lean"
        formal = REPO / rel
        original = Path(overrides.get(module, formal))
        if module in PINS and dataless(formal):
            original = MIRROR / rel
            if sha(original) != PINS[module]:
                raise RuntimeError("mirror of dataless pinned source does not match its pin: " + module)
            receipt.setdefault("mirroredDataless", {})[module] = {"from": str(original), "sha256": sha(original),
                                                                  "pinSha256": PINS[module], "copy": "cp -c -p"}
        elif module in PINS and (module in overrides or sha(formal) != PINS[module]):
            raise RuntimeError("pinned dependency changed or overridden: " + module)
        copy = src_root / rel
        copy.parent.mkdir(parents=True, exist_ok=True)
        if module in receipt.get("mirroredDataless", {}):
            subprocess.run(["/bin/cp", "-c", "-p", str(original), str(copy)], check=True)  # Root 2026-11-20: clone
            if sha(copy) != PINS[module]:
                raise RuntimeError("cloned mirror differs from its pin: " + module)
        else:
            shutil.copyfile(original, copy)
        if module in overrides:
            receipt["overrides"][module] = {"path": str(original), "sha256": sha(original), "formalSha256": sha(formal)}
        units.append((module, copy, str(original)))
    if driver:
        drv = (HERE / driver).resolve()
        copy = src_root / drv.name
        shutil.copyfile(drv, copy)
        units.append((drv.stem, copy, str(drv)))
    objects = []
    with (out / "build.log").open("w") as log:
        def call(cmd):
            cmd = list(map(str, cmd))
            receipt["commands"].append(cmd)
            log.write("$ " + " ".join(cmd) + "\n"); log.flush()
            if subprocess.run(cmd, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT).returncode:
                (out / "failed-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
                raise RuntimeError("private build failed; see " + str(out / "build.log"))
        baseUnits = {}
        if base:
            for u in json.loads((Path(base) / "receipt.json").read_text())["units"]:
                baseUnits[u["module"]] = u
            receipt["base"] = {"path": str(base), "receiptSha256": sha(Path(base) / "receipt.json")}
        for module, src, original in units:
            rel = module.replace(".", "/")
            olean, ilean, c, obj = lib / (rel + ".olean"), lib / (rel + ".ilean"), ir / (rel + ".c"), ir / (rel + ".o")
            olean.parent.mkdir(parents=True, exist_ok=True); c.parent.mkdir(parents=True, exist_ok=True)
            bu = baseUnits.get(module)
            if module in PINS and bu and bu["sourceSha256"] == PINS[module]:
                # pinned unit: reuse the base build's outputs (APFS clones, hashes re-checked)
                for dst, key, sub in ((olean, "oleanSha256", "lib/" + rel + ".olean"), (ilean, "ileanSha256", "lib/" + rel + ".ilean"),
                                      (c, "cSha256", "ir/" + rel + ".c"), (obj, "objectSha256", "ir/" + rel + ".o")):
                    subprocess.run(["/bin/cp", "-c", "-p", str(Path(base) / sub), str(dst)], check=True)
                    if sha(dst) != bu[key]:
                        raise RuntimeError("base output drifted: " + sub)
            else:
                call([lean, "--root=" + str(src_root), "-o", olean, "-i", ilean, "-c", c, src])
                call([leanc, "-O3", "-c", c, "-o", obj, "-mmacosx-version-min=15.0"])
            objects.append(obj)
            receipt["units"].append({"module": module, "original": original, "boundSource": str(src),
                                     "sourceSha256": sha(src), "oleanSha256": sha(olean), "ileanSha256": sha(ilean),
                                     "cSha256": sha(c), "objectSha256": sha(obj)})
        if driver:
            exe = out / Path(driver).stem
            rsp = out / "link.rsp"
            rsp.write_text("\n".join(["-o", str(exe), *map(str, objects), "-L", str(PREFIX / "lib"),
                                      "-mmacosx-version-min=15.0"]) + "\n")
            call([leanc, "@" + str(rsp)])
            receipt["responseFile"] = {"path": str(rsp), "sha256": sha(rsp), "text": rsp.read_text()}
            receipt["executable"] = {"path": str(exe), "sha256": sha(exe)}
    for module, src, original in units:
        if not dataless(original) and sha(src) != sha(original):
            raise RuntimeError("source drift during build: " + module)
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return out / Path(driver).stem if driver else out


if __name__ == "__main__":
    args = sys.argv[1:]
    ov = {}
    while "--override" in args:
        i = args.index("--override"); k, v = args[i + 1].split("=", 1); ov[k] = v; del args[i:i + 2]
    bs = None
    if "--base" in args:
        i = args.index("--base"); bs = HERE / args[i + 1]; del args[i:i + 2]
    print(build(HERE / args[0], args[1] if len(args) > 1 else None, ov, bs))
