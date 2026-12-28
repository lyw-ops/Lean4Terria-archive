from pathlib import Path
import json,sys,hashlib
src=Path(sys.argv[1]).resolve();dst=Path(sys.argv[2]).resolve();dst.mkdir(exist_ok=True);data=json.loads(src.read_text());paths=[]
for trace in data['traces']:
 p=dst/(trace['name']+'.ndjson');paths.append(str(p))
 with p.open('w') as h:
  h.write(json.dumps({k:v for k,v in trace.items() if k!='rows'})+'\n')
  for row in trace['rows']:h.write(json.dumps(row)+'\n')
(dst/'paths.txt').write_text('\n'.join(paths)+'\n')
(dst/'provenance.json').write_text(json.dumps(dict(source=str(src),sha256=hashlib.sha256(src.read_bytes()).hexdigest(),scope='lossless trace partition; no native values edited'),indent=2)+'\n')
