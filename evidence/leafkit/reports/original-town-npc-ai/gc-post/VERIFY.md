# leafkit verify: .lake/original-town-npc-ai — **ACCEPT-WITH-NOTES**

format leafkit/1, 2026-11-21T00:18:14, 244 s

1. Hashes: 519 checked (dependency/ok 9, evidence/archived 44, evidence/ok 460, formal/ok 1, toolchain/ok 5); 34 unbound values; manifests RELEASE.json, source-sha256.json, .lake/original-town-npc-ai/builds/b2/receipt.json.
   - gc: 394 file(s) packed in 4 chunk(s) (.lake/original-town-npc-ai/gc/GC-20261121-001734.json); 44 bound hash(es) matched through that manifest
2. Replay: arm64 PASS (PASS boundary Lean4Terria.OriginalTownNpcAI.Boundary.attack 10 4, boundary Lean4Terria.OriginalTownNpcAI.Bound, 1 claimed lines); x86_64 PASS (PASS boundary Lean4Terria.OriginalTownNpcAI.Boundary.attack 10 4, boundary Lean4Terria.OriginalTownNpcAI.Bound, 1 claimed lines)
3. Controls: 67 mutants {'DETECTED': 64, 'SURVIVED': 2, 'HOLE': 1}; re-ran 6: walk-overspeed-x-only SURVIVED->SURVIVED (from gc archive), walk-turn-localAI3 SURVIVED->SURVIVED (from gc archive), danger-range-200 HOLE->SURVIVED (from gc archive), walk-speed-max DETECTED->DETECTED (from gc archive), danger-flee-wait DETECTED->DETECTED (from gc archive), emote-talk-frame-16 DETECTED->DETECTED (from gc archive)
   - equivalent `walk-overspeed-x-only`: inside `if velocity.y == 0` the only binary32 values equal to zero are +0/-0, and ±0 * 0.8f keeps the bits, so dropping `* 0.8` on y stores the same state (IL_2 — CHECK rc 0: == bits(-0.0) == 0x80000000
PASS nonzero subnormal / normal / NaN patterns are not zero
OK
   - equivalent `walk-turn-localAI3`: dead store: the turn at the remembered x stores localAI[3] = V_78 (180) and the next statement (IL_2a90 → IL_2ad6, not drowning) overwrites localAI[3] = -1f; th — CHECK rc 0: stops at the liquid boundary before the turn
PASS mutant changes only the dead constant
OK
   - tier `float`: met (67 controls, categories {'boundary': 13, 'constant': 34, 'flag': 11, 'float': 5, 'order': 8}, arches ['arm64', 'x86_64'])
4. Scan: 0 hard hits; notes comment-marker 6, Float64 9; allowlisted 1

## Declared coverage holes (survive; not equivalent)
- `danger-range-200`: UNREACHABLE in scope. AI_007 IL_13b2..13d1: V_19 = 200f only when NPCID.Sets.DangerDetectRange[type] == -1. The formal update accepts only townNPC && aiStyle == 7 && !unsupportedType; per the native t

## Notes
- replay arm64 reports refusals/skips: PASS boundary Lean4Terria.OriginalTownNpcAI.Boundary.attack 10 7, boundary Lean4Terria.OriginalTownNpcAI.Boundary.attack 12 1, boundary Lean
- replay x86_64 reports refusals/skips: PASS boundary Lean4Terria.OriginalTownNpcAI.Boundary.attack 10 7, boundary Lean4Terria.OriginalTownNpcAI.Boundary.attack 12 1, boundary Lean
- scan comment-marker: 6 (e.g. Lean4Terria/OriginalTownNpcAI.lean:28: ## Boundaries (`Stop.boundary`; the caller must then run the original for this fr)
- scan Float64: 9 (e.g. Lean4Terria/OriginalTownNpcAI.lean:208: frameCounter : Float := 0)
