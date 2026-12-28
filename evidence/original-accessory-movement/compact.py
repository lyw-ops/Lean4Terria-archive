import sys,re
lo,hi=sys.argv[2],sys.argv[3]
out=[]
for l in open(sys.argv[1]):
    l=l.rstrip('\n')
    if ': ' not in l: continue
    off,ins=l.split(': ',1)
    if not (lo<=off<hi): continue
    ins=re.sub(r' #f32=[0-9A-F]+','',ins)
    ins=ins.replace('ldarg.0','this').replace('Player::','').replace('Entity::','').replace('Single ','').replace('Int32 ','').replace('Boolean ','').replace('ldfld ','.').replace('stfld ','=.').replace('ldflda Vector2 ','&').replace('ldc.i4.','#').replace('ldc.r4 ','#f').replace('ldc.i4 ','#').replace('Vector2::','v.')
    out.append(f'{off}:{ins}')
print(';'.join(out))
