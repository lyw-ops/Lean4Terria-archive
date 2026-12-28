"""Compile the formal Lean sources and link a replay entirely inside this directory.

Every Lean4Terria module in the import closure of the given roots is elaborated from the working
tree with LEAN_PATH pointing only at OUT/lib, compiled to C, to an object, and linked with the
replay driver. Nothing under .lake/build is read or written.
usage: build_replay.py OUT REPLAY.lean [Module=override.lean ...]
"""
from pathlib import Path
import hashlib, json, os, subprocess, sys

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build(out, replay, overrides=None, share=None):
    """Returns (ok, stage). `share` reuses the oleans/objects of an earlier build for modules that
    are neither overridden nor downstream of an override."""
    out = Path(out).resolve(); overrides = {m: Path(p).resolve() for m, p in dict(overrides or {}).items()}
    lib, ir = out / "lib", out / "ir"
    for p in (lib, ir):
        p.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy(); env["LEAN_PATH"] = str(lib); env.pop("LEAN_CC", None)
    replay = Path(replay).resolve()
    src = lambda m: Path(overrides[m]) if m in overrides else BASE / (m.replace(".", "/") + ".lean")
    imports = lambda p: [d for l in Path(p).read_text().splitlines() if l.startswith("import ") for d in l.split()[1:] if d.startswith("Lean4Terria.")]
    order, seen = [], set()

    def visit(m):
        if m in seen:
            return
        seen.add(m)
        for d in imports(src(m)):
            visit(d)
        order.append(m)
    for m in imports(replay):
        visit(m)
    dirty = set()
    receipt = dict(environment=dict(LEAN_PATH=str(lib), LEAN_CC="unset"), modules=[], commands=[])
    log = (out / "build.log").open("w")

    def run(cmd):
        receipt["commands"].append(list(map(str, cmd)))
        log.write("$ " + " ".join(map(str, cmd)) + "\n"); log.flush()
        return subprocess.run(list(map(str, cmd)), cwd=BASE, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=900).returncode
    for m in order:
        rel = m.replace(".", "/")
        olean, c, obj = lib / (rel + ".olean"), ir / (rel + ".c"), ir / (rel + ".o")
        for p in (olean, c):
            p.parent.mkdir(parents=True, exist_ok=True)
        if m in overrides or any(d in dirty for d in imports(src(m))):
            dirty.add(m)
        before = digest(src(m))
        if share and m not in dirty:
            for kind, dst in (("lib", olean), ("ir", obj)):
                source = Path(share) / kind / (rel + dst.suffix)
                if not dst.exists():
                    os.link(source, dst)
            for extra in (".ilean", ".olean.server", ".olean.private"):
                source = Path(share) / "lib" / (rel + extra)
                if source.exists() and not (lib / (rel + extra)).exists():
                    os.link(source, lib / (rel + extra))
        else:
            # an overriding source sits in a mirror tree so that it keeps its module name
            root = ["--root=" + str(Path(str(src(m))[:-len(rel + ".lean")]))] if m in overrides else []
            assert not root or str(src(m)).endswith(rel + ".lean"), src(m)
            if run(["lean", *root, "-o", olean, "-c", c, src(m)]):
                return False, f"{m}: elaboration failed"
            if run(["leanc", "-O2", "-c", c, "-o", obj]):
                return False, f"{m}: C compilation failed"
        assert digest(src(m)) == before, "source drift while compiling " + m
        receipt["modules"].append(dict(module=m, source=str(src(m)), sha256=before, rebuilt=not (share and m not in dirty)))
    stem = replay.stem
    if run(["lean", "-o", lib / (stem + ".olean"), "-c", ir / (stem + ".c"), replay]):
        return False, "replay elaboration failed"
    binary = out / stem.lower()
    # externs of the closure that the replays never call (file encryption, atomic file writes) are
    # satisfied by stubs.c next to this script, when it exists
    stubs = [ROOT / "stubs.c"] if (ROOT / "stubs.c").exists() else []
    if run(["leanc", "-O2", ir / (stem + ".c"), *stubs, *[ir / (m.replace(".", "/") + ".o") for m in order], "-o", binary]):
        return False, "link failed"
    receipt["replay"] = dict(source=str(replay), sha256=digest(replay), binary=str(binary), binarySha256=digest(binary))
    (out / "build-receipt.json").write_text(json.dumps(receipt, indent=1) + "\n")
    return True, str(binary)


if __name__ == "__main__":
    overrides = dict(a.split("=", 1) for a in sys.argv[3:])
    ok, what = build(sys.argv[1], sys.argv[2], overrides)
    print("built" if ok else "FAILED", what)
    sys.exit(0 if ok else 1)
