"""Write ../source-sha256.json and ../RELEASE.json from actual files (refuses if any replay or negative is missing).
    python3 -I release.py"""
import hashlib, json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
TASK = HERE.parent
REPO = TASK.parents[1]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

formal = ["Lean4Terria/OriginalTileLightSources.lean", "Lean4Terria/OriginalTileLightSources/Basic.lean",
          "Lean4Terria/OriginalTileLightSources/Arms.lean"]
pins = {"Lean4Terria/OriginalLightMap.lean": "17aeaf5a68892616e5e197ecdb34de5294ed4a3634bf31d1551c81c949a123a0",
        "Lean4Terria/OriginalTileLightMask.lean": "862a2a8482c3585961784783e3c6926ae5c00e635f76cd2296d65ea8a3a484a1"}
for p, h in pins.items():
    assert sha(REPO / p) == h, p
build = HERE / "build-r4"
receipt = json.loads((build / "receipt.json").read_text())
bound = {u["module"]: u for u in receipt["units"]}
for f in formal:
    mod = f[:-5].replace("/", ".")
    assert bound[mod]["sourceSha256"] == sha(REPO / f), ("formal source changed after build-r4", f)

corpora = ["mono-arm64-uzixoocd", "mono-arm64-qfscu513", "mono-arm64-l7a9h3vw", "mono-x86_64-6nxq3gru", "mono-x86_64-gdj21j6b"]
replays = {}
for c in corpora:
    cap = json.loads((HERE / c / "capture.json").read_text())
    integ = json.loads((HERE / c / "input-integrity.json").read_text())
    assert cap["exitCode"] == 0 and integ["before"] == integ["after"], c
    rp = HERE / f"replay-r4-{c}.txt"
    text = rp.read_text()
    total = [l for l in text.splitlines() if l.startswith("TOTAL")][0]
    m = re.match(r"TOTAL (\d+) calls, (\d+) failures; (\d+) passes", total)
    rows = {l.split(":")[0]: l.split(":")[1].strip() for l in text.splitlines() if re.match(r"^[A-Z] \S+: pass", l)}
    replays[c] = {"arch": cap["arch"], "seed": cap["seed"], "parts": cap["parts"], "corpusSha256": cap["corpusSha256"],
                  "probeSourceSha256": cap["probeSourceSha256"], "probeExeSha256": cap["probeExeSha256"],
                  "launcherSha256": cap["launcherSha256"], "terrariaExeSha256": cap["copiedResourcesSha256"]["Terraria.exe"],
                  "installedAndSavesUnchanged": True, "replaySha256": sha(rp), "calls": int(m[1]), "failures": int(m[2]),
                  "nanPayloadOnly": int(m[3]), "perFamily": rows}
    assert int(m[2]) == 0, c

negs = [json.loads(l) for l in (HERE / "negatives.ndjson").read_text().splitlines()]
latest = {}
for n in negs:
    latest[n["name"]] = n
status = {}
for n in latest.values():
    status.setdefault(n["status"], []).append(n["name"])

src = {f: sha(REPO / f) for f in formal}
evidence = {p: sha(HERE / p) for p in ["SourcesProbe.cs", "capture_sources.py", "safeio.py", "ReplaySources.lean", "build.py",
                                      "negatives.py", "gen_arms.py", "dispatch_map.py", "dispatch.json", "DumpBits.cs", "dump.py",
                                      "negatives.ndjson", "INTERFACE.draft.md"]}
(TASK / "source-sha256.json").write_text(json.dumps({"formal": src, "pinnedDependencies": pins, "evidence": evidence}, indent=2) + "\n")
release = {
    "package": "OriginalTileLightSources", "status": "RELEASED (independent leaf, not integrated)",
    "nativeExecutable": "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0",
    "runtime": "shipped macOS Mono 6.13.0 (main/bac5187f), arm64 and x86_64 (Rosetta), physical private copies",
    "formalSources": src, "pinnedDependencies": pins,
    "build": {"dir": str(build), "receiptSha256": sha(build / "receipt.json"),
              "executableSha256": receipt["executable"]["sha256"], "responseFileSha256": receipt["responseFile"]["sha256"],
              "rootCompileOnlyReceipt": str(TASK / "claude-b3/receipt.json"), "rootCompileOnlyReceiptSha256": sha(TASK / "claude-b3/receipt.json")},
    "nativeReplays": replays,
    "negativeControls": {k: sorted(v) for k, v in status.items()},
    "boundaries": ["conv.i4/conv.u1 of NaN/out-of-range float -> Fault.runtimeDependentConversion (arm64 and x86_64 differ natively)",
                   "Main.rand == null -> Fault.mainRandNullTimeSeeded (native TickCount seed)",
                   "NaN payload bits not observable via Lean Float32.ofBits/toBits (counted as nanPayloadOnly)"],
    "pending": ["ExportTo/scan loop/IsTileNullOrTouchingNull", "Update call site", "LightingEngine phases", "AddLight",
                "minimap", "renderer/GPU", "TorchID.Initialize call site", "shared integration (Main)"],
}
(TASK / "RELEASE.json").write_text(json.dumps(release, indent=2) + "\n")
print(json.dumps(release["negativeControls"]), sum(r["calls"] for r in replays.values()))
