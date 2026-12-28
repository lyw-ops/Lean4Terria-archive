"""Caller negatives of the G02-start + S00–S05 package (L4 underground spawner, Angry Bones door sounds, sockets S01–S04), against the frozen application build.
Same method as ../pickup-dust-client/text-snow-negatives.py: the frozen copy of one linked source is
edited, elaborated with its frozen setup JSON (frozen oleans only), compiled and linked into the frozen
replay response file in place of the frozen object; a case counts only if it built, linked and then
failed at run time with a MISMATCH.   usage (repository root): python3 .../death-runtime/negatives.py"""
from pathlib import Path
import hashlib, json, os, shlex, subprocess, sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path.cwd() / '.lake/forest-desktop-integration/pickup-dust-client'))
import frozen_verify

ROOT = Path.cwd()
HERE = ROOT / '.lake/forest-desktop-integration/g02-release'
# coverage-2 copy: lives in g02-release/coverage-2/ and writes its OUT directory there; replay and traces stay in g02-release
COVERAGE = HERE / 'coverage-2'
assert Path(__file__).resolve().parent == COVERAGE, 'run from the repository root'
# usage: negatives.py [BOUND_NAME [REPLAY_DIR_NAME [OUT_NAME]]]
BOUND = ROOT / '.lake/forest-desktop-integration/pickup-dust-client' / (sys.argv[1] if len(sys.argv) > 1 else 'g02-frozen-build')
REPLAY = HERE / (sys.argv[2] if len(sys.argv) > 2 else 'replay')
# the replay run whose declared traces and results the cases use (argv[4])
TRACES = HERE / (sys.argv[4] if len(sys.argv) > 4 else 'client-replay-PENDING')
OUT = COVERAGE / (sys.argv[3] if len(sys.argv) > 3 else 'caller-negatives-run-3')
OUT.mkdir(exist_ok=False)
FROZEN = BOUND / 'frozen'
ALIASES = ['~/Documents/ChatGPT/Lean4Terria']
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt = json.loads((BOUND / 'receipt.json').read_text())
binding = json.loads((REPLAY / 'binding.json').read_text())
assert receipt['frozen'] and binding['frozenReceiptSha256'] == sha(BOUND / 'receipt.json')
args = shlex.split((REPLAY / 'Replay.rsp').read_text())
def source(module):
    file = 'Lean4Terria/' + module + '.lean'
    text = (BOUND / 'source' / file).read_text()
    assert hashlib.sha256(text.encode()).hexdigest() == receipt['bindings'][file], file
    return file, text

