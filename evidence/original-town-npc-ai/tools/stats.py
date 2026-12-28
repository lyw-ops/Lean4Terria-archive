import json,sys,struct
fb=lambda b: struct.unpack('<f',struct.pack('<I',b))[0]
for line in open(sys.argv[1]+'/corpus.ndjson'):
    r=json.loads(line); c=r['in']; o=r.get('out')
    if c['kind']=='survey': continue
    if c['kind']=='heal': print(c['name'], 'cost',o['cost'],'life',o['life'],'dialog',o['dialog'],'err',o['error'], 'svc',o['nurseService'], [b for b in o['buffs'] if b[0]][:5]); continue
    fr=o['frames']; last=fr[-1]; fails=[f['fail'] for f in fr if f['fail']]
    ais=sorted(set(fb(n[14]) for f in fr for n in f['npcs']))
    doors=sum(1 for a,b in zip(fr,fr[1:]) if a['tiles']!=b['tiles'])
    n0=last['npcs'][0]
    print(c['name'][:16].ljust(16), len(fr)-1, 'ai0', ais, 'doorchanges', doors, 'end x', round(fb(n0[2])/16,1), fails[:1])
