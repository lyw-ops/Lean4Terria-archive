import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
cases=['client_pick_water','client_pick_peace','client_support_shadow','client_bench_pair','client_hammer_nested']
if '--all' in sys.argv:cases.insert(2,'client_pick_shadow')
flags=['--audio'] if '--audio' in sys.argv else []
progress=[]
for case in cases:
 log=ROOT/(case+('-audio-on' if flags else '-audio-off')+'.log')
 with log.open('w') as out:r=subprocess.run([sys.executable,str(ROOT/'timeline.py'),case,*flags],stdout=out,stderr=subprocess.STDOUT)
 lines=log.read_text().splitlines();run=next((Path(x[len('capturing '):]) for x in lines if x.startswith('capturing ')),None)
 row=dict(case=case,audio=bool(flags),exit=r.returncode,run=str(run),log=str(log));progress.append(row)
 (ROOT/('batch-audio-on.json' if flags else 'batch-audio-off.json')).write_text(json.dumps(progress,indent=2)+'\n')
 print(json.dumps(row),flush=True)
 if r.returncode!=0:raise SystemExit(r.returncode)
 subprocess.run([sys.executable,str(ROOT/'inspect_run.py'),str(run)],check=True)
