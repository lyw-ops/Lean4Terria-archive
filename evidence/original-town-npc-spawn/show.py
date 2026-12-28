import json,sys
d=json.load(open(sys.argv[1]+'/native.json'))
for r in d['rows']:
    last=r['steps'][-1] if r['steps'] else None
    fails=[s['fail'] for s in r['steps'] if s['fail']]
    born=[n for n in (last['s']['npcs'] if last else []) if n[11]==2]
    print(r['name'][:28].ljust(28), 'FAIL' if r['fail'] else '', [s['op']+':'+str(s['ret']) for s in r['steps']][1:6], 'pri',[s['s']['prioritized'] for s in r['steps']][:4], 'born',[(n[0],n[1],n[4],n[5],n[6]) for n in born], (fails[0][:200] if fails else '') + (r['fail'] or '')[:300])
