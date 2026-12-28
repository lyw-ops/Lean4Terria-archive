"""Private (no Lake, no shared build) closure build for main-B glue modules + optional driver.
Recipe of ../original-tile-light-sources/claude/build.py: each source physically copied into OUT/src,
elaborated from the copy with LEAN_PATH = OUT/lib, C -> object, optional link with -L toolchain/lib.
Released leaf pins are checked against their RELEASE hashes; a receipt binds every hash.

    python3 -I build.py CLOSURE OUT [DRIVER.lean]       CLOSURE = lighting | ...
"""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PREFIX = Path("~/.elan/toolchains/leanprover--lean4---v4.35.0")
PINS = {  # released leaves (Root ACCEPT / RELEASE) -> formal source sha256
    "Lean4Terria.OriginalLightMap": "17aeaf5a68892616e5e197ecdb34de5294ed4a3634bf31d1551c81c949a123a0",
    "Lean4Terria.OriginalTileLightMask": "862a2a8482c3585961784783e3c6926ae5c00e635f76cd2296d65ea8a3a484a1",
    "Lean4Terria.OriginalLightingEngine": "123e73416a78da6362aa728a9388fb22e8f3184cef827b0a331b2fe37734a118",
    "Lean4Terria.OriginalTileLightSources.Basic": "0b578fc303737eb79bd1d2b8892a7afcaceb2fdfeea2442de10448ba2532b702",
    "Lean4Terria.OriginalTileLightSources.Arms": "584c6dd99935aeae716f8eae40d44edfdca48b71f93b86c1374975fd8a9e3235",
    "Lean4Terria.OriginalTileLightSources": "70456dc8efe7aa57f5a1aa5b24f1304f5248cbac507ccde9308fd18b14cfdfaa",
    "Lean4Terria.OriginalMiningTools": "9d63d03b6226395a32616829f9f5caaedb9554b905268c8669b36ae34628a45c",
    "Lean4Terria.OriginalMiningTools.Tables": "c9fdd8c233d6bb1025ac667edbce5ed06ac13410841c41d5cf3bf9eaf8c85eaf",
    "Lean4Terria.OriginalHealingPotions": "165e5dbd101cd469815786a24bc213b58daa76e7f5c4974a7981a51bb7a91b28",
    "Lean4Terria.OriginalPlayerArrows": "81105bb4658c866c915c8914d8783f6c69b4d9e91e3db93c7e3a97140c0e8fa9",
    "Lean4Terria.OriginalBowUse": "a8cad82587a05e36785ff43e3dc8c32abfc38d0d4a9ecc87c07ecf8e00b09cf2",
    "Lean4Terria.OriginalWeaponStats": "e4b06cfec0f6688de205c0896cccfa014fe2d9226b11b9d6e15e513ce9d55308",
    "Lean4Terria.OriginalWeaponStats.Model": "fc8340cc950ea45f568b0385aa836c91dc60bd6ed5229d7531f719d5213f76d5",
    "Lean4Terria.OriginalWeaponStats.Tables": "cfe579c1bbc8ecf1d983e55b4eddd9cea7f0a69f5d54868dd408b52aefb0d989",
    "Lean4Terria.OriginalEyeOfCthulhu": "662a5c755a13da4765c41259d7dbb2cc8950a7e7c03fa8048179515ea2107d06",
    "Lean4Terria.OriginalAccessoryMovement": "e761969b425e2a07192be5c9e6f5c73a06229405d7f54e0a5d4627ad42e35489",
    "Lean4Terria.OriginalPotionBuffs": "fe544dcc5553517e5c59aa0e6804b264ff0bab0e78b3eed5dea7468dec52030d",
    "Lean4Terria.OriginalPlayerArmorDraw": "1c557f8b6ffd183eaf97bc75c6039d54c505e639257190b28298078429afa9b3",
    "Lean4Terria.OriginalPlayerArmorDraw.Basic": "99866acd28a667995d87ace9c4b73026d4c1ab4520022b6a97859e52f9892ebc",
    "Lean4Terria.OriginalPlayerArmorDraw.Tables": "e9afc4e9b36b77d5946c882df753ea17cd873ea343991c9fb59d2cff11ec31a9",
}
CLOSURES = {
    "lighting": ["Lean4Terria.UnifiedRandom", "Lean4Terria.OriginalWorld", "Lean4Terria.OriginalLightMap",
                 "Lean4Terria.OriginalTileLightMask", "Lean4Terria.OriginalLightingEngine",
                 "Lean4Terria.OriginalTileLightSources.Basic", "Lean4Terria.OriginalTileLightSources.Arms",
                 "Lean4Terria.OriginalTileLightSources", "Lean4Terria.OriginalLightingRuntime.Tables",
                 "Lean4Terria.OriginalLightingRuntime"],
}


