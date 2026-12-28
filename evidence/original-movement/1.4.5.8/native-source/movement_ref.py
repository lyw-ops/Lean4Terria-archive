#!/usr/bin/env python3
"""Vanilla Terraria 1.4.5.8 movement reference: Player.HorizontalMovement(), Player.JumpMovement()
called directly, and whole Player.Update(i) ticks, all executed on the game's own Mono.

usage:
  movement_ref.py --host <dir with Probe.app> --osx <game MacOS/osx dir> --work <scratch>
                  --out <reference.json> [--summary <txt>]
"""
import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hostio import Stream, run_host, f32, bits  # noqa: E402

PW, PH = 20, 42
G = f32(0.4)
WHO = 1                                   # Main.player index the test player is registered at
WORLD = [("maxTilesX", "i32", 4200), ("maxTilesY", "i32", 1200), ("worldSurface", "f64", 323.0),
         ("rockLayer", "f64", 419.0), ("leftWorld", "f32", 0.0), ("rightWorld", "f32", 67200.0),
         ("topWorld", "f32", 0.0), ("bottomWorld", "f32", 19200.0), ("netMode", "i32", 0)]
SNAP = [("player", n, k) for n, k in [
    ("position", "vec2"), ("velocity", "vec2"), ("direction", "i32"), ("jump", "i32"),
    ("releaseJump", "bool"), ("justJumped", "bool"), ("controlLeft", "bool"), ("controlRight", "bool"),
    ("controlJump", "bool"), ("maxRunSpeed", "f32"), ("runAcceleration", "f32"), ("runSlowdown", "f32"),
    ("accRunSpeed", "f32"), ("gravity", "f32"), ("maxFallSpeed", "f32"), ("gravDir", "f32"),
    ("jumpHeight", "i32"), ("jumpSpeed", "f32"), ("sliding", "bool"), ("slideDir", "i32"),
    ("rocketRelease", "bool"), ("fallStart", "i32"), ("stairFall", "bool"), ("gfxOffY", "f32"),
    ("stepSpeed", "f32"), ("oldVelocity", "vec2"), ("wet", "bool"), ("statLife", "i32"),
    ("dashDelay", "i32"), ("onWrongGround", "bool")]] + [("Collision", "up", "bool"), ("Collision", "down", "bool")]
KIND = {n: k for _, n, k in SNAP}
KIND.update({"active": "bool", "releaseLeft": "bool", "releaseRight": "bool"})
REGION = 60


def T(x, y, type=1, **kw):
    d = {"x": x, "y": y, "type": type}
    d.update(kw)
    return d


def controls(s):
    return {"controlLeft": "L" in s, "controlRight": "R" in s, "controlJump": "J" in s}


