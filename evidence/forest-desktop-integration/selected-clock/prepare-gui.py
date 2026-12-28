"""Build a private GUI acceptance directory for the selected-item / scene-clock wiring.

usage: prepare-gui.py BINARY LABEL
Copies the seed-42 original world and writes the declared candle character beside a copy of the
binary under a fresh private temp directory. Nothing in the repository or the original install is
modified; exports go to the same private directory."""
from pathlib import Path
import hashlib, json, shlex, shutil, subprocess, sys, tempfile

base = Path('.lake/forest-desktop-integration/selected-clock')
binary = Path(sys.argv[1]).resolve(strict=True)
label = sys.argv[2]
world = Path('.lake/original-world/1.4.5.8-seed42/seed42_small.wld').resolve(strict=True)
# The original-created test character (a durable copy of the cursed-skull GUI base).
plain = (base / 'base-character.plain').resolve(strict=True)
root = Path(tempfile.mkdtemp(prefix=f'lean4terria-selected-{label}-'))
with (base / f'fixture-{label}.log').open('w') as out:
    subprocess.run(['lake', 'env', 'lean', '--run', str(base / 'Fixture.lean'), str(plain), str(root / 'Input.plain')],
                   stdout=out, stderr=subprocess.STDOUT, check=True)
key = 'h3y_gUyZ'.encode('utf-16-le').hex()
enc = subprocess.run(['/usr/bin/openssl', 'enc', '-aes-128-cbc', '-K', key, '-iv', key],
                     input=(root / 'Input.plain').read_bytes(), capture_output=True, check=True)
(root / 'Input.plr').write_bytes(enc.stdout)
shutil.copyfile(world, root / 'Input.wld')
game = root / 'lean4terria'
if binary.parent.name == 'MacOS':
    game = binary  # an extracted signed bundle is launched in place
else:
    shutil.copyfile(binary, game)
    game.chmod(0o755)
(root / 'captures').mkdir()
command = [str(game), '--original-world', str(root / 'Input.wld'), '--player', str(root / 'Input.plr'),
           '--export-world', str(root / 'After.wld'), '--export-player', str(root / 'After.plr')]
session = {
    'root': str(root), 'label': label, 'command': command,
    'env': {'LEAN4TERRIA_CAPTURE_DIR': str(root / 'captures')},
    'hashes': {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
               for p in [game, root / 'Input.wld', root / 'Input.plr', world, plain]},
}
(base / f'session-{label}.json').write_text(json.dumps(session, indent=2) + '\n')
(root / 'run.sh').write_text('#!/bin/sh\nLEAN4TERRIA_CAPTURE_DIR=' + shlex.quote(str(root / 'captures')) +
                             ' exec ' + shlex.join(command) + ' > ' + shlex.quote(str(root / 'game.log')) + ' 2>&1\n')
(root / 'run.sh').chmod(0o755)
print(root)
