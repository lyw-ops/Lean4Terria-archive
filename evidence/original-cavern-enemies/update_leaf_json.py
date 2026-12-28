"""Rewrite leaf.json for the Mono captures: pins the latest successful captures/NAME-ARCH-* of every corpus, adds one replay per
(corpus, arch) and keeps the 9 legacy .NET 8 replays (renamed legacy-*). Idempotent: rebuilds the replay list from CAPTURES."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from capture_mono import CAPTURES
spec = json.loads((HERE / "leaf.json").read_text())
legacy = [e for e in spec["replay"] if not e["name"].startswith("mono-")]
for e in legacy:
    if not e["name"].startswith("legacy-"): e["name"] = "legacy-" + e["name"]
pins, replay = {}, []
for name, (probe, args, leg) in CAPTURES.items():
    for arch in ("arm64", "x86_64"):
        runs = sorted(d for d in (HERE / "captures").glob(f"{name}-{arch}-*") if (d / "capture.json").exists()
                      and json.loads((d / "capture.json").read_text()).get("corpusSha256") and json.loads((d / "capture.json").read_text()).get("exitCode") == 0)
        assert runs, f"no successful capture {name}-{arch}"
        key = f"{name}-{arch}"; pins[key] = f"captures/{runs[-1].name}"
        driver = "bat" if name.startswith("bat") else "granite"
        a = [driver, "{capture:%s}/native.json" % key]
        if name == "granite-natural":
            a += ["{capture:%s}/world.wld" % key, "{capture:%s}/A-native.json" % key]
        replay.append({"name": "mono-" + key, "args": a})
spec["replay"] = replay + legacy
spec["pins"] = pins
spec["probe"] = "mono/GraniteProbeMono.cs"
ev = spec["evidence"]
for f in ("mono/EnemyProbeMono.cs", "mono/MonoCompat.cs", "port_probe.py", "capture_mono.py", "compare_corpora.py", "compare_all.sh",
          "run_all_captures.sh", "update_leaf_json.py", "runs-arm/compare-all.log", "runs-arm/capture-arm64.log", "runs-arm/capture-x86_64.log"):
    if f not in ev: ev.append(f)
spec["limits"] = [
    "Native corpora: Steam's Mono 6.13 on the unmodified Terraria.exe, captured on arm64 and x86_64 (`capture_mono.py`, ports of the .NET 8 probes made by `port_probe.py`). "
    "The nine legacy corpora of the older .NET 8 harness (x86_64) are kept as extra replays: on x86_64 the Mono corpora are byte-identical to them "
    "(bat-flight, granite mixed/flight/loot/expert/focus; bat-mixed differs only by the added `mode` key, granite-natural only by two diagnostic stack-trace strings); "
    "arm64 differs from x86_64 only in the default-NaN sign (canonicalised by the drivers), see runs-arm/compare-all.log.",
    "Liquids (wet) are unsupported; Remix / Don't Starve rules, expert ScaleStats, combat text, pools, banners, sounds, contact damage and actor scheduling are the caller's."]
(HERE / "leaf.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n")
print(len(spec["replay"]), "replays;", len(pins), "pins")
