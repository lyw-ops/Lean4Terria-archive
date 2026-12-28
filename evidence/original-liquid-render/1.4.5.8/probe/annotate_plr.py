#!/usr/bin/env python3
"""Byte map of the personal-storage block of a 1.4.5.8 .plr plaintext (Player.Serialize order), as a test vector.
usage: annotate_plr.py <file.plr> [out.json]"""
import sys, json, struct
import plrdecode
path = sys.argv[1]; d = plrdecode.decrypt(path); o = plrdecode.parse(d)
p = o["offsets"]["banks"]; rows = []; layout = []
for b, size in (("bank", 9), ("bank2", 9), ("bank3", 9), ("bank4", 10)):
    start = p
    for k in range(40):
        t, st, pre = struct.unpack_from("<iiB", d, p)
        if t or st:
            row = dict(store=b, slot=k, offset=p, hex=d[p:p + size].hex(), type=t, stack=st, prefix=pre)
            if size == 10: row["favorited"] = bool(d[p + 9])
            rows.append(row)
        p += size
    layout.append(dict(store=b, offset=start, slots=40, bytes_per_slot=size, fields="i32 type, i32 stack, u8 prefix" + (", bool favorited" if size == 10 else "")))
layout.append(dict(store="voidVaultInfo", offset=p, bytes=1, value=d[p], bits="bit0 = IsVoidVaultEnabled (Player.Update: HasItem(4131))"))
out = dict(file=path, version=o["version"], plaintext_len=len(d), inventory_offset=o["offsets"]["inventory"], layout=layout, nonempty_slots=rows,
           next_field_buffs_offset=o["offsets"]["buffs"])
assert o["offsets"]["buffs"] == p + 1
txt = json.dumps(out, indent=1)
if len(sys.argv) > 2: open(sys.argv[2], "w").write(txt)
print(txt)