def scenarios(bx, by):
    C = []
    X0, Y0 = bx * 16.0, by * 16.0
    stand = (X0 + 2, Y0 - PH)
    floor = [T(bx + d, by) for d in range(-45, 46)]

    def add(cid, group, desc, tiles, setup, steps, registered=False):
        C.append({"id": cid, "group": group, "description": desc, "tiles": tiles, "setup": dict(setup),
                  "steps": steps, "registered": registered})

    def call(name, n=1):
        return [{"call": name}] * n

    # ---- A: HorizontalMovement() called directly ------------------------------------------------
    g = "horizontal_direct"
    base = {"position": stand, "accRunSpeed": 3.0}       # accRunSpeed: Update sets it to maxRunSpeed every tick
    vxs = [-4.0, -3.5, -3.0, -2.96, -2.92, -1.0, -0.2, -0.1, -0.05, 0.0, 0.05, 0.1, 0.2, 1.0, 2.92, 2.96, 3.0, 3.5, 4.0]
    for vy in (0.0, 2.0):
        for d in (1, -1):
            for ctl in ("", "L", "R", "LR"):
                for vx in vxs:
                    s = dict(base, velocity=(vx, vy), direction=d, **controls(ctl))
                    add("ha_vy%g_d%+d_%s_vx%+g" % (vy, d, ctl or "none", vx), g,
                        "one HorizontalMovement(): velocity (%g,%g), direction %+d, keys '%s'" % (vx, vy, d, ctl),
                        floor, s, call("HorizontalMovement"))
    for vy, tag in ((0.0, "ground"), (2.0, "air")):
        steps = ([{"set": controls("R")}] + call("HorizontalMovement", 60) + [{"set": controls("")}]
                 + call("HorizontalMovement", 40) + [{"set": controls("L")}] + call("HorizontalMovement", 80)
                 + [{"set": controls("LR")}] + call("HorizontalMovement", 20))
        add("hs_%s_right60_none40_left80_both20" % tag, g,
            "repeated HorizontalMovement() with velocity.Y fixed at %g: hold right 60, nothing 40, left 80, both 20" % vy,
            floor, dict(base, velocity=(0.0, vy)), steps)

    # ---- B: JumpMovement() called directly --------------------------------------------------------
    g = "jump_direct"
    for vy in (0.0, G, -3.0, 2.0):
        for cj in (False, True):
            for rj in (False, True):
                for jump in (0, 1, 5, 15):
                    add("ja_vy%g_cj%d_rj%d_jump%d" % (vy, cj, rj, jump), g,
                        "one JumpMovement(): velocity.Y %g, controlJump %s, releaseJump %s, jump %d" % (vy, cj, rj, jump),
                        floor, {"position": stand, "velocity": (0.0, vy), "controlJump": cj, "releaseJump": rj, "jump": jump},
                        call("JumpMovement"))
    add("js_hold20_release5", g, "repeated JumpMovement(): hold 20 calls from the ground, then release 5 (velocity is not integrated)",
        floor, {"position": stand, "velocity": (0.0, 0.0), "controlJump": True, "releaseJump": True},
        call("JumpMovement", 20) + [{"set": controls("")}] + call("JumpMovement", 5))
    add("js_hold5_release3_hold5", g, "hold 5, release 3, hold 5 (still at velocity.Y -5.01, so not grounded)",
        floor, {"position": stand, "velocity": (0.0, 0.0), "controlJump": True, "releaseJump": True},
        call("JumpMovement", 5) + [{"set": controls("")}] + call("JumpMovement", 3) + [{"set": controls("J")}] + call("JumpMovement", 5))

    # ---- C: whole Player.Update(i) ticks ------------------------------------------------------------
    g = "update_ticks"

    def ticks(spec):
        out = []
        for keys, n in spec:
            for _ in range(n):
                out.append({"set": controls(keys)})
                out.append({"call": "Update", "arg": WHO})
        return out

    def addu(cid, desc, spec, tiles=floor, pos=stand, vel=(0.0, 0.0)):
        add(cid, g, desc + "  keys per tick: " + " ".join("%s x%d" % (k or "-", n) for k, n in spec), tiles,
            {"position": pos, "velocity": vel, "active": True, "fallStart": int(pos[1] // 16)}, ticks(spec), registered=True)

    addu("uc01_idle", "standing still", [("", 10)])
    addu("uc02_walk_right_release", "accelerate right, then let go", [("R", 70), ("", 30)])
    addu("uc03_walk_left_release", "accelerate left, then let go", [("L", 70), ("", 30)])
    addu("uc04_walk_right_then_left", "ground turnaround", [("R", 50), ("L", 60)])
    addu("uc05_both_keys", "left and right together from rest", [("LR", 20)])
    addu("uc05b_right_then_both", "right, then both keys", [("R", 30), ("LR", 20)])
    I = [("", 2)]                                # two idle ticks first: a fresh player has releaseJump == false
    addu("uc06_jump_tap", "one-tick jump press", I + [("J", 1), ("", 45)])
    addu("uc06z_press_without_prior_release", "jump held from the very first tick of a fresh player (releaseJump still false)", [("J", 10), ("", 3), ("J", 3), ("", 40)])
    for k in (2, 3, 5, 8, 10, 12, 14, 15, 16, 17, 20, 30):
        addu("uc07_jump_hold_%02d" % k, "hold jump %d ticks, then release" % k, I + [("J", k), ("", 55)])
    addu("uc08_jump_hold_forever", "keep jump held through landing", I + [("J", 90)])
    addu("uc09_jump_repress_in_air", "hold 5, release 5, press again in the air", I + [("J", 5), ("", 5), ("J", 10), ("", 40)])
    addu("uc10_jump_air_turn", "jump moving right, steer left in the air", I + [("JR", 10), ("JL", 10), ("L", 40)])
    addu("uc11_running_jump", "run right, jump while running, keep running", [("R", 50), ("RJ", 20), ("R", 40)])
    high = (stand[0], stand[1] - 60)
    addu("uc12_fall_no_input", "released 60px above the floor", [("", 25)], pos=high)
    addu("uc12b_fall_hold_right", "released 60px above the floor, holding right", [("R", 30)], pos=high)
    addu("uc12c_fall_with_vx_no_input", "airborne with velocity (3,0), no keys", [("", 25)], pos=high, vel=(3.0, 0.0))
    addu("uc12d_fall_with_vx_hold_left", "airborne with velocity (3,0), holding left", [("L", 25)], pos=high, vel=(3.0, 0.0))
    ceil = floor + [T(bx + d, by - 4) for d in range(-45, 46)]
    addu("uc13_jump_low_ceiling", "ceiling 6px above the head", I + [("J", 10), ("", 20)], tiles=ceil)
    wall = floor + [T(bx + 4, by - d) for d in (1, 2, 3)]
    addu("uc14_walk_into_wall", "wall 26px ahead", [("R", 40)], tiles=wall)
    ledge = [T(bx + d, by) for d in range(-45, 3)] + [T(bx + d, by + 5) for d in range(-45, 46)]
    addu("uc15_walk_off_ledge", "floor ends 3 tiles ahead, lower floor 5 tiles down", [("R", 70)], tiles=ledge)
    addu("uc16_jump_land_jump", "jump, land, jump again", I + [("J", 20), ("", 40), ("J", 3), ("", 40)])
    addu("uc19_tap_right", "one tick of right, then nothing", [("R", 1), ("", 6)])
    addu("uc19b_right5_stop", "five ticks of right, then nothing", [("R", 5), ("", 10)])
    addu("uc20_quick_reverse", "right 10, left 10, right 10", [("R", 10), ("L", 10), ("R", 10)])
    addu("uc21_jump_at_full_speed_release_keys", "run to full speed, jump and let go of everything", [("R", 60), ("RJ", 3), ("", 60)])
    return C


def encode(cases, with_snap_def=True):
    s = Stream()
    s.info()
    s.setf("Main", "dedServ", "bool", True)                  # Program.RunGame does this first
    s.new_main()                                             # ... then `new Main()`
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")                                 # Game.Initialize -> Main.Initialize (via DedServ in the real server)
    for name, kind, value in WORLD:
        s.setf("Main", name, kind, value)
    s.new_player()
    s.defsnap(SNAP)
    s.snap("fresh_player")
    for c in cases:
        bx, by = c["base_tile"]
        s.fill(bx - REGION, by - REGION, bx + REGION, by + REGION)
        for t in c["tiles"]:
            assert abs(t["x"] - bx) <= REGION and abs(t["y"] - by) <= REGION
            s.tile(t)
        s.reset_flags()
        s.new_player()
        if c["registered"]:
            s.register(WHO)
        for k, v in c["setup"].items():
            s.setf("player", k, KIND[k], v)
        s.snap("initial")
        for st in c["steps"]:
            if "set" in st:
                for k, v in st["set"].items():
                    s.setf("player", k, KIND[k], v)
            elif "arg" in st:
                s.calli(st["call"], st["arg"]); s.snap("after")
            else:
                s.call0(st["call"]); s.snap("after")
    return s


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--osx", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary")
    args = ap.parse_args()
    os.makedirs(args.work, exist_ok=True)

    bases = {"A": (1000, 280), "B": (2102, 307)}
    cases = []
    for tag, (bx, by) in bases.items():
        for c in scenarios(bx, by):
            c["id"] += "@" + tag
            c["base_tile"] = [bx, by]
            cases.append(c)
    s = encode(cases)
    stream = s.end()
    d1, log1, _ = run_host(args.host, args.osx, args.work, "run1", stream)
    d2, _, _ = run_host(args.host, args.osx, args.work, "run2", stream)
    dec = s.decode(d1)
    it = iter(dec)
    info = next(it)[1]
    fresh = next(it)[1]

    layouts, lkeys, out_cases = {}, {}, []
    ncall = 0
    for c in cases:
        key = json.dumps(c["tiles"], sort_keys=True)
        if key not in lkeys:
            lkeys[key] = "L%03d" % len(lkeys)
            layouts[lkeys[key]] = c["tiles"]
        initial = next(it)[1]
        events, pending, prev = [], {}, initial
        for st in c["steps"]:
            if "set" in st:
                pending.update(st["set"])
                continue
            after = next(it)[1]
            ev = {"call": st["call"]}
            if "arg" in st:
                ev["arg"] = st["arg"]
            ev["inputs_set_before_call"] = pending
            ev["after"] = after
            events.append(ev)
            pending = {}
            prev = after
            ncall += 1
        setup = {}
        for k, v in c["setup"].items():
            if KIND[k] == "vec2":
                setup[k] = {"value": [f32(v[0]), f32(v[1])], "bits": [bits(v[0]), bits(v[1])]}
            elif KIND[k] == "f32":
                setup[k] = {"value": f32(v), "bits": bits(v)}
            else:
                setup[k] = {"value": v}
        out_cases.append({"id": c["id"], "group": c["group"], "description": c["description"],
                          "base_tile": c["base_tile"], "layout": lkeys[key],
                          "registered_in_Main_player": WHO if c["registered"] else None,
                          "setup": setup, "initial_state": initial, "events": events})
    assert next(it, None) is None

    # ---- second pass: does an Update tick reproduce the two methods called on their own? -----------------
    # For every Update tick: fresh player, velocity/direction/jump/releaseJump copied from the state before the
    # tick, the tick's keys, accRunSpeed = 3 (Update's prelude), then HorizontalMovement() and JumpMovement().
    probes = []
    s2 = Stream()
    s2.info()
    s2.setf("Main", "dedServ", "bool", True); s2.new_main()
    s2.callstatic("Terraria.Lang", "InitializeLegacyLocalization"); s2.callmain("Initialize")
    for name, kind, value in WORLD:
        s2.setf("Main", name, kind, value)
    s2.new_player(); s2.defsnap(SNAP)
    for c in out_cases:
        if c["group"] != "update_ticks":
            continue
        prev = c["initial_state"]
        for ti, ev in enumerate(c["events"]):
            s2.new_player()
            s2.setf("player", "position", "vec2", prev["position"])
            s2.setf("player", "velocity", "vec2", prev["velocity"])
            for k in ("direction", "jump"):
                s2.setf("player", k, "i32", prev[k])
            s2.setf("player", "releaseJump", "bool", prev["releaseJump"])
            s2.setf("player", "accRunSpeed", "f32", 3.0)
            keys = {k: prev[k] for k in ("controlLeft", "controlRight", "controlJump")}
            keys.update(ev["inputs_set_before_call"])
            for k, v in keys.items():
                s2.setf("player", k, "bool", v)
            s2.call0("HorizontalMovement"); s2.call0("JumpMovement"); s2.snap("p")
            probes.append((c["id"], ti, ev["after"]))
            prev = ev["after"]
    d3, _, _ = run_host(args.host, args.osx, args.work, "run3_composition", s2.end())
    dec3 = [v for tag, v in s2.decode(d3) if tag == "p"]
    comp = {"what": "every Update tick was re-run as HorizontalMovement() then JumpMovement() on a fresh player given the "
                    "pre-tick velocity, direction, jump, releaseJump and the tick's keys (accRunSpeed = 3)",
            "ticks": len(probes), "jump_and_releaseJump_equal": 0, "jump_cleared_by_ceiling_hit": 0, "direction_equal": 0,
            "velocityX_equal": 0, "velocityX_differs_only_when_Update_velocityX_is_smaller_in_magnitude": 0,
            "velocityY_equals_method_result_plus_gravity_capped": 0, "velocityY_changed_by_collision": 0,
            "unexplained": []}
    for (cid, ti, after), p in zip(probes, dec3):
        ok = True
        if (after["jump"], after["releaseJump"]) == (p["jump"], p["releaseJump"]):
            comp["jump_and_releaseJump_equal"] += 1
        elif after["jump"] == 0 and p["jump"] > 0 and after["releaseJump"] == p["releaseJump"] and "ceiling" in cid:
            comp["jump_cleared_by_ceiling_hit"] += 1          # DryCollision: Collision.up && gravDir == 1 -> jump = 0
        else:
            ok = False
        if after["direction"] == p["direction"]:
            comp["direction_equal"] += 1
        else:
            ok = False
        if after["velocity_bits"][0] == p["velocity_bits"][0]:
            comp["velocityX_equal"] += 1
        elif abs(after["velocity"][0]) < abs(p["velocity"][0]):
            comp["velocityX_differs_only_when_Update_velocityX_is_smaller_in_magnitude"] += 1   # wall
        else:
            ok = False
        vy = f32(p["velocity"][1] + after["gravity"])
        if vy > after["maxFallSpeed"]:
            vy = after["maxFallSpeed"]
        if bits(vy) == after["velocity_bits"][1]:
            comp["velocityY_equals_method_result_plus_gravity_capped"] += 1
        elif after["Collision.down"] or after["Collision.up"] or abs(after["velocity"][1]) < abs(vy):
            comp["velocityY_changed_by_collision"] += 1
        else:
            ok = False
        if not ok and len(comp["unexplained"]) < 20:
            comp["unexplained"].append("%s tick %d" % (cid, ti))

    res = os.path.join(os.path.abspath(args.host), "Probe.app", "Contents", "Resources")
    doc = {
        "reference_format": 3,
        "evidence": "executed: Player.HorizontalMovement / JumpMovement / Update of TerrariaServer.exe 1.4.5.8, in-process on the game's bundled Mono",
        "game": {"assembly": os.path.realpath(os.path.join(res, "TerrariaServer.exe")),
                 "assembly_sha256": sha(os.path.join(res, "TerrariaServer.exe")), "assembly_version": "1.4.5.8"},
        "host": {"probe_exe_sha256": sha(os.path.join(res, "Probe.exe")), "stdout_stderr": log1.strip()[:4000]},
        "initialization": {
            "process": ["Program.SavePath = <scratch dir>",
                        "Main.dedServ = true            (first statement of Program.RunGame in this server assembly)",
                        "Main.instance = new Main()",
                        "Lang.InitializeLegacyLocalization()",
                        "Main.Initialize()              (the game's own full initialisation; sets Main.netMode = 2)",
                        "then overridden: " + ", ".join("Main.%s = %s" % (n, v) for n, _, v in WORLD),
                        "NOT done: world load/generation, Main.Update loop, any networking, LoadContent"],
            "per_case": ["Main.tile[x,y] = new Tile() for the %dx%d box around base_tile, then the layout tiles" % (2 * REGION + 1, 2 * REGION + 1),
                         "Collision static flags cleared; player = new Player()",
                         "update_ticks cases only: Main.player[%d] = player; player.whoAmI = %d (Main.myPlayer stays 0, so the "
                         "player takes the non-local branch of Update and keeps the control fields it is given)" % (WHO, WHO),
                         "`setup` fields assigned, snapshot `initial_state`, then the events in order"],
            "fresh_player_defaults": fresh,
        },
        "call_forms": {"HorizontalMovement": "player.HorizontalMovement()   (MethodInfo.Invoke, no arguments)",
                       "JumpMovement": "player.JumpMovement()",
                       "Update": "player.Update(%d)" % WHO},
        "conventions": {
            "events": "each event is one call; `inputs_set_before_call` lists the fields assigned since the previous snapshot; `after` is the full snapshot",
            "grounded": "the game has no separate grounded flag here: JumpMovement tests velocity.Y == 0. Collision.up/down are whatever the last TileCollision of the call left; after a whole Update they are NOT a landing flag (they read false while standing)",
            "floats": "`*_bits` are raw IEEE-754 single patterns",
            "bases": {k: list(v) for k, v in bases.items()},
        },
        "static_il_evidence_not_executed_separately": [
            "Player.Update IL_0037-0086: maxFallSpeed = 10; gravity = Player.defaultGravity; Player.jumpHeight = 15; Player.jumpSpeed = 5.01f; "
            "maxRunSpeed = Player.originalRunSpeed; runAcceleration = 0.08f; runSlowdown = 0.2f; accRunSpeed = maxRunSpeed",
            "Player.Update IL_0253-0260: maxFallSpeed += 0.01f   (after the wet/honey/merman/trident branches)",
            "call order in Player.Update (IL offsets): ResetEffects 0x2006, UpdateJumpHeight 0x335c, DashMovement 0x436d, "
            "HorizontalMovement 0x4b5e, JumpMovement 0x4d89, WingMovement 0x5017, gravity 0x6801, fall-speed cap 0x684b, "
            "SlopeDownMovement 0x8394, Collision.StepDown 0x846a, Collision.StepUp 0x84d8/0x854c, DryCollision 0x8b25..0x8c2b, "
            "SlopingCollision 0x8c6b, BordersMovement 0x8e19",
            "gravity (IL_57e2..): unless wingsLogic > 0 && controlJump && velocity.Y > 0 (glide), control reaches IL_67f8: "
            "if (cartRampTime <= 0) velocity.Y += gravity * gravDir; else cartRampTime--",
            "cap (IL_684b..): for gravDir == 1: if (velocity.Y > maxFallSpeed) velocity.Y = maxFallSpeed; then the slowFall branches",
            "Update passes DryCollision/SlopingCollision (controlDown, false) for a plain player (locals 19 and 18, IL_85b0-85b9)",
        ],
        "not_executable_here": [
            "the local-player branch of Update (i == Main.myPlayer): it reads PlayerInput and reaches Graphics.Camera "
            "(Player.ItemCheck_PlayInstruments -> Camera.get_ScaledSize), which has no graphics device in the server assembly; "
            "it threw NullReferenceException there. All update_ticks cases therefore use i != Main.myPlayer.",
        ],
        "runtime_info": {"maxTilesX_at_start": info[0], "maxTilesY_at_start": info[1]},
        "self_checks": {"two_runs_byte_identical": d1 == d2, "update_tick_vs_methods_called_alone": comp},
        "case_count": len(out_cases), "call_count": ncall,
        "snapshot_fields": [("%s.%s" % (t, n) if t != "player" else n) + ":" + k for t, n, k in SNAP],
        "layouts": layouts, "cases": out_cases,
    }
    with open(args.out, "w") as f:
        json.dump(doc, f, indent=1)
    if args.summary:
        with open(args.summary, "w") as f:
            f.write("# case | n | call | keys | position bits | velocity bits | direction jump releaseJump justJumped | up/down\n")
            for c in out_cases:
                for i, ev in enumerate(c["events"]):
                    a = ev["after"]
                    f.write("%s | %d | %s | %s | %s %s | %s %s | %d %d %d %d | %d%d\n" % (
                        c["id"], i, ev["call"], "".join(k for k, n in (("L", "controlLeft"), ("R", "controlRight"), ("J", "controlJump")) if a[n]) or "-",
                        *a["position_bits"], *a["velocity_bits"], a["direction"], a["jump"], a["releaseJump"], a["justJumped"],
                        a["Collision.up"], a["Collision.down"]))
    print("cases %d calls %d" % (len(out_cases), ncall))
    print("fresh", {k: v for k, v in fresh.items() if not k.endswith("_bits")})
    print("checks", json.dumps(doc["self_checks"])[:1500])
    if log1.strip():
        print("host output:", log1.strip()[:1500])


if __name__ == "__main__":
    main()
