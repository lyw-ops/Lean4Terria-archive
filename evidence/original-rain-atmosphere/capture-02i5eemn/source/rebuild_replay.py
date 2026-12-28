from pathlib import Path
import hashlib,json,os,subprocess,sys
r=Path(__file__).resolve().parent;out=r/sys.argv[1];root=r.parents[1]
prefix=Path(subprocess.check_output(['lean','--print-prefix'],cwd=root,text=True).strip());env=dict(os.environ,LEAN_PATH=str(out/'lib'),LEAN_CC='/usr/bin/clang')
src=r/'Replay.lean';c=out/'ir/Replay.c';obj=out/'ir/Replay.o';exe=out/'Replay'
commands=[[prefix/'bin/lean','--root='+str(root),'-c',c,'-o',out/'lib/Replay.olean',src],[prefix/'bin/leanc','-O3','-c',c,'-o',obj,'-mmacosx-version-min=15.0'],[prefix/'bin/leanc','-o',exe,*sorted(p for p in (out/'ir').glob('*.o') if p != obj),obj,'-L',prefix/'lib','-mmacosx-version-min=15.0']]
with (out/'driver-rebuild.log').open('w') as log:
 for command in commands:
  log.write('$ '+' '.join(map(str,command))+'\n');log.flush();subprocess.run(list(map(str,command)),cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
(out/'driver-rebuild-receipt.json').write_text(json.dumps(dict(sourceSha256=hashlib.sha256(src.read_bytes()).hexdigest(),executableSha256=hashlib.sha256(exe.read_bytes()).hexdigest(),commands=[list(map(str,c)) for c in commands]),indent=2)+'\n')
print(exe)
