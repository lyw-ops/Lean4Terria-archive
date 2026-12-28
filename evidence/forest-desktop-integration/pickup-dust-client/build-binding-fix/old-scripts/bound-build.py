from pathlib import Path
import hashlib,json,subprocess,shlex,sys,time
root=Path.cwd();task=root/'.lake/forest-desktop-integration/pickup-dust-client'
name=sys.argv[1];out=task/name;out.mkdir(exist_ok=False)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=list((root/'Lean4Terria').rglob('*.lean'))+list((root/'native').glob('*.[ch]'))+[root/'Main.lean',root/'lakefile.lean',root/'lean-toolchain']
before={str(p.relative_to(root)):sha(p) for p in files}
(out/'before.json').write_text(json.dumps(before,indent=2)+'\n')
with (out/'app.log').open('w') as log:r=subprocess.run(['bash','scripts/build-macos.sh'],stdout=log,stderr=subprocess.STDOUT)
receipt={'exitCode':r.returncode,'compiledSourceDrift':[]}
if r.returncode==0:
 rsp=(root/'.lake/build/bin/lean4terria.rsp').read_text();(out/'app.rsp').write_text(rsp)
 names=['Main.lean','lakefile.lean','lean-toolchain','native/desktop.c','native/terraria_font.h','native/terraria_player_crypto.c']
 for arg in shlex.split(rsp):
  prefix=str(root/'.lake/build/ir')+'/'
  if arg.startswith(prefix) and arg.endswith('.c.o.export'):
   name=arg[len(prefix):-len('.c.o.export')]+'.lean'
   if (root/name).is_file():names.append(name)
 bindings={name:sha(root/name) for name in sorted(set(names))}
 receipt.update(bindings=bindings,executableSha256=sha(root/'.lake/build/bin/lean4terria'))
 receipt['compiledSourceDrift']=[n for n,h in bindings.items() if before.get(n)!=h]
 if not receipt['compiledSourceDrift']:
  for name in bindings:
   dest=out/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((root/name).read_bytes())
  (out/'lean4terria-tested').write_bytes((root/'.lake/build/bin/lean4terria').read_bytes());(out/'lean4terria-tested').chmod(0o700)
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({k:v for k,v in receipt.items() if k!='bindings'}),flush=True)
raise SystemExit(r.returncode or bool(receipt['compiledSourceDrift']))
