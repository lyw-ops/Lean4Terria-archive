"""Compiled + linked negative controls for Lean4Terria/OriginalLightMap.lean.

Each mutant replaces exactly one occurrence of `old` by `new` in a copy of the formal source
(written to controls/<run>/<name>/OriginalLightMap.lean), is built through the complete private
pipeline (build.py: bound source copy -> lean -> C -> leanc object -> response file -> link) and the
linked replay runs on the positive corpus. Detected = replay exit != 0. Build failures never count.
Every attempt is appended to negative-attempts.ndjson.

    python3 -I negatives.py RUN_NAME CORPUS [JOBS] [NAME_FILTER]
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, json, subprocess, sys, time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402

SOURCE = builder.REPO / "Lean4Terria/OriginalLightMap.lean"

BLUR_TAIL = "    if shell.height < 0 then throw (.negativeParallelRange shell.height)\n    colors ← rowLines shell colors\n  return { shell with colors, random := shell.random.nextSeed }"
SINGLE_TAIL = "    colors ← columnLines shell colors\n    colors ← rowLines shell colors\n  return { shell with colors, random := shell.random.nextSeed }"

MUTANTS = [
    # BlurLine channel step / threshold / flags
    ("threshold-0.0186", "cut-off 0.0186", "def blurThreshold : Float32 := 0.0185", "def blurThreshold : Float32 := 0.0186"),
    ("threshold-le", "cut-off test <=", "if acc < blurThreshold then (acc, true, cell)", "if acc ≤ blurThreshold then (acc, true, cell)"),
    ("channel-le", "running max takes equal cells", "if acc < cell then (cell, false, cell)", "if acc ≤ cell then (cell, false, cell)"),
    ("flag-not-reset", "brighter cell keeps the flag", "if acc < cell then (cell, false, cell)", "if acc < cell then (cell, flag, cell)"),
    ("no-write-back", "running value not written back", "else (acc, flag, acc)", "else (acc, flag, cell)"),
    ("flags-or", "decay skipped when any channel flagged", "if fx && fz && fy then blurLoop", "if fx || fz || fy then blurLoop"),
    ("flags-ignore-y", "decay skip ignores Y", "if fx && fz && fy then blurLoop", "if fx && fz then blurLoop"),
    ("flagged-channel-decays", "flagged channels still decay", "let apply (fx : Bool) (a k : Float32) : Float32 := if fx then a else a * k",
     "let apply (fx : Bool) (a k : Float32) : Float32 := if fx then a * k else a * k"),
    ("line-excludes-end", "line stops before endIndex", "blurLoop m (stop + stride) stride (colors.size + 2) start", "blurLoop m stop stride (colors.size + 2) start"),
    # decay per mask
    ("air-uses-solid", "air cells decay as solid", "  | 0 => let k := m.lightDecayThroughAir", "  | 0 => let k := m.lightDecayThroughSolid"),
    ("solid-uses-cracked", "solid cells decay as cracked brick", "  | 1 => let k := m.lightDecayThroughSolid", "  | 1 => let k := m.lightDecayThroughCrackedBrick"),
    ("cracked-uses-air", "cracked bricks decay as air", "  | 4 => let k := m.lightDecayThroughCrackedBrick", "  | 4 => let k := m.lightDecayThroughAir"),
    ("unknown-mask-as-air", "mask bytes >= 5 decay as air", "  | _ => acc\n", "  | _ => let k := m.lightDecayThroughAir\n         ⟨apply fx acc.x k, apply fy acc.y k, apply fz acc.z k⟩\n"),
    ("honey-swizzle", "honey X/Y factors swapped", "⟨apply fx acc.x w.x, apply fy acc.y w.y, apply fz acc.z w.z⟩", "⟨apply fx acc.x w.y, apply fy acc.y w.x, apply fz acc.z w.z⟩"),
    ("water-range-97", "water factor Next(97, 100)", ".nextRange 98 100", ".nextRange 97 100"),
    ("water-unmodified-random", "water random without WithModifier(i)", "(m.random.withModifier index.toInt64.toUInt64).nextRange", "m.random.nextRange"),
    ("water-modifier-plus-1", "water modifier i + 1", "(m.random.withModifier index.toInt64.toUInt64)", "(m.random.withModifier (index + 1).toInt64.toUInt64)"),
    ("water-div-101", "water factor / 101", "let r := n.toFloat32 / 100", "let r := n.toFloat32 / 101"),
    ("water-association", "acc * water * r (left-assoc)", "⟨apply fx acc.x (w.x * r),", "⟨(if fx then acc.x else acc.x * w.x * r),"),
    ("water-channel-z-uses-y", "water Z uses Y factor", "apply fz acc.z (w.z * r)⟩", "apply fz acc.z (w.y * r)⟩"),
    # pass structure / order / random persistence
    ("blur-one-pass", "Blur runs one BlurPass", "  for _ in [0:2] do\n    if shell.width < 0", "  for _ in [0:1] do\n    if shell.width < 0"),
    ("blur-no-nextseed", "Blur keeps _random", BLUR_TAIL, BLUR_TAIL.replace("random := shell.random.nextSeed", "random := shell.random")),
    ("blur-double-nextseed", "Blur advances _random twice", BLUR_TAIL, BLUR_TAIL.replace("shell.random.nextSeed", "shell.random.nextSeed.nextSeed")),
    ("single-no-nextseed", "forced Blur keeps _random", SINGLE_TAIL, SINGLE_TAIL.replace("random := shell.random.nextSeed", "random := shell.random")),
    ("rows-first", "forced Blur rows before columns", SINGLE_TAIL, "    colors ← rowLines shell colors\n    colors ← columnLines shell colors\n  return { shell with colors, random := shell.random.nextSeed }"),
    ("column-backward-first", "column backward line first",
     "    colors ← blurLine m colors (m.indexOf i 0) (m.indexOf i (h - 1 - pad)) 1\n    colors ← blurLine m colors (m.indexOf i (h - 1)) (m.indexOf i pad) (-1)",
     "    colors ← blurLine m colors (m.indexOf i (h - 1)) (m.indexOf i pad) (-1)\n    colors ← blurLine m colors (m.indexOf i 0) (m.indexOf i (h - 1 - pad)) 1"),
    ("column-forward-no-pad", "column forward line ignores padding", "(m.indexOf i (h - 1 - pad)) 1", "(m.indexOf i (h - 1)) 1"),
    ("column-backward-to-0", "column backward line runs to 0", "(m.indexOf i pad) (-1)", "(m.indexOf i 0) (-1)"),
    ("row-forward-no-pad", "row forward line ignores padding", "(m.indexOf (w - 1 - pad) j) h", "(m.indexOf (w - 1) j) h"),
    ("row-backward-to-0", "row backward line runs to 0", "(m.indexOf pad j) (-h)", "(m.indexOf 0 j) (-h)"),
    ("negative-width-no-throw", "negative Width does not throw", "    if shell.width < 0 then throw (.negativeParallelRange shell.width)\n", ""),
    # state / index / resize / clear
    ("index-row-major", "IndexOf row-major", "def indexOf (m : LightMap) (x y : Int32) : Int32 := x * m.height + y", "def indexOf (m : LightMap) (x y : Int32) : Int32 := y * m.width + x"),
    ("setsize-always-realloc", "SetSize always reallocates", "let m := if n.toInt > (m.colors.size : Int) then", "let m := if true then"),
    ("setsize-ge", "SetSize reallocates on >=", "let m := if n.toInt > (m.colors.size : Int) then", "let m := if n.toInt ≥ (m.colors.size : Int) then"),
    ("clear-keeps-mask", "Clear leaves _mask", "mask := Array.replicate m.colors.size 0 }", "mask := m.mask }"),
    ("ctor-cracked-0.81", "ctor cracked-brick decay 0.81", "lightDecayThroughCrackedBrick := 0.8,", "lightDecayThroughCrackedBrick := 0.81,"),
    # FastRandom
    ("rng-add-13", "LCG increment 13", "def randomAdd : UInt64 := 11", "def randomAdd : UInt64 := 13"),
    ("rng-shift-47", "NextBits shift 47 - bits", "(((48 : Int32) - bits) &&& 63)", "(((47 : Int32) - bits) &&& 63)"),
    ("rng-pow2-shift-30", "power-of-two branch >> 30", "((max.toInt64 * bits.toInt64) >>> 31).toInt32", "((max.toInt64 * bits.toInt64) >>> 30).toInt32"),
    ("rng-reject-le", "rejection on <= 0", "if bits - value + (max - 1) < 0 then", "if bits - value + (max - 1) ≤ 0 then"),
    ("rng-xy-shift-5", "WithModifier(x, y) y << 5", "(y64 <<< 6)", "(y64 <<< 5)"),
    ("rng-int-ctor-zero-extend", ".ctor(int) zero-extends", "def ofInt32 (seed : Int32) : FastRandom := ⟨seed.toInt64.toUInt64⟩", "def ofInt32 (seed : Int32) : FastRandom := ⟨seed.toUInt32.toUInt64⟩"),
    ("rng-modifier-no-xor", "WithModifier adds instead of xor", "⟨nextSeedOf modifier ^^^ r.seed⟩", "⟨nextSeedOf modifier + r.seed⟩"),
    # engine pieces
    ("decay-style-11-default", "water style 11 resets water decay", "    | 0 | 1 | 7 | 8 => some", "    | 0 | 1 | 7 | 8 | 11 => some"),
    ("decay-style-9-swizzle", "water style 9 channels", "    | 9 => some ⟨1, 0.88, 0.84⟩", "    | 9 => some ⟨1, 0.84, 0.88⟩"),
    ("decay-nightvision-1.04", "night vision 1.04", "if i.nightVision then m := both m 1.03", "if i.nightVision then m := both m 1.04"),
    ("decay-scene-swapped", "SceneState air factor on solid", "lightDecayThroughSolid := m.lightDecayThroughSolid * i.solidLightDecay", "lightDecayThroughSolid := m.lightDecayThroughSolid * i.airLightDecay"),
    ("perframe-list-swapped", "same-count frames read current list", "let list := if gameUpdateCount == e.perFrameLightSwapUpdateCount then e.oldPerFrameLights\n    else e.perFrameLights",
     "let list := if gameUpdateCount == e.perFrameLightSwapUpdateCount then e.perFrameLights\n    else e.oldPerFrameLights"),
    ("perframe-capture-ignored", "capturing still swaps/clears", "  if !isCapturing then\n    if gameUpdateCount", "  if true then\n    if gameUpdateCount"),
    ("perframe-max-args", "Max(light, map) argument order", "(Vector3.max current light.color)", "(Vector3.max light.color current)"),
    ("perframe-overwrite", "light overwrites instead of Max", "(Vector3.max current light.color)", "light.color"),
    ("getcolor-offset", "GetColor y offset + 1", "else e.activeLightMap.get (x - a.x) (y - a.y)", "else e.activeLightMap.get (x - a.x) (y - a.y + 1)"),
    ("contains-inclusive", "Contains includes right edge", "r.x ≤ px && px < r.x + r.width", "r.x ≤ px && px ≤ r.x + r.width"),
    ("area-padding-27", "ProcessScan Inflate(27, 27)", "def areaPadding : Int32 := 28", "def areaPadding : Int32 := 27"),
    ("visible-padding-17", "NonVisiblePadding 17", "def nonVisiblePadding : Int32 := 18", "def nonVisiblePadding : Int32 := 17"),
    ("present-keeps-area", "Present does not swap areas", "activeProcessedArea := e.workingProcessedArea, workingProcessedArea := e.activeProcessedArea }", "activeProcessedArea := e.activeProcessedArea, workingProcessedArea := e.workingProcessedArea }"),
    ("state-mod-5", "IncrementState % 5", "{ e with state := (e.state + 1) % 4 }", "{ e with state := (e.state + 1) % 5 }"),
    ("lighting-256", "Lighting.GetColor * 256", "let k := globalBrightness * 255", "let k := globalBrightness * 256"),
    ("tovector-256", "Color.ToVector3 / 256", "toUInt8.toFloat32 / 255", "toUInt8.toFloat32 / 256"),
]

EQUIVALENT = {}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run_one(result_dir, corpus, name, description, old, new):
    text = SOURCE.read_text()
    count = text.count(old)
    record = {"name": name, "description": description, "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "equivalence": EQUIVALENT.get(name), "sourceSha256": sha(text.encode()), "occurrences": count}
    if count != 1:
        record.update(status="invalid-pattern")
        return record
    tree = result_dir / name
    tree.mkdir(parents=True)
    src = tree / "OriginalLightMap.lean"
    mutated = text.replace(old, new)
    src.write_text(mutated)
    record["mutatedSha256"] = sha(mutated.encode())
    try:
        exe = builder.build(tree / "build", "ReplayLightMap.lean", source=src)
    except Exception as e:
        record.update(status="build-failed", error=str(e))
        return record
    receipt = json.loads((tree / "build/receipt.json").read_text())
    record["executableSha256"] = receipt["executable"]["sha256"]
    record["responseFileSha256"] = receipt["responseFile"]["sha256"]
    record["boundModule"] = receipt["units"][0]
    try:
        p = subprocess.run([str(exe), str(corpus)], cwd=HERE, capture_output=True, text=True, timeout=900)
        out, err, code = p.stdout, p.stderr, p.returncode
    except subprocess.TimeoutExpired:
        out, err, code = "", "TIMEOUT", -999
    (tree / "replay.log").write_text(out + err)
    total = [l for l in out.splitlines() if l.startswith("TOTAL")]
    first = [l for l in err.splitlines() if l.startswith("MISMATCH")][:3]
    status = "detected" if code != 0 else ("equivalent" if name in EQUIVALENT else "SURVIVED")
    record.update(status=status, exitCode=code, total=total[0] if total else None,
                  firstMismatches=[m[:300] for m in first], runtimeError=None if total else (err[-400:] or None))
    return record


def main():
    run_name, corpus = sys.argv[1], Path(sys.argv[2]).resolve()
    jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    only = sys.argv[4] if len(sys.argv) > 4 else None
    names = [m[0] for m in MUTANTS]
    assert len(names) == len(set(names)), "duplicate mutant names"
    result_dir = HERE / "controls" / run_name
    result_dir.mkdir(parents=True, exist_ok=False)
    mutants = [m for m in MUTANTS if not only or only in m[0]]
    results = []
    with ThreadPoolExecutor(jobs) as pool:
        for record in pool.map(lambda m: run_one(result_dir, corpus, *m), mutants):
            record["run"] = run_name
            results.append(record)
            with (HERE / "negative-attempts.ndjson").open("a") as f:
                f.write(json.dumps(record) + "\n")
            print(record["status"], record["name"], record.get("total") or (record.get("error") or "")[:100],
                  (record.get("firstMismatches") or [""])[0][:160], flush=True)
    summary = {s: sum(r["status"] == s for r in results) for s in sorted({r["status"] for r in results})}
    (result_dir / "results.json").write_text(json.dumps({"corpus": str(corpus), "corpusSha256": sha(corpus.read_bytes()),
                                                         "summary": summary, "results": results}, indent=2) + "\n")
    print(summary)


if __name__ == "__main__":
    main()
