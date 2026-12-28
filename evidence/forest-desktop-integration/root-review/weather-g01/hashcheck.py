import json,hashlib,os,sys
from pathlib import Path
base=Path('~/Documents/ChatGPT/Lean4Terria')
fi=base/'.lake/forest-desktop-integration'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rp=fi/'pickup-dust-client/weather-frozen-build/receipt.json'
print('receipt',sha(rp))
r=json.load(open(rp))
fr=Path(r['frozenRoot'])
print('exe',sha(fi/'pickup-dust-client/weather-frozen-build/lean4terria-tested'), r['executableSha256'])
bad=[];n=0;miss=[]
# frozenFiles are relative to frozenRoot
for k,v in r['frozenFiles'].items():
    p=fr/k
    if not p.is_file(): miss.append(k);continue
    n+=1
    if sha(p)!=v: bad.append(k)
print('frozenFiles',len(r['frozenFiles']),'checked',n,'missing',len(miss),'bad',len(bad),bad[:5],miss[:5])
# rewritten
n2=0;bad2=[]
for k,v in r['rewrittenFrozenSha256'].items():
    p=fr/k
    if p.is_file():
        n2+=1
        if sha(p)!=v: bad2.append(k)
    else: bad2.append('MISSING '+k)
print('rewritten',len(r['rewrittenFrozenSha256']),'ok-checked',n2,'bad',bad2[:5])
# modules sources: frozen source copies
bd=fi/'pickup-dust-client/weather-frozen-build'
b=json.load(open(fi/'weather-runtime/replay/binding.json'))
print('binding keys',list(b.keys()))
print('driver',sha(fi/'weather-runtime/replay/Replay.lean'),b['replaySourceSha256'])
print('replayexe',sha(fi/'weather-runtime/replay/client-replay'),b['executableSha256'] if 'executableSha256' in b else None)
print('replay obj',sha(fi/'weather-runtime/replay/Replay.o'),b['replayObjectSha256'])
# bindings vs receipt bindings and working tree
print('bindings equal receipt',b['bindings']==r['bindings'],len(b['bindings']))
drift=[];missing=[]
for k,v in b['bindings'].items():
    p=base/k
    if not p.is_file(): missing.append(k)
    elif sha(p)!=v: drift.append(k)
print('tree drift',len(drift),drift,'missing',missing)
# frozen source copies
src=bd/'source'
print('source dir',[x.name for x in src.iterdir()])
# modules sourceSha vs frozen source copies
mm=0;cnt=0;miss=[]
for name,m in r['modules'].items():
    cand=[src/m['source'],bd/'frozen'/m['source'],fr/m['source']]
    f=next((c for c in cand if c.is_file()),None)
    if f is None: miss.append(m['source']);continue
    cnt+=1
    if sha(f)!=m['sourceSha256']: mm+=1
print('module sources found',cnt,'mismatch',mm,'missing',len(miss),miss[:5])
