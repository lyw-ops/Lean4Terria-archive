"""Caller negatives of package 4 (outer weather frame, rain drops, water dust, rain spawner gates), against the frozen application build.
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
HERE = ROOT / '.lake/forest-desktop-integration/weather-runtime'
assert Path(__file__).resolve().parent == HERE, 'run from the repository root'
# usage: negatives.py [BOUND_NAME [REPLAY_DIR_NAME [OUT_NAME]]]
BOUND = ROOT / '.lake/forest-desktop-integration/pickup-dust-client' / (sys.argv[1] if len(sys.argv) > 1 else 'weather-frozen-build')
REPLAY = HERE / (sys.argv[2] if len(sys.argv) > 2 else 'replay')
# the replay run whose declared traces and results the cases use (argv[4])
TRACES = HERE / (sys.argv[4] if len(sys.argv) > 4 else 'client-replay-PENDING')
OUT = HERE / (sys.argv[3] if len(sys.argv) > 3 else 'caller-negatives')
OUT.mkdir(exist_ok=False)
FROZEN = BOUND / 'frozen'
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

# (name, module, old, new, scenario) — one edit of one frozen source; only that module is recompiled.
cases = [
    ('zone-rain-never-set', 'OriginalForest', '      (surface, raining && surface && !sandstorm, sandstorm)', '      (surface, false, sandstorm)', 'weather_rain-real-client-audio-on'),
    ('ambience-server-skipped', 'OriginalForest', '      let step := OriginalForestAmbience.step ambience ambientWorld #[viewer] fs.random', '      let step : OriginalForestAmbience.Step := { state := ambience, random := fs.random }', 'weather_counters-real-client-audio-on'),
    ('ambient-counter-stuck', 'OriginalForest', '  let counter := w.ambientCounter + 1', '  let counter := w.ambientCounter', 'weather_dry-real-client-audio-on'),
    ('rain-made-without-wind', 'OriginalForest', '    waterStyle := state.waterStyle.getD 0, windCurrent := runtime.dry.windCurrent', '    waterStyle := state.waterStyle.getD 0, windCurrent := 0', 'weather_rain-real-client-audio-on'),
    ('atmosphere-halved', 'OriginalSession', '  let atmo := if atmo > 1 then 1 else atmo', '  let atmo := (if atmo > 1 then 1 else atmo) * 0.5', 'weather_rain-real-client-audio-on'),
    ('splash-post-block-skipped', 'OriginalSession', '    match OriginalWaterDust.splash water birth pending.splash result.random with', '    match OriginalWaterDust.birth water birth (OriginalWaterDust.Request.ofSplash pending.splash) result.random with', 'weather_rain-real-client-audio-on'),
    ('water-dust-not-updated', 'OriginalSession', "        ({ state with forest }, out.state.water.filter (·.dust.active))", "        ({ state with forest }, state.combat.waterDust)", 'weather_rain-real-client-audio-on'),
    ('clouds-not-shared-with-updatetime', 'OriginalSession', '      rain := { rain with clouds := w.dry.clouds, cloudBackgroundActive := w.dry.cloudBackground.active } } } }', '      rain := rain } } }', 'weather_counters-real-client-audio-on'),
    ('rain-pool-not-kept-after-draw', 'OriginalSession', '  let forest := { forest with weather := some { w with rain := result.pool, random := result.random, wetFlags := result.wetFlags } }', '  let forest := { forest with weather := some { w with random := result.random, wetFlags := result.wetFlags } }', 'weather_rain-real-client-audio-on'),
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
for name, module, old, new, pattern in cases:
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
    row = {'name': name, 'module': module, 'old': old, 'new': new, 'frozenSourceSha256': digest, 'mutantSourceSha256': sha(src), 'compiledAndLinked': built}
    if built:
        run = next(Path(t['run']) for t in runs if t['scenario'] == pattern)
        trace = TRACES / (run.name + '-declared.json')
        assert trace.is_file(), trace
        with (d / 'runtime.log').open('w') as log:
            r = subprocess.run([str(exe), str(run / 'world.wld'), str(trace)], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        output = (d / 'runtime.log').read_text()
        first = output.splitlines()[0][:300] if output else ''
        entry = next(t for t in runs if t['scenario'] == pattern)
        # a capture the unedited build already stops in (recorded as incomplete) counts only when the
        # mutant fails differently from that baseline
        baseline = '' if entry['exitCode'] == 0 else entry['tail'].splitlines()[0][:300]
        row.update(exitCode=r.returncode, firstDifference=first, baselineExitCode=entry['exitCode'], baselineFirstLine=baseline,
                   detected=r.returncode != 0 and first != baseline and ('MISMATCH' in output or 'boundary' in output), executableSha256=sha(exe), trace=str(trace))
    else:
        row['detected'] = False
    checked_after = frozen_verify.verify(BOUND)
    assert not checked_after[1], ('frozen files changed during the case', checked_after[1][:5])
    row['frozenFilesVerifiedBeforeAndAfter'] = checked_after[0]
    results.append(row)
    (OUT / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print(name, 'BUILT' if built else 'BUILD-FAILED', 'DETECTED' if row['detected'] else 'not detected', '|', row.get('firstDifference', '')[:150], flush=True)
print(sum(r['detected'] for r in results), '/', len(results), 'detected;', sum(not r['compiledAndLinked'] for r in results), 'build failures')
