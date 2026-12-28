"""Private Lean -> olean/C -> object -> response file -> link build of OriginalTileLightMask + a driver.

The import closure is ONLY `Lean4Terria.OriginalTileLightMask` (it imports nothing but core). Every
source is first copied physically into OUT/src (the bound copy; paths rewritten into OUT), and
elaborated from that copy with LEAN_PATH = OUT/lib (no shared .lake/build, no lake). A receipt
binds source/olean/ilean/C/object hashes, the response file, the executable and toolchain files.

    python3 -I build.py OUT [DRIVER.lean] [--source FILE]   # --source: mutated module source
"""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MODULE = "Lean4Terria.OriginalTileLightMask"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(out, driver=None, source=None):
    out = Path(out).resolve()
    src_root, lib, ir = out / "src", out / "lib", out / "ir"
    for d in (src_root, lib, ir):
        d.mkdir(parents=True, exist_ok=False)
    prefix = Path(subprocess.check_output(["lean", "--print-prefix"], cwd=REPO, text=True).strip())
    lean, leanc = prefix / "bin/lean", prefix / "bin/leanc"
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", ""), "LEAN_PATH": str(lib), "LEAN_CC": "/usr/bin/clang"}
    original = Path(source) if source else REPO / "Lean4Terria/OriginalTileLightMask.lean"
    mod_copy = src_root / "Lean4Terria/OriginalTileLightMask.lean"
    mod_copy.parent.mkdir(parents=True)
    shutil.copyfile(original, mod_copy)
    units = [(MODULE, mod_copy, src_root)]
    if driver:
        drv_copy = src_root / Path(driver).name
        shutil.copyfile(HERE / driver, drv_copy)
        units.append((Path(driver).stem, drv_copy, src_root))
    receipt = {"lean": str(lean), "leanSha256": sha(lean), "leancSha256": sha(leanc),
               "leanVersion": subprocess.check_output([lean, "--version"], text=True).strip(),
               "toolchainLibSha256": {p.name: sha(p) for p in sorted((prefix / "lib/lean").glob("*.a"))},
               "originalSource": {"path": str(original), "sha256": sha(original)},
               "units": [], "commands": []}
    objects = []
    with (out / "build.log").open("w") as log:
        def call(cmd):
            cmd = list(map(str, cmd))
            receipt["commands"].append(cmd)
            log.write("$ " + " ".join(cmd) + "\n"); log.flush()
            if subprocess.run(cmd, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT).returncode:
                raise RuntimeError("private build failed; see " + str(out / "build.log"))
        for module, src, root in units:
            rel = module.replace(".", "/")
            olean, ilean, c, obj = lib / (rel + ".olean"), lib / (rel + ".ilean"), ir / (rel + ".c"), ir / (rel + ".o")
            olean.parent.mkdir(parents=True, exist_ok=True); c.parent.mkdir(parents=True, exist_ok=True)
            call([lean, "--root=" + str(root), "-o", olean, "-i", ilean, "-c", c, src])
            call([leanc, "-O3", "-c", c, "-o", obj, "-mmacosx-version-min=15.0"])
            objects.append(obj)
            receipt["units"].append({"module": module, "boundSource": str(src), "sourceSha256": sha(src),
                                     "oleanSha256": sha(olean), "ileanSha256": sha(ilean), "cSha256": sha(c), "objectSha256": sha(obj)})
        if driver:
            exe = out / Path(driver).stem
            rsp = out / "link.rsp"
            rsp.write_text("\n".join(["-o", str(exe), *map(str, objects), "-L", str(prefix / "lib"), "-mmacosx-version-min=15.0"]) + "\n")
            call([leanc, "@" + str(rsp)])
            receipt["responseFile"] = {"path": str(rsp), "sha256": sha(rsp), "text": rsp.read_text()}
            receipt["executable"] = {"path": str(exe), "sha256": sha(exe)}
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return out / Path(driver).stem if driver else None


if __name__ == "__main__":
    args = sys.argv[1:]
    src = None
    if "--source" in args:
        i = args.index("--source"); src = args[i + 1]; del args[i:i + 2]
    print(build(HERE / args[0], args[1] if len(args) > 1 else None, src))
