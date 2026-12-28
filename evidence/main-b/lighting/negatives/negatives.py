"""(round 2+: python3 -I negatives.py NATIVE_V1 ROUNDDIR [SCENARIO NATIVE]...)
Compiled negative controls for OriginalLightingRuntime: each mutant is a one-site edit of the formal source,
built privately (build.py --override), run on scenario-v1 and compared with the recorded native capture.
    python3 -I negatives.py NATIVE"""
import hashlib, json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
LIGHT = HERE.parent
REPO = LIGHT.parents[2]
SRC = REPO / "Lean4Terria/OriginalLightingRuntime.lean"
MUT = [
 ("tilecolor-weight-8", "let ch (c : UInt8) : UInt8 := ((sum + c.toNat * 7) / 10).toUInt8", "let ch (c : UInt8) : UInt8 := ((sum + c.toNat * 8) / 10).toUInt8"),
 ("halfbrick-bit-dropped", "let half : UInt16 := if t.shape == .halfBlock then 1024 else 0", "let half : UInt16 := 0"),
 ("slope-shift-11", "| .slope s => (s.toUInt16 &&& 7) <<< 12", "| .slope s => (s.toUInt16 &&& 7) <<< 11"),
 ("area-right-margin-1", "let right := (← floorI4 ((px + sx) / 16)) + 2", "let right := (← floorI4 ((px + sx) / 16)) + 1"),
 ("area-top-margin-0", "let top := (← floorI4 (py / 16)) - 1", "let top := (← floorI4 (py / 16))"),
 ("blind-brightness-ignored", "let globalBrightness : Float32 := if g.localPlayerBlind then 1 else 1.2", "let globalBrightness : Float32 := 1.2"),
 ("color-ctor-rounds", "let c := f * 255\n", "let c := f * 255 + 0.5\n"),
 ("liquid-amount-dropped", "| some l => (l.amount, match l.kind with", "| some l => (0, match l.kind with"),
 ("lava-honey-swapped", "| .water => 0 | .lava => 32 | .honey => 64", "| .water => 0 | .lava => 64 | .honey => 32"),
 ("wall-paint-dropped", "let b : UInt8 := (t.wallPaint &&& 31) ||| kind ||| yellow", "let b : UInt8 := kind ||| yellow"),
 ("actuated-bit-dropped", "let bits : UInt16 := (if active then 32 else 0) ||| (if t.actuated then 64 else 0)", "let bits : UInt16 := (if active then 32 else 0)"),
 ("invisible-walls-always", "let draw := g.echoMonolith || g.canSeeInvisibleBlocks.getD false", "let draw := true"),
 ("scene-metrics-not-requested", "updateSceneMetrics := modify fun c => { c with outcome := { c.outcome with updateSceneMetrics := true } }", "updateSceneMetrics := pure ()"),
]
native = Path(sys.argv[1]).resolve()
import os
ONLY = set(filter(None, os.environ.get("ONLY", "").split(",")))
ROUND = HERE / sys.argv[2]            # output dir of this round
SCEN = [(LIGHT / a, Path(b).resolve()) for a, b in zip(sys.argv[3::2], sys.argv[4::2])]  # scenario/native pairs (extra)
ROUND.mkdir(exist_ok=False)
formal = SRC.read_text()
results = []
for name, old, new in MUT:
    assert formal.count(old) == 1, name
    if ONLY and name not in ONLY:
        continue
    d = ROUND / name
    d.mkdir(exist_ok=False)
    m = d / "OriginalLightingRuntime.lean"
    m.write_text(formal.replace(old, new))
    r = {"name": name, "mutantSha256": hashlib.sha256(m.read_bytes()).hexdigest()}
    b = subprocess.run([sys.executable, "-I", str(LIGHT.parent / "build.py"), "lighting", str(d / "build"), str(LIGHT / "JointLighting.lean"),
                        "--override", f"Lean4Terria.OriginalLightingRuntime={m}"], capture_output=True, text=True)
    if b.returncode:
        r["status"] = "build-failed"; results.append(r); print(name, "build-failed"); continue
    out = d / "lean.txt"
    subprocess.run([str(d / "build/JointLighting"), "run", str(LIGHT / "world/seed42-small.wld"), str(LIGHT / "scenario-v1.txt"), str(out)], check=True)
    c = subprocess.run([sys.executable, "-I", str(LIGHT / "compare.py"), str(out), str(native)], capture_output=True, text=True)
    r["status"] = "detected" if c.returncode else "SURVIVED"
    r["compare"] = c.stdout.strip().splitlines()[-1]
    for scen, nat in SCEN:
        o2 = d / ("lean-" + scen.stem + ".txt")
        subprocess.run([str(d / "build/JointLighting"), "run", str(LIGHT / "world/seed42-small.wld"), str(scen), str(o2)], check=True)
        c2 = subprocess.run([sys.executable, "-I", str(LIGHT / "compare.py"), str(o2), str(nat)], capture_output=True, text=True)
        r[scen.stem] = ("detected" if c2.returncode else "SURVIVED") + " " + c2.stdout.strip().splitlines()[-1]
        if c2.returncode: r["status"] = "detected"
    r["exeSha256"] = hashlib.sha256((d / "build/JointLighting").read_bytes()).hexdigest()
    results.append(r); print(name, r["status"], r["compare"], {k: v for k, v in r.items() if k.startswith("scenario")}, flush=True)
(ROUND / "results.json").write_text(json.dumps({"native": str(native), "formalSha256": hashlib.sha256(formal.encode()).hexdigest(), "results": results}, indent=2) + "\n")
