#!/usr/bin/env python3
"""A small CIL interpreter for the vanilla 1.4.5.8 natural-spawn code (stdlib only).

It executes the IL of NPC.SpawnNPC / Spawner.* straight from the locally installed TerrariaServer.exe (read with
cil_probe.py) against the data one capture dumped from the vanilla host (statics, bool sets, a tile box, the player).
Every UnifiedRandom call is logged with the method and IL offset that made it, so one replay gives the exact path,
the random stream and the result; the caller compares that with what the host itself produced (draw count, final
SeedArray, spawned NPC).

Scope: whatever the forest fixture reaches.  Anything else - a static the capture did not dump, a method that is not
implemented natively and has no IL body, an opcode not listed - raises Missing(...), never a guess.
Float semantics: Mono keeps float32 arithmetic in float32 (both operands r4 -> result rounded to r4), r8 otherwise."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cil_probe import Assembly, decode, T_METHOD, T_MEMBERREF
import importlib.util
_spec = importlib.util.spec_from_file_location("uni", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uni.py"))
uni = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(uni)

class Missing(Exception): pass
class Stop(Exception):
    def __init__(self, what): self.what = what

def f32(x): return struct.unpack("<f", struct.pack("<f", x))[0]
def i32(x):
    x &= 0xFFFFFFFF
    return x - (1 << 32) if x & 0x80000000 else x

class F:                      # a float on the evaluation stack, r4 or r8
    __slots__ = ("v", "r4")
    def __init__(self, v, r4): self.v, self.r4 = (f32(v) if r4 else float(v)), r4
    def __repr__(self): return ("%rf" if self.r4 else "%rd") % self.v

class Ref:                    # managed pointer: read/write a slot
    def __init__(self, get, put, desc): self.get, self.put, self.desc = get, put, desc
    def __repr__(self): return "&" + self.desc

class Obj(dict):
    def __init__(self, typ, **kw): super().__init__(kw); self.typ = typ
    def __repr__(self): return "<%s>" % self.typ

VALUETYPES = {"Vector2", "Vector4", "Point", "Rectangle", "Color", "Microsoft.Xna.Framework.Vector2", "Microsoft.Xna.Framework.Rectangle"}
def vcopy(v):
    """.NET value-type semantics: loading or storing a struct copies it"""
    if isinstance(v, Obj) and v.typ in VALUETYPES:
        o = Obj(v.typ); o.update(v); return o
    return v

def vec(x, y): return Obj("Vector2", X=F(x, True), Y=F(y, True))
def rect(x, y, w, h): return Obj("Rectangle", X=i32(x), Y=i32(y), Width=i32(w), Height=i32(h))

class Tile:
    """Main.tile[x, y] as the capture dumped it: [type, active, half, inActive, slope, liquid, liquidType, wall]."""
    def __init__(self, x, y, raw):
        self.x, self.y = x, y
        t = list(raw or [0, 0, 0, 0, 0, 0, 0, 0])
        if len(t) < 11: t += [0] * (11 - len(t))
        self.type, self.act, self.half, self.inact, self.slope, self.liquid, self.ltype, self.wall, self.frameX, self.frameY, self.color = t[:11]
    def __repr__(self): return "Tile(%d,%d)" % (self.x, self.y)

def sig_info(blob):
    """(hasthis, nparams, returns_void) from a method signature blob"""
    b0 = blob[0]; p = 1
    if b0 & 0x10: p += 1              # generic param count (small)
    n = blob[p]; p += 1
    return bool(b0 & 0x20), n, blob[p] == 0x01

class Interp:
    def __init__(self, exe, data, log_calls=False, int_arrays=()):
        self.int_arrays = set(int_arrays)
        self.asm = Assembly(exe)
        self.data = data
        self.st = dict(data["statics"]); self.st.update({"get:" + k: v for k, v in data["getters"].items()})
        self.arrays = {}
        for k, v in data["arrays"].items():
            n = [x for x in v if isinstance(x, list)][0][1]
            vals = [x for x in v if not isinstance(x, list)]
            # DUMPARR writes an int[] in full and a bool[] as the indices that are true
            self.arrays[k] = (list(vals), n, "int") if len(vals) == n and n > 0 and k in self.int_arrays else (set(vals), n, "bool")
        self.box = data["box"]; self.tiles = data["tiles"]
        self.rand = None; self.draws = []; self.trace = []; self.events = []; self.exec_log = None; self.last_op = (0, ''); self.continue_newnpc = False; self.newnpcs = []; self.npc_types = []; self.cache = {}; self.statics_written = {}
        self.methods = {}
        for t, m, rid, rva in self.asm.methods(): self.methods.setdefault("%s::%s" % (t, m), []).append((rid, rva))
        self.log_calls = log_calls; self.depth = 0
        self.player = None

    # ---- data access -------------------------------------------------------------------------------------------
    def static(self, name):
        if name in self.statics_written: return self.statics_written[name]
        t, f = name.rsplit("::", 1)
        key = NESTED.get(t, t) + ":"
        if key + f in self.st:
            v = self.st[key + f]
            if isinstance(v, list) and len(v) == 2: return vec(struct.unpack("<f", struct.pack("<I", v[0] & 0xFFFFFFFF))[0], struct.unpack("<f", struct.pack("<I", v[1] & 0xFFFFFFFF))[0])
            if isinstance(v, bool): return int(v)
            if isinstance(v, str):
                try: return int(v)
                except ValueError: return v
            if isinstance(v, float): return F(v, False) if f in F64_STATICS else F(v, True)
            return v
        aq = None if t == "Sets" else NESTED.get(t, t)
        for k, (s, n, kind) in self.arrays.items():
            if k.endswith(":" + f) and (aq is None or k.startswith(aq + ":")):
                return ("iarr", k, s, n) if kind == "int" else ("arr", k, s, n)
        if name == "Terraria.Main::rand": return self.rand
        if name == "Terraria.WorldGen::TownManager": return Obj("TownRoomManager")
        if name == "Terraria.Main::tile": return ("tiles",)
        if name == "Terraria.Main::dust": return ("dusts",)
        if name == "Terraria.Main::player": return ("players",)
        if name == "Terraria.Main::npc": return ("npcs",)
        raise Missing("static " + name)

    def tile(self, x, y):
        x0, y0, x1, y1 = self.box
        if not (x0 <= x <= x1 and y0 <= y <= y1): raise Missing("tile outside the dumped box: %d,%d" % (x, y))
        return Tile(x, y, self.tiles.get("%d,%d" % (x, y)))

    # ---- methods -----------------------------------------------------------------------------------------------
    def body(self, rid):
        if rid not in self.cache:
            r = self.asm.row(T_METHOD, rid)
            ins = list(decode(self.asm.body(r[0])))
            idx = {o: i for i, (o, _, _, _) in enumerate(ins)}
            hasthis, n, void = sig_info(self.asm.blob_at(r[4]))
            self.cache[rid] = (ins, idx, hasthis, n, void, self.asm.method_name(rid))
        return self.cache[rid]

    def call_def(self, rid, args):
        ins, idx, hasthis, n, void, name = self.body(rid)
        self.depth += 1
        try: return self.run(name, ins, idx, args)
        except (Missing, Stop): raise
        except Exception as e:
            raise Missing("python error %r in %s (last IL_%04x %s)" % (e, name, self.last_op[0], self.last_op[1]))
        finally: self.depth -= 1

    def run(self, name, ins, idx, args):
        loc = {}; stack = []; pc = 0
        args = list(args)
        def larg(i):
            return Ref(lambda: args[i], lambda v: args.__setitem__(i, v), "%s.arg%d" % (name, i))
        def lloc(i):
            return Ref(lambda: loc.get(i, 0), lambda v: loc.__setitem__(i, v), "%s.loc%d" % (name, i))
        while True:
            o, op, v, kind = ins[pc]; pc += 1
            self.last_op = (o, op)
            if self.exec_log is not None: self.exec_log.append((self.depth, name, o, op, v, kind, len(self.draws)))
            tok = self.asm.token(v) if kind == "tok" else None
            if op == "nop": continue
            if op.startswith("ldarg.") and op[-1].isdigit(): stack.append(vcopy(args[int(op[6:])])); continue
            if op in ("ldarg.s", "ldarg"): stack.append(vcopy(args[v])); continue
            if op in ("starg.s", "starg"): args[v] = stack.pop(); continue
            if op in ("ldarga.s", "ldarga"): stack.append(larg(v)); continue
            if op.startswith("ldloc.") and op[-1].isdigit(): stack.append(vcopy(loc.get(int(op[6:]), 0))); continue
            if op in ("ldloc.s", "ldloc"): stack.append(vcopy(loc.get(v, 0))); continue
            if op.startswith("stloc.") and op[-1].isdigit(): loc[int(op[6:])] = vcopy(stack.pop()); continue
            if op in ("stloc.s", "stloc"): loc[v] = vcopy(stack.pop()); continue
            if op in ("ldloca.s", "ldloca"): stack.append(lloc(v)); continue
            if op == "ldc.i4": stack.append(i32(v)); continue
            if op == "ldc.r4": stack.append(F(v, True)); continue
            if op == "ldc.r8": stack.append(F(v, False)); continue
            if op == "ldnull": stack.append(None); continue
            if op == "dup": stack.append(stack[-1]); continue
            if op == "pop": stack.pop(); continue
            if op == "ret":
                return stack.pop() if stack else None
            if op == "op66": a = stack.pop(); stack.append(i32(~a)); continue                       # not
            if op in ("add", "sub", "mul", "div", "op5f", "op60", "rem", "op5d", "op5c", "op5e", "op61"):
                b = stack.pop(); a = stack.pop(); stack.append(arith(op, a, b)); continue
            if op in ("op62", "op63", "op64"):          # shl / shr / shr.un
                b = stack.pop(); a = stack.pop()
                stack.append(i32(a << b) if op == "op62" else (a >> b) if op == "op63" else i32((a & 0xFFFFFFFF) >> b)); continue
            if op == "op65": a = stack.pop(); stack.append(F(-a.v, a.r4) if isinstance(a, F) else i32(-a)); continue
            if op == "conv.i4": a = stack.pop(); stack.append(i32(int(a.v)) if isinstance(a, F) else i32(a)); continue
            if op == "conv.i2":
                a = stack.pop(); a = int(a.v) if isinstance(a, F) else a; a &= 0xFFFF; stack.append(a - 0x10000 if a & 0x8000 else a); continue
            if op == "conv.u1": a = stack.pop(); stack.append((int(a.v) if isinstance(a, F) else a) & 0xFF); continue
            if op in ("op6d", "op6e", "conv.i8", "opd1", "ope0", "opd3", "op76"):
                a = stack.pop(); a = int(a.v) if isinstance(a, F) else a
                if op == "opd1": a &= 0xFFFF
                elif op in ("op6d", "ope0"): a &= 0xFFFFFFFF
                elif op == "op6e": a &= 0xFFFFFFFFFFFFFFFF
                elif op == "op76": stack.append(F(float(a & 0xFFFFFFFF), False)); continue
                stack.append(a); continue
            if op == "conv.r4": a = stack.pop(); stack.append(F(a.v if isinstance(a, F) else a, True)); continue
            if op == "conv.r8": a = stack.pop(); stack.append(F(a.v if isinstance(a, F) else a, False)); continue
            if op in ("ceq", "cgt", "clt", "fe03", "fe05"):
                b = stack.pop(); a = stack.pop(); x, y = num(a), num(b)
                if op in ("fe03", "fe05") and isinstance(x, int) and isinstance(y, int) and not (a is None or b is None):
                    x &= 0xFFFFFFFF; y &= 0xFFFFFFFF            # cgt.un / clt.un on integers
                stack.append(int({"ceq": x == y, "cgt": x > y, "clt": x < y, "fe03": x > y, "fe05": x < y}[op])); continue
            if kind == "br":
                cond = op.rstrip(".s")
                if cond in ("br", "leave"): pc = idx[v]; continue
                if cond in ("brtrue", "brfalse"):
                    a = stack.pop(); t = truthy(a)
                    if (cond == "brtrue") == t: pc = idx[v]
                    continue
                b = stack.pop(); a = stack.pop(); x, y = num(a), num(b)
                if cond in ("bge.un", "bgt.un", "ble.un", "blt.un") and isinstance(x, int) and isinstance(y, int):
                    x &= 0xFFFFFFFF; y &= 0xFFFFFFFF            # integer ".un": unsigned comparison
                t = {"beq": x == y, "bne.un": x != y, "bge": x >= y, "bgt": x > y, "ble": x <= y, "blt": x < y,
                     "bge.un": x >= y, "bgt.un": x > y, "ble.un": x <= y, "blt.un": x < y}[cond]
                if t: pc = idx[v]
                continue
            if op == "switch":
                a = stack.pop(); tg = [int(s[3:], 16) for s in v.split("[")[1].rstrip("]").split()]
                if 0 <= a < len(tg): pc = idx[tg[a]]
                continue
            if op in ("op46", "op47", "op48", "op49", "op4a", "op4b", "op4c", "op4d", "op4e", "op4f", "op50"):   # ldind.*
                stack.append(vcopy(stack.pop().get())); continue
            if op in ("op51", "op52", "op53", "op54", "op55", "op56", "op57"):                                  # stind.*
                val = stack.pop(); r = stack.pop()
                if op == "op56" and isinstance(val, F): val = F(val.v, True)
                if op == "op57" and isinstance(val, F): val = F(val.v, False)
                r.put(vcopy(val)); continue
            if op == "ldsfld": stack.append(self.static(tok)); continue
            if op == "stsfld": self.statics_written[tok] = stack.pop(); continue
            if op == "ldfld":
                obj = stack.pop(); stack.append(vcopy(self.field(obj, tok))); continue
            if op == "ldflda":
                obj = stack.pop(); f = tok.split("::")[1]
                stack.append(Ref(lambda obj=obj, f=f: self.field(obj, "x::" + f), lambda val, obj=obj, f=f: self.setfield(obj, f, val), "%r.%s" % (obj, f))); continue
            if op == "stfld":
                val = stack.pop(); obj = stack.pop(); self.setfield(obj, tok.split("::")[1], vcopy(val)); continue
            if op in ("ldelem.u1", "ldelem.i1", "ldelem.ref", "ldelem.i4", "op98", "op97", "op92", "op93", "op95", "op96", "ldelem", "op99"):
                i = stack.pop(); a = stack.pop(); stack.append(vcopy(self.elem(a, i))); continue
            if op in ("isinst", "castclass"):
                o2 = stack.pop(); want = tok.split(".")[-1]
                ok_ = isinstance(o2, Obj) and o2.typ.split(".")[-1] == want
                if op == "castclass" and not ok_ and o2 is not None: raise Missing("castclass %s on %r" % (tok, o2))
                stack.append(o2 if ok_ else None); continue
            if op == "ldobj":
                r = stack.pop(); stack.append(vcopy(r.get() if isinstance(r, Ref) else r)); continue
            if op == "stobj":
                val = stack.pop(); r = stack.pop(); r.put(val); continue
            if op == "initobj":
                r = stack.pop(); o = Obj(tok); o.zero = True; r.put(o); continue
            if op == "ldelema":
                i = stack.pop(); a = stack.pop()
                if isinstance(a, tuple) and a[0] == "arrmap":
                    m = a[2]
                    if i not in m: raise Missing("array %s[%d] not captured" % (a[1], i))
                    stack.append(Ref(lambda m=m, i=i: m[i], lambda val, m=m, i=i: m.__setitem__(i, val), "%s[%d]" % (a[1], i))); continue
                if isinstance(a, list):
                    stack.append(Ref(lambda a=a, i=i: a[1 + i], lambda val, a=a, i=i: a.__setitem__(1 + i, val), "arr[%d]" % i)); continue
                raise Missing("ldelema on %r" % (a,))
            if op == "newarr":
                n = stack.pop(); stack.append(["arr:" + tok] + [0] * n); continue
            if op in ("op9c", "op9d", "op9e", "stelem.i1", "stelem.i4", "opa0", "opa1", "stelem.ref", "op9b", "stelem"):
                val = stack.pop(); i = stack.pop(); a = stack.pop()
                if isinstance(a, tuple) and a[0] == "arrmap": a[2][i] = val; continue
                if isinstance(a, tuple) and a[0] == "arr":           # a captured static bool array: (tag, key, true-set, n)
                    if truthy(val): a[2].add(i)
                    else: a[2].discard(i)
                    continue
                a[1 + i] = val; continue
            if op == "ldlen":
                a = stack.pop()
                if isinstance(a, tuple) and a[0] == "arrmap":
                    # captured NPC arrays: oldPos / oldRot hold 10 entries (NPCID.Sets.TrailCacheLength default)
                    stack.append({"oldPos": 10, "oldRot": 10, "ai": 4, "localAI": 4, "buffType": 20, "buffTime": 20, "immune": 256, "playerInteraction": 256}[a[1]])
                elif isinstance(a, tuple) and a[0] in ("arr", "iarr"): stack.append(a[3])
                else: stack.append(len(a) - 1)
                continue
            if op == "call" and tok == "tok:2b000006":
                # Terraria.Utils.Swap<int>(ref a, ref b) (SolidTilesVersatile IL_0008)
                rb = stack.pop(); ra = stack.pop(); va, vb = ra.get(), rb.get(); ra.put(vb); rb.put(va); continue
            if op == "call" and tok == "tok:2b000005":
                # Terraria.Utils.Clamp<int>(value, min, max) (DrownCollision IL_00b6 …): value < min ? min : value > max ? max : value
                hi = stack.pop(); lo = stack.pop(); val = stack.pop()
                if any(isinstance(x, F) for x in (hi, lo, val)): raise Missing("Utils.Clamp on floats")
                stack.append(lo if val < lo else hi if val > hi else val); continue
            if op in ("call", "callvirt") and tok in ("tok:2b000062", "tok:2b000063"):
                # Terraria.Utils.SelectRandom<T>(UnifiedRandom r, params T[] choices) = choices[r.Next(choices.Length)]
                # (the only generic SelectRandom in the assembly; IL: ldarg.1 ldarg.0 ldarg.1 ldlen conv.i4 callvirt Next(int) ldelem)
                arr = stack.pop(); r = stack.pop(); assert r is self.rand and isinstance(arr, list)
                k = self.rand.next(len(arr) - 1)
                self.draws.append(dict(at="%s IL_%04x" % (name, o), call="SelectRandom(%s)" % arr[1:], result=arr[1 + k]))
                stack.append(arr[1 + k]); continue
            if op in ("call", "callvirt", "newobj"):
                res = self.call(op, v, tok, stack, name, o)
                if res is not NOVALUE: stack.append(res)
                continue
            raise Missing("opcode %s at %s IL_%04x" % (op, name, o))

    def field(self, obj, tok):
        f = tok.split("::")[1]
        if isinstance(obj, Ref): obj = obj.get()
        if obj == 0 and tok.startswith("Microsoft.Xna.Framework."): return F(0.0, True) if f in ("X", "Y") and "Vector2" in tok else 0
        if isinstance(obj, Tile):
            if f == "type": return obj.type
            if f == "wall": return obj.wall
            if f == "liquid": return obj.liquid
            if f == "frameX": return obj.frameX
            if f == "frameY": return obj.frameY
            raise Missing("Tile field " + f)
        if isinstance(obj, Obj):
            if f in obj: return obj[f]
            if getattr(obj, "zero", False): return 0           # default(struct): every field zero
            if obj.typ == "Player" and f == "inventory": return ("items", [obj["inv%d" % i] for i in range(10)])
            if obj.typ == "Item" and f == "type": return obj["type"]
            if obj.typ == "Player": raise Missing("player field " + f)
            if obj.typ == "Spawner": return 0          # fields not yet written (new object: default 0 / false)
            raise Missing("%s field %s" % (obj.typ, f))
        raise Missing("ldfld %s on %r" % (tok, obj))

    def setfield(self, obj, f, val):
        if isinstance(obj, Ref):
            r = obj; obj = r.get()
            if obj == 0 or obj is None:            # a zero-initialised struct local / field written through its address
                obj = Obj("struct"); obj.zero = True; r.put(obj)
        if isinstance(obj, Obj): obj[f] = val; return
        raise Missing("stfld %s on %r" % (f, obj))

    def elem(self, a, i):
        if isinstance(a, tuple) and a[0] == "iarr":
            _, k, vals, n = a
            if not 0 <= i < n: raise IndexError(k)
            return vals[i]
        if isinstance(a, tuple) and a[0] == "arr":
            _, k, s, n = a
            if not 0 <= i < n: raise IndexError(k)
            return int(i in s)
        if isinstance(a, tuple) and a[0] == "arrmap":
            if i not in a[2]: raise Missing("array %s[%d] not captured" % (a[1], i))
            return a[2][i]
        if isinstance(a, tuple) and a[0] == "items":
            if not 0 <= i < len(a[1]): raise Missing("inventory slot %d not captured" % i)
            return Obj("Item", type=a[1][i])
        if a == ("dusts",):
            # Dust.NewDust returns 6000 when it spawns nothing (off screen, pool full …); callers then write into
            # Main.dust[6000], a spare element nobody updates or draws
            if i != 6000: raise Missing("a dust was really spawned (Main.dust[%d])" % i)
            if not hasattr(self, "spare_dust"): self.spare_dust = Obj("Dust", velocity=vec(0.0, 0.0), position=vec(0.0, 0.0)); self.spare_dust.zero = True
            return self.spare_dust
        if a == ("players",):
            if i == self.player["whoAmI"]: return self.player
            if i in self.data["players_active"]: raise Missing("a second active player (%d)" % i)
            return Obj("Player", active=0, dead=int(i in self.data["players_dead"]), whoAmI=i)
        if a == ("npcs",) and getattr(self, "npc_objs", None) is not None and i < 200:
            if i in self.npc_objs: return self.npc_objs[i]
            return Obj("NPC", active=0, type=0, whoAmI=i)
        if a == ("npcs",):
            if i >= 200: return Obj("NPC", active=1, type=0, whoAmI=i, width=0, height=0)    # a slot handed out by the stand-in NewNPC
            t = dict(self.npc_types).get(i)
            return Obj("NPC", active=int(t is not None), type=t or 0, whoAmI=i)
        raise Missing("ldelem on %r" % (a,))

    # ---- calls -------------------------------------------------------------------------------------------------
    def call(self, op, tokv, tok, stack, caller, o):
        tb, rid = tokv >> 24, tokv & 0xFFFFFF
        if tb == 0x06:
            r = self.asm.row(T_METHOD, rid); hasthis, n, void = sig_info(self.asm.blob_at(r[4]))
        elif tb == 0x0A:
            r = self.asm.row(T_MEMBERREF, rid); hasthis, n, void = sig_info(self.asm.blob_at(r[2]))
        else: raise Missing("call token %s in %s IL_%04x" % (tok, caller, o))
        if op == "newobj":
            args = [stack.pop() for _ in range(n)][::-1]
            return self.native_new(tok, args)
        args = [stack.pop() for _ in range(n)][::-1]
        this = stack.pop() if hasthis else None
        mname = tok.split("(")[0]
        nat = self.native(mname, this, args, caller, o)
        if nat is not NOTNATIVE:
            return NOVALUE if void else nat
        if tb != 0x06: raise Missing("external method " + tok)
        if self.log_calls: print("  " * self.depth + "-> " + tok)
        full = ([this] if hasthis else []) + args
        res = self.call_def(rid, full)
        if mname.startswith("Spawner::") or mname in WATCH:
            self.events.append(dict(call=mname, at="%s IL_%04x" % (caller, o), draws_before=None, draws_after=len(self.draws),
                                    args=[show(a) for a in args], result=show(res) if not void else None))
        return NOVALUE if void else res

    def native_new(self, tok, args):
        R = lambda r: r.get() if isinstance(r, Ref) else r
        if tok.startswith("Microsoft.Xna.Framework.Point::.ctor"): return Obj("Point", X=args[0], Y=args[1])
        if tok.startswith("Microsoft.Xna.Framework.Vector2::.ctor"): return vec(args[0].v, args[1].v)
        if tok.startswith("Microsoft.Xna.Framework.Rectangle::.ctor"): return rect(*args)
        if tok.startswith("Microsoft.Xna.Framework.Vector4::.ctor"):
            if len(args) == 3: v2, z, w = args; return Obj("Vector4", X=F(R(v2)["X"].v, True), Y=F(R(v2)["Y"].v, True), Z=F(z.v, True), W=F(w.v, True))
            if len(args) == 4: return Obj("Vector4", X=F(args[0].v, True), Y=F(args[1].v, True), Z=F(args[2].v, True), W=F(args[3].v, True))
        raise Missing("newobj " + tok)

    def native(self, m, this, args, caller, o):
        R = lambda r: r.get() if isinstance(r, Ref) else r
        if m == "Terraria.Utilities.UnifiedRandom::Next":
            if len(args) == 1: val = self.rand.next(args[0])
            else: val = self.rand.next(args[0], args[1])
            self.draws.append(dict(at="%s IL_%04x" % (caller, o), call="Next(%s)" % ", ".join(map(str, args)), result=val))
            return val
        if m == "Terraria.Utils::NextFloat":
            val = f32(self.rand.sample())
            self.draws.append(dict(at="%s IL_%04x" % (caller, o), call="NextFloat()", result=val)); return F(val, True)
        if m == "System.Math::Abs":
            a0 = args[0]; return F(abs(a0.v), a0.r4) if isinstance(a0, F) else abs(a0)
        if m == "Microsoft.Xna.Framework.Vector2::.ctor" and this is not None:
            this.put(vec(args[0].v, args[1].v)); return None
        if m == "System.Object::.ctor": return None
        # NetMessage.SendData returns at once when Main.netMode == 0 (IL_0000); its arguments are only computed for it
        if m == "Terraria.Collision::StepConveyorBelt":
            # for a non-player entity: scans the edge tiles of its hitbox inflated by 2 px for conveyor belts
            # (TileID.Sets.ConveyorDirection != 0: tiles 421, 422) and changes nothing when there is none (IL_00b4 … IL_03ed)
            e = R(args[0])
            if e.typ == "Player": raise Missing("StepConveyorBelt for a player")
            x0 = int((e["position"]["X"].v - 2) // 16) - 1; x1 = int((e["position"]["X"].v + e["width"] + 2) // 16) + 1
            y0 = int((e["position"]["Y"].v - 2) // 16) - 1; y1 = int((e["position"]["Y"].v + e["height"] + 2) // 16) + 1
            for xx in range(x0, x1 + 1):
                for yy in range(y0, y1 + 1):
                    t = self.tile(xx, yy)
                    if t.act and t.type in (421, 422): raise Missing("conveyor belt near the NPC")
            return None
        if m == "Terraria.GameContent.ConditionalDialogue::TryGetPendingDialogue":
            # _registry holds an entry only for type 208 (ConditionalDialogue.Init IL_000a); otherwise: next = null, false
            if R(args[0])["type"] == 208: raise Missing("conditional dialogue of type 208")
            args[1].put(None); return 0
        if m == "Terraria.NetMessage::SendData":
            if self.static("Terraria.Main::netMode") != 0: raise Missing("SendData with netMode != 0")
            return None
        if m == "Terraria.GameContent.TownRoomManager::GetHouseholdStatus": return 0      # only passed to SendData above
        V = "Microsoft.Xna.Framework.Vector2::"
        def fv(o): o = R(o); return o["X"].v, o["Y"].v
        if m.startswith(V):
            op = m[len(V):]
            if op in ("op_Addition", "op_Subtraction"):
                (ax, ay), (bx, by) = fv(args[0]), fv(args[1]); sg = 1 if op == "op_Addition" else -1
                return vec(f32(ax + sg * bx), f32(ay + sg * by))
            if op in ("op_Multiply", "op_Division"):
                a0, b0 = args
                if isinstance(b0, F) and isinstance(R(a0), Obj):
                    (ax, ay), k = fv(a0), b0.v
                    return vec(f32(ax * k), f32(ay * k)) if op == "op_Multiply" else vec(f32(ax / k), f32(ay / k))
                if isinstance(a0, F):
                    (bx, by), k = fv(b0), a0.v; return vec(f32(bx * k), f32(by * k))
                (ax, ay), (bx, by) = fv(a0), fv(b0)
                return vec(f32(ax * bx), f32(ay * by)) if op == "op_Multiply" else vec(f32(ax / bx), f32(ay / by))
            if op == "op_UnaryNegation": ax, ay = fv(args[0]); return vec(-ax, -ay)
            if op in ("op_Equality", "op_Inequality"):
                e = fv(args[0]) == fv(args[1]); return int(e if op == "op_Equality" else not e)
            if op == "get_Zero": return vec(0.0, 0.0)
            if op == "get_One": return vec(1.0, 1.0)
            if op == "get_UnitX": return vec(1.0, 0.0)
            if op == "get_UnitY": return vec(0.0, 1.0)
            if op == "Length":
                x, y = fv(this); return F(f32((f32(f32(x * x) + f32(y * y))) ** 0.5), True)
            if op == "Distance":
                (ax, ay), (bx, by) = fv(args[0]), fv(args[1]); dx, dy = f32(ax - bx), f32(ay - by)
                return F(f32(f32(f32(dx * dx) + f32(dy * dy)) ** 0.5), True)
            if op == "Normalize" and this is not None:
                x, y = fv(this); l = f32(1.0 / f32(f32(f32(x * x) + f32(y * y)) ** 0.5))
                this.put(vec(f32(x * l), f32(y * l))); return None
        if m == "Microsoft.Xna.Framework.MathHelper::Clamp":
            v0, lo, hi = (a.v for a in args); return F(max(lo, min(hi, v0)), True)
        if m == "System.Math::Sign":
            a0 = args[0]; x = a0.v if isinstance(a0, F) else a0; return (x > 0) - (x < 0)
        if m in ("System.Math::Min", "System.Math::Max"):
            if any(isinstance(x, F) for x in args): raise Missing(m + " on floats")
            return min(args) if m.endswith("Min") else max(args)
        if m == "Microsoft.Xna.Framework.Rectangle::.ctor":
            this.put(rect(*args)); return None
        if m.startswith("Microsoft.Xna.Framework.Rectangle::get_"):
            r = R(this); p = m.split("get_")[1]
            return {"Left": r["X"], "Right": i32(r["X"] + r["Width"]), "Top": r["Y"], "Bottom": i32(r["Y"] + r["Height"])}[p]
        if m == "Microsoft.Xna.Framework.Rectangle::Inflate":
            r = R(this); h, v = args; r["X"] -= h; r["Y"] -= v; r["Width"] += 2 * h; r["Height"] += 2 * v; return None
        if m == "Microsoft.Xna.Framework.Rectangle::get_Center":
            r = R(this); return Obj("Point", X=i32(r["X"] + r["Width"] // 2), Y=i32(r["Y"] + r["Height"] // 2))
        if m == "Microsoft.Xna.Framework.Rectangle::Contains" and len(args) == 1:
            r = R(this); pnt = R(args[0]); x, y = pnt["X"], pnt["Y"]
            return int(r["X"] <= x < r["X"] + r["Width"] and r["Y"] <= y < r["Y"] + r["Height"])
        if m == "Microsoft.Xna.Framework.Rectangle::Contains":
            r = R(this); x, y = args
            return int(r["X"] <= x < r["X"] + r["Width"] and r["Y"] <= y < r["Y"] + r["Height"])
        if m == "Microsoft.Xna.Framework.Rectangle::Intersects":
            a, b = R(this), R(args[0])
            return int(b["X"] < a["X"] + a["Width"] and a["X"] < b["X"] + b["Width"] and b["Y"] < a["Y"] + a["Height"] and a["Y"] < b["Y"] + b["Height"])
        if False and m == "Terraria.Utils::ToTileCoordinates":
            vv = R(args[0]); return Obj("Point", X=i32(int(vv["X"].v / 16.0)), Y=i32(int(vv["Y"].v / 16.0)))
        if False and m == "Terraria.Utils::CenteredRectangle":
            c, s = args
            return rect(c["X"] - s["X"] // 2 if s["X"] >= 0 else None, c["Y"] - s["Y"] // 2, s["X"], s["Y"])
        if False and m == "Terraria.WorldBuilding.WorldUtils::ClampToWorld":
            r, fluff = R(args[0]), args[1]
            left = max(fluff, min(r["X"], self.st["Terraria.Main:maxTilesX"] - fluff))
            top = max(fluff, min(r["Y"], self.st["Terraria.Main:maxTilesY"] - fluff))
            right = max(fluff, min(r["X"] + r["Width"], self.st["Terraria.Main:maxTilesX"] - fluff))
            bottom = max(fluff, min(r["Y"] + r["Height"], self.st["Terraria.Main:maxTilesY"] - fluff))
            return rect(left, top, right - left, bottom - top)
        if m == "typespec::Get":
            return self.tile(args[0], args[1])
        if m.startswith("Terraria.Tile::"):
            t = R(this); p = m.split("::")[1]
            if p == "nactive": return int(bool(t.act) and not t.inact)
            if p == "active": return int(bool(t.act))
            if p == "inActive": return int(bool(t.inact))
            if p == "liquidType": return t.ltype
            if p == "lava": return int(t.ltype == 1)
            if p == "honey": return int(t.ltype == 2)
            if p == "shimmer": return int(t.ltype == 3)
            if p == "anyLava": return int(t.liquid > 0 and t.ltype == 1)
            if p == "halfBrick": return int(bool(t.half))
            if p == "slope": return t.slope
            if p == "topSlope": return int(t.slope in (1, 2))
            if p == "bottomSlope": return int(t.slope in (3, 4))
            if p == "leftSlope": return int(t.slope in (2, 4))
            if p == "rightSlope": return int(t.slope in (1, 3))
            raise Missing("Tile method " + p)
        if m == "Terraria.Entity::get_Center":
            p = R(this); pos = p["position"]
            return vec(pos["X"].v + p["width"] / 2.0, pos["Y"].v + p["height"] / 2.0)
        if m == "Terraria.Player::get_selectedItem": return R(this)["selectedItem"]
        if m.startswith("Terraria.Player::get_Zone"):
            p = R(this); z = m.split("get_")[1]
            if z not in p: raise Missing("player zone " + z)
            return p[z]
        if m == "Terraria.Player::GetEffectiveArmor":
            p = R(this); i = args[0]
            # armor[i] is returned unless it is air and a loadout holds a favorited shareable piece; the fixture
            # player (new Player()) has every armor and loadout slot empty, which the capture records.
            if p["armor%d" % i] == 0 and any(p["loadout%d.armor%d" % (j, i)] for j in range(3)): raise Missing("loadout armor sharing")
            return Obj("Item", type=p["armor%d" % i])
        if m in ("Terraria.Player::isNearNPC", "Terraria.Player::isNearFairy"):
            return 0                                                  # no NPC is active in the fixture
        if m in ("Terraria.NPC::AnyNPCs",): return int(any(t == args[0] for _, t in self.npc_types))
        if m in ("Terraria.NPC::CountNPCS",): return sum(1 for _, t in self.npc_types if t == args[0])
        if m == "Terraria.GameContent.CoinLossRevengeSystem::CheckRespawns": return None
        if m == "Terraria.NPC::NewNPC":
            call = dict(x=args[1], y=args[2], type=args[3], start=args[4], ai=[a.v for a in args[5:9]], target=args[9], draws_before=len(self.draws))
            if not self.continue_newnpc:
                raise Stop(dict(NewNPC={k: v for k, v in call.items() if k != "draws_before"}))
            # NPC.NewNPC itself is not interpreted: assume it draws nothing from Main.rand and return a fresh slot index;
            # the comparison with the host's SeedArray checks that assumption for every type it meets
            self.newnpcs.append(call)
            return 200 + len(self.newnpcs)
        if m == "Terraria.NPC::GetSpawnSourceForNaturalSpawn": return "natural"
        if m == "Terraria.ID.NPCID::FromNetId":
            # NPCID.FromNetId: id < 0 -> NetIdMap[-id - 1] (table read from the host into il/NPCID.NetIdMap.json)
            if args[0] >= 0: return args[0]
            return NETIDMAP[-args[0] - 1]
        if m == "Terraria.Main::get_GameUpdateCount": return int(self.st["Terraria.Main:_gameUpdateCount"])
        for g in ("Terraria.Main::", "Terraria.NPC::"):
            if m.startswith(g + "get_") and this is None:
                k = "get:" + g[:-2] + ":" + m.split("::")[1]
                if k in self.st:
                    v = self.st[k]; return int(v) if isinstance(v, bool) else v
                raise Missing("getter " + m)
        return NOTNATIVE

NOVALUE = object(); NOTNATIVE = object()
import json as _json
NETIDMAP = _json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "il", "NPCID.NetIdMap.json")))
WATCH = {"Terraria.WorldGen::SolidTile3"}
def show(a):
    if isinstance(a, Ref): a = a.get()
    if isinstance(a, F): return a.v
    if isinstance(a, Obj):
        if a.typ in ("Rectangle", "Point", "Vector2"): return {k: show(v) for k, v in a.items()}
        return "<%s>" % a.typ
    if isinstance(a, (Tile, tuple)): return repr(a)
    return a
NESTED = {"Spawner": "Terraria.NPC+Spawner", "CurrentFrameFlags": "Terraria.Main+CurrentFrameFlags", "Skyblock": "Terraria.WorldGen+Skyblock"}
F64_STATICS = {"worldSurface", "rockLayer", "time"}

def num(a):
    if isinstance(a, F): return a.v
    if a is None: return 0
    if isinstance(a, (int, float)): return a
    return 1          # an object reference compared with null (ceq / cgt.un / brtrue on references)
def truthy(a):
    if isinstance(a, F): return a.v != 0
    if isinstance(a, (Obj, Tile, Ref, tuple, uni.UnifiedRandom)): return True
    return bool(a)
def arith(op, a, b):
    if isinstance(a, F) or isinstance(b, F):
        r4 = isinstance(a, F) and isinstance(b, F) and a.r4 and b.r4
        x, y = num(a), num(b)
        if op == "add": v = x + y
        elif op == "sub": v = x - y
        elif op == "mul": v = x * y
        elif op == "div": v = x / y if y != 0 else (float("inf") if x > 0 else float("-inf") if x < 0 else float("nan"))
        elif op in ("rem", "op5d"):
            import math as _m; v = _m.fmod(x, y)
        else: raise Missing(op + " on floats")
        return F(v, r4)
    if op == "add": return i32(a + b)
    if op == "sub": return i32(a - b)
    if op == "mul": return i32(a * b)
    if op == "div":
        q = abs(a) // abs(b); return i32(q if (a >= 0) == (b >= 0) else -q)
    if op in ("rem", "op5d"):
        q = abs(a) % abs(b); return i32(q if a >= 0 else -q)
    if op == "op5c": return i32((a & 0xFFFFFFFF) // (b & 0xFFFFFFFF))
    if op == "op5e": return i32((a & 0xFFFFFFFF) % (b & 0xFFFFFFFF))
    if op == "op61": return i32(a ^ b)
    if op == "op5f": return i32(a & b)
    if op == "op60": return i32(a | b)
    raise Missing(op)
