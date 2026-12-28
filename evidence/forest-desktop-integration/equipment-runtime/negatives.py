"""Caller negatives of the equipment integration, against the frozen application build.
Same method as ../pickup-dust-client/text-snow-negatives.py: the frozen copy of OriginalSession.lean is
edited, elaborated with its frozen setup JSON (frozen oleans only), compiled and linked into the frozen
replay response file in place of the frozen object; a case counts only if it built, linked and then
failed at run time with a MISMATCH.   usage (repository root): python3 .../equipment-runtime/negatives.py"""
from pathlib import Path
import hashlib, json, os, shlex, subprocess, sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path.cwd() / '.lake/forest-desktop-integration/pickup-dust-client'))
import frozen_verify

ROOT = Path.cwd()
HERE = ROOT / '.lake/forest-desktop-integration/equipment-runtime'
assert Path(__file__).resolve().parent == HERE, 'run from the repository root'
# usage: negatives.py [BOUND_NAME [REPLAY_DIR_NAME [OUT_NAME]]]
BOUND = ROOT / '.lake/forest-desktop-integration/pickup-dust-client' / (sys.argv[1] if len(sys.argv) > 1 else 'equipment-frozen-build')
REPLAY = HERE / (sys.argv[2] if len(sys.argv) > 2 else 'replay')
TRACES = HERE / 'traces-accepted'
OUT = HERE / (sys.argv[3] if len(sys.argv) > 3 else 'caller-negatives')
OUT.mkdir(exist_ok=False)
FROZEN = BOUND / 'frozen'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt = json.loads((BOUND / 'receipt.json').read_text())
binding = json.loads((REPLAY / 'binding.json').read_text())
assert receipt['frozen'] and binding['frozenReceiptSha256'] == sha(BOUND / 'receipt.json')
args = shlex.split((REPLAY / 'Replay.rsp').read_text())
module = 'OriginalSession'
file = 'Lean4Terria/OriginalSession.lean'
base = (BOUND / 'source' / file).read_text()
digest = hashlib.sha256(base.encode()).hexdigest()
assert digest == receipt['bindings'][file]
cases = [
    ('defense-not-passed-to-contact', '(defense := state.statDefense) (view := viewport)', '(defense := 0) (view := viewport)', 'equip_contact_gold'),
    ('defense-not-clamped-and-negated', '(state.equipmentEffects.map fun effects => max 0 effects.statDefense).getD 0', '(state.equipmentEffects.map fun effects => max 0 (effects.statDefense - 1)).getD 0', 'equip_contact_wood'),
    ('equipment-life-regen-dropped', 'lifeRegen := buffed.lifeRegen + effects.lifeRegen', 'lifeRegen := buffed.lifeRegen', 'equip_regen_bands'),
    ('mana-regen-on-base-maximum', '({ health with statManaMax := manaMax2 }).advanceMana', 'health.advanceMana', 'equip_regen_bands'),
    ('mana-maximum-not-clamped', '(state.equipmentEffects.map fun effects => min 400 effects.statManaMax2).getD state.health.statManaMax', '(state.equipmentEffects.map fun effects => effects.statManaMax2).getD state.health.statManaMax', 'equip_mana_cap'),
    ('move-speed-not-applied-to-max-run-speed', 'maxRunSpeed := move.maxRunSpeed * e.moveSpeed', 'maxRunSpeed := move.maxRunSpeed', 'equip_run_aglet'),
    ('move-speed-not-applied-to-acceleration', 'runAcceleration := move.runAcceleration * e.moveSpeed', 'runAcceleration := move.runAcceleration', 'equip_run_aglet'),
    ('boots-band-not-applied', 'accRunSpeed := e.accRunSpeed', 'accRunSpeed := move.accRunSpeed', 'equip_sprint_hermes'),
    ('acc-run-speed-scaled-by-move-speed', 'accRunSpeed := e.accRunSpeed', 'accRunSpeed := e.accRunSpeed * e.moveSpeed', 'equip_sprint_hermes'),
    ('balloon-jump-speed-ignored', 'let jumpSpeed := if e.jumpBoost then max move.jumpSpeed 6.51 else move.jumpSpeed', 'let jumpSpeed := move.jumpSpeed', 'equip_jump_balloon'),
    ('balloon-jump-height-ignored', 'let jumpHeight := if e.jumpBoost then max move.jumpHeight 20 else move.jumpHeight', 'let jumpHeight := move.jumpHeight', 'equip_jump_balloon'),
    ('classic-world-treated-as-master', '{ expertMode := mode == 1 || mode == 2, masterMode := mode == 2', '{ expertMode := true, masterMode := true', 'equip_slots_classic'),
    ('equipment-ignored-in-update', 'let effects := OriginalPlayerEquipment.update state.equipment (state.equipmentContext buffed)', 'let effects := OriginalPlayerEquipment.update {} (state.equipmentContext buffed)', 'equip_contact_gold'),
]
env = {k: v for k, v in os.environ.items() if k not in ('LEAN_SRC_PATH', 'LAKE', 'LAKE_HOME')}
env.update(LEAN_PATH=str(FROZEN / 'build/lib/lean'), LEAN_CC='/usr/bin/clang')
live = str(ROOT / '.lake/build') + '/'
runs = json.loads((TRACES / 'results.json').read_text())
results = []
for name, old, new, pattern in cases:
    assert base.count(old) == 1, (name, base.count(old))
    d = OUT / name
    (d / 'src/Lean4Terria').mkdir(parents=True)
    src = d / 'src' / file
    src.write_text(base.replace(old, new, 1))
    obj, c, exe = d / (module + '.o'), d / (module + '.c'), d / 'replay'
    original = str(FROZEN / ('build/ir/Lean4Terria/' + module + '.c.o.export'))
    assert args.count(original) == 1
    swapped = [str(obj) if x == original else x for x in args]
    assert not any(x.startswith(live) for x in swapped)
    (d / 'Replay.rsp').write_text('\n'.join(shlex.quote(x) for x in swapped) + '\n')
    setup = FROZEN / ('build/ir/Lean4Terria/' + module + '.setup.json')
    cmds = [['lean', '--setup', str(setup), '-c', str(c), '-o', str(d / (module + '.olean')), str(src)],
            ['leanc', '-O3', '-c', str(c), '-o', str(obj), '-mmacosx-version-min=15.0'],
            ['leanc', '-o', str(exe), '@' + str(d / 'Replay.rsp'), '-mmacosx-version-min=15.0']]
    checked_before = frozen_verify.verify(BOUND)
    assert not checked_before[1], ('frozen files changed', checked_before[1][:5])
    built = True
    for k, cmd in enumerate(cmds):
        with (d / f'build-{k}.log').open('w') as log:
            r = subprocess.run(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        if r.returncode:
            built = False
            break
    row = {'name': name, 'old': old, 'new': new, 'frozenSourceSha256': digest, 'mutantSourceSha256': sha(src), 'compiledAndLinked': built}
    if built:
        matches = sorted(TRACES.glob('run-' + pattern + '-*-declared.json'))
        assert len(matches) == 1, (name, matches)
        trace = matches[0]
        scenario = json.loads(trace.read_text())['scenario']
        run = next(Path(t['run']) for t in runs if t['scenario'] == scenario)
        with (d / 'runtime.log').open('w') as log:
            r = subprocess.run([str(exe), str(run / 'world.wld'), str(trace)], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        output = (d / 'runtime.log').read_text()
        row.update(exitCode=r.returncode, firstDifference=output.splitlines()[0][:300] if output else '',
                   detected=r.returncode != 0 and 'MISMATCH' in output, executableSha256=sha(exe), trace=str(trace))
    else:
        row['detected'] = False
    checked_after = frozen_verify.verify(BOUND)
    assert not checked_after[1], ('frozen files changed during the case', checked_after[1][:5])
    row['frozenFilesVerifiedBeforeAndAfter'] = checked_after[0]
    results.append(row)
    (OUT / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print(name, 'BUILT' if built else 'BUILD-FAILED', 'DETECTED' if row['detected'] else 'not detected', '|', row.get('firstDifference', '')[:150], flush=True)
print(sum(r['detected'] for r in results), '/', len(results), 'detected;', sum(not r['compiledAndLinked'] for r in results), 'build failures')
