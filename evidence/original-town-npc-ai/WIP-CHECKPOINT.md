# OriginalTownNpcAI — WIP checkpoint (2026-11-20, paused by Root/user instruction)

## Where it stands
- Formal source: `Lean4Terria/OriginalTownNpcAI.lean` (single file). Build `builds/b1` replay sha256
  00b00794f09f98ca814814c8c3aa27e6d6063193310f49f7a649e6101ab9c09e (built from the current source; dev build identical).
  Source sha256: 29e36290ecb5a3bcfb8a5d210a52cb864caee68afee010a0c45efc7bd5bfa51e.
- Captures (pinned in leaf.json): `captures/main-arm64-20261120-111240`, `captures/main-x86_64-20261120-111535`,
  168 cases, corpora byte-identical (sha256 83f5bba25586fd2e7e4fbd06e2a7ff396a15e157044adca8de90c33d96e35dea).
- `leafkit replay . b1`: both PASS — 155 frame cases, 209,807 frames (45 NPC fields + Main.rand + NPC.gravity + door
  tiles per frame), 12 nurse-heal cases (9 paid, 3 refused), survey; boundaries: attack 10 ×7, 12 ×1, 15 ×1,
  emote ×5, hurt ×1 (attack boundaries checked against the native ai[0] of the same frame).
- Negatives `negatives.json` (67 mutants): run `n1` started with `-j 3` and FAILED (exit 1) — the disk filled up
  during the run (ENOSPC on the system volume). Results in `negatives/n1/` are partial / unknown.

## Transcribed
UpdateNPC frame wrapper (town), AI_007_TownEntities non-attack states (idle, walk, doors, jumps, ledge/stuck, home
pull, teleport home, resting spot/chairs, danger scan and flight, talked-to, pause, sit, talk, NPC chats/games start,
furniture, nurse-heal and attack starts as boundaries), town UpdateCollision, town FindFrame (emote frames are
boundaries), WorldGen.OpenDoor/CloseDoor (genRand == Main.rand), Shop button table, Nurse heal
(GetNurseHealCost, NPCChatText_DoNurseHeal, BuyItem via OriginalMerchantShop, DelBuff, HealEffect).

## IL folding tool (reusable)
`tools/IlFlat.cs` (Cecil; records call arity/`this`), `tools/ilflat.py Terraria.Type.Method` → `il/flat-*.txt`,
`tools/fold.py il/flat-X.txt [overload]` → one statement per line (symbolic stack). `tools/joinbraces.py` fixes Lean
4.35 multi-line struct literals. Folded listings are in `il/fold-*.txt`.

## Remaining
1. Free disk space, then rerun `../leafkit/leafkit negatives . n2 -j 2` (n1 is unusable); close or declare any
   survivors in leaf.json `equivalent`.
2. `../leafkit/leafkit release . --build b1 --negatives n2`, then `../leafkit/leafkit verify .`.
3. Optional follow-ups: PickNPCEmote (emote boundary), party dance, hostile-hit HitEffect for non-Guide types,
   liquids/swimming, pets and town slimes.
4. Disk: my superseded debug captures are gzip'd in `failed-captures/` (~116 MB); `builds/dev` duplicates `builds/b1`.
- 2026-11-20 stop point: negatives n1 aborted by ENOSPC (no process still running); waiting for Root.

## 2026-11-20 23:2x update (Sonnet session town-ai-homeless, stopped at ~40% context)
- n2 finished: 46 DETECTED / 21 SURVIVED (no BUILD-FAILED / NOT-APPLIED). The 21 survivors are declared as `holes` in leaf.json (coverage gaps, reasons there).
- `release . --build b1 --negatives n2` wrote RELEASE.json; `verify` = INCOMPLETE only because tier float needs ≥2 float-kind controls (had 1).
- Fix applied: negatives.json kinds of walk-speed-max, walk-accel, gravity-floor-quarter, hit-above-001 now "… float"; full rerun `negatives . n3 -j 3`
  started 23:2x (log negatives-n3.log; ~60–80 min under load). NEXT: when negatives/n3/results.json exists:
  `../leafkit/leafkit release . --build b1 --negatives n3` then `../leafkit/leafkit verify .` (expect ACCEPT-WITH-NOTES; verify itself takes ~20 min:
  it reruns the survivors). If a hole turns out DETECTED in n3 delete it from `holes`. Then 6.5 cleanup (negatives/n1,n2 are rebuildable; builds/dev duplicates b1; failed-captures 116 MB gz = my superseded debug captures).

## 2026-11-20 23:5x update (Opus session taking over from town-ai-homeless)
- n3 had finished (46/21, same as n2). Root rejected the 21 holes; new targeted corpus `extra` (gen_extra.py, 122 cases,
  captures pinned: extra-arm64-20261120-234357, extra-x86_64-20261120-234853, byte-identical). Probe: optional tile shape
  (column 7) and NPC breath; Replay.lean: tile shape + `.gz` streaming. Build `b2` (formal source unchanged) PASS on both.
- Screening runs s1..s4 (`--only`): 18 of the 21 now DETECTED. Left: equivalent `walk-overspeed-x-only`,
  `walk-turn-localAI3` (checks/ scripts), hole `danger-range-200` (unreachable, checks/danger_range_default_unreachable.py).
- Superseded iteration captures moved to superseded-captures/. NEXT: full `negatives . n4 -j 3` (running), then
  `release . --build b2 --negatives n4`, `verify .`, 6.5 cleanup (gc; n1..n3, s1..s4 rebuildable).
- 2026-11-21 00:4x RELEASED: n4 64/67 DETECTED, 2 equivalent (checked), 1 hole (unreachable, checked); release b2+n4;
  verify ACCEPT-WITH-NOTES before and after gc/cleanup. Data assessment in DATA-ASSESSMENT.md.
