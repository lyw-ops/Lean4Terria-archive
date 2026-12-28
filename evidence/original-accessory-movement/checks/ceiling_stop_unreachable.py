"""Evidence that the 0.01 ceiling stop of Player.Update IL_8d5d..8d6a is never taken by a slope-free world (mutant
`ceiling-stop-0.02` survives for that reason, declared as a hole in leaf.json).  Exit 0 = every assertion holds.
Run from the leaf directory:  /usr/bin/python3 -I checks/ceiling_stop_unreachable.py
IL facts (dumps of the installed Terraria.exe 1.4.5.8, kept in the leaf as *.flat):
  1. Update IL_8d5d reads Collision.up and, if set, stores velocity.Y = 0.01 (IL_8d6a).
  2. Between Player.SlopingCollision (IL_8c6b) and IL_8d5d the only Collision.* call is StepConveyorBelt, which does
     not write Collision.up; nothing else in that stretch stores it.
  3. Player.SlopingCollision calls Collision.SlopeCollision (IL_004f); its LAST step is
     TileCollision(position, V_4 - position, ...) (IL_067c), whose first instruction stores Collision.up = false
     (IL_0001), and the only store of `true` in TileCollision is IL_0619 on the upward-move branch, which needs the
     requested velocity V_10 to move the box up; V_4 == position without slope tiles, so V_10 == 0.
     SlopeCollision itself also stores up = false at IL_0706.
Native evidence: in every recorded corpus no frame ends with velocity.Y == 0.01f, although ceiling hits are present."""
import glob, re, struct, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
ok = True
def need(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok &= bool(cond)
def il(name):
    return (HERE / name).read_text().splitlines()
upd = il("upd.flat")
i = next(k for k, l in enumerate(upd) if l.startswith("8d5d: ldsfld Boolean Collision::up"))
need(any(l.startswith("8d6a: ldc.r4 0.01") for l in upd[i:i + 6]), "Update IL_8d5d reads Collision.up, IL_8d6a stores 0.01")
def off(l):
    m = re.match(r"^([0-9a-f]{4}):", l); return int(m.group(1), 16) if m else None
seg = [l for l in upd if off(l) is not None and 0x8c6b <= off(l) < 0x8d5d]
need(any("Player::SlopingCollision" in l for l in seg), "IL_8c6b is Player.SlopingCollision")
coll = [l for l in seg if "Collision::" in l and "SlopingCollision" not in l]
need(len(coll) == 1 and "StepConveyorBelt" in coll[0], "only StepConveyorBelt between IL_8c6b and IL_8d5d: " + "; ".join(c[:60] for c in coll))
need(not any("stsfld Boolean Collision::up" in l for l in seg), "no store of Collision.up in IL_8c6b..8d5d")
sc = il("SlopingCollision.flat")
need(any(l.startswith("004f: call Vector4 Collision::SlopeCollision") for l in sc), "SlopingCollision IL_004f calls Collision.SlopeCollision")
sl = il("SlopeCollision.flat")
calls = [l for l in sl if "call Vector2 Collision::TileCollision" in l]
need(calls and calls[-1].startswith("067c:"), "SlopeCollision's last TileCollision call is IL_067c")
k = next(i for i, l in enumerate(sl) if l.startswith("067c:"))
need(any("op_Subtraction" in l for l in sl[k - 20:k]) and any("ldloc.s V_4" in l for l in sl[k - 20:k]), "its velocity argument is V_4 - position")
need(any(l.startswith("0706: stsfld Boolean Collision::up") for l in sl) and any(l.startswith("0705: ldc.i4.0") for l in sl), "SlopeCollision IL_0706 stores up = false")
tc = il("TileCollision.flat")
need(tc[1].startswith("0000: ldc.i4.0") and tc[2].startswith("0001: stsfld Boolean Collision::up"), "TileCollision starts with Collision.up = false")
need(sum("stsfld Boolean Collision::up" in l for l in tc) == 2 and any(l.startswith("0618: ldc.i4.1") for l in tc), "TileCollision stores up = true only at IL_0619")
frames = hit = 0
for d in sorted(glob.glob(str(HERE / "traj-arm64-*/corpus.txt"))):
    prev = {}
    for line in open(d):
        if not line.startswith("F "):
            continue
        a = line.split(" | ")
        h = a[0].split()
        cid = h[1]; pos = a[1].split() if False else line.split(" | ", 1)[1].split()
        vy = int(pos[3], 16); vyf = struct.unpack(">f", struct.pack(">I", vy))[0]
        frames += 1
        if vy == 0x3C23D70A:
            print("FAIL frame with velocity.Y == 0.01f in", d, line[:60]); ok = False
        pv = prev.get(cid)
        if pv is not None and pv < -1 and abs(vyf) < 1e-3:
            hit += 1                      # rising fast, then stopped dead: the ceiling (jump := 0, y = tile bottom + 0.01)
        prev[cid] = vyf
need(frames > 100000, f"{frames} native frames read, none with velocity.Y == 0.01f")
need(hit > 0, f"{hit} native frames where a rising player (vy < -1) stopped to |vy| < 1e-3: ceilings are hit")
sys.exit(0 if ok else 1)
