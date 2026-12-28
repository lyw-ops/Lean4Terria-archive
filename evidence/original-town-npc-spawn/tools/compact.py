import re,sys
# fold "ldsfld Main::npc; ldloc.s N; ldelem.ref; ldfld X" into "npc[N].X" and join straight-line runs
lines=[l.rstrip() for l in open(sys.argv[1])]
out=[];i=0
while i<len(lines):
    l=lines[i]
    m=re.match(r"\s+(IL_\w+) (\S+)\s*(.*)",l)
    if not m: out.append(l);i+=1;continue
    lab,op,arg=m.groups()
    if op=="ldsfld" and arg.endswith(("Main::npc","Main::player")) and i+3<len(lines):
        a=lines[i+1].split();b=lines[i+2].split();c=lines[i+3].split()
        if a[1].startswith("ldloc") and b[1]=="ldelem.ref" and c[1] in("ldfld","callvirt","ldflda"):
            out.append(f"  {lab} {arg.split('::')[1]}[{a[-1]}].{c[2].split('::')[-1]}");i+=4;continue
    out.append(f"  {lab} {op} {arg}".rstrip());i+=1
print("\n".join(out))
