"""Negative controls: one text edit of a formal source per case. The mutated source is elaborated,
compiled to C, to an object and linked into the replay inside controls/<name>/; only then is it run
against the native records. A build failure is listed as such and never counted as a detection.
The mutant executables are kept.   usage: controls.py [name ...]"""
from pathlib import Path
import hashlib, json, subprocess, sys
sys.dont_write_bytecode = True
import build_replay

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
F, Q, TB = "Lean4Terria.OriginalPlayerFile", "Lean4Terria.OriginalPlayerEquipment", "Lean4Terria.OriginalPlayerEquipment.Tables"
CODEC = ROOT / "codec-c8rhacdx/native.json"
READBACK = ROOT / "readback-070j11cx/native.json"
EFFECTS = ROOT / "effects-cmix2z2a/native.json"
CASES = [
 # ---- character file codec ----
 ("armor-record-five-bytes", F, "private def armorSlotSize : Nat := 6", "private def armorSlotSize : Nat := 5"),
 ("misc-equip-and-dye-swapped", F, "(miscOffset + 2 * i * miscSlotSize) false \"misc equipment\"", "(miscOffset + (2 * i + 1) * miscSlotSize) false \"misc equipment\""),
 ("armor-favourite-not-read", F, "favorited := favorite && bytes[offset + 5]! != 0 }", "favorited := false }"),
 ("armor-prefix-from-favourite-byte", F, "stack := if item == 0 then 0 else 1, prefixId := bytes[offset + 4]!", "stack := if item == 0 then 0 else 1, prefixId := bytes[offset + 5]!"),
 ("hide-bits-reversed", F, "fun i => hidden / 2 ^ i % 2 == 1", "fun i => hidden / 2 ^ (9 - i) % 2 == 1"),
 ("hide-high-byte-ignored", F, "let hidden := bytes[difficultyOffset + 15]!.toNat + 256 * bytes[difficultyOffset + 16]!.toNat", "let hidden := bytes[difficultyOffset + 15]!.toNat"),
 ("hide-misc-offset", F, "hideMisc := bytes[difficultyOffset + 17]!", "hideMisc := bytes[difficultyOffset + 18]!"),
 ("extra-accessory-offset", F, "extraAccessory := bytes[difficultyOffset + 35]! != 0", "extraAccessory := bytes[difficultyOffset + 36]! != 0"),
 ("loadout-favourite-not-read", F, "prefixId := bytes[offset + 8]!\n           favorited := bytes[offset + 9]! != 0 }", "prefixId := bytes[offset + 8]!\n           favorited := false }"),
 ("loadout-index-offset", F, "let currentLoadout := getU32 bytes loadoutOffset", "let currentLoadout := getU32 bytes (loadoutOffset + 1)"),
 ("loadout-hide-offset", F, "let hide := (Array.range 10).map fun i => bytes[start + 30 * slotSize + i]! != 0", "let hide := (Array.range 10).map fun i => bytes[start + 30 * slotSize + 9 - i]! != 0"),
 ("slider-power-one-byte", F, "| 14 => some 4", "| 14 => some 1"),
 ("toggle-power-four-bytes", F, "| 5 | 11 => some 1", "| 5 | 11 => some 4"),
 ("temporary-item-ten-bytes", F, "then offset := offset + (slotSize - 1)", "then offset := offset + slotSize"),
 ("minecart-flags-skipped", F, "      offset := offset + 1\n      if offset + 4 + 3 * loadoutSize > bytes.size", "      if offset + 4 + 3 * loadoutSize > bytes.size"),
 ("write-armor-favourite-dropped", F, "if favorite then bytes.set! (offset + 5) (if slot.favorited then 1 else 0) else bytes", "bytes"),
 ("write-extra-accessory-offset", F, "bytes := bytes.set! (difficultyOffset + 35) (if updated.extraAccessory then 1 else 0)", "bytes := bytes.set! (difficultyOffset + 36) (if updated.extraAccessory then 1 else 0)"),
 ("write-loadout-order", F, "let after := updated.loadouts[index]!", "let after := updated.loadouts[2 - index]!"),
 ("write-loadout-stack-dropped", F, "let bytes := putU32 (putU32 bytes offset slot.item.toUInt32) (offset + 4) slot.stack.toUInt32", "let bytes := putU32 bytes offset slot.item.toUInt32"),
 ("write-hide-low-byte-only", F, "bytes := (bytes.set! (difficultyOffset + 15) low).set! (difficultyOffset + 16) high", "bytes := bytes.set! (difficultyOffset + 15) low"),
 ("write-current-loadout-dropped", F, "  bytes := putU32 bytes loadoutOffset updated.currentLoadout.toUInt32\n", ""),
 ("write-misc-dye-on-equip", F, "bytes := writeEquipSlot bytes (miscOffset + (2 * i + 1) * miscSlotSize) updated.miscDyes[i]! false", "bytes := writeEquipSlot bytes (miscOffset + 2 * i * miscSlotSize) updated.miscDyes[i]! false"),
 ("write-equipment-ignored", F, "    archive.loadoutOffset archive.equipment equipment\n", "    archive.loadoutOffset archive.equipment archive.equipment\n"),
 # ---- equipment effects ----
 ("demon-heart-slot-in-classic", Q, "then equipment.extraAccessory && (context.expertMode || context.gameMenu)\n  else if", "then equipment.extraAccessory\n  else if"),
 ("demon-heart-slot-without-heart", Q, "then equipment.extraAccessory && (context.expertMode || context.gameMenu)\n  else if", "then (context.expertMode || context.gameMenu)\n  else if"),
 ("master-slot-always", Q, "then context.masterMode || context.gameMenu", "then true"),
 ("master-slot-ignores-menu", Q, "then context.masterMode || context.gameMenu", "then context.masterMode"),
 ("any-kind-grants", Q, "  if slot == 0 then info.head else if slot == 1 then info.body else if slot == 2 then info.legs else info.accessory", "  true"),
 ("prefix-65-three", Q, "| 65 => { e with statDefense := e.statDefense + 4 }", "| 65 => { e with statDefense := e.statDefense + 3 }"),
 ("prefix-66-ten-mana", Q, "| 66 => { e with statManaMax2 := e.statManaMax2 + 20 }", "| 66 => { e with statManaMax2 := e.statManaMax2 + 10 }"),
 ("prefix-67-crit-four", Q, "| 67 => crit 2", "| 67 => crit 4"),
 ("prefix-crit-misses-magic", Q, "meleeCrit := e.meleeCrit + bonus, rangedCrit := e.rangedCrit + bonus, magicCrit := e.magicCrit + bonus }", "meleeCrit := e.meleeCrit + bonus, rangedCrit := e.rangedCrit + bonus }"),
 ("prefix-72-damage-three", Q, "| 72 => damage 0.04", "| 72 => damage 0.03"),
 ("prefix-damage-misses-minion", Q, "magicDamage := e.magicDamage + bonus, minionDamage := e.minionDamage + bonus }", "magicDamage := e.magicDamage + bonus }"),
 ("prefix-76-move-five", Q, "| 76 => { e with moveSpeed := e.moveSpeed + 0.04 }", "| 76 => { e with moveSpeed := e.moveSpeed + 0.05 }"),
 ("prefix-80-melee-speed", Q, "| 80 => { e with meleeSpeed := e.meleeSpeed + 0.04 }", "| 80 => { e with meleeSpeed := e.meleeSpeed + 0.03 }"),
 ("prefix-69-as-double", Q, "| 69 => damage 0.01", "| 69 => damage 0.0100001"),
 ("no-defense", Q, "statDefense := e.statDefense + info.defense, lifeRegen", "statDefense := e.statDefense, lifeRegen"),
 ("no-item-life-regen", Q, "lifeRegen := e.lifeRegen + info.lifeRegen", "lifeRegen := e.lifeRegen"),
 ("shield-flag-ignored", Q, "hasRaisableShield := e.hasRaisableShield || info.shield }", "hasRaisableShield := e.hasRaisableShield }"),
 ("hermes-speed-five", Q, "| 54 => some fun e => { e with accRunSpeed := 6 }", "| 54 => some fun e => { e with accRunSpeed := 5 }"),
 ("spectre-rockets-one", Q, "{ e with accRunSpeed := 6, rocketBoots := 2 }", "{ e with accRunSpeed := 6, rocketBoots := 1 }"),
 ("starpower-twenty", Q, "| 111 => some fun e => { e with statManaMax2 := e.statManaMax2 + 40 }", "| 111 => some fun e => { e with statManaMax2 := e.statManaMax2 + 20 }"),
 ("horseshoe-no-fall-flag", Q, "| 158 => some fun e => { e with noFallDmg := true, hasLuck_LuckyHorseshoe := true }", "| 158 => some fun e => { e with hasLuck_LuckyHorseshoe := true }"),
 ("aglet-ten", Q, "| 285 => some fun e => { e with moveSpeed := e.moveSpeed + 0.05 }", "| 285 => some fun e => { e with moveSpeed := e.moveSpeed + 0.1 }"),
 ("aglet-added-in-double", Q, "| 285 => some fun e => { e with moveSpeed := e.moveSpeed + 0.05 }", "| 285 => some fun e => { e with moveSpeed := (e.moveSpeed.toFloat + 0.05).toFloat32 }"),
 ("apply-ignores-start", Q, "  let mut e := start\n", "  let mut e := reset equipment context\n"),
 ("anklet-multiplies", Q, "| 212 => some fun e => { e with moveSpeed := e.moveSpeed + 0.1 }", "| 212 => some fun e => { e with moveSpeed := e.moveSpeed * 1.1 }"),
 ("claws-ten", Q, "meleeSpeed := e.meleeSpeed + 0.12 }", "meleeSpeed := e.meleeSpeed + 0.1 }"),
 ("spikes-do-not-stack", Q, "{ e with spikedBoots := e.spikedBoots + 1 }", "{ e with spikedBoots := 1 }"),
 ("natures-gift-adds", Q, "{ e with manaCost := e.manaCost - 0.06 }", "{ e with manaCost := e.manaCost + 0.06 }"),
 ("frog-leg-fall-five", Q, "extraFall := e.extraFall + 10 }", "extraFall := e.extraFall + 5 }"),
 ("diving-helmet-flag-missing", Q, "| 268 => some fun e => { e with accDivingHelm := true }", "| 268 => some fun e => e"),
 ("luck-for-other-players", Q, "if context.localPlayer && e.hasLuck_LuckyHorseshoe then", "if e.hasLuck_LuckyHorseshoe then"),
 ("luck-three-percent", Q, "equipmentBasedLuckBonus := e.equipmentBasedLuckBonus + 0.05 }", "equipmentBasedLuckBonus := e.equipmentBasedLuckBonus + 0.03 }"),
 ("wood-set-two", Q, '| "Wood" => some fun e => { e with statDefense := e.statDefense + 1 }', '| "Wood" => some fun e => { e with statDefense := e.statDefense + 2 }'),
 ("metal-tier1-three", Q, '| "MetalTier1" => some fun e => { e with statDefense := e.statDefense + 2 }', '| "MetalTier1" => some fun e => { e with statDefense := e.statDefense + 3 }'),
 ("metal-tier2-two", Q, '| "MetalTier2" => some fun e => { e with statDefense := e.statDefense + 3 }', '| "MetalTier2" => some fun e => { e with statDefense := e.statDefense + 2 }'),
 ("platinum-three", Q, '| "Platinum" => some fun e => { e with statDefense := e.statDefense + 4 }', '| "Platinum" => some fun e => { e with statDefense := e.statDefense + 3 }'),
 ("pumpkin-misses-minions", Q, "rangedDamage := e.rangedDamage + 0.1, minionDamage := e.minionDamage + 0.1 }", "rangedDamage := e.rangedDamage + 0.1 }"),
 ("cactus-no-thorns", Q, '| "Cactus" => some fun e => { e with cactusThorns := true }', '| "Cactus" => some fun e => e'),
 ("set-lookup-head-only", Q, "((containing head).find? complete <|> (containing body).find? complete)", "((containing head).find? complete)"),
 ("set-needs-every-part", Q, "(h == 0 || h == head.toNat) &&", "(h == head.toNat) &&"),
 ("set-ignores-legs", Q, "&& (l == 0 || l == legs.toNat)", ""),
 ("set-lists-as-head-only", Q, "    Tables.sets.filter (fun set => set.1 == type.toNat) ++ Tables.sets.filter (fun set => set.2.1 == type.toNat) ++\n      Tables.sets.filter (fun set => set.2.2.1 == type.toNat)", "    Tables.sets.filter (fun set => set.1 == type.toNat)"),
 ("set-benefit-not-applied", Q, "    | some effect => e := effect e\n    | none => e := { e with unsupported := e.unsupported.push { slot := none", "    | some _ => pure ()\n    | none => e := { e with unsupported := e.unsupported.push { slot := none"),
 ("share-without-favourite", Q, "fun candidate => !candidate.isAir && candidate.favorited with", "fun candidate => !candidate.isAir with"),
 ("share-over-own-item", Q, "  if !own.isAir then (own, none)\n  else\n    match equipment.loadouts.findSome?", "  if false then (own, none)\n  else\n    match equipment.loadouts.findSome?"),
 ("share-ignores-vanity-copy", Q, "    else some !((List.range 3).any fun k => !(equipment.armor[10 + k]!).isAir && (equipment.armor[10 + k]!).item == item)", "    else some true"),
 ("share-ignores-dual-equip", Q, "    else if dualEquip[item.toNat]?.getD false then some true\n", ""),
 ("share-any-kind", Q, "    if !kind then some false\n    else if dualEquip", "    if false then some false\n    else if dualEquip"),
 ("share-accessories-silently", Q, "      if slot ≥ 3 then\n        (own, some {", "      if slot ≥ 30 then\n        (own, some {"),
 ("extra-slot-count-ignores-mode", Q, "extraAccessorySlots := if equipment.extraAccessory && (context.expertMode || context.gameMenu) then 1 else 0 }", "extraAccessorySlots := if equipment.extraAccessory then 1 else 0 }"),
 ("mana-base-twenty", Q, "statLifeMax2 := context.statLifeMax, statManaMax2 := context.statManaMax,", "statLifeMax2 := context.statLifeMax, statManaMax2 := 20,"),
 ("life-base-hundred", Q, "statLifeMax2 := context.statLifeMax, statManaMax2 := context.statManaMax,", "statLifeMax2 := 100, statManaMax2 := context.statManaMax,"),
 ("run-speed-base-zero", Q, "accRunSpeed := context.accRunSpeed\n", "accRunSpeed := 0\n"),
 ("functional-ignores-slot-lock", Q, "    if !slotUsable equipment context slot then continue\n    let item := worn[slot]!", "    let item := worn[slot]!"),
 ("grant-ignores-slot-lock", Q, "if item.isAir || !slotUsable equipment context slot then continue", "if item.isAir then continue"),
 ("plain-table-not-trusted", Q, "(plainItems[item.toNat]?.getD false) || genericOnly item", "genericOnly item"),
 ("unsupported-never-reported", Q, "    if !supported item.item then\n", "    if false then\n"),
 ("unknown-set-silently-ignored", Q, "    | none => e := { e with unsupported := e.unsupported.push { slot := none, reason := s!\"ArmorSetBonus {name}\" } }", "    | none => pure ()"),
 # ---- generated tables ----
 ("table-copper-helmet-defense", TB, "(89, 1, 0, 1)", "(89, 2, 0, 1)"),
 ("table-band-of-regeneration", TB, "(49, 0, 2, 8)", "(49, 0, 1, 8)"),
 ("table-gold-set-is-tier1", TB, "(92, 83, 79, ", "(92, 83, 78, "),
 ("table-shield-of-cthulhu-plain", TB, "def plain : Array Nat := #[\n    ", "def plain : Array Nat := #[\n    3097, "),
 ("table-dual-equip-empty", TB, "def dualEquipArmor : Array Nat := #[205, 4955, 5004]", "def dualEquipArmor : Array Nat := #[]"),
]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(args, log):
    r = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=1800)
    text = r.stdout + r.stderr
    Path(log).write_text(text)
    first = next((l for l in text.splitlines() if l.startswith(("uncaught exception", "FIRST DIFFERENCE"))), "")
    return r.returncode, first[:300]


