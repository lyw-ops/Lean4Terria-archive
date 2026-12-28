"""leafkit/1 wrappers around the legacy TrajProbe captures (capture_traj.py).  For each legacy capture dir
`traj-<arch>-<id>` make `captures/traj-<arch>-<id>/` holding an APFS clone of corpus.txt, the legacy capture.json
extended with the keys leafkit's release expects (`capture`, `vanillaTerrariaExeSha256`, `legacyCaptureDir`,
`legacyCaptureSha256`), a copy of input-integrity.json and the probe source as Probe.cs.  The legacy dirs (host
clones, native.log, sandbox profile) stay untouched as the primary evidence.   python3 -I wrap_captures.py"""
import hashlib, json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PAIRS = [  # (capture name, arm64 dir, x86_64 dir) newest first
    ("traj-20261127", "traj-arm64-dyscbm8j", None),     # x86 filled in below from argv
    ("traj-20261126", "traj-arm64-pn0majn3", "traj-x86_64-zf_3gjw1"),
    ("traj-20261124", "traj-arm64-bi0woftv", "traj-x86_64-xi6qv38l"),
    ("traj-20261123", "traj-arm64-9q1wdh1n", "traj-x86_64-47rxab0r"),
    ("traj-20261121", "traj-arm64-a84mwq6_", "traj-x86_64-t44t1fdg"),
]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def wrap(name, legacy):
    src = HERE / legacy
    meta = json.loads((src / "capture.json").read_text())
    assert meta["exitCode"] == 0 and meta["corpusSha256"] == sha(src / "corpus.txt"), legacy
    integ = json.loads((src / "input-integrity.json").read_text())
    assert integ["before"] == integ["after"], legacy
    dst = HERE / "captures" / legacy
    dst.mkdir(parents=True, exist_ok=True)
    if not (dst / "corpus.txt").exists():
        subprocess.run(["/bin/cp", "-c", "-p", str(src / "corpus.txt"), str(dst / "corpus.txt")], check=True)
    assert sha(dst / "corpus.txt") == meta["corpusSha256"]
    (dst / "Probe.cs").write_bytes((src / "TrajProbe.cs").read_bytes())
    assert sha(dst / "Probe.cs") == meta["probeSourceSha256"]
    (dst / "input-integrity.json").write_bytes((src / "input-integrity.json").read_bytes())
    wrapped = {"leaf": ".lake/original-accessory-movement", "capture": name, "arch": meta["arch"],
               "vanillaTerrariaExeSha256": meta["copiedResourcesSha256"]["Terraria.exe"],
               "legacyCaptureDir": legacy, "legacyCaptureSha256": sha(src / "capture.json"),
               "legacyNativeLog": legacy + "/native.log", **meta}
    (dst / "capture.json").write_text(json.dumps(wrapped, indent=1) + "\n")
    return dst


if __name__ == "__main__":
    x86_new = sys.argv[1]
    spec = {"leaf": "OriginalAccessoryMovement.frame against the real Player.Update(0) trajectories (TrajProbe, shipped Mono)",
            "tier": "float", "formal": ["Lean4Terria.OriginalAccessoryMovement"], "sources": {}, "driver": "ReplayTraj.lean",
            "probe": "TrajProbe.cs", "patch": None, "captures": [], "replay": [], "negatives": "negatives.json"}
    for name, a, x in PAIRS:
        x = x or x86_new
        for legacy, arch in ((a, "arm64"), (x, "x86_64")):
            d = wrap(name, legacy)
            spec["replay"].append({"name": f"{name}-{arch}", "args": ["{leaf}/captures/" + legacy + "/corpus.txt", "3"]})
    (HERE / "leaf.part.json").write_text(json.dumps(spec, indent=1) + "\n")
    print(len(spec["replay"]), "replay entries")
