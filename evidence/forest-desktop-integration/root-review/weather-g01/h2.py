import json,hashlib
from pathlib import Path
base=Path('~/Documents/ChatGPT/Lean4Terria');fi=base/'.lake/forest-desktop-integration'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.load(open(fi/'pickup-dust-client/weather-frozen-build/receipt.json'));fr=Path(r['frozenRoot'])
bad=[k for k,v in r['frozenFiles'].items() if sha(fr/k)!=v]
print(len(bad),'non-setup',[k for k in bad if not k.endswith('.setup.json')],'all in rewritten',all(k in r['rewrittenFrozenSha256'] for k in bad))
print('rewritten match disk',all(sha(fr/k)==v for k,v in r['rewrittenFrozenSha256'].items()))
print('orig sha match for setup ones? count orig==', sum(1 for k in bad if r['originalArtifactSha256'].get(k)==r['frozenFiles'][k]))
# external originals still in workspace?
miss=0;diff=0
for k,v in r['originalArtifactSha256'].items():
    pass
# tree compare of frozen source copies vs tree
src=fi/'pickup-dust-client/weather-frozen-build/source'
d=[];n=0
for f in src.rglob('*'):
    if f.is_file():
        rel=f.relative_to(src);t=base/rel;n+=1
        if not t.is_file() or sha(t)!=sha(f): d.append(str(rel))
print('source copies',n,'differ from tree',len(d),d[:10])