def one(name, module, old, new):
    d = ROOT / "controls" / name
    d.mkdir(parents=True, exist_ok=True)
    source = (BASE / (module.replace(".", "/") + ".lean")).read_text()
    assert source.count(old) == 1, (name, source.count(old))
    mutated = d / "src" / (module.replace(".", "/") + ".lean")
    mutated.parent.mkdir(parents=True, exist_ok=True)
    mutated.write_text(source.replace(old, new))
    record = dict(name=name, module=module, old=old, new=new, sourceSha256=sha(mutated), runs=[])
    replays = [("CodecReplay", "codec")] if module == F else [("EffectsReplay", "effects")]
    detected = False
    for replay, base in replays:
        ok, what = build_replay.build(d / replay.lower(), ROOT / (replay + ".lean"), {module: mutated}, share=ROOT / "build" / base)
        if not ok:
            record["runs"].append(dict(replay=replay, built=False, stage=what))
            continue
        if replay == "CodecReplay":
            steps = [("decode", [what, "decode", CODEC, d / "lean-written.json"]), ("verify", [what, "verify", CODEC, READBACK])]
        else:
            steps = [("effects", [what, ROOT / "scenarios.json", EFFECTS])]
        for step, args in steps:
            code, first = run(args, d / f"{replay}.{step}.log")
            record["runs"].append(dict(replay=replay, step=step, built=True, binarySha256=sha(what), exit=code, first=first))
            detected = detected or code != 0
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
              "|", "; ".join(x.get("first", x.get("stage", ""))[:100] for x in r["runs"] if x.get("first") or x.get("stage")), flush=True)
    if wanted:
        # a rerun of single cases replaces their entries in the recorded results
        path = ROOT / "controls" / "results.json"
        old = json.loads(path.read_text())
        by = {r["name"]: r for r in results}
        path.write_text(json.dumps([by.get(r["name"], r) for r in old], indent=1) + "\n")
    if not wanted:
        (ROOT / "controls" / "results.json").write_text(json.dumps(results, indent=1) + "\n")
        print(sum(r["detected"] for r in results), "/", len(results), "detected;", sum(not r["allBuilt"] for r in results), "build failures")
