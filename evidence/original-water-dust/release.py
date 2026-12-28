"""Freeze the accepted state: fresh private builds of both replays, positive runs, hashes.

    python3 -I release.py CAPTURE_DIR NEGATIVE_RUN

Writes build-release-capture/, build-release-rain/, positive-capture.log,
positive-rain-corpora.log, source-sha256.json and RELEASE.json. Never overwrites an
existing release directory or log.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402

REPO = builder.REPO
RAIN = REPO / ".lake/original-rain-atmosphere"
RAIN_CORPORA = [RAIN / f"capture-{c}/native.json" for c in ("ll9kw5ee", "i7pg6o8u", "rc20dzov")]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path):
    return str(Path(path).resolve().relative_to(REPO))


def run(exe, args, log):
    if log.exists():
        raise RuntimeError(f"refusing to overwrite {log}")
    p = subprocess.run([str(exe), *map(str, args)], cwd=HERE, capture_output=True, text=True, timeout=3600)
    log.write_text(p.stdout + p.stderr)
    if p.returncode:
        raise RuntimeError(f"positive replay failed, see {log}")
    return [l for l in p.stdout.splitlines() if l.startswith(("TOTAL", "rain corpora"))][-1]


def main():
    capture = (HERE / sys.argv[1]).resolve()
    negative_run = sys.argv[2]
    corpus = capture / "native.json"
    exe_capture = builder.build(HERE / "build-release-capture", "ReplayCapture.lean")
    exe_rain = builder.build(HERE / "build-release-rain", "ReplayRainCorpora.lean")
    total_capture = run(exe_capture, [corpus], HERE / "positive-capture.log")
    total_rain = run(exe_rain, RAIN_CORPORA, HERE / "positive-rain-corpora.log")
    coverage = {l.split()[1]: int(l.split()[2]) for l in (HERE / "positive-capture.log").read_text().splitlines()
                if l.startswith("coverage ")}
    negatives = json.loads((HERE / "controls" / negative_run / "results.json").read_text())
    first = json.loads((HERE / "controls/first/results.json").read_text())

    tracked = [REPO / "Lean4Terria/OriginalWaterDust.lean"]
    tracked += [HERE / n for n in ("WaterDustProbe.cs", "WaterDustPatch.cs", "capture.py", "safeio.py", "build.py",
                                   "negatives.py", "release.py", "ReplayCapture.lean", "ReplayRainCorpora.lean",
                                   "tools/il_reach.py", "INTERFACE.md", "REPORT.md")]
    tracked += sorted(HERE.glob("*.log")) + [HERE / "negative-attempts.ndjson"]
    tracked += sorted(capture.glob("il/*")) + [corpus, capture / "input-integrity.json"]
    tracked += sorted((HERE / "controls").glob("*/results.json"))
    tracked += [HERE / "build-release-capture/receipt.json", HERE / "build-release-rain/receipt.json",
                HERE / "build-release-capture/link.rsp", HERE / "build-release-rain/link.rsp"]
    tracked += RAIN_CORPORA
    manifest = {rel(p): sha(p) for p in tracked}
    (HERE / "source-sha256.json").write_text(json.dumps(manifest, indent=2) + "\n")

    receipts = {name: json.loads((HERE / name / "receipt.json").read_text())
                for name in ("build-release-capture", "build-release-rain")}
    release = {
        "status": "RELEASE",
        "scope": ("Dust.NewDust birth, Rain.Update splash post-block, Dust.UpdateDust lifecycle, GetAlpha/GetColor and "
                  "Main.DrawDust contribution of the eleven dustWater() types 33, 98..105, 123, 288, on the shared "
                  "6000-slot table with the Main.dust[6000] sentinel. Not whole-game, not GPU, not Root integration."),
        "sourceOriginalDesktopSha256": json.loads(corpus.read_text())["desktopSha256"],
        "formalSource": {"Lean4Terria/OriginalWaterDust.lean": sha(REPO / "Lean4Terria/OriginalWaterDust.lean")},
        "privateBuilds": {name: {"receipt": f"{name}/receipt.json", "receiptSha256": sha(HERE / name / "receipt.json"),
                                 "executableSha256": r["executable"]["sha256"],
                                 "responseFileSha256": r["responseFile"]["sha256"],
                                 "closure": {m["module"]: {k: m[k] for k in ("sourceSha256", "oleanSha256", "cSha256", "objectSha256")}
                                             for m in r["modules"]}}
                          for name, r in receipts.items()},
        "positive": {"corpus": rel(corpus), "corpusSha256": sha(corpus), "result": total_capture,
                     "rainCorpora": {rel(p): sha(p) for p in RAIN_CORPORA}, "rainResult": total_rain,
                     "coverage": coverage},
        "negatives": {"final": {"run": negative_run, "summary": negatives["summary"], "corpusSha256": negatives["corpusSha256"]},
                      "first": {"run": "first", "summary": first["summary"], "corpusSha256": first["corpusSha256"]},
                      "allAttempts": "negative-attempts.ndjson"},
        "artifacts": {n: sha(HERE / n) for n in ("INTERFACE.md", "REPORT.md", "source-sha256.json")},
    }
    (HERE / "RELEASE.json").write_text(json.dumps(release, indent=2) + "\n")
    print(total_capture)
    print(total_rain)
    print(negatives["summary"])


if __name__ == "__main__":
    main()
