"""Private Lean -> olean/C -> object -> link build for OriginalWaterDust replays.

Nothing is read from or written to the shared `.lake/build`: LEAN_PATH is the build's own
`lib`, every Lean4Terria module of the import closure is elaborated from source here,
compiled with leanc, and linked through a response file. A receipt binds the hashes of
every source, olean, C file, object, the response file and the executable.

    python3 -I build.py OUT [DRIVER]          # DRIVER: a .lean file in this directory
    build(out, driver, replacements={module: path}, source_root=...)  # negative controls
"""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
IMPORT = re.compile(r"^import\s+(Lean4Terria\.[\w.]+)", re.M)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def closure(roots, source_of):
    order, seen = [], set()

    def visit(module):
        if module in seen:
            return
        seen.add(module)
        for dep in IMPORT.findall(source_of(module).read_text()):
            visit(dep)
        order.append(module)

    for root in roots:
        visit(root)
    return order


def build(out, driver=None, replacements=None, roots=("Lean4Terria.OriginalWaterDust",)):
    out = Path(out)
    replacements = {k: Path(v) for k, v in (replacements or {}).items()}
    lib, ir = out / "lib", out / "ir"
    lib.mkdir(parents=True, exist_ok=False)
    ir.mkdir(parents=True)
    prefix = Path(subprocess.check_output(["lean", "--print-prefix"], cwd=REPO, text=True).strip())
    lean, leanc = prefix / "bin/lean", prefix / "bin/leanc"
    env = dict(os.environ, LEAN_PATH=str(lib), LEAN_CC="/usr/bin/clang")

    def source_of(module):
        if module in replacements:
            return replacements[module]
        return REPO / (module.replace(".", "/") + ".lean")

    roots = list(roots)
    if driver:
        roots += IMPORT.findall((HERE / driver).read_text())
    modules = closure(roots, source_of)
    receipt = {"lean": str(lean), "leanVersion": subprocess.check_output([lean, "--version"], text=True).strip(),
               "modules": [], "replacements": {k: str(v) for k, v in replacements.items()}, "commands": []}
    objects = []
    with (out / "build.log").open("w") as log:
        def call(cmd):
            cmd = list(map(str, cmd))
            receipt["commands"].append(cmd)
            log.write("$ " + " ".join(cmd) + "\n")
            log.flush()
            if subprocess.run(cmd, cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT).returncode:
                raise RuntimeError("private build failed; see " + str(out / "build.log"))

        def compile_one(module, src, root):
            rel = module.replace(".", "/")
            olean, c, obj = lib / (rel + ".olean"), ir / (rel + ".c"), ir / (rel + ".o")
            olean.parent.mkdir(parents=True, exist_ok=True)
            c.parent.mkdir(parents=True, exist_ok=True)
            call([lean, "--root=" + str(root), "-o", olean, "-c", c, src])
            call([leanc, "-O3", "-c", c, "-o", obj, "-mmacosx-version-min=15.0"])
            objects.append(obj)
            receipt["modules"].append({"module": module, "source": str(src), "sourceSha256": sha(src),
                                       "oleanSha256": sha(olean), "cSha256": sha(c), "objectSha256": sha(obj)})

        for module in modules:
            src = source_of(module)
            # --root fixes the logical module name for mirrored (mutated) sources.
            root = src.parents[len(module.split(".")) - 1]
            compile_one(module, src, root)
        if driver:
            compile_one(Path(driver).stem, HERE / driver, HERE)
            exe = out / Path(driver).stem
            rsp = out / "link.rsp"
            rsp.write_text("\n".join(["-o", str(exe), *map(str, objects), "-L", str(prefix / "lib"),
                                      "-mmacosx-version-min=15.0"]) + "\n")
            call([leanc, "@" + str(rsp)])
            receipt["responseFile"] = {"path": str(rsp), "sha256": sha(rsp)}
            receipt["executable"] = {"path": str(exe), "sha256": sha(exe)}
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return out / Path(driver).stem if driver else None


if __name__ == "__main__":
    print(build(HERE / sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
