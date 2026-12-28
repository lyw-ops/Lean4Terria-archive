"""Caller negatives against a FROZEN application build.

usage (repository root): python3 .lake/forest-desktop-integration/pickup-dust-client/text-snow-negatives.py
                                 [FROZEN_BUILD_DIR [TRACE_DIR [OUT_NAME]]]
Each case edits the frozen copy of one module source (FROZEN_BUILD_DIR/source, whose hash the receipt
binds), elaborates it with that module's frozen setup JSON (imports resolve to frozen oleans only; no
`lake env`), compiles it, and links it into the frozen replay response file in place of the frozen object
of the same module. Only a mutant that elaborated, compiled and linked and then failed at run time with a
MISMATCH counts as detected. The workspace file of the module may differ from the frozen source; that is
recorded as drift and is not what is mutated. Nothing is deleted; an existing output directory is refused.
"""
from pathlib import Path
import hashlib, json, os, shlex, subprocess, sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frozen_verify

ROOT = Path.cwd()
HERE = ROOT / '.lake/forest-desktop-integration/pickup-dust-client'
assert Path(__file__).resolve().parent == HERE, 'run from the repository root'
BOUND = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / 'stable-frozen-build'
TRACES = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else sorted(p for p in BOUND.glob('client-replay-*') if (p / 'results.json').is_file() and '-wrong-cwd' not in p.name)[-1]
OUT = BOUND / (sys.argv[3] if len(sys.argv) > 3 else 'caller-negatives')
OUT.mkdir(exist_ok=False)
FROZEN = BOUND / 'frozen'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt = json.loads((BOUND / 'receipt.json').read_text())
binding = json.loads((BOUND / 'replay/binding.json').read_text())
assert receipt['frozen'] and binding['frozenReceiptSha256'] == sha(BOUND / 'receipt.json')
args = shlex.split((BOUND / 'replay/Replay.rsp').read_text())
frozen_source = lambda module: BOUND / 'source/Lean4Terria' / (module + '.lean')
session = frozen_source('OriginalSession').read_text()
earlier = (HERE / 'all-text-bound-build/source/Lean4Terria/OriginalSession.lean').read_text()
a, b = 'private def State.grabItems', 'private def State.refreshInventory'
body = lambda s: s[s.index(a):s.index(b)]
cases = [
    ('collect-later-slots-before-font-error', 'OriginalSession', body(session), body(earlier), 'pickup_font_error'),
    ('lose-player-shared-pool', 'OriginalSession', 'texts := (rng.text.map (·.state)).getD state.combat.texts', 'texts := state.combat.texts', 'pickup_text_99'),
    ('lose-npc-shared-pool', 'OriginalCombat', 'texts := (text.channel.map (·.state)).getD state.texts', 'texts := state.texts', 'npc_text_99'),
    ('discard-snow-frame-variant', 'OriginalBankMining', 'w.frameNumbers.insert (cx.toNat,cy.toNat) number.toNat', 'w.frameNumbers.insert (cx.toNat,cy.toNat) 0', 'client_pick_snow')]
env = {k: v for k, v in os.environ.items() if k not in ('LEAN_SRC_PATH', 'LAKE', 'LAKE_HOME')}
env.update(LEAN_PATH=str(FROZEN / 'build/lib/lean'), LEAN_CC='/usr/bin/clang')
live = str(ROOT / '.lake/build') + '/'
results = []
for name, module, old, new, pattern in cases:
    file = 'Lean4Terria/' + module + '.lean'
    base = frozen_source(module).read_text()
    digest = hashlib.sha256(base.encode()).hexdigest()
    assert digest == receipt['bindings'][file] == receipt['modules']['Lean4Terria.' + module]['sourceSha256'], (file, 'frozen source is not the bound one')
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
    response = d / 'Replay.rsp'
    response.write_text('\n'.join(shlex.quote(x) for x in swapped) + '\n')
    setup = FROZEN / ('build/ir/Lean4Terria/' + module + '.setup.json')
    assert live not in setup.read_text()
    cmds = [['lean', '--setup', str(setup), '-c', str(c), '-o', str(d / (module + '.olean')), str(src)],
            ['leanc', '-O3', '-c', str(c), '-o', str(obj), '-mmacosx-version-min=15.0'],
            ['leanc', '-o', str(exe), '@' + str(response), '-mmacosx-version-min=15.0']]
    # the frozen closure (objects, oleans, the setup JSON really used) is checked before and after each case
    checked_before = frozen_verify.verify(BOUND)
    assert not checked_before[1], ('frozen files changed', checked_before[1][:5])
    built = True
    for k, cmd in enumerate(cmds):
        with (d / f'build-{k}.log').open('w') as log:
            r = subprocess.run(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        if r.returncode:
            built = False
            break
    row = {'name': name, 'module': file, 'frozenSourceSha256': digest, 'mutantSourceSha256': sha(src),
           'workspaceSourceDiffersFromFrozen': sha(ROOT / file) != digest, 'compiledAndLinked': built, 'commands': cmds,
           'leanPath': env['LEAN_PATH'], 'frozenReceiptSha256': binding['frozenReceiptSha256']}
    if built:
        matches = sorted(TRACES.glob('run-' + pattern + '*-declared.json'))
        assert len(matches) == 1, (name, matches)
        trace = matches[0]
        data = json.loads(trace.read_text())
        runs = json.loads((TRACES / 'results.json').read_text())
        run = next(Path(t['run']) for t in runs if t['scenario'] == data['scenario'])
        assert (run / 'world.wld').is_file()
        with (d / 'runtime.log').open('w') as log:
            r = subprocess.run([str(exe), str(run / 'world.wld'), str(trace)], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        output = (d / 'runtime.log').read_text()
        row.update(exitCode=r.returncode, firstDifference=output.splitlines()[0] if output else '',
                   detected=r.returncode != 0 and 'MISMATCH' in output, executableSha256=sha(exe), trace=str(trace))
    else:
        row['detected'] = False
    checked_after = frozen_verify.verify(BOUND)
    assert not checked_after[1], ('frozen files changed during the case', checked_after[1][:5])
    row['frozenFilesVerifiedBeforeAndAfter'] = checked_after[0]
    results.append(row)
    (OUT / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    print(name, built, row['detected'], row.get('firstDifference', '')[:200], flush=True)
assert all(r['compiledAndLinked'] and r['detected'] for r in results), results
