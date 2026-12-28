from pathlib import Path
import os,subprocess,json,hashlib
base=Path.cwd();r=Path(__file__).resolve().parent;lib=r/'build/lib';ir=r/'build/ir';env=os.environ.copy();env['LEAN_PATH']=str(lib);env.pop('LEAN_CC',None)
commands=[['lean','-o',str(lib/'ReplayDraw.olean'),'-c',str(ir/'ReplayDraw.c'),str(r/'ReplayDraw.lean')],['leanc','-O2',str(ir/'ReplayDraw.c'),*[str(ir/(name.replace('.','/')+'.o')) for name in ['Lean4Terria.UnifiedRandom','Lean4Terria.OriginalForestChatLayout','Lean4Terria.OriginalCombatText']],'-o',str(r/'build/bin/combat-text-draw-replay')],[str(r/'build/bin/combat-text-draw-replay'),str(r/'text-5vcbi_ra/native.json')]]
for command,name in zip(commands,['draw-replay-lean.log','draw-replay-link.log','draw-replay.log']):
 with (r/name).open('w') as f:subprocess.run(command,cwd=base,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=120,check=True)
receipt={'commands':commands,'sourceSha256':hashlib.sha256(Path('Lean4Terria/OriginalCombatText.lean').read_bytes()).hexdigest(),'binarySha256':hashlib.sha256((r/'build/bin/combat-text-draw-replay').read_bytes()).hexdigest()};(r/'draw-build-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print((r/'draw-replay.log').read_text(),end='')
