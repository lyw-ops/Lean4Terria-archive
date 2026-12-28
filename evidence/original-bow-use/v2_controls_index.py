"""Index of the 29 negative controls that apply to OriginalBowUse v2, in one results file `lk verify` can read.

    python3 -I v2_controls_index.py

Sources (read only, nothing is deleted or rewritten):
  ../original-bow-arrow-audio/controls/r1/results.json   (target OriginalBowUse: the 6 use-sound mutants, built with
                                                          ReplayAudio.lean, replayed on the audible corpus)
  ../original-bow-arrow-audio/controls/g1/results.json   (target OriginalBowUse: the 23 v1 mutants re-run on the v2 source)
Output: controls/v2/results.json  (schema legacy-index/1): one entry per control with the mutant executable (`exe`),
the stored mutant source (`src`), recorded hashes/status, and a `kind` (mistake class, read off the mutation diff in
controls.py of each run) that leafkit/tier.py turns into categories.
"""
import hashlib, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAKE = HERE.parent
AUDIO = LAKE / 'original-bow-arrow-audio'
MODULE = 'Lean4Terria.OriginalBowUse'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

# mistake class per mutant (words are matched against leafkit/kit/tier.py CATEGORIES)
KIND = {
    'per-frame-roll-missing': 'callee random draw removed',
    'revolver-bonus-ignored': 'state counter not updated',
    'hasAmmo-includes-cursor': 'boundary range 58 -> 59',
    'ammo-order-inventory-first': 'order of the ammo slot scan',
    'conservation-short-circuit': 'branch guard skips the roll',
    'consume-even-if-saved': 'branch guard missing',
    'last-stack-keeps-type': 'compare boundary <= vs <',
    'quiver-speed-missing': 'float multiplication missing',
    'archery-ignored': 'float multiplication missing',
    'item-time-not-applied': 'state field not set',
    'animation-plus-one': 'flag negated',
    'release-not-required': 'branch guard missing',
    'zero-aim-faces-right': 'compare boundary >= vs >',
    'gravity-flip-ignored': 'branch guard disabled',
    'gfx-offset-ignored': 'float arith offset dropped',
    'projectile-from-bow': 'branch picks the wrong value',
    'ccd-not-blocking': 'flag branch disabled',
    'rotation-without-direction': 'float sign of atan2 arguments',
    'time-decrement-after-shoot': 'order state update moved',
    'point-uses-bottom-only': 'float arith coordinate',
    'ammo-damage-dropped': 'compare branch inverted',
    'magic-quiver-roll-missing': 'callee random draw removed',
    'ammo-cost-75-as-5': 'constant 4 -> 5',
    'use-sound-not-played': 'branch guard disabled',
    'use-sound-pitch-range-10': 'constant boundary range -6..7 -> -10..11',
    'use-sound-at-feet': 'float arith position',
    'use-sound-pan-unclamped': 'float boundary clamp removed',
    'use-sound-volume-unscaled': 'float arith factor dropped',
    'use-sound-after-shoot': 'order of sound and shot',
}

entries = []
for run in ('r1', 'g1'):
    res = json.loads((AUDIO / 'controls' / run / 'results.json').read_text())['results']
    for c in res:
        if c.get('target') != MODULE:
            continue
        short = c['name'].removeprefix('OriginalBowUse-')
        d = AUDIO / 'controls' / run / c['name']
        exe = AUDIO / 'builds' / f"ctl-{run}-{c['name']}" / 'replay'
        src = d / 'OriginalBowUse.lean'
        assert src.is_file() and sha(src) == c['mutantSha256'], (run, c['name'])
        entry = {'name': short if run == 'g1' else c['name'], 'run': run, 'target': MODULE, 'moduleSha256': c['moduleSha256'],
                 'mutantSha256': c['mutantSha256'], 'status': c['status'], 'kind': KIND[short], 'first': c.get('first'),
                 'src': '.lake/' + str(src.relative_to(LAKE)), 'build': '.lake/' + str(exe.parent.relative_to(LAKE)),
                 'exe': '.lake/' + str(exe.relative_to(LAKE))}
        if exe.is_file():
            entry['executableSha256'] = sha(exe)
            if 'executableSha256' in c:
                assert entry['executableSha256'] == c['executableSha256'], (run, c['name'], 'executable drift')
        else:
            assert 'executableSha256' in c, (run, c['name'], 'no executable and no recorded hash')
            entry['executableSha256'] = c['executableSha256']
        entries.append(entry)

assert len(entries) == 29, len(entries)
assert len({e['name'] for e in entries}) == 29
assert {e['moduleSha256'] for e in entries} == {sha(HERE.parent.parent / 'Lean4Terria/OriginalBowUse.lean')}, 'controls ran on another source'
out = HERE / 'controls' / 'v2'
out.mkdir(parents=True, exist_ok=True)
(out / 'results.json').write_text(json.dumps({'schema': 'legacy-index/1', 'module': MODULE,
                                              'note': 'index only; the mutant sources, executables and run results stay in original-bow-arrow-audio/controls/{r1,g1}',
                                              'results': entries}, indent=2, ensure_ascii=False) + '\n')
print(len(entries), 'controls', {s: sum(e['status'] == s for e in entries) for s in {e['status'] for e in entries}})
