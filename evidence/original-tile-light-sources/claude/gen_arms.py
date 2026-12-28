"""Generate provenance-bound constant arm tables for the five large frame switches of
TileLightScanner.ApplyTileLight (token 100672134) from the Cecil dump of the unmodified exe.

Only exact instruction shapes are recognised; any other arm makes the script fail, so every
non-table arm is transcribed by hand in Lean.  Output: OriginalTileLightSources/Arms.lean.

    python3 -I gen_arms.py DUMP_IL_DIR OUT_LEAN
"""
import hashlib, re, sys
from pathlib import Path

il_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
src = next(il_dir.glob("TileLightScanner.ApplyTileLight-100672134.il"))
text = src.read_text()
ins, at = [], {}
for line in text.splitlines():
    m = re.match(r"IL_([0-9a-f]{4}): (\S+)(?: (.*))?$", line)
    if m:
        at[int(m.group(1), 16)] = len(ins)
        ins.append((int(m.group(1), 16), m.group(2), m.group(3) or ""))

EPI = 0x45A8


def label(op):
    return int(op.split("IL_")[1][:4], 16)


def f32(operand):
    m = re.search(r"#f32=([0-9A-F]{8})", operand)
    return (operand.split()[0], m.group(1))


def lit(v):
    s, bits = v
    return f"(f32 0x{bits} /- {s} -/)"


def seq(i, shape):
    """Match `shape` (list of (opcode, operand-predicate|None)) starting at instruction i."""
    got = []
    for k, (op, pred) in enumerate(shape):
        if i + k >= len(ins):
            return None
        o, opc, opd = ins[i + k]
        if opc != op or (pred is not None and not pred(opd)):
            return None
        got.append(opd)
    return got


def classify(off):
    i = at[off]
    o, op, opd = ins[i]
    # ---- constant assignment block: [ldc.r4 a stloc.0]? [.. stloc.1]? [.. stloc.2]? [ldc.i4.1 stloc.3]? br
    vals, j, flag = {}, i, False
    while ins[j][1] == "ldc.r4" and ins[j + 1][1] in ("stloc.0", "stloc.1", "stloc.2"):
        vals[int(ins[j + 1][1][-1])] = f32(ins[j][2]); j += 2
    if ins[j][1] == "ldc.i4.1" and ins[j + 1][1] == "stloc.3":
        flag = True; j += 2
    if (vals or flag) and ins[j][1] in ("br", "br.s") and label(ins[j][2]) == EPI:
        ch = lambda k: f"(some {lit(vals[k])})" if k in vals else "none"
        return f".const {ch(0)} {ch(1)} {ch(2)} {'true' if flag else 'false'}"
    # ---- paint-or-constant: color()==0 -> (r,g,b); else paint flag
    g = seq(i, [("ldarg.1", None), ("callvirt", lambda s: "Tile::color()" in s), ("brtrue.s", None),
                ("ldc.r4", None), ("stloc.0", None), ("ldc.r4", None), ("stloc.1", None), ("ldc.r4", None),
                ("stloc.2", None), ("br", lambda s: label(s) == EPI), ("ldc.i4.1", None), ("stloc.3", None),
                ("br", lambda s: label(s) == EPI)])
    if g and label(g[2]) == ins[i + 10][0]:
        return f".paintedOr {lit(f32(g[3]))} {lit(f32(g[5]))} {lit(f32(g[7]))}"
    # ---- demon torch blend: r = A*d + B*(C - d); g = G; b = D*d + E*(F - d)
    dt = lambda s: "Main::demonTorch" in s
    g = seq(i, [("ldc.r4", None), ("ldsfld", dt), ("mul", None), ("ldc.r4", None), ("ldc.r4", None), ("ldsfld", dt),
                ("sub", None), ("mul", None), ("add", None), ("stloc.0", None), ("ldc.r4", None), ("stloc.1", None),
                ("ldc.r4", None), ("ldsfld", dt), ("mul", None), ("ldc.r4", None), ("ldc.r4", None), ("ldsfld", dt),
                ("sub", None), ("mul", None), ("add", None), ("stloc.2", None), ("br", lambda s: label(s) == EPI)])
    if g:
        a = [lit(f32(g[k])) for k in (0, 3, 4, 10, 12, 15, 16)]
        return f".demonBlend {' '.join(a)}"
    # ---- hslToRgb(demonTorch*K + H, S, L, 255).ToVector3() * M
    g = seq(i, [("ldsfld", dt), ("ldc.r4", None), ("mul", None), ("ldc.r4", None), ("add", None), ("ldc.r4", None),
                ("ldc.r4", None), ("ldc.i4", lambda s: s == "255"), ("call", lambda s: "Main::hslToRgb(" in s),
                ("stloc.s", None), ("ldloca.s", None), ("call", lambda s: "Color::ToVector3()" in s),
                ("ldc.r4", None), ("call", lambda s: "Vector3::op_Multiply(" in s), ("dup", None),
                ("ldfld", None), ("stloc.0", None), ("dup", None), ("ldfld", None), ("stloc.1", None),
                ("ldfld", None), ("stloc.2", None), ("br", lambda s: label(s) == EPI)])
    if g:
        a = [lit(f32(g[k])) for k in (1, 3, 5, 6, 12)]
        return f".demonHsl {' '.join(a)}"
    # ---- GetShimmerBaseColor((float)x,(float)y) * M, each of XYZ clamped to [0,1]
    clamp = [("ldc.r4", lambda s: s.startswith("0 ")), ("ldc.r4", lambda s: s.startswith("1 ")),
             ("call", lambda s: "MathHelper::Clamp(System.Single" in s)]
    g = seq(i, [("ldarg.2", None), ("conv.r4", None), ("ldarg.3", None), ("conv.r4", None),
                ("call", lambda s: "LiquidRenderer::GetShimmerBaseColor" in s), ("ldc.r4", None),
                ("call", lambda s: "Vector4::op_Multiply(" in s), ("dup", None), ("ldfld", lambda s: "::X" in s), *clamp,
                ("stloc.0", None), ("dup", None), ("ldfld", lambda s: "::Y" in s), *clamp, ("stloc.1", None),
                ("ldfld", lambda s: "::Z" in s), *clamp, ("stloc.2", None), ("br", lambda s: label(s) == EPI)])
    if g:
        return f".shimmerClamped {lit(f32(g[5]))}"
    # ---- TorchID.TorchColor(K, out r, out g, out b)
    g = seq(i, [("ldc.i4.s", None), ("ldloca.s", lambda s: s == "V_0"), ("ldloca.s", lambda s: s == "V_1"),
                ("ldloca.s", lambda s: s == "V_2"), ("call", lambda s: "TorchID::TorchColor" in s),
                ("br", lambda s: label(s) == EPI)])
    if g:
        return f".torch {int(g[0])}"
    return None


