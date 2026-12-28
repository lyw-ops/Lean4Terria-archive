"""Negative controls: one text edit of a formal source per case, elaborated, compiled, linked into
controls/<name>/ and run against the native captures. A build failure is listed, never counted as a
detection. usage: controls.py [name ...]"""
from pathlib import Path
import hashlib, json, subprocess, sys
sys.dont_write_bytecode = True
import build_replay
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
W, TB = "Lean4Terria.OriginalWeaponStats", "Lean4Terria.OriginalWeaponStats.Tables"
DIRS = ["survey-dghqak8n", "sweep-i8vajfvu", "prefix-impcqq22", "stats-wvidlooi"]
CASES = [
 ("round-half-up", W, "else if (lower / 2).floor * 2 == lower then lower else lower + 1", "else lower + 1"),
 ("round-half-down", W, "else if (lower / 2).floor * 2 == lower then lower else lower + 1", "else lower"),
 ("damage-no-epsilon", W, "weaponDamageMultiplier stats item + f 916964780)", "weaponDamageMultiplier stats item)"),
 ("damage-epsilon-double", W, "+ f 916964780).toInt32.toInt", "+ f 916964781).toInt32.toInt"),
 ("reject-damage-skipped", W, "if m.dmg != 1 && (roundEven ((Float32.ofInt item.damage * m.dmg).toFloat)) == (Float32.ofInt item.damage).toFloat then none\n  else if m.useTime", "if false then none\n  else if m.useTime"),
 ("reject-useanim-skipped", W, "else if m.useTime != 1 && (roundEven ((Float32.ofInt item.useAnimation * m.useTime).toFloat)) == (Float32.ofInt item.useAnimation).toFloat then none", "else if false then none"),
 ("reject-mana-skipped", W, "else if m.mana != 1 && (roundEven ((Float32.ofInt item.mana * m.mana).toFloat)) == (Float32.ofInt item.mana).toFloat then none", "else if false then none"),
 ("reject-knockback-skipped", W, "else if m.kb != 1 && item.knockBack == 0 then none", "else if false then none"),
 ("reroll-skips-plain-roll", W, "        if plain == 0 then cur := 0", "        if plain == 1 then cur := 0"),
 ("reroll-rng-not-threaded", W, "        let (index, next) := rng.next 0 pool.size\n        rng := next", "        let (index, _) := rng.next 0 pool.size"),
 ("reroll-range-three", W, "let (plain, next) := rng.next 0 4", "let (plain, next) := rng.next 0 3"),
 ("prefix-byte-not-set", W, "prefixId := (cur % 256).toNat.toUInt8 }", "prefixId := item.prefixId }"),
 ("value-not-squared", W, "let squared := value * value", "let squared := value"),
 ("rare-no-clamp", W, "let rare := if rare > -11 then max (-1) rare |> min 11 else rare", "let rare := rare"),
 ("rare-threshold-1.05-as-1.1", W, "else if value.toFloat ≥ 1.05 then rare + 1", "else if value.toFloat ≥ 1.1 then rare + 1"),
 ("usetime-on-reusedelay-missing", W, "reuseDelay := scaleRound item.reuseDelay m.useTime", "reuseDelay := item.reuseDelay"),
 ("mana-uses-time-mult", W, "mana := scaleRound item.mana m.mana", "mana := scaleRound item.mana m.useTime"),
 ("knockback-mult-missing", W, "knockBack := item.knockBack * m.kb", "knockBack := item.knockBack"),
 ("crit-add-doubled", W, "crit := item.crit + m.crit", "crit := item.crit + 2 * m.crit"),
 ("tag-damage-missing", W, "bonusTagDamage := item.bonusTagDamage + m.tag", "bonusTagDamage := item.bonusTagDamage"),
 ("armorpen-missing", W, "armorPenetration := item.armorPenetration + m.armorPen", "armorPenetration := item.armorPenetration"),
 ("value-factor-no-crit", W, "(1.0 + Float32.ofInt m.crit * f 1017370378) *", "1.0 *"),
 ("value-accessory-1.2-as-1.15", W, "then v * f 1067030938 else v", "then v * f 1066611507 else v"),
 ("explicit-no-pool-allowed", W, "else if !item.canHavePrefixes then some { ok := false, item, rng }", "else if false then some { ok := false, item, rng }"),
 ("mult-melee-as-ranged", W, "  if item.melee then stats.meleeDamage\n  else if item.ranged then", "  if item.ranged then stats.rangedDamage\n  else if item.melee then stats.meleeDamage\n  else if item.ranged then"),
 ("bow-formula-no-mult", W, "((stats.rangedDamage / stats.rangedMultDamage + stats.arrowDamageAdditiveStack) *\n        stats.rangedMultDamage) * stats.arrowDamage", "(stats.rangedDamage + stats.arrowDamageAdditiveStack) * stats.arrowDamage"),
 ("gun-uses-rocket", W, "| .bullet => stats.rangedDamage * stats.bulletDamage", "| .bullet => stats.rangedDamage * stats.rocketDamage"),
 ("crit-magic-as-ranged", W, "else if item.magic then stats.magicCrit", "else if item.magic then stats.rangedCrit"),
 ("kb-glove-on-all", W, "if item.melee && stats.kbGlove then kb * 2.0", "if stats.kbGlove then kb * 2.0"),
 ("kb-buff-two", W, "kb * 1.5 else kb", "kb * 2.0 else kb"),
 ("kb-minion-missing", W, "if item.summon then knockback + stats.minionKB else knockback", "knockback"),
 ("kb-vortex-uses-melee", W, "if item.ranged && stats.setVortex then", "if item.melee && stats.setVortex then"),
 ("effects-minion-crit", W, "meleeCrit := effects.meleeCrit, rangedCrit := effects.rangedCrit, magicCrit := effects.magicCrit }", "meleeCrit := effects.meleeCrit, rangedCrit := effects.rangedCrit, magicCrit := effects.meleeCrit }"),
 ("effects-ranged-crit-as-melee", W, "rangedCrit := effects.rangedCrit, magicCrit := effects.magicCrit }", "rangedCrit := effects.meleeCrit, magicCrit := effects.magicCrit }"),
 ("effects-melee-crit-as-ranged", W, "meleeCrit := effects.meleeCrit, rangedCrit", "meleeCrit := effects.rangedCrit, rangedCrit"),
 ("table-prefix-3-damage", TB, "(3, { dmg := f 1065772646,", "(3, { dmg := f 1066192077,"),
 ("table-prefix-81-crit", TB, "(81, { kb := f 1066611507, dmg := f 1066611507, crit := 5,", "(81, { kb := f 1066611507, dmg := f 1066611507, crit := 4,"),
 ("table-pool-sword-drops-81", TB, "59, 60, 61, 81]", "59, 60, 61]") ,
]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def one(name, module, old, new):
    d = ROOT / "controls" / name; d.mkdir(parents=True, exist_ok=True)
    src = (BASE / (module.replace(".", "/") + ".lean")).read_text()
    if src.count(old) != 1:
        return dict(name=name, error=f"pattern count {src.count(old)}", allBuilt=False, detected=False)
    m = d / "src" / (module.replace(".", "/") + ".lean"); m.parent.mkdir(parents=True, exist_ok=True); m.write_text(src.replace(old, new))
    ok, what = build_replay.build(d / "replay", ROOT / "WeaponReplay.lean", {module: m}, share=ROOT / "build-replay")
    rec = dict(name=name, module=module, old=old, new=new, sourceSha256=sha(m), allBuilt=ok)
    if not ok:
        rec.update(stage=what, detected=False); return rec
    args = [what] + [f"{ROOT/DIRS[0]}/native.json", f"{ROOT/DIRS[1]}/sweep-scenarios.json", f"{ROOT/DIRS[1]}/native.json",
            f"{ROOT/DIRS[2]}/prefix-scenarios.json", f"{ROOT/DIRS[2]}/native.json", f"{ROOT/DIRS[3]}/stats-scenarios.json", f"{ROOT/DIRS[3]}/native.json"]
    r = subprocess.run(args, capture_output=True, text=True, timeout=3000); text = r.stdout + r.stderr
    (d / "replay.log").write_text(text)
    first = next((l for l in text.splitlines() if l.startswith("FIRST DIFFERENCE")), "")
    rec.update(binarySha256=sha(what), exit=r.returncode, first=first[:300], detected=r.returncode != 0)
    return rec
if __name__ == "__main__":
    wanted = set(sys.argv[1:]); out = []
    for c in CASES:
        if wanted and c[0] not in wanted: continue
        r = one(*c); out.append(r)
        print(r["name"], "BUILT" if r["allBuilt"] else "BUILD-FAILED", "DETECTED" if r["detected"] else "not detected", "|", r.get("first", r.get("stage", r.get("error", "")))[:140], flush=True)
    if not wanted:
        (ROOT / "controls" / "results.json").write_text(json.dumps(out, indent=1) + "\n")
        print(sum(r["detected"] for r in out), "/", len(out), "detected;", sum(not r["allBuilt"] for r in out), "build failures")
