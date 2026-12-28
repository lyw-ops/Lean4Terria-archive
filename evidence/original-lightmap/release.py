"""Release package: fresh private build of the formal source + replay driver, replay of the final
native corpora with the linked executable, and the hash bindings (source-sha256.json, RELEASE.json).

    python3 -I release.py BUILD_DIR CORPUS_DIR [CORPUS_DIR ...] --negatives controls/<run>/results.json
"""
from pathlib import Path
import hashlib, json, subprocess, sys, time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402
from safeio import snapshot  # noqa: E402


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    args = sys.argv[1:]
    i = args.index("--negatives")
    negatives = HERE / args[i + 1]
    del args[i:i + 2]
    out, corpora = HERE / args[0], [HERE / a for a in args[1:]]
    exe = builder.build(out, "ReplayLightMap.lean")
    receipt = json.loads((out / "receipt.json").read_text())
    replays = []
    for c in corpora:
        p = subprocess.run([str(exe), str(c / "corpus.bin")], cwd=HERE, capture_output=True, text=True, timeout=1800)
        (out / f"replay-{c.name}.log").write_text(p.stdout + p.stderr)
        replays.append({"capture": c.name, "corpusSha256": sha(c / "corpus.bin"), "capture.json": json.loads((c / "capture.json").read_text()),
                        "inputIntegrity": json.loads((c / "input-integrity.json").read_text()),
                        "exitCode": p.returncode, "total": [l for l in p.stdout.splitlines() if l.startswith("TOTAL")]})
    neg = json.loads(negatives.read_text())
    formal = builder.REPO / "Lean4Terria/OriginalLightMap.lean"
    sources = {
        "Lean4Terria/OriginalLightMap.lean": sha(formal),
        **{f".lake/original-lightmap/{n}": sha(HERE / n) for n in (
            "ReplayLightMap.lean", "LightProbe.cs", "Dump.cs", "DumpSel.cs", "Consts.cs", "Parity.cs", "build.py", "negatives.py",
            "release.py", "capture.py", "dump.py", "dumpsel.py", "consts.py", "parity.py", "safeio.py", "mono_float_sensitivity.py",
            "INTERFACE.md", "REPORT.md")},
    }
    (HERE / "source-sha256.json").write_text(json.dumps(sources, indent=2) + "\n")
    bound = receipt["units"][0]
    release = {
        "module": "Lean4Terria.OriginalLightMap", "status": "RELEASED leaf (not integrated; formal lightAt unchanged)",
        "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "formalSource": {"path": "Lean4Terria/OriginalLightMap.lean", "sha256": sha(formal),
                         "boundCopy": bound["boundSource"], "boundCopySha256": bound["sourceSha256"],
                         "olean": bound["oleanSha256"], "ilean": bound["ileanSha256"], "c": bound["cSha256"], "object": bound["objectSha256"]},
        "driver": receipt["units"][1],
        "responseFile": receipt["responseFile"], "executable": receipt["executable"],
        "toolchain": {"leanVersion": receipt["leanVersion"], "lean": receipt["leanSha256"], "leanc": receipt["leancSha256"],
                      "libs": receipt["toolchainLibSha256"]},
        "buildReceipt": {"path": str(out / "receipt.json"), "sha256": sha(out / "receipt.json")},
        "replays": replays,
        "negatives": {"results": str(negatives), "sha256": sha(negatives), "summary": neg["summary"], "corpusSha256": neg["corpusSha256"]},
        "integrityAtRelease": snapshot(),
        "sourceSha256File": sha(HERE / "source-sha256.json"),
    }
    (HERE / "RELEASE.json").write_text(json.dumps(release, indent=2) + "\n")
    ok = all(r["exitCode"] == 0 for r in replays)
    print("replays", [(r["capture"], r["total"]) for r in replays], "negatives", neg["summary"], "OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
