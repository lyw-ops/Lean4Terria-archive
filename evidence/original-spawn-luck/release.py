"""Freeze the accepted state: fresh private unit-replay build, positive run, hashes, RELEASE.json.

    python3 -I release.py UNIT_CAPTURE_DIR
Never overwrites an existing build or log.
"""
from pathlib import Path
import glob, hashlib, json, subprocess, sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402

REPO = builder.REPO
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
rel = lambda p: str(Path(p).resolve().relative_to(REPO))


def main():
    capture = (HERE / sys.argv[1]).resolve()
    corpus = capture / "native.json"
    exe = builder.build(HERE / "build-release-units", "ReplayUnits.lean")
    log = HERE / "positive-units.log"
    assert not log.exists()
    p = subprocess.run([str(exe), str(corpus)], cwd=HERE, capture_output=True, text=True)
    log.write_text(p.stdout + p.stderr)
    assert p.returncode == 0, "positive unit replay failed"
    total_units = [l for l in p.stdout.splitlines() if l.startswith("TOTAL")][0]

    dump = sorted(HERE.glob("dump-*/il"), key=lambda d: d.stat().st_mtime)[-1]
    identity = {d.name: sha(d) for d in sorted(dump.iterdir())
                if d.name.startswith(("Spawner.", "Luck.", "Player.", "NPC.SpawnNPC", "Utils.NextFloat")) and d.suffix == ".il"}
    sweeps = {}
    for v in ("A", "B"):
        latest = sorted((HERE / "hurt-mirror").glob(f"replay-{v}-*/results.json"), key=lambda q: q.stat().st_mtime)[-1]
        res = json.loads(latest.read_text())
        sweeps[v] = {"results": rel(latest), "executableSha256": res["executableSha256"],
                     "receipt": rel(HERE / f"hurt-mirror/build-{v}/receipt.json"),
                     "receiptSha256": sha(HERE / f"hurt-mirror/build-{v}/receipt.json"),
                     "linkResponseSha256": sha(HERE / f"hurt-mirror/build-{v}/link.rsp"),
                     "mirrorManifest": json.loads((HERE / f"hurt-mirror/{v}/mirror-manifest.json").read_text()),
                     "passed": sum(r["exitCode"] == 0 for r in res["results"]), "captures": len(res["results"]),
                     "failed": [r["scenario"] for r in res["results"] if r["exitCode"] != 0]}
    unit_neg = {run: json.loads((HERE / f"controls/{run}/results.json").read_text())["summary"] for run in ("first", "final")}
    session_neg = [json.loads(Path(f).read_text()) for f in sorted(glob.glob(str(HERE / "controls/session-*/*/result.json")))]

    tracked = [REPO / "Lean4Terria/OriginalForestSpawn.lean", REPO / "Lean4Terria/OriginalLuck.lean",
               HERE / "before/OriginalForestSpawn.lean"]
    tracked += [HERE / n for n in ("LuckProbe.cs", "Dump.cs", "dump.py", "capture.py", "safeio.py", "build.py",
                                   "negatives.py", "session_negatives.py", "hurt_mirror.py", "release.py",
                                   "ReplayUnits.lean", "hurt-mirror/Replay.lean", "tools/required_edges.py",
                                   "INTERFACE.md", "REPORT.md", "main-last-strict-runs.txt", "negative-attempts.ndjson")]
    tracked += sorted(HERE.glob("*.log")) + [corpus, capture / "input-integrity.json"]
    tracked += sorted(dump.iterdir()) + sorted((HERE / "controls").glob("*/results.json"))
    tracked += sorted((HERE / "controls").glob("session-*/*/result.json"))
    tracked += [HERE / "build-release-units/receipt.json", HERE / "build-release-units/link.rsp"]
    tracked += [HERE / f"hurt-mirror/build-{v}/{n}" for v in ("A", "B") for n in ("receipt.json", "link.rsp")]
    tracked += [Path(r) / "native.json" for r in (HERE / "main-last-strict-runs.txt").read_text().split()]
    manifest = {rel(q): sha(q) for q in tracked if Path(q).is_file()}
    (HERE / "source-sha256.json").write_text(json.dumps(manifest, indent=2) + "\n")

    receipt = json.loads((HERE / "build-release-units/receipt.json").read_text())
    release = {
        "status": "RELEASE",
        "scope": ("OriginalForestSpawn: marble/granite flags split and read only where SpawnAnNPC reads them; exact "
                  "Terraria.GameContent.Luck consumers on the transcribed spawn path; OriginalLuck: Player.luck producer "
                  "(UpdateEquips bonus, RecalculateLuck, ladybug, coin). Not whole game, not Root runtime acceptance."),
        "sourceOriginalDesktopSha256": json.loads(corpus.read_text())["desktopSha256"],
        "changedSources": {"Lean4Terria/OriginalForestSpawn.lean": {"before": sha(HERE / "before/OriginalForestSpawn.lean"),
                                                                     "after": sha(REPO / "Lean4Terria/OriginalForestSpawn.lean")},
                           "Lean4Terria/OriginalLuck.lean": {"before": None, "after": sha(REPO / "Lean4Terria/OriginalLuck.lean")}},
        "originalMethodIdentity": {"dump": rel(dump), "exeSha256": (dump.parent / "exe-sha256.txt").read_text().strip(),
                                   "methods": identity},
        "privateBuild": {"receipt": rel(HERE / "build-release-units/receipt.json"),
                         "receiptSha256": sha(HERE / "build-release-units/receipt.json"),
                         "executableSha256": receipt["executable"]["sha256"],
                         "responseFileSha256": receipt["responseFile"]["sha256"],
                         "closure": {m["module"]: {k: m[k] for k in ("sourceSha256", "oleanSha256", "cSha256", "objectSha256")}
                                     for m in receipt["modules"]}},
        "positive": {"unitCorpus": rel(corpus), "unitCorpusSha256": sha(corpus), "unitResult": total_units,
                     "sessionMirror": sweeps},
        "negatives": {"unitFirst": unit_neg["first"], "unitFinal": unit_neg["final"],
                      "session": [{k: r.get(k) for k in ("name", "status", "captures")} | {"rejectedBy": [x["scenario"] for x in r.get("rejectedBy", [])]}
                                  for r in session_neg],
                      "allAttempts": "negative-attempts.ndjson"},
        "artifacts": {n: sha(HERE / n) for n in ("INTERFACE.md", "REPORT.md", "source-sha256.json")},
    }
    (HERE / "RELEASE.json").write_text(json.dumps(release, indent=2) + "\n")
    print(total_units)
    print({v: (s["passed"], s["captures"]) for v, s in sweeps.items()})
    print(unit_neg, [(r["name"], r["status"]) for r in session_neg])


if __name__ == "__main__":
    main()