def closure_of(roots):
    """Topologically ordered repo-module import closure of `roots` (Init/Lean/Std excluded)."""
    import re
    order, seen = [], set()
    def visit(m):
        if m in seen: return
        seen.add(m)
        path = REPO / (m.replace(".", "/") + ".lean")
        for imp in re.findall(r"^import\s+(\S+)", path.read_text(), re.M):
            if imp.startswith("Lean4Terria"):
                visit(imp)
        order.append(m)
    for r in roots: visit(r)
    return order


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build(closure, out, driver=None, overrides=None):
    overrides = overrides or {}
    out = Path(out).resolve()
    assert out.is_relative_to(HERE), "output outside .lake/main-b"
    src_root, lib, ir = out / "src", out / "lib", out / "ir"
    for d in (src_root, lib, ir):
        d.mkdir(parents=True, exist_ok=False)
    lean, leanc = PREFIX / "bin/lean", PREFIX / "bin/leanc"
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", ""), "LEAN_PATH": str(lib), "LEAN_CC": "/usr/bin/clang"}
    receipt = {"scope": "main-B private closure build", "closure": closure, "leanSha256": sha(lean),
               "leanVersion": subprocess.check_output([lean, "--version"], text=True).strip(), "units": [], "commands": []}
    units = []
    modules = CLOSURES[closure] if closure in CLOSURES else closure_of(closure.split(","))
    receipt["modules"] = modules
    for module in modules:
        rel = module.replace(".", "/") + ".lean"
        formal = REPO / rel
        if module in PINS and sha(formal) != PINS[module]:
            raise RuntimeError("pinned released leaf changed: " + module)
        copy = src_root / rel
        copy.parent.mkdir(parents=True, exist_ok=True)
        if module in overrides:
            assert module not in PINS, "released leaves are never overridden"
            receipt.setdefault("overrides", {})[module] = {"path": overrides[module], "sha256": sha(overrides[module]),
                                                           "formalSha256": sha(formal)}
            formal = Path(overrides[module])
        shutil.copyfile(formal, copy)
        units.append((module, copy, formal))
    if driver:
        drv = Path(driver).resolve()
        copy = src_root / drv.name
        shutil.copyfile(drv, copy)
        units.append((drv.stem, copy, drv))
    objects = []
    with (out / "build.log").open("w") as log:
        def call(cmd):
            cmd = list(map(str, cmd))
            receipt["commands"].append(cmd)
            log.write("$ " + " ".join(cmd) + "\n"); log.flush()
            if subprocess.run(cmd, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT).returncode:
                (out / "failed-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
                raise RuntimeError("private build failed; see " + str(out / "build.log"))
        for module, src, original in units:
            rel = module.replace(".", "/")
            olean, ilean, c, obj = lib / (rel + ".olean"), lib / (rel + ".ilean"), ir / (rel + ".c"), ir / (rel + ".o")
            olean.parent.mkdir(parents=True, exist_ok=True); c.parent.mkdir(parents=True, exist_ok=True)
            call([lean, "--root=" + str(src_root), "-o", olean, "-i", ilean, "-c", c, src])
            call([leanc, "-O3", "-c", c, "-o", obj, "-mmacosx-version-min=15.0"])
            objects.append(obj)
            receipt["units"].append({"module": module, "original": str(original), "pinned": module in PINS,
                                     "sourceSha256": sha(src), "oleanSha256": sha(olean), "cSha256": sha(c),
                                     "objectSha256": sha(obj)})
        if driver:
            exe = out / Path(driver).stem
            rsp = out / "link.rsp"
            rsp.write_text("\n".join(["-o", str(exe), *map(str, objects), "-L", str(PREFIX / "lib"),
                                      "-mmacosx-version-min=15.0"]) + "\n")
            call([leanc, "@" + str(rsp)])
            receipt["responseFile"] = {"sha256": sha(rsp)}
            receipt["executable"] = {"path": str(exe), "sha256": sha(exe)}
    for module, src, original in units:
        if sha(src) != sha(original):
            raise RuntimeError("source drift during build: " + module)
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    ov = {}
    while "--override" in args:
        i = args.index("--override"); k, v = args[i + 1].split("=", 1); ov[k] = v; del args[i:i + 2]
    print(build(args[0], args[1], args[2] if len(args) > 2 else None, ov))
