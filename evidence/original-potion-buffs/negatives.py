"""OriginalPotionBuffs compiled, linked negative controls (adapted from ../original-player-armor-draw/negatives.py): each mutant is a physical copy of ONE owned source with one textual
change, built with build.py --override into its own directory, linked with the unchanged replay driver,
and run on the native corpora. Classification: detected (replay reports failures), survived (0 failures),
build-failed. Nothing is deleted; results append to negatives.ndjson.

    python3 -I negatives.py RUN_NAME BASE_BUILD CORPUS [CORPUS ...]   (pinned units reused from BASE_BUILD)
"""
import hashlib, json, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import build, REPO

M = "Lean4Terria.OriginalPotionBuffs"
MUTANTS = [  # (name, family, module, old, new, occurrence)
 ("ironskin-defense-7", "effect", M, "s.statDefense + 8", "s.statDefense + 7", "unique"),
 ("regeneration-3", "effect", M, "s.lifeRegen + 4", "s.lifeRegen + 3", "unique"),
 ("swiftness-0.125", "effect", M, "moveSpeed := s.moveSpeed + Float32.ofBits 0x3E800000", "moveSpeed := s.moveSpeed + Float32.ofBits 0x3E000000", "unique"),
 ("magic-power-mul", "effect", M, "magicDamage := s.magicDamage + Float32.ofBits", "magicDamage := s.magicDamage * Float32.ofBits", "unique"),
 ("archery-add", "effect", M, "s.arrowDamage * Float32.ofBits 0x3F8CCCCD", "s.arrowDamage + Float32.ofBits 0x3F8CCCCD", "unique"),
 ("mining-sign", "effect", M, "s.pickSpeed - Float32.ofBits", "s.pickSpeed + Float32.ofBits", "unique"),
 ("thorns-compare", "effect", M, "if s.thorns < 1 then", "if s.thorns > 1 then", "unique"),
 ("obsidian-no-immunity", "effect", M, "fireWalk := true, immuneOnFire := true", "fireWalk := true, immuneOnFire := false", "unique"),
 ("flipper-no-ignoreWater", "effect", M, "{ s with ignoreWater := true, accFlipper := true }", "{ s with accFlipper := true }", "unique"),
 ("cursed-no-noItems", "effect", M, "{ s with noItems := true, cursed := true }", "{ s with cursed := true }", "unique"),
 ("gills-sets-nightVision", "effect", M, "pure ({ s with gills := true }, lights)", "pure ({ s with nightVision := true }, lights)", "unique"),
 ("shine-y-uses-width", "light", M, "(b.height.tdiv 2)", "(b.width.tdiv 2)", "unique"),
 ("shine-floor-division", "light", M, "x := cx.tdiv 16", "x := cx / 16", "unique"),
 ("shine-ignores-pause", "light", M, "if b.gamePaused then lights else", "if false then lights else", "unique"),
 ("shine-green-0.9", "light", M, "g := Float32.ofBits 0x3F733333", "g := Float32.ofBits 0x3F666666", "unique"),
 ("timer-not-decremented", "timer", M, "slots.times.set! i (slots.times[i]! - 1)", "slots.times.set! i (slots.times[i]! - 0)", "unique"),
 ("luck-sync-dropped", "tail", M, "if s.luckPotion != s.oldLuckPotion then", "if false then", "unique"),
 ("lava-opacity-step", "tail", M, "s.lavaOpacity + Float32.ofBits 0x3D23D70A", "s.lavaOpacity + Float32.ofBits 0x3D4CCCCD", "unique"),
 ("lava-clamp-dropped", "tail", M, "if s.lavaOpacity > 1 then s := { s with lavaOpacity := 1 }", "if false then s := { s with lavaOpacity := 1 }", "unique"),
 ("reset-keeps-defense", "reset", M, "{ s with statDefense := 0, lifeRegen := 0,", "{ s with lifeRegen := 0,", "unique"),
 ("reset-clears-lavaOpacity", "reset", M, "           luckPotion := 0,\n", "           luckPotion := 0, lavaOpacity := 1,\n", "unique"),
 ("reset-keeps-immunity", "reset", M, "immuneOnFire := false }  -- Update IL_225a", "immuneOnFire := s.immuneOnFire }  -- Update IL_225a", "unique"),
 ("expiry-loop-dropped", "cleanup", M, "let slots := OriginalCandleBuffs.clearExpired slots", "let slots := slots", "unique"),
 ("immunity-loop-dropped", "cleanup", M, "let slots := removeImmune slots (fun t => t == onFire && stats.immuneOnFire)", "let slots := removeImmune slots (fun _ => false)", "unique"),
 ("potion-station-1.25", "addbuff", M, "Float32.ofBits 0x3F99999A", "Float32.ofBits 0x3FA00000", "unique"),
 ("potion-station-ignores-quiet", "addbuff", M, "let time := if quiet then time else determineBuffTime ctx type time", "let time := determineBuffTime ctx type time", "unique"),
 ("potion-station-all-types", "addbuff", M, "if ctx.deadCellsPotionStation && extendedByPotionStation type then", "if ctx.deadCellsPotionStation then", "unique"),
 ("immunity-ignored", "addbuff", M, "if ctx.buffImmune type then return slots", "if false then return slots", "unique"),
 ("cursed-does-not-block", "itemcheck", M, "let canUse := !noItems", "let canUse := true", "unique"),
 ("use-animation-plus-one", "itemcheck", M, "itemAnimation := item.useAnimation, itemAnimationMax", "itemAnimation := item.useAnimation + 1, itemAnimationMax", "unique"),
 ("item-time-max-not-set", "itemcheck", M, "u := { u with itemTime := item.useTime, itemTimeMax := item.useTime }", "u := { u with itemTime := item.useTime }", "unique"),
 ("consumption-dropped", "itemcheck", M, "if held.stack > 0 then held := { held with stack := held.stack - 1 }", "if false then held := { held with stack := held.stack - 1 }", "unique"),
 ("turn-to-air-dropped", "itemcheck", M, "if u.itemAnimation == 0 && held.isAir && held.type != 0 then", "if false then", "unique"),
 ("release-latch-constant", "itemcheck", M, "u := { u with releaseUseItem := !u.controlUseItem }", "u := { u with releaseUseItem := true }", "unique"),
 ("pending-reuse-dropped", "itemcheck", M, "u := { u with pendingItemReuse := true }", "u := { u with pendingItemReuse := false }", "unique"),
 ("last-attempt-untracked", "itemcheck", M, "if canUse != u.lastItemUseAttemptSuccess then u := { u with lastItemUseAttemptSuccess := canUse }", "if false then u := { u with lastItemUseAttemptSuccess := canUse }", "unique"),
 ("reuse-delay-dropped", "itemcheck", M, "if u.itemAnimation == 0 && u.reuseDelay > 0 then", "if false then", "unique"),
 ("alt-function-reset-dropped", "itemcheck", M, "if u.itemAnimation == 0 && u.altFunctionUse == 2 then u := { u with altFunctionUse := 0 }", "if false then u := { u with altFunctionUse := 0 }", "unique"),
 ("empty-stack-item-time", "itemcheck", M, "if held.stack ≤ 0 then u := { u with itemTime := u.itemAnimation }", "if false then u := { u with itemTime := u.itemAnimation }", "unique"),
 ("buff-frame-needs-animation", "itemcheck", M, "if u.itemTime == 0 && u.itemAnimation > 0 then", "if u.itemTime == 0 then", "unique"),
]

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    run_name, base, corpora = sys.argv[1], HERE / sys.argv[2], [Path(c).resolve() for c in sys.argv[3:]]
    root = HERE / run_name
    root.mkdir(exist_ok=False)
    log = (HERE / "negatives.ndjson").open("a")
    only = set(filter(None, (Path(HERE / "negatives-only.txt").read_text().split() if (HERE / "negatives-only.txt").exists() else [])))
    for name, family, module, old, new, occ in MUTANTS:
        if only and name not in only:
            continue
        formal = REPO / (module.replace(".", "/") + ".lean")
        text = formal.read_text()
        n = text.count(old)
        if n == 0 or (occ == "unique" and n != 1):
            rec = {"name": name, "status": "mutation-not-applicable", "occurrences": n}
            log.write(json.dumps(rec) + "\n"); log.flush(); print(rec); continue
        mdir = root / name
        mdir.mkdir()
        mutated = mdir / formal.name
        mutated.write_text(text.replace(old, new, 1))
        rec = {"name": name, "family": family, "base": str(base), "module": module, "formalSha256": sha(formal),
               "mutantSourceSha256": sha(mutated), "old": old, "new": new, "time": time.time()}
        try:
            exe = build(mdir / "build", "ReplayPotion.lean", {module: str(mutated)}, base)
            rec["executableSha256"] = sha(exe)
        except Exception as e:
            rec["status"] = "build-failed"; rec["error"] = str(e)
            log.write(json.dumps(rec) + "\n"); log.flush(); print(name, "build-failed"); continue
        results = []
        for c in corpora:
            out = mdir / ("replay-" + c.parent.name + ".txt")
            p = subprocess.run([str(exe), str(c), "3"], capture_output=True, text=True, timeout=1800)
            out.write_text(p.stdout + p.stderr)
            total = [l for l in p.stdout.splitlines() if l.startswith("TOTAL")]
            results.append({"corpus": str(c), "exit": p.returncode, "total": total[0] if total else None,
                            "outputSha256": sha(out)})
        rec["runs"] = results
        rec["status"] = "detected" if any(r["exit"] != 0 for r in results) else "survived"
        log.write(json.dumps(rec) + "\n"); log.flush()
        print(name, rec["status"], [r["total"] for r in results])


if __name__ == "__main__":
    main()
