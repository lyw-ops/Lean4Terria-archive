"""Private Lean -> olean/C -> object -> response file -> link build of OriginalPlayerArmorDraw (+ driver).

Same recipe as the released ../../original-tile-light-mask/build.py and Root's
../../forest-desktop-integration/claude-api-controller/private_build.py (which compiles this closure but
cannot link: its response file lacks `-L <toolchain>/lib`, so `-lgmp` fails — see ../claude-b2/build.log).

Closure: pinned released `OriginalLightMap` (17aeaf5a…) and `OriginalTileLightMask` (862a2a84…), then the
owned `OriginalTileLightSources.Basic`, `.Arms`, `OriginalTileLightSources`, then the driver. Every source is
physically copied into OUT/src and elaborated from that copy with LEAN_PATH = OUT/lib (no Lake, no shared
build). A receipt binds source/olean/ilean/C/object hashes, the response file and the executable.

    python3 -I build.py OUT [DRIVER.lean] [--override MODULE=PATH ...]   # override: mutated owned source
"""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PREFIX = Path("~/.elan/toolchains/leanprover--lean4---v4.35.0")
PINS = {"Lean4Terria.OriginalPlayerEquipment.Model": "f12712ba02baf4a5cdd4072536f5c3f9146892d0e13c2cf763722b734583dac9"}
OWNED = ["Lean4Terria.OriginalPlayerArmorDraw.Tables", "Lean4Terria.OriginalPlayerArmorDraw.Basic", "Lean4Terria.OriginalPlayerArmorDraw"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(out, driver=None, overrides=None):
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
        if module not in overrides and os.stat(formal).st_flags & 0x40000000:
            # file provider evicted the formal source ("dataless": reads block). Use build-r6's physical copy, bound
            # to the released hash in source-sha256.json (Root confirmed via git that the formal file is unchanged).
            released = json.loads((HERE / "source-sha256.json").read_text())
            want = {**released["formal"], **released["pinnedDependencies"]}[rel]
            original = HERE / "build-r6" / "src" / rel
            if sha(original) != want:
                raise RuntimeError("mirror of dataless formal source does not match the released hash: " + rel)
            receipt.setdefault("mirroredDataless", {})[module] = {"from": str(original), "sha256": sha(original),
                                                                  "releasedSha256": want, "copy": "cp -c -p"}
        if module in PINS and (module in overrides or sha(original) != PINS[module]):
            raise RuntimeError("pinned dependency changed or overridden: " + module)
        copy = src_root / rel
        copy.parent.mkdir(parents=True, exist_ok=True)
        if module in receipt.get("mirroredDataless", {}):
            subprocess.run(["/bin/cp", "-c", "-p", str(original), str(copy)], check=True)  # Root 2026-11-20: clone
            if sha(copy) != receipt["mirroredDataless"][module]["releasedSha256"]:
                raise RuntimeError("cloned mirror differs from the released hash: " + module)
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
        for module, src, original in units:
            rel = module.replace(".", "/")
            olean, ilean, c, obj = lib / (rel + ".olean"), lib / (rel + ".ilean"), ir / (rel + ".c"), ir / (rel + ".o")
            olean.parent.mkdir(parents=True, exist_ok=True); c.parent.mkdir(parents=True, exist_ok=True)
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
        if sha(src) != sha(original):  # (original = the mirror for dataless formal sources)
            raise RuntimeError("source drift during build: " + module)
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return out / Path(driver).stem if driver else out


if __name__ == "__main__":
    args = sys.argv[1:]
    ov = {}
    while "--override" in args:
        i = args.index("--override"); k, v = args[i + 1].split("=", 1); ov[k] = v; del args[i:i + 2]
    print(build(HERE / args[0], args[1] if len(args) > 1 else None, ov))
