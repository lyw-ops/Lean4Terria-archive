"""Fresh whole-player candle captures with declared, initialized tile UI.

The existing native methods and observer host are reused unchanged. Unlike the
historical UI-null fixture, BestiaryUI is nonnull and MouseOversClear runs at
the real pre-update phase. Native outputs never initialize production ticks.
"""
from pathlib import Path
import hashlib
import json
import sys

repo = Path.cwd()
original = repo / '.lake/original-candle-placement'
sys.path.insert(0, str(original))
import timeline

out = repo / '.lake/forest-desktop-integration/candle-removal-interaction'
timeline.PLAYER.update(releaseUseTile='bool', tileInteractAttempted='bool',
                      tileInteractionHappened='bool', cursorItemIconID='i32',
                      _quickGrappleCooldown='i32', _lockTileInteractionsTimer='i32')
old_keys = timeline.keys

def keys_with_mouseover_clear(script, pressed):
    script.callstatic('Terraria.Main', 'MouseOversClear')
    old_keys(script, pressed)

timeline.keys = keys_with_mouseover_clear
records = []
arguments = sys.argv[1:] or ['y_right_click']
for argument in arguments:
    if argument in timeline.ALL:
        name = argument
        scenario = timeline.ALL[name]()
    else:
        scenario = json.loads(Path(argument).read_text())
        name = scenario['name']
    scenario['name'] = 'root_' + name
    scenario['bestiaryPlaceholder'] = True
    with timeline.private_run('run-root-' + name) as run:
        print('capturing', run, flush=True)
        timeline.exclusive(run / 'root-capture.py', Path(__file__).read_bytes())
        timeline.exclusive(run / 'timeline-source.py', Path(timeline.__file__).read_bytes())
        timeline.exclusive(run / 'observer-Patch.cs', (original / 'Patch.cs').read_bytes())
        timeline.exclusive(run / 'scenario.json', json.dumps(scenario, indent=1).encode())
        timeline.capture(run, scenario)
        data = json.loads((run / 'native.json').read_text())
        data['declaredBestiaryReferenceEqual'] = False
        data['declaredMouseOversClearBeforeUpdate'] = True
        data['captureScriptSha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        # A derived header only. All original output fields remain byte-for-byte values.
        path = run / 'native-ui.json'
        timeline.exclusive(path, json.dumps(data, separators=(',', ':')).encode())
        records.append({'scenario': name, 'run': str(run), 'trace': str(path),
                        'world': str(run / 'world.wld'), 'frames': len(data['rows'])})
        print('captured', name, len(data['rows']), flush=True)
label = '-'.join(arguments)
if len(label) > 160 or '/' in label:
    label = 'batch-' + hashlib.sha256(label.encode()).hexdigest()[:16]
manifest = out / ('capture-' + label + '.json')
manifest.write_text(json.dumps(records, indent=2) + '\n')
