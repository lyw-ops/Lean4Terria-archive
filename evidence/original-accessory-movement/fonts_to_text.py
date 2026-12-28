"""Derive fonts.txt (line format readable from Mono without System.Text.Json) from fonts.json (cloned from
../original-healing-potions, extracted there from the installed Combat_Text/Combat_Crit .xnb). Lossless:
FONT name spacingBits lineSpacing defaultCharCode pageCount; PAGE w h n; then n lines
'charCode gx gy gw gh px py pw ph k0 k1 k2' (kerning as float bits)."""
import json, sys
d = json.load(open('fonts.json'))
out = []
for name in ("Combat_Text", "Combat_Crit"):
    f = d[name]
    out.append(f"FONT {name} {f['spacing_bits']} {f['line_spacing']} {ord(f['default'])} {len(f['pages'])}")
    for p in f['pages']:
        n = len(p['chars'])
        assert len(p['glyphs']) == len(p['padding']) == len(p['kerning']) == n
        out.append(f"PAGE {p['texture']['width']} {p['texture']['height']} {n}")
        for i in range(n):
            out.append(" ".join(map(str, [ord(p['chars'][i]), *p['glyphs'][i], *p['padding'][i], *p['kerning'][i]])))
open('fonts.txt', 'x').write("\n".join(out) + "\n")
