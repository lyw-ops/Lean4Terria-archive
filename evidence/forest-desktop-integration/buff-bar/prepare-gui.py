from pathlib import Path
import json, subprocess, shutil, shlex, plistlib, hashlib
base=Path('.lake/forest-desktop-integration/buff-bar')
r=Path(json.loads((base/'session.json').read_text())['root'])
src=Path('/tmp/lean4terria-guide-icons-vko_2_42')
with (base/'fixture.log').open('w') as out:
    subprocess.run(['lake','env','lean','--run',str(base/'Fixture.lean'),str(src/'Icon-Input.plain'),str(r/'Buff-Input.plain')],stdout=out,stderr=subprocess.STDOUT,check=True)
k='h3y_gUyZ'.encode('utf-16-le').hex()
p=subprocess.run(['/usr/bin/openssl','enc','-aes-128-cbc','-K',k,'-iv',k],input=(r/'Buff-Input.plain').read_bytes(),capture_output=True,check=True)
(r/'Buff-Input.plr').write_bytes(p.stdout)
shutil.copyfile(src/'Icon-Input.wld',r/'Buff-Input.wld')
shutil.copyfile('.lake/build/bin/lean4terria',r/'buff-preview-game')
(r/'buff-preview-game').chmod(0o755)
app=r/'Buff Bar Check.app'/'Contents'
(app/'MacOS').mkdir(parents=True,exist_ok=True)
(app/'Info.plist').write_bytes(plistlib.dumps({'CFBundleIdentifier':'io.github.lyw-ops.Lean4Terria.buff-check','CFBundleExecutable':'run','CFBundleName':'Buff Bar Check','CFBundlePackageType':'APPL'}))
cmd=[str(r/'buff-preview-game'),'--original-world',str(r/'Buff-Input.wld'),'--player',str(r/'Buff-Input.plr'),'--export-world',str(r/'Buff-Final.wld'),'--export-player',str(r/'Buff-Final.plr')]
(app/'MacOS'/'run').write_text('#!/bin/sh\nexec '+shlex.join(cmd)+' > '+shlex.quote(str(r/'game.log'))+' 2>&1\n')
(app/'MacOS'/'run').chmod(0o755)
(base/'fixture-hashes.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [src/'Icon-Input.wld',src/'Icon-Input.plain',r/'Buff-Input.plr',r/'buff-preview-game']},indent=2)+'\n')
print(r/'Buff Bar Check.app')
