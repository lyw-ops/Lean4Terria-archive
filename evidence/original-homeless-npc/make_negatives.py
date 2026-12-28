"""Writes negatives.json (leafkit/1) from the 66 legacy controls in controls.py (same old/new texts; each must occur once in the formal
source) plus two float-specific ones. Kinds follow leafkit's categories (branch compare boundary constant order state flag arith float callee)."""
import ast, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
src = (ROOT / "controls.py").read_text(); i = src.index("CASES = ["); j = src.index("\n]\n", i) + 3
cases = ast.literal_eval(src[i + len("CASES = "):j])
KIND = {  # by name; default by pattern below
 "unspawn-center-off": "arith", "screen-safe-range-y": "constant", "screen-width": "constant", "attempt-threshold-19": "boundary", "attempt-margin-zero": "boundary",
 "attempts-29": "constant", "search-ring-from-21": "boundary", "search-sides-swapped": "order", "search-top-clamp": "boundary", "search-bottom-clamp-missing": "float boundary",
 "search-liquid-two-rows": "boundary", "search-solid-rect-two-rows": "boundary", "search-bounds-eleven": "boundary", "scan-two-rows-above": "boundary", "scan-left-nine": "boundary",
 "scan-right-nine": "boundary", "scan-no-platform-ground": "branch", "newnpc-pet-draws-two": "constant", "newnpc-one-draw": "arith", "newnpc-worthy-draw-missing": "arith",
 "announcement-draw-missing": "state", "announcement-range": "constant", "birth-direction-swapped": "order", "birth-type-merchant": "constant", "birth-slot-zero": "state",
 "boundary-town-spawn-timeout": "constant", "boundary-spawned-keeps-before-stream": "state", "boundary-spawned-ignores-timeout": "state", "boundary-spawned-continues": "branch",
 "no-pick-draw": "state", "candidate-old-man": "flag", "any-homeless-counts-truffle": "flag", "any-homeless-skip-guide": "flag", "homed-includes-old-man": "flag", "homed-includes-merchant368": "flag",
 "prioritized-inactive-counts": "flag", "housed-slot-from-zero": "arith", "housed-room-state-dropped": "state", "housed-bestxy-not-staged": "state",
 "housed-event-ignored": "flag", "housed-new-npc-category-zero": "state", "housed-donor-category-zero": "state", "housed-new-npc-not-homeless": "flag",
 "housed-donors-townnpc-false": "flag", "housed-donors-homeless-false": "flag", "unspawn-clear-needs-all-three": "compare", "unspawn-ignores-townnpc": "flag",
 "unspawn-never-clears": "branch", "unspawn-ignores-sight": "branch", "search-ignores-players": "branch", "spawn-night-allowed": "branch", "spawn-invasion-ignored": "branch",
}
def kind(n):
    if n in KIND: return KIND[n]
    if n.startswith("gates-open"): return "branch"
    if n.startswith("housed-quickfind"): return "state"
    if n.endswith("-ignored") or "-no-" in n or n.endswith("-ignored"): return "branch"
    return "branch"
WHY = {"announcement-range": "Next(6) vs Next(5): same single sample, but a different HomelessArrived_<variant> key for many samples (the probe records the broadcast key)",
       "housed-new-npc-category-zero": "the new NPC's own housing category (1 for a pet) is read only when another NPC's home equals the best spot",
       "housed-new-npc-not-homeless": "QuickFindHome writes `homeless` of the new NPC on every path, so its input value is never read",
       "housed-event-ignored": "QuickFindHome's NotifyProgressionEvent(8) (the probe records every progression event)"}
muts = [dict(name=n, kind=kind(n), why=WHY.get(n, "legacy control " + n + " (controls.py)"), old=o, new=w) for n, o, w in cases]
muts += [dict(name="float-surface-strict", kind="float compare", why="the spawn search needs spawnY <= worldSurface (a Float compare); strict < drops the equal case",
              old="if (Float.ofInt spawnY) ≤ w.worldSurface then", new="if (Float.ofInt spawnY) < w.worldSurface then"),
         dict(name="float-bottom-le", kind="float boundary", why="the scan runs while y < bottom (Float); <= scans one more row",
              old="while Float.ofInt y < bottom do", new="while Float.ofInt y ≤ bottom do")]
muts += [dict(name="announce-key-homeless-ignored", kind="branch", why="the arrival key depends on `homeless` after QuickFindHome (HasArrived when it found a room)",
              old="if b.homeless then \"Announcement.HomelessArrived_\" ++ toString b.announcement else \"Announcement.HasArrived\"",
              new="\"Announcement.HomelessArrived_\" ++ toString b.announcement"),
         dict(name="unspawn-key-misc34", kind="constant", why="UnspawnHomelessNPC broadcasts Lang.misc[35]; misc[34] is another line",
              old="def unspawnAnnouncementKey : String := \"LegacyMisc.35\"", new="def unspawnAnnouncementKey : String := \"LegacyMisc.34\"")]
(ROOT / "negatives.json").write_text(json.dumps(dict(mutants=muts), indent=1, ensure_ascii=False) + "\n")
print(len(muts))
