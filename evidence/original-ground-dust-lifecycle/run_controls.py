from pathlib import Path
import json,os,subprocess,time,sys
r=Path(__file__).resolve().parent;c=r/'controls'; base=Path.cwd(); results=[]
env=os.environ.copy();env['LEAN_PATH']=str(c)+':'+str(base/'.lake/build/lib/lean')
for m in json.loads((c/'mutations.json').read_text()):
 if len(sys.argv)>1 and m['name'] not in sys.argv[1:]: continue
 name=m['name']; started=time.monotonic()
 with (c/(name+'-build.log')).open('w') as log:
  build=subprocess.run(['lake','env','lean','-o',str(c/(name+'.olean')),str(c/(name+'.lean'))],stdout=log,stderr=subprocess.STDOUT,timeout=60)
 if build.returncode:
  raise RuntimeError('mutant failed compilation: '+name)
 with (c/(name+'-replay.log')).open('w') as log:
  test=subprocess.run(['lean','--run',str(c/(name+'Replay.lean')),str(r/'negative-trace.json')],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=60)
 text=(c/(name+'-replay.log')).read_text(); rejects=[line for line in text.splitlines() if line.startswith('FIRST DIFFERENCE ') or 'alpha-matrix' in line]
 if not test.returncode or not rejects or ': error:' in text:
  raise RuntimeError('mutant did not execute and reject: '+name+' '+text[:1000])
 row={**m,'compiled':True,'returncode':test.returncode,'firstDifference':rejects[0],'seconds':round(time.monotonic()-started,3)};results.append(row);previous=json.loads((c/'results.json').read_text()) if (c/'results.json').exists() else []; previous=[old for old in previous if old['name']!=name]+[row]; previous.sort(key=lambda v:v['name']); (c/'results.json').write_text(json.dumps(previous,indent=2)+'\n')
 print('KILLED',name,m['label'],flush=True)
print('PASS',len(results),'compiled successful mutants all rejected')