def switch_at(off):
    i = at[off]
    assert ins[i][1] == "switch", (hex(off), ins[i])
    targets = [int(t[3:], 16) for t in ins[i][2].split(",")]
    nxt = ins[i + 1]
    assert nxt[1] in ("br", "br.s")
    return targets, label(nxt[2])


SWITCHES = [  # (Lean name, switch offset, native meaning)
    ("lampArms", 0x19E4, "type 93 lamps: index = frameY / 54 - 1 (frameX == 0)"),
    ("candleArms", 0x217B, "type 33 candles: index = frameY / 22 (frameX == 0)"),
    ("candelabraArms", 0x285A, "types 100/173 candelabras: index = frameY / 36 - 1 (frameX < 36)"),
    ("chandelierArms", 0x2F59, "type 34 chandeliers: index = frameY / 54 + 37 * (frameX / 108) - 7 (frameX % 108 < 54)"),
    ("lanternArms", 0x386F, "type 42 lanterns: index = frameY / 36 (frameX == 0)"),
]
SPECIAL = {}  # label -> name of a hand-written Lean arm
for name, special in (("lantern3a36", 0x3A36), ("lantern3a7a", 0x3A7A)):
    SPECIAL[special] = name

lines = []
emit = lines.append
dump_sha = hashlib.sha256(src.read_bytes()).hexdigest()
emit("import Lean4Terria.OriginalTileLightSources.Basic")
emit("")
emit("/-! GENERATED by `.lake/original-tile-light-sources/claude/gen_arms.py` — do not edit.")
emit("")
emit(f"Source: `{src.name}` (Cecil dump of the unmodified desktop `Terraria.exe`")
emit("d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0), dump sha256")
emit(f"`{dump_sha}`.")
emit("Every element is the switch arm the native `switch` jumps to for that index; the comment is")
emit("the IL label.  Float literals are the exact `ldc.r4` bit patterns. -/")
emit("")
emit("namespace Lean4Terria.OriginalTileLightSources.Arms")
emit("open Lean4Terria.OriginalTileLightSources")
emit("")
total = 0
for name, off, meaning in SWITCHES:
    targets, default = switch_at(off)
    emit(f"/-- `switch` at IL_{off:04x}: {meaning}. {len(targets)} cases. -/")
    emit(f"def {name} : Array Arm := #[")
    body = []
    for k, t in enumerate(targets):
        arm = f".special .{SPECIAL[t]}" if t in SPECIAL else classify(t)
        if arm is None:
            raise SystemExit(f"unrecognised arm IL_{t:04x} in switch IL_{off:04x} case {k}")
        body.append((arm, f"  -- [{k}] IL_{t:04x}"))
    emit("\n".join(f"  {a}{',' if n + 1 < len(body) else ''}{c}" for n, (a, c) in enumerate(body)))
    emit("]")
    darm = classify(default)
    if darm is None:
        raise SystemExit(f"unrecognised default IL_{default:04x}")
    emit(f"/-- default arm of IL_{off:04x} (IL_{default:04x}). -/")
    emit(f"def {name}Default : Arm := {darm}")
    emit("")
    total += len(targets)
emit("end Lean4Terria.OriginalTileLightSources.Arms")
out.write_text("\n".join(lines) + "\n")
print(f"{total} arms from {len(SWITCHES)} switches -> {out}")
