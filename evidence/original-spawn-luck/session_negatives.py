"""Session-level compiled negatives: the mutants the unit corpus cannot reach, run through the
private full-session mirror (variant B tree copied, then the formal module mutated in the copy,
the whole closure rebuilt privately and linked with Main's frozen native inputs, then every
capture of Main's last strict sweep replayed). Build failures are recorded, never counted.

    python3 -I session_negatives.py RUN NAME...
"""
from pathlib import Path
import hashlib, json, shutil, subprocess, sys, time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402
import hurt_mirror  # noqa: E402
import negatives  # noqa: E402

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    run_name, names = sys.argv[1], sys.argv[2:]
    root = HERE / "controls" / ("session-" + run_name)
    root.mkdir(parents=True, exist_ok=False)
    runs = (HERE / "main-last-strict-runs.txt").read_text().split()
    base = HERE / "hurt-mirror/B"
    for name in names:
        (_, module, description, old, new) = next(m for m in negatives.MUTANTS if m[0] == name)
        tree = root / name / "tree"
        shutil.copytree(base / "Lean4Terria", tree / "Lean4Terria")
        target = tree / (module.replace(".", "/") + ".lean")
        text = target.read_text()
        record = {"name": name, "module": module, "description": description, "run": "session-" + run_name,
                  "driver": "hurt-mirror/Replay.lean (variant B tree)", "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
                  "occurrences": text.count(old)}
        if text.count(old) != 1:
            record["status"] = "invalid-pattern"
        else:
            target.write_text(text.replace(old, new))
            record["mutatedSha256"] = sha(target)
            try:
                exe = builder.build(root / name / "build", str(hurt_mirror.MIRROR / "Replay.lean"), roots=(),
                                    source_root=tree, link_extra=hurt_mirror.link_extra(), jobs=6)
                record["executableSha256"] = sha(exe)
                failed = []
                for r in runs:
                    r = Path(r).resolve()
                    native = json.loads((r / "native.json").read_text())
                    native["declaredClientEvents"] = str(r / "client-events.ndjson")
                    native["declaredTextures"] = json.loads((r / "textures.json").read_text())
                    native["declaredNormalizedLights"] = True
                    trace = root / name / (r.name + "-declared.json")
                    trace.write_text(json.dumps(native) + "\n")
                    # declared traces are kept with their hashes (the first session run deleted them;
                    # see REPORT: those were regenerated post hoc and are labelled so)
                    record.setdefault("declaredTraces", {})[trace.name] = sha(trace)
                    p = subprocess.run([str(exe), str(r / "world.wld"), str(trace)], cwd=builder.REPO,
                                       capture_output=True, text=True)
                    if p.returncode != 0:
                        failed.append({"scenario": native["scenario"], "tail": (p.stdout + p.stderr)[-300:]})
                record.update(status="detected" if failed else "SURVIVED", rejectedBy=failed, captures=len(runs))
            except Exception as e:
                record.update(status="build-failed", error=str(e))
        with (HERE / "negative-attempts.ndjson").open("a") as f:
            f.write(json.dumps(record) + "\n")
        (root / name / "result.json").write_text(json.dumps(record, indent=2) + "\n")
        print(record["status"], name, [x["scenario"] for x in record.get("rejectedBy", [])], flush=True)


if __name__ == "__main__":
    main()