# (name, module, old, new, scenarios) — one edit of one frozen source; only that module is recompiled.
# A case is detected when ANY listed scenario (tried in order, stopping at the first detection) fails differently
# from its baseline with a MISMATCH or a boundary.
cases = [
    # G02 start: L4 underground spawner and its caller facts
    ('g02-underground-flag-inverted', 'OriginalForestSpawn', '      waterTile, livingTree, noWorms, underGround := !(Float.ofInt y > w.rockLayer)', '      waterTile, livingTree, noWorms, underGround := (Float.ofInt y > w.rockLayer)', ['luck_cave_scan', 'night_zombie_contact-v8w3w43p']),
    ('g02-world-id-zero', 'OriginalForest', '    worldID := some (Int32.ofUInt32 h.id).toInt, savedStylist := h.timeFlags.savedStylist', '    worldID := some 0, savedStylist := h.timeFlags.savedStylist', ['night_zombie_contact-v8w3w43p', 'luck_cave_scan', 'g02_cavern_spawn-', 'g02_cavern_spawn_chest-']),
    ('g02-offensive-to-tim-undecided', 'OriginalSession', '(some state.health.statLifeMax) offensiveToTim', '(some state.health.statLifeMax) none', ['luck_cave_scan', 'night_zombie_contact-v8w3w43p']),
    ('g02-door-open-pitch-not-drawn', 'OriginalCombat', '  let (pitch, random) := random.nextRange (-20) 21\n  return (random, some { typeId := 8', '  let (pitch, _) := random.nextRange (-20) 21\n  return (random, some { typeId := 8', ['luck_contact_bones_long']),
    # S01 lighting runtime: the replay compares the phase counters (_state, renderCount, mapDelay)
    ('s01-enter-map-delay-3', 'OriginalSession', '    lighting := { state.lighting with statics := { state.lighting.statics with mapDelay := 2 } }', '    lighting := { state.lighting with statics := { state.lighting.statics with mapDelay := 3 } }', ['death_contact-02ke424f', 'weather_dry']),
    ('s01-render-now-count-98', 'OriginalSession', '            statics := { state.lighting.statics with renderCount := 99 } } }', '            statics := { state.lighting.statics with renderCount := 98 } } }', ['death_contact-02ke424f', 'weather_dry']),
    # S02 one Player.hitTile: the legacy copper-pick owner reads it through hitCacheOf
    ('s02-hit-cache-damage-lost', 'OriginalSession', '      return ⟨⟨e.x.toNat, e.y.toNat⟩, e.damage.toNat, e.timeToLive.toNat⟩ }', '      return ⟨⟨e.x.toNat, e.y.toNat⟩, 0, e.timeToLive.toNat⟩ }', ['client_pick_snow', 'client_pick_ice']),
    # S03 one Pool.update loop threads the UpdateProjectiles stream
    ('s03-projectile-stream-not-threaded', 'OriginalSession', '      projectileRandom := phase.random\n', '      projectileRandom := initial.combat.projectileRandom\n', ['style_melee_bones', 'death_contact_swing', 'death_contact-02ke424f', 'death_respawn-']),
    ('s03-reuse-slot-direction-dropped', 'OriginalCombat', '    | some (.other _ previous) => (projectile.reuseSlot previous, none)', '    | some (.other _ previous) => (projectile, none)', ['death_respawn-', 'death_contact-02ke424f', 'style_melee_bones']),
    # S04 weaponNumbers into melee damage / knockback / crit
    ('s04-melee-damage-plus-one', 'OriginalSession', '(state, { weapon with damage := n.damage.toNat, knockBack := n.knockback }, n.crit)', '(state, { weapon with damage := n.damage.toNat + 1, knockBack := n.knockback }, n.crit)', ['death_contact_swing', 'luck_melee_slime-', 'night_zombie_melee']),
    ('s04-melee-knockback-zero', 'OriginalSession', '(state, { weapon with damage := n.damage.toNat, knockBack := n.knockback }, n.crit)', '(state, { weapon with damage := n.damage.toNat, knockBack := 0 }, n.crit)', ['luck_melee_slime-', 'night_zombie_melee', 'death_contact_swing']),
    ('s04-melee-crit-always', 'OriginalSession', '(state, { weapon with damage := n.damage.toNat, knockBack := n.knockback }, n.crit)', '(state, { weapon with damage := n.damage.toNat, knockBack := n.knockback }, n.crit + 100)', ['luck_melee_slime-', 'luck_melee_slimes', 'night_zombie_melee', 'death_contact_swing']),
    ('s04-stab-crit-not-stored', 'OriginalCombat', '    { inserted with stabCrit := meleeCrit })', '    { inserted with stabCrit := 4 })', ['style_melee_bones', 'death_contact_swing', 'g02_prefixed_stab-']),
]
env = {k: v for k, v in os.environ.items() if k not in ('LEAN_SRC_PATH', 'LAKE', 'LAKE_HOME')}
env.update(LEAN_PATH=str(FROZEN / 'build/lib/lean'), LEAN_CC='/usr/bin/clang')
live = str(ROOT / '.lake/build') + '/'
runs = json.loads((TRACES / 'results.json').read_text())
results = []
# optional: ONLY=name1,name2 runs a subset (a later run into its own OUT directory; earlier runs stay as they are)
only = [x for x in os.environ.get('ONLY', '').split(',') if x]
if only:
    assert all(any(c[0] == x for c in cases) for x in only), only
    cases = [c for c in cases if c[0] in only]
