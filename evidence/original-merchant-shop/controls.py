"""Negative controls for OriginalMerchantShop: one text edit of the formal source per case, elaborated, compiled and linked into
controls/<name>/, then run against the native captures. A build failure is listed and never counted as a detection.
usage: controls.py [name ...]"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, json, subprocess, sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import build_replay
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
M = "Lean4Terria.OriginalMerchantShop"
DIRS = dict(survey="survey-txhbmeh2", stock="stock-ylw8k74y", add="add-xvst_cuy", price="price-_mpbjfmp", buy="buy-2_rmwvdj")
import os
def pick(prefix, need):
    return next(d for d in sorted(os.listdir(ROOT)) if d.startswith(prefix) and (ROOT / d / need).exists())
DIRS.update(sell=pick("sell-", "native.json"), mood=pick("mood-", "mood-scenarios.json"), npc=pick("npcinfo-", "native.json"), coins=pick("coins-", "native.json"), sort=pick("sort-", "native.json"))
CASES = [
 ("pylon-universal-below-surface", "else if !belowSurface then ids := ids.push 4876", "else if belowSurface then ids := ids.push 4876"),
 ("beach-pylon-and", "beach := beach || (outerX", "beach := beach && (outerX"),
 ("hasitem-all-slots", "(viewer.inventory.toList.take 58).any fun", "viewer.inventory.toList.any fun"),
 ("stock-188-on-bloodmoon", "if w.hardMode then ids := ids.push 188", "if w.bloodMoon then ids := ids.push 188"),
 ("stock-4388-ignores-remix", "if w.notTheBeesWorld && !w.remixWorld then ids := ids.push 4388", "if w.notTheBeesWorld then ids := ids.push 4388"),
 ("stock-not-marked-shop-item", "slots := slots.modify k fun item => { item with isAShopItem := true }", "slots := slots"),
 ("stock-930-any-slot", "if (v.inventory.toList.take 58).any fun (t, _) => t == 930", "if v.inventory.any fun (t, _) => t == 930"),
 ("add-merges-non-buyonce", "if slot.buyOnce && slot.canStack item then", "if slot.canStack item then"),
 ("add-keeps-favorited", "{ item with favorited := false, buyOnce := true, stack := remaining }", "{ item with buyOnce := true, stack := remaining }"),
 ("add-forty-slots", "while j < 39 && remaining > 0 do", "while j < 40 && remaining > 0 do"),
 ("price-discount-75", "(Float32.ofInt buy * 0.8).toInt32.toInt", "(Float32.ofInt buy * 0.75).toInt32.toInt"),
 ("price-buyonce-multiplies", "(toInt32Round (Float32.ofInt buy / adjustment), toInt32Round (Float32.ofInt sell / adjustment))", "(toInt32Round (Float32.ofInt buy * adjustment), toInt32Round (Float32.ofInt sell / adjustment))"),
 ("price-no-minimum-one", "let buy := if item.buyOnce && value != 0 && buy < 1 then 1 else buy", "let buy := buy"),
 ("price-sell-multiplies", "else (toInt32Round (Float32.ofInt buy * adjustment), toInt32Round (Float32.ofInt sell / adjustment))", "else (toInt32Round (Float32.ofInt buy * adjustment), toInt32Round (Float32.ofInt sell * adjustment))"),
 ("round-half-up", "  else if (lower / 2).floor * 2 == lower then lower else lower + 1\n\nprivate def toInt32Round", "  else lower + 1\n\nprivate def toInt32Round"),
 ("coins-gold-thousand", "| 73 => s.stack * 10000", "| 73 => s.stack * 1000"),
 ("coins-cap-exclusive", "if total ≥ 9999999999 then", "if total > 9999999999 then"),
 ("buy-no-initial-sort", "st := { st with empties := st.empties.set! 0 (sortY st.empties[0]!) }", "st := st"),
 ("buy-no-final-sort", "st := { st with empties := st.empties.map sortY }", "st := st"),
 ("buy-change-wrong-coin", "(slotOf st.lists p).type.toNat == 74 - d2 && (slotOf st.lists p).stack ≥ 1", "(slotOf st.lists p).type.toNat == 73 - d2 && (slotOf st.lists p).stack ≥ 1"),
 ("buy-no-restore", "for (p, item) in st.backups do lists := setSlot lists p item", "for (_, _) in st.backups do lists := lists"),
 ("buy-backup-first-only", "| some k => { st with backups := st.backups.set! k (p, item) }", "| some _ => st"),
 ("buy-ammo-slots-count", "let ignore : List Nat := if i == 0 then [58, 57, 56, 55, 54] else []", "let ignore : List Nat := []"),
 ("buy-empties-ascending", "let j := slots.size - 1 - k", "let j := k"),
 ("buy-bank-list-ignored", "if bank ≥ 1 && bank ≤ 4 && st.empties[bank]!.size > 0 then bank else 0", "0"),
 ("sell-unit-quarter", "let unit := max 1 (sell / 5)", "let unit := max 1 (sell / 4)"),
 ("sell-no-memo-bonus", "if amount > 0 then total := total + (buy - unit) * (min amount item.stack)", "if amount > 1000000000 then total := total"),
 ("sell-no-docoins", "total := total - value\n              inv := doCoins inv i", "total := total - value"),
 ("sell-no-restore", "for i in [:58] do inv := inv.set! i backup[i]!", "for i in [:58] do inv := inv"),
 ("docoins-at-99", "if it.stack == 100 && (it.type == 71", "if it.stack == 99 && (it.type == 71"),
 ("mood-far-home-100", "> mf 1123024896 then\n    adj := mf 1148846080", "> mf 1120403456 then\n    adj := mf 1148846080"),
 ("mood-near-radius-30", "if d < mf 1103626240 then", "if d < mf 1106247680 then"),
 ("mood-crowd-from-4", "for _ in [3:near] do adj := adj * mf 1065772646", "for _ in [4:near] do adj := adj * mf 1065772646"),
 ("mood-lovespace-one", "if near ≤ 2 && far < 4 then", "if near ≤ 1 && far < 4 then"),
 ("mood-forest-like-missing", "else if inForest then adj := adj * mf 1064346583", "else if inForest then adj := adj"),
 ("mood-desert-hate", "if zones.desert then adj := adj * mf 1065856532", "if zones.desert then adj := adj * mf 1066359849"),
 ("mood-taxcollector-like", "if byType[441]! then adj := adj * mf 1065856532", "if byType[441]! then adj := adj * mf 1064346583"),
 ("mood-angler-missing", "if byType[369]! then adj := adj * mf 1066359849", "if byType[369]! then adj := adj"),
 ("mood-limit-two", "let x := if x > mf 1069547520 then mf 1069547520 else x", "let x := if x > mf 1073741824 then mf 1073741824 else x"),
 ("mood-dungeon-not-evil", "(zones.corrupt || zones.crimson || zones.dungeon)", "(zones.corrupt || zones.crimson)"),
 ("mood-remix-continues", "if remixWorld then return adj", "if false then return adj"),
 ("mood-categories-ignored", "!(keeper.housingCategory != other.housingCategory)", "true"),
 ("sort-heap-fallback-unsorted", "else if depth == 0 then (heapSort a lo size, true)", "else if depth == 0 then (a, true)"),
 ("sort-heap-child-tie", "if child < n && cmpY a[lo + child - 1]! a[lo + child]! < 0 then child := child + 1", "if child < n && cmpY a[lo + child - 1]! a[lo + child]! ≤ 0 then child := child + 1"),
 ("mood-princess-missing", "if byType[663]! then adj := adj * mf 1064346583", "if byType[663]! then adj := adj"),
]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def one(name, old, new):
    d = ROOT / "controls" / name; d.mkdir(parents=True, exist_ok=True)
    src = (BASE / (M.replace(".", "/") + ".lean")).read_text()
    if src.count(old) != 1:
        return dict(name=name, error=f"pattern count {src.count(old)}", allBuilt=False, detected=False)
    m = d / "src" / (M.replace(".", "/") + ".lean"); m.parent.mkdir(parents=True, exist_ok=True); m.write_text(src.replace(old, new))
    ok, what = build_replay.build(d / "replay", ROOT / "ShopReplay.lean", {M: m}, share=ROOT / "build-replay")
    rec = dict(name=name, old=old, new=new, sourceSha256=sha(m), allBuilt=ok)
    if not ok:
        rec.update(stage=what, detected=False); return rec
    D = DIRS
    args = [what, f"{ROOT/D['survey']}/native.json", f"{ROOT/D['stock']}/stock-scenarios.json", f"{ROOT/D['stock']}/native.json",
            f"{ROOT/D['add']}/add-scenarios.json", f"{ROOT/D['add']}/native.json", f"{ROOT/D['price']}/price-scenarios.json", f"{ROOT/D['price']}/native.json",
            f"{ROOT/D['buy']}/buy-scenarios.json", f"{ROOT/D['buy']}/native.json", f"{ROOT/D['sell']}/sell-scenarios.json", f"{ROOT/D['sell']}/native.json",
            f"{ROOT/D['mood']}/mood-scenarios.json", f"{ROOT/D['mood']}/native.json", f"{ROOT/D['npc']}/native.json",
            f"{ROOT/D['coins']}/coins-scenarios.json", f"{ROOT/D['coins']}/native.json",
            f"{ROOT/D['sort']}/sort-scenarios.json", f"{ROOT/D['sort']}/native.json"]
    r = subprocess.run(args, capture_output=True, text=True, timeout=3000); text = r.stdout + r.stderr
    (d / "replay.log").write_text(text)
    first = next((l for l in text.splitlines() if l.startswith("FIRST DIFFERENCE")), "")
    rec.update(binarySha256=sha(what), exit=r.returncode, first=first[:300], detected=r.returncode != 0)
    return rec
if __name__ == "__main__":
    wanted = set(sys.argv[1:]); todo = [c for c in CASES if not wanted or c[0] in wanted]
    with ThreadPoolExecutor(4) as ex:
        out = list(ex.map(lambda c: one(*c), todo))
    for r in out:
        print(r["name"], "BUILT" if r["allBuilt"] else "BUILD-FAILED", "DETECTED" if r["detected"] else "not detected", "|", r.get("first", r.get("stage", r.get("error", "")))[:130], flush=True)
    if not wanted:
        (ROOT / "controls" / "results.json").write_text(json.dumps(out, indent=1) + "\n")
        print(sum(r["detected"] for r in out), "/", len(out), "detected;", sum(not r["allBuilt"] for r in out), "build failures")
