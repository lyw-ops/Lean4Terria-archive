"""Negative controls: each mutant is one meaningful branch/order/constant error in OriginalPlayerArrows.lean.

    python3 -I controls.py NATIVE.json RUN_NAME

For every mutant: write controls/RUN_NAME/<name>/OriginalPlayerArrows.lean (the replacement must apply exactly
once), build it privately with `private_build.py --module-source`, run the replay on NATIVE.json and record
DETECTED (replay failed, message kept) / SURVIVED (replay passed) / BUILD-FAILED. Results:
controls/RUN_NAME/results.json. Nothing is deleted.
"""
import hashlib, json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
MODULE = REPO / 'Lean4Terria/OriginalPlayerArrows.lean'
native, run = sys.argv[1], sys.argv[2]

M = [
 ('no-hit-particle-draws', 'direction 2 step.random step.text ctx.shooter.luck', 'direction 0 step.random step.text ctx.shooter.luck'),
 ('crit-strict-less', 'let critChance := ctx.shooter.rangedCrit +', 'let critChance := -1 + ctx.shooter.rangedCrit +'),
 ('luck-ignored', 'direction 2 step.random step.text ctx.shooter.luck', 'direction 2 step.random step.text 0'),
 ('crit-roll-shifted', 'direction 2 step.random step.text ctx.shooter.luck', 'direction 1 ((step.random.next 0 1).2) step.text ctx.shooter.luck'),
 ('immune-respected', 'if npc.active && npc.life > 0 && !npc.friendly', 'if npc.immune == 0 && npc.active && npc.life > 0 && !npc.friendly'),
 ('features-not-marked', 'features := step.arrow.features ||| 3', 'features := step.arrow.features'),
 ('npcProj-sentinel-owner', 'fromPlayer := step.arrow.owner, gore', 'fromPlayer := 255, gore'),
 ('penetrate-not-spent', 'penetrate := step.arrow.penetrate - 1,', 'penetrate := step.arrow.penetrate,'),
 ('targets-high-slot-first', 'for slot in [:targets.size] do\n    let some target := targets[slot]! | continue',
     'for k in [:targets.size] do\n    let slot := targets.size - 1 - k\n    let some target := targets[slot]! | continue'),
 ('allocate-last-free', '  match (List.range maxProjectiles).find? (fun i => !(slots.getD i {}).active) with',
     '  match (List.range maxProjectiles).reverse.find? (fun i => !(slots.getD i {}).active) with'),
 ('oldest-takes-last-tie', '!s.netImportant && s.timeLeft < least', '!s.netImportant && s.timeLeft ≤ least'),
 ('oldest-ignores-netImportant', '!s.netImportant && s.timeLeft < least', 's.timeLeft < least'),
 ('oldest-none-999', '  let mut best := maxProjectiles\n', '  let mut best := maxProjectiles - 1\n'),
 ('generation-not-incremented', '  let g := generationBefore + 1\n', '  let g := generationBefore\n'),
 ('clamp-vy-symmetric', 'v.y ≥ 16 || v.y < -16', 'v.y ≥ 16 || v.y ≤ -16'),
 ('clamp-none', 'velocity := clampVelocity launch.velocity', 'velocity := launch.velocity'),
 ('gravity-from-14', 'let vy := if age ≥ 15 then', 'let vy := if age ≥ 14 then'),
 ('tile-roll-missing', 'step := kill { step with random := (step.random.next 0 3).2 } .tile', 'step := kill step .tile'),
 ('kill-dust-9', 'typeId := 7 } 10', 'typeId := 7 } 9'),
 ('recovery-wooden-arrow', 'def recoveryRequests (_ : Step) : Array OriginalItems.Drop := #[]',
     'def recoveryRequests (s : Step) : Array OriginalItems.Drop :=\n  if s.ended == some .tile then #[{ stack := { item := 40, count := 1 }, position := s.arrow.position, velocity := ⟨0, 0⟩ }] else #[]'),
 ('expiry-before-hit', '''  if let some (slot, target) := firstTarget targets step.arrow then
    step := hitNpc ctx step slot target
  if step.text.boundary.isSome then return step
  step := { step with arrow := { step.arrow with timeLeft := step.arrow.timeLeft - 1 } }
  if step.arrow.timeLeft == 0 then return kill step .expired''', '''  step := { step with arrow := { step.arrow with timeLeft := step.arrow.timeLeft - 1 } }
  if step.arrow.timeLeft == 0 then return kill step .expired
  if let some (slot, target) := firstTarget targets step.arrow then
    step := hitNpc ctx step slot target
  if step.text.boundary.isSome then return step'''),
 ('slime-dust-floor', '((damage.toFloat / npc.lifeMax.toFloat * 100).ceil.toInt64.toInt).toNat', '((damage.toFloat / npc.lifeMax.toFloat * 100).floor.toInt64.toInt).toNat'),
 ('world-edge-inclusive', 'arrow.position.x > single bounds.x && arrow.position.y > single bounds.y', 'arrow.position.x ≥ single bounds.x + 16 && arrow.position.y > single bounds.y'),
]

out = HERE / 'controls' / run
out.mkdir(parents=True, exist_ok=False)
base = MODULE.read_text()
results = []
for name, old, new in M:
    count = base.count(old)
    if count != 1:
        results.append({'name': name, 'status': 'NOT-APPLIED', 'occurrences': count}); continue
    d = out / name; d.mkdir()
    src = d / 'OriginalPlayerArrows.lean'
    src.write_text(base.replace(old, new))
    b = subprocess.run([sys.executable, '-I', str(HERE / 'private_build.py'), f'ctl-{run}-{name}', str(HERE / 'ReplayPlayerArrows.lean'),
                        '--module-source', str(src)], capture_output=True, text=True)
    (d / 'build.out').write_text(b.stdout + b.stderr)
    entry = {'name': name, 'mutantSha256': hashlib.sha256(src.read_bytes()).hexdigest(), 'build': f'builds/ctl-{run}-{name}'}
    if b.returncode:
        entry['status'] = 'BUILD-FAILED'
    else:
        exe = HERE / 'builds' / f'ctl-{run}-{name}' / 'replay'
        entry['executableSha256'] = hashlib.sha256(exe.read_bytes()).hexdigest()
        r = subprocess.run([str(exe), native], capture_output=True, text=True, timeout=1200)
        (d / 'replay.out').write_text(r.stdout + r.stderr)
        entry['status'] = 'SURVIVED' if r.returncode == 0 else 'DETECTED'
        entry['first'] = (r.stderr.strip().splitlines() or [''])[0][:300]
    results.append(entry)
    print(name, entry['status'], entry.get('first', ''), flush=True)
(out / 'results.json').write_text(json.dumps({'native': native, 'moduleSha256': hashlib.sha256(base.encode()).hexdigest(),
                                              'results': results}, indent=2) + '\n')
print({s: sum(1 for r in results if r['status'] == s) for s in {r['status'] for r in results}})
