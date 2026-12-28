from pathlib import Path
import json,hashlib,shutil,subprocess,os
base=Path.cwd();root=Path(__file__).resolve().parent;frozen=root/'frozen-build';build=json.loads((root/'build-receipt.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[]
for m in build['modules']:
 source=base/m['source'];assert sha(source)==m['sha256'],str(source)
 for label,original,relative in [('source',source,Path('source')/m['source']),('olean',root/m['olean'],Path('lib')/Path(m['source']).with_suffix('.olean')),('c',root/'build/ir'/Path(m['source']).with_suffix('.c'),Path('ir')/Path(m['source']).with_suffix('.c')),('object',root/m['object'],Path('ir')/Path(m['source']).with_suffix('.o'))]:
  out=frozen/relative;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(original,out);inputs.append({'module':m['module'],'kind':label,'frozen':str(relative),'sha256':sha(out),'bytes':out.stat().st_size})
for src,rel in [(root/'Replay.lean',Path('source/Replay.lean')),(root/'build/ir/Replay.c',Path('ir/Replay.c')),(root/'build/lib/Replay.olean',Path('lib/Replay.olean'))]:
 out=frozen/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,out);inputs.append({'module':'Replay','kind':src.suffix,'frozen':str(rel),'sha256':sha(out),'bytes':out.stat().st_size})
binary=frozen/'bin/hurt-effects-replay';binary.parent.mkdir(parents=True,exist_ok=True)
cmd=['leanc','-O2',str(frozen/'ir/Replay.c'),*[str(frozen/'ir'/Path(m['source']).with_suffix('.o'))for m in build['modules']],'-o',str(binary)]
(frozen/'link.rsp').write_text('\n'.join(json.dumps(x)for x in cmd[1:])+'\n')
env=os.environ.copy();env['LEAN_PATH']=str(frozen/'lib');env.pop('LEAN_CC',None)
with (frozen/'link.log').open('w')as stream:subprocess.run(cmd,cwd=base,env=env,stdout=stream,stderr=subprocess.STDOUT,check=True,timeout=120)
# The exact frozen object/olean bytes remain fixed during actual link/replay.
for x in inputs:assert sha(frozen/x['frozen'])==x['sha256'],x
run=[str(binary),str(root/'blood-sg1o_2sq/native.json'),str(root/'hurt-q2x50h6l/native.json')]
with (frozen/'replay.log').open('w')as stream:subprocess.run(run,cwd=base,env=env,stdout=stream,stderr=subprocess.STDOUT,check=True,timeout=120)
for x in inputs:assert sha(frozen/x['frozen'])==x['sha256'],x
receipt={'projectImports':'frozen private lib only; no shared .lake/build','sourceAndArtifactInputs':inputs,'actualLinkCommand':cmd,'equivalentRsp':'link.rsp','rspSha256':sha(frozen/'link.rsp'),'runtimeCommand':run,'binarySha256':sha(binary),'positiveExit':0,'formalSources':{m['source']:m['sha256']for m in build['modules']},'nativeData':{str(p.relative_to(root)):sha(p)for p in [root/'blood-sg1o_2sq/native.json',root/'hurt-q2x50h6l/native.json']}}
(frozen/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS frozen source/olean/C/object/rsp/binary link and complete original-data replay',len(build['modules']),'modules')
print('binary SHA256',sha(binary))
