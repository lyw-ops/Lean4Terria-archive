import gzip,json,struct,glob,sys
def f32(b): return struct.unpack('<f', struct.pack('<I', b))[0]
path, scn = sys.argv[1], sys.argv[2]; keys = sys.argv[3].split(',') if len(sys.argv) > 3 else ['direction','velocity','ai']
lim = int(sys.argv[4]) if len(sys.argv) > 4 else 40
for line in gzip.open(path,'rt'):
    r=json.loads(line); i=r['in']
    if i.get('scn')!=scn: continue
    n=0
    for t,f in enumerate(r['out']['frames']):
        b=f['b']; sel={k:b[k] for k in keys if k in b}
        if not sel: continue
        def dec(k,v):
            if k in ('velocity','position','ai','oldVelocity'): return [round(f32(x),4) for x in v]
            return v
        print(t, {k:dec(k,v) for k,v in sel.items()}); n+=1
        if n>=lim: break
