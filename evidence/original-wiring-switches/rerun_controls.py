"""Rebuild and re-run recorded negative controls without touching controls/results.json (release evidence).

Why a separate base: some build products of the released closure in build/ have been evicted to cloud placeholders
(`dataless`; this repository folder is synced and the placeholders can no longer be downloaded). The modules whose
products are not local are rebuilt from their unchanged sources (each source hash is checked against
build/build-receipt.json first) into build-rerun/, together with everything downstream; every other product is
hard-linked from build/. Each mutant is then rebuilt from its kept mirror source (hash checked against results.json and
against "release source with the single anchor replaced"), linked with the unchanged replay and run on the same inputs.
usage: rerun_controls.py NAME ...   -> controls-r4/rerun-<NAME>/, controls-r4/rerun.json (appended)"""
import hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
sys.path.insert(0, str(ROOT))
from build_replay import build
import controls as C

SF_DATALESS = 0x40000000
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
dataless = lambda p: bool(os.lstat(p).st_flags & SF_DATALESS)


def rerun_base():
    out = ROOT / "build-rerun"
    if (out / "wiringreplay").exists():
        return out
    receipt = json.loads((ROOT / "build/build-receipt.json").read_text())
    overrides, mirror = {}, ROOT / "build-rerun-mirror"
    for m in receipt["modules"]:
        assert not dataless(m["source"]) and sha(m["source"]) == m["sha256"], f"source changed or not local: {m['module']}"
        rel = m["module"].replace(".", "/")
        products = [ROOT / "build/lib" / (rel + ".olean"), ROOT / "build/ir" / (rel + ".o")]
        if any(not p.exists() or dataless(p) for p in products):
            dst = mirror / (rel + ".lean"); dst.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["cp", "-c", "-p", m["source"], str(dst)], check=True)  # APFS clone, same bytes
            assert sha(dst) == m["sha256"]
            overrides[m["module"]] = dst
    ok, what = build(out, ROOT / "replay/WiringReplay.lean", overrides, share=ROOT / "build")
    assert ok, what
    (out / "rebuilt-from-source.json").write_text(json.dumps(sorted(overrides), indent=1) + "\n")
    return out


def main(names):
    results = json.loads((ROOT / "controls-r4/results.json").read_text())
    anchors = {n: (o, w) for n, o, w in C.MUTANTS}
    release_src = (BASE / "Lean4Terria/OriginalWiringSwitches.lean").read_text()
    base = rerun_base()
    log_path = ROOT / "controls-r4/rerun.json"
    log = json.loads(log_path.read_text()) if log_path.exists() else []
    # the unmutated base must still pass, so the rebuilt closure is equivalent for this replay
    base_runs = [subprocess.run([str(base / "wiringreplay"), str(i)], cwd=BASE, capture_output=True, text=True, timeout=600) for i in C.INPUTS]
    base_ok = all(r.returncode == 0 for r in base_runs)
    for name in names:
        rec = results[name]; old, new = anchors[name]
        mutated = ROOT / "controls-r4" / name / "mirror/Lean4Terria/OriginalWiringSwitches.lean"
        checks = dict(mirrorMatchesResults=sha(mutated) == rec["mutantSha256"],
                      mirrorIsReleaseWithAnchorReplaced=mutated.read_text() == release_src.replace(old, new))
        ok, what = build(ROOT / "controls-r4" / f"rerun-{name}", ROOT / "replay/WiringReplay.lean", {"Lean4Terria.OriginalWiringSwitches": mutated}, share=base)
        runs = []
        if ok:
            for inp in C.INPUTS:
                r = subprocess.run([what, str(inp)], cwd=BASE, capture_output=True, text=True, timeout=300)
                (ROOT / "controls-r4" / f"rerun-{name}" / f"replay-{inp.stem}.log").write_text(r.stdout + r.stderr)
                runs.append(dict(input=inp.name, exit=r.returncode, total=next((l for l in r.stdout.splitlines() if l.startswith("total")), "")))
        recorded = [dict(input=x["input"], exit=x["exit"], total=x["total"]) for x in rec.get("runs", [])]
        entry = dict(name=name, time=time.strftime("%Y-%m-%d %H:%M"), built=ok, checks=checks, runs=runs, recorded=recorded,
                     sameAsRecorded=ok and runs == recorded, baseReplayStillPasses=base_ok,
                     outcome=("DETECTED" if any(r["exit"] != 0 for r in runs) else "SURVIVED") if ok else "BUILD-FAILED")
        log.append(entry)
        print(name, entry["outcome"], "same as recorded:", entry["sameAsRecorded"], checks, flush=True)
    log_path.write_text(json.dumps(log, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
