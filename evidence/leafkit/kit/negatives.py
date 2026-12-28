"""Negative controls: declared mutations of the formal source(s) -> private build -> every replay -> DETECTED /
SURVIVED / BUILD-FAILED / NOT-APPLIED. Intermediate src/ir/lib are deleted afterwards (executable, receipt,
link.rsp, logs and the mutant source stay; `rebuild` recreates a pruned mutant from its recorded sources)."""
import json, shutil, subprocess, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .common import REPO, sha, rel, dump, run_replay, replay_args, resolve
from .build import build, prune, BuildFailed

STATUSES = ("DETECTED", "SURVIVED", "BUILD-FAILED", "NOT-APPLIED")


def formal_modules(leaf, spec):
    """{module: path} of the leaf's formal sources (spec['formal'] = list of module names)."""
    out = {}
    for m in spec["formal"]:
        p = spec.get("sources", {}).get(m)
        out[m] = (leaf / p) if p else REPO / (m.replace(".", "/") + ".lean")
    return out


def make_mutant(leaf, spec, mut, d):
    formal = formal_modules(leaf, spec)
    module = mut.get("module") or spec["formal"][0]
    base = formal[module]
    dst = d / (module.replace(".", "/") + ".lean"); dst.parent.mkdir(parents=True, exist_ok=True)
    if "old" in mut:
        text = base.read_text(); n = text.count(mut["old"])
        if n != 1:
            return module, None, f"pattern occurs {n} times"
        dst.write_text(text.replace(mut["old"], mut["new"]))
    elif "patch" in mut:
        shutil.copyfile(base, dst)
        p = subprocess.run(["/usr/bin/patch", "-s", "-o", "-", str(base), str(leaf / mut["patch"])], capture_output=True, text=True)
        if p.returncode:
            return module, None, "patch does not apply: " + (p.stdout + p.stderr)[-200:]
        dst.write_text(p.stdout)
    elif "replace" in mut:
        shutil.copyfile(leaf / mut["replace"], dst)
    else:
        raise SystemExit(f"mutant {mut['name']}: give old/new, patch or replace")
    if sha(dst) == sha(base):
        return module, None, "mutation is a no-op"
    return module, dst, None


def one(leaf, spec, run_dir, mut, corpora_args, keep_exe=None):
    d = run_dir / mut["name"]; d.mkdir(parents=True)
    module, src, err = make_mutant(leaf, spec, mut, d / "mutant")
    rec = {"name": mut["name"], "module": module, "kind": mut.get("kind", ""), "why": mut.get("why", "")}
    if err:
        return {**rec, "status": "NOT-APPLIED", "first": err}
    rec["mutantSha256"] = sha(src)
    srcs = {m: leaf / p for m, p in spec.get("sources", {}).items()}
    try:
        receipt = build(d / "build", leaf / spec["driver"], srcs, {module: src}, tuple(spec.get("projectPrefixes", ["Lean4Terria"])),
                        link=spec.get("link", "shared"))
    except BuildFailed as e:
        prune(d / "build")
        tail = (d / "build" / "build.log").read_text()[-600:]
        return {**rec, "status": "BUILD-FAILED", "first": tail.strip().splitlines()[-1] if tail.strip() else str(e)}
    exe = d / "build/replay"
    rec.update(executableSha256=receipt["executableSha256"], receiptSha256=sha(d / "build/receipt.json"), runs=[])
    status = "SURVIVED"
    for name, args in corpora_args:
        r = run_replay(exe, args, timeout=spec.get("replayTimeout", 3600))
        (d / f"replay-{name}.log").write_text(r["stdout"] + r["stderr"])
        rec["runs"].append({"replay": name, "rc": r["rc"], "first": r["first"]})
        if r["rc"] != 0:
            status = "DETECTED"; rec["first"] = r["first"]
            break                                     # one rejecting corpus is enough
    if keep_exe is None:                              # shared-linked mutants are ~0.1 MB: keep them all
        keep_exe = "all" if receipt.get("link") == "shared" else "survived"
    prune(d / "build", keep_exe=keep_exe == "all" or status == "SURVIVED")
    rec["executableKept"] = (d / "build/replay").exists()
    return {**rec, "status": status}


def run(leaf, spec, run_name, only=(), jobs=2, keep_exe=None):
    from .common import require_frozen_setups
    require_frozen_setups(leaf, "negatives")           # setup JSONs that import live oleans would make the controls meaningless
    muts = json.loads((leaf / spec.get("negatives", "negatives.json")).read_text())["mutants"]
    if only:
        muts = [m for m in muts if m["name"] in only]
    names = [m["name"] for m in muts]
    if len(set(names)) != len(names):
        raise SystemExit("duplicate mutant names")
    run_dir = leaf / "negatives" / run_name; run_dir.mkdir(parents=True, exist_ok=False)
    corpora = [(e["name"], replay_args(leaf, spec, e)) for e in spec["replay"]]
    t0 = time.time()
    with ThreadPoolExecutor(jobs) as ex:
        results = list(ex.map(lambda m: one(leaf, spec, run_dir, m, corpora, keep_exe), muts))
    for r in results:
        print(f"{r['name']:40s} {r['status']:13s} {r.get('first', '')[:110]}", flush=True)
    counts = {s: sum(r["status"] == s for r in results) for s in STATUSES}
    formal = formal_modules(leaf, spec)
    out = {"schema": "leafkit/1", "run": run_name, "seconds": round(time.time() - t0),
           "formal": {m: sha(p) for m, p in formal.items()},
           "corpora": {n: {"args": [rel(a) if Path(a).exists() else a for a in args],
                           "sha256": {rel(a): sha(a) for a in args if Path(a).is_file()}} for n, args in corpora},
           "counts": {"total": len(results), **counts}, "results": results}
    dump(run_dir / "results.json", out)
    print(json.dumps(out["counts"]))
    return out


def rebuild(leaf, spec, run_name, name, out=None, link=None):
    """Recreate a pruned mutant executable from its mutant source (kept, or re-derived from negatives.json old/new or
    patch) + the current closure, linked the way the run recorded it; compare to the recorded hash."""
    run_dir = leaf / "negatives" / run_name
    res = json.loads((run_dir / "results.json").read_text())
    rec = next(r for r in res["results"] if r["name"] == name)
    out = Path(out or tempfile.mkdtemp(prefix=f"rebuild-{name}-"))
    src = run_dir / name / "mutant" / (rec["module"].replace(".", "/") + ".lean")
    if not src.is_file():                             # gc'd or never kept: re-apply the declared mutation
        muts = json.loads((leaf / spec.get("negatives", "negatives.json")).read_text())["mutants"]
        _, src, err = make_mutant(leaf, spec, next(m for m in muts if m["name"] == name), out / "mutant")
        if err:
            raise SystemExit(f"rebuild {name}: {err}")
    if rec.get("mutantSha256") and sha(src) != rec["mutantSha256"]:
        raise SystemExit(f"rebuild {name}: mutant source {sha(src)[:12]} != recorded {rec['mutantSha256'][:12]} (formal moved?)")
    old = run_dir / name / "build/receipt.json"
    if link is None:
        link = json.loads(old.read_text()).get("link", "static") if old.is_file() else spec.get("link", "shared")
    srcs = {m: leaf / p for m, p in spec.get("sources", {}).items()}
    receipt = build(out / "build", leaf / spec["driver"], srcs, {rec["module"]: src},
                    tuple(spec.get("projectPrefixes", ["Lean4Terria"])), link=link)
    return out / "build" / "replay", receipt["executableSha256"] == rec.get("executableSha256")