for name, module, old, new, patterns in cases:
    file, base = source(module)
    digest = hashlib.sha256(base.encode()).hexdigest()
    assert base.count(old) == 1, (name, base.count(old))
    d = OUT / name
    (d / 'src/Lean4Terria').mkdir(parents=True)
    src = d / 'src' / file
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text(base.replace(old, new, 1))
    obj, c, exe = d / (module + '.o'), d / (module + '.c'), d / 'replay'
    obj.parent.mkdir(parents=True, exist_ok=True)
    original = str(FROZEN / ('build/ir/Lean4Terria/' + module + '.c.o.export'))
    assert args.count(original) == 1
    swapped = [str(obj) if x == original else x for x in args]
    assert not any(x.startswith(live) for x in swapped)
    (d / 'Replay.rsp').write_text('\n'.join(shlex.quote(x) for x in swapped) + '\n')
    # The frozen setup JSONs of g02-frozen-build still name the live build through the old workspace alias
    # (~/Documents/ChatGPT/Lean4Terria -> this repository), which bound-build.py did not rewrite: elaborate
    # with a per-case copy whose import artefacts point at the frozen copies only, and check that.
    frozen_setup = FROZEN / ('build/ir/Lean4Terria/' + module + '.setup.json')
    text = frozen_setup.read_text()
    for alias in ALIASES:
        text = text.replace(alias + '/.lake/build/', str(FROZEN / 'build') + '/')
    assert not any(a + '/.lake/build/' in text for a in ALIASES + [str(ROOT)]), 'setup still names the live build'
    for path in __import__('re').findall(r'"(/[^"]+\.(?:olean|ilean|dylib|so))"', text):
        assert Path(path).is_file() and path.startswith(str(FROZEN)) or '/.elan/' in path or '/toolchains/' in path, path
    setup = d / (module + '.setup.json')
    setup.write_text(text)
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
    row = {'name': name, 'module': module, 'old': old, 'new': new, 'frozenSourceSha256': digest, 'mutantSourceSha256': sha(src), 'compiledAndLinked': built}
    if built:
        tried = []
        for pattern in patterns:
            entry = next(t for t in runs if pattern in t['scenario'] or pattern in Path(t['run']).name)
            run = Path(entry['run'])
            trace = TRACES / (run.name + '-declared.json')
            assert trace.is_file(), trace
            log_path = d / ('runtime-' + run.name + '.log')
            with log_path.open('w') as log:
                r = subprocess.run([str(exe), str(run / 'world.wld'), str(trace)], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            output = log_path.read_text()
            lines = [l for l in output.splitlines() if 'MISMATCH' in l or 'boundary' in l.lower() or 'exception' in l or 'unsupported' in l]
            first = (lines[0] if lines else (output.splitlines()[-1] if output else ''))[:300]
            # a capture the unedited build already stops in counts only when the mutant fails differently
            baseline = '' if entry['exitCode'] == 0 else entry['tail'].strip().splitlines()[-1][:300]
            hit = r.returncode != 0 and first != baseline and ('MISMATCH' in output or 'boundary' in output.lower() or 'Stop.unsupported' in output)
            tried.append({'scenario': run.name, 'exitCode': r.returncode, 'firstDifference': first,
                          'baselineExitCode': entry['exitCode'], 'baselineLast': baseline, 'detected': hit, 'log': str(log_path)})
            if hit:
                break
        row.update(tried=tried, detected=any(t['detected'] for t in tried), firstDifference=tried[-1]['firstDifference'],
                   executableSha256=sha(exe))
    else:
        row['detected'] = False
    checked_after = frozen_verify.verify(BOUND)
    assert not checked_after[1], ('frozen files changed during the case', checked_after[1][:5])
    row['frozenFilesVerifiedBeforeAndAfter'] = checked_after[0]
    results.append(row)
    (OUT / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print(name, 'BUILT' if built else 'BUILD-FAILED', 'DETECTED' if row['detected'] else 'not detected', '|', row.get('firstDifference', '')[:150], flush=True)
print(sum(r['detected'] for r in results), '/', len(results), 'detected;', sum(not r['compiledAndLinked'] for r in results), 'build failures')
