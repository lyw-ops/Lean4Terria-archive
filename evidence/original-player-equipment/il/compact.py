import re,sys
def compact(path,lo=0,hi=10**9):
    out=[]
    for l in open(path).read().split("\n"):
        m=re.match(r"\s*IL_(\w+)\s+(\S+)\s*(.*)",l)
        if not m: continue
        off,op,arg=m.groups()
        if not (lo<=int(off,16)<=hi): continue
        arg=arg.replace("Terraria.","").replace("System.IO.BinaryWriter::","W.").replace("System.IO.BinaryReader::","R.").replace("System.","").replace("Microsoft.Xna.Framework.","")
        if op in("call","callvirt","newobj"): out.append(f"{off}:{arg}")
        elif op in("ldfld","ldsfld","ldflda","stfld","stsfld"): out.append(f"{off}:{'=' if op.startswith('st') else ''}.{arg.split('::')[-1]}")
        elif op.startswith("ldc.i4") and arg and abs(int(arg))>2: out.append(f"{off}:#{arg}")
        elif op.startswith("ldc.r"): out.append(f"{off}:#{arg}")
        elif op.startswith(("blt","bge","ble","bgt","beq","bne","brtrue","brfalse","br")): out.append(f"{off}:{op}->{arg[-4:]}")
        elif op=="switch": out.append(f"{off}:switch")
    return " | ".join(out)
if __name__=="__main__":
    a=sys.argv
    print(compact(a[1],int(a[2],16) if len(a)>2 else 0,int(a[3],16) if len(a)>3 else 10**9)[:int(a[4]) if len(a)>4 else 6000])
