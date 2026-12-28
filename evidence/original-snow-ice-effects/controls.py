"""Negative controls: one text edit of a formal module per case. Each mutated source is elaborated,
compiled to C, compiled to an object and linked into both replays inside controls/<name>/; only then
is it run against the native records. A build failure is reported as such and never counted as a detection.
usage: controls.py [name ...]
"""
from pathlib import Path
import hashlib, json, subprocess, sys
sys.dont_write_bytecode = True
import build_replay

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
E, D = "Lean4Terria.OriginalSnowIceEffects", "Lean4Terria.OriginalSnowIceDust"
PREFIX = ROOT / "prefix-wl5psa3y/native.json"
DUST = ROOT / "dust-bnvv9i44/native.json"
CASES = [
 ("snow-choice-bound-3", E, "result.random.next 0 2", "result.random.next 0 3"),
 ("snow-choice-inverted", E, "(if roll == 0 then 48 else 49, random)", "(if roll == 0 then 49 else 48, random)"),
 ("ice-draws-a-choice", E, "else (50, result.random)", "else (50, (result.random.next 0 2).2)"),
 ("snow-choice-needs-audio", E, "if kind == 51 then\n        let (roll", "if kind == 51 && context.audioSupported then\n        let (roll"),
 ("pitch-range-of-dig", E, "random.next (-6) 7", "random.next (-10) 11"),
 ("pitch-scale-002", E, "single pitch * 0.01", "single pitch * 0.02"),
 ("variation-draw-before-pitch", E, "let (pitch, random) := random.next (-6) 7", "let (pitch, random) := (random.next 0 3).2.next (-6) 7"),
 ("inaudible-call-draws-pitch", E, "context.soundVolume == 0 then\n    return (none, random)", "context.soundVolume == 0 then\n    return (none, (random.next (-6) 7).2)"),
 ("far-call-draws-pitch", E, "if !global && !(distance < context.attenuationDistance) then return (none, random)", "if !global && !(distance < context.attenuationDistance) then return (none, (random.next (-6) 7).2)"),
 ("net2-plays", E, "(context.generating || context.netMode == 2)", "context.generating"),
 ("menu-plays-sound", E, "!context.generating && !context.gameMenu then", "!context.generating then"),
 ("dedicated-asks-for-sound", E, "!context.stopDrops && !context.dedicatedServer &&", "!context.stopDrops &&"),
 ("effect-only-plays-sound", E, "if !context.effectOnly && !context.stopDrops", "if !context.stopDrops"),
 ("stop-drops-plays-sound", E, "!context.effectOnly && !context.stopDrops &&", "!context.effectOnly &&"),
 ("variation-zero", E, "request, variation := request.style", "request, variation := 0"),
 ("volume-ignores-setting", E, "let volume := volume * context.soundVolume", "let volume := volume"),
 ("pan-full-width", E, "(context.maxWorldViewWidth * 0.5)", "context.maxWorldViewWidth"),
 ("fail-makes-four", E, "if fail then 3 else 10", "if fail then 4 else 10"),
 ("success-makes-nine", E, "if fail then 3 else 10", "if fail then 3 else 9"),
 ("ice-dust-79", E, "| some 161 => some 80", "| some 161 => some 79"),
 ("snow-dust-76", E, "| some 147 => some 51\n", "| some 147 => some 76\n"),
 ("paused-makes-dust", E, "!context.gameMenu && !context.paused &&", "!context.gameMenu &&"),
 ("net2-makes-dust", E, "!context.generating && context.netMode != 2", "!context.generating"),
 ("enabled-not-restored", E, "return {result with pool := {result.pool with enabled}}", "return result"),
 ("dust-from-first-state", E, "OriginalSnowIceDust.newDust result.pool request result.random", "OriginalSnowIceDust.newDust result.pool request random"),
 ("sound-after-dust-state", E, "let (sound, random) := playItem request context random", "let (sound, _) := playItem request context random"),
 ("ice-alpha-not-50", D, "if request.typeId == 80 then { dust with", "if request.typeId == 81 then { dust with"),
 ("snow-alpha-50", D, "if request.typeId == 80 then { dust with", "if request.typeId != 0 then { dust with"),
 ("ice-alpha-60", D, "alpha := 50 } }", "alpha := 60 } }"),
 ("update-ignores-budget", D, "else if particle.slot < drawBudget then particle.advance view else none", "else particle.advance view"),
 ("ice-not-updated", D, "    if !supports particle.request.typeId then some particle\n", "    if particle.request.typeId != 51 then some particle\n"),
 ("draw-margin-x-zero", D, "truncF32 view.position.x - 1000", "truncF32 view.position.x - 0"),
 ("draw-width-margin-1000", D, "(view.width : Int) + 2000", "(view.width : Int) + 1000"),
 ("draw-height-margin-2000", D, "(view.height : Int) + 2100", "(view.height : Int) + 2000"),
 ("draw-margin-y-1000", D, "truncF32 view.position.y - 1050", "truncF32 view.position.y - 1000"),
 ("cull-transparent-black", D, "if base != 0x000000ff then", "if base != 0x00000000 then"),
 ("never-cull-black", D, "if base != 0x000000ff then live := live.push particle", "live := live.push particle"),
 ("overlay-without-colour", D, "if particle.request.color != 0 && overlay != 0 then", "if overlay != 0 then"),
 ("no-overlay", D, "if particle.request.color != 0 && overlay != 0 then sprites := sprites.push (pose overlay)\n", ""),
 ("origin-zero", D, "particle.rotation 4 4 particle.scale", "particle.rotation 0 0 particle.scale"),
 ("light-sample-without-4", D, "(particle.position.x.toFloat + 4)", "(particle.position.x.toFloat + 0)"),
 ("draw-descending", D, "particles.qsort (fun p q => p.slot < q.slot)", "particles.qsort (fun p q => p.slot > q.slot)"),
 ("draw-ignores-budget", D, "|| particle.slot ≥ drawBudget then", "|| false then"),
 ("outside-kept", D, "        if base != 0x000000ff then live := live.push particle\n", "        if base != 0x000000ff then live := live.push particle\n      else live := live.push particle\n"),
]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def one(name, module, old, new):
    d = ROOT / "controls" / name
    d.mkdir(parents=True, exist_ok=True)
    source = (BASE / (module.replace(".", "/") + ".lean")).read_text()
    assert source.count(old) == 1, (name, source.count(old))
    mutated = d / "src" / (module.replace(".", "/") + ".lean")
    mutated.parent.mkdir(parents=True, exist_ok=True)
    mutated.write_text(source.replace(old, new))
    record = dict(name=name, module=module, old=old, new=new, sourceSha256=sha(mutated), runs=[])
    detected = False
    for replay, native in (("PrefixReplay", PREFIX), ("DustReplay", DUST)):
        ok, what = build_replay.build(d / replay.lower(), ROOT / (replay + ".lean"), {module: mutated},
                                      share=ROOT / "build" / ("prefix" if replay == "PrefixReplay" else "dust"))
        if not ok:
            record["runs"].append(dict(replay=replay, built=False, stage=what))
            continue
        run = subprocess.run([what, str(native)], capture_output=True, text=True, timeout=900)
        text = run.stdout + run.stderr
        (d / (replay + ".run.log")).write_text(text)
        first = next((l for l in text.splitlines() if l.startswith(("uncaught exception", "FIRST DIFFERENCE"))), "")
        record["runs"].append(dict(replay=replay, built=True, binarySha256=sha(what), exit=run.returncode, first=first[:300]))
        detected = detected or run.returncode != 0
    record["allBuilt"] = all(r["built"] for r in record["runs"])
    record["detected"] = detected and record["allBuilt"]
    return record


if __name__ == "__main__":
    wanted = set(sys.argv[1:])
    results = []
    for case in CASES:
        if wanted and case[0] not in wanted:
            continue
        r = one(*case)
        results.append(r)
        print(r["name"], "BUILT" if r["allBuilt"] else "BUILD-FAILED", "DETECTED" if r["detected"] else "not detected",
              "|", "; ".join(x.get("first", x.get("stage", ""))[:90] for x in r["runs"]), flush=True)
    if not wanted:
        (ROOT / "controls" / "results.json").write_text(json.dumps(results, indent=1) + "\n")
        print(sum(r["detected"] for r in results), "/", len(results), "detected;", sum(not r["allBuilt"] for r in results), "build failures")
