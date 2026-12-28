import json,sys
R=set(json.load(open(sys.argv[1]))); a,b=int(sys.argv[3],16),int(sys.argv[4],16)
out=[]
for l in open(sys.argv[2]):
    t=l.split()
    if t and t[0].startswith('IL_'):
        o=int(t[0][3:],16)
        if a<=o<b and o in R:
            s=l.rstrip().replace('Terraria.','').replace('Microsoft.Xna.Framework.','').replace('System.','')
            out.append(s)
open(sys.argv[5],'w').write('\n'.join(out)+'\n'); print(len(out))
