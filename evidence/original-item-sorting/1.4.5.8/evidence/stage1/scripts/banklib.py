"""Helpers for personal storage (bank = piggy bank, bank2 = safe, bank3 = defender's forge, bank4 = void vault)."""
import os, json, shutil, hashlib
from dungeon import *
BANKS = ("bank", "bank2", "bank3", "bank4")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

def item_field(s, holder, slot, field, tag):
    player_reg(s)
    if holder == "inventory": regf(s, "inventory")
    else: regf(s, holder); regf(s, "item")
    regidx(s, slot); regf(s, field); s.callm2(tag, "reg", "ToString", [], ret="str")

def dump_store(s, tag, holder, n):
    for k in range(n):
        for f in ("type", "stack", "prefix", "favorited"): item_field(s, holder, k, f, "%s.%s.%d.%s" % (tag, holder, k, f))

def dump_all(s, tag):
    dump_store(s, tag, "inventory", 58)
    for b in BANKS: dump_store(s, tag, b, 40)
    s.callm2(tag + ".vv", "player", "get_IsVoidVaultEnabled", [], ret="bool")

def parse_store(res, tag, holder, n):
    r = {t: v for t, v in res}; out = []
    for k in range(n):
        g = lambda f: r["%s.%s.%d.%s" % (tag, holder, k, f)]["ret"]
        t, st, pre, fav = int(g("type")), int(g("stack")), int(g("prefix")), g("favorited") == "True"
        if t or st: out.append(dict(slot=k, type=t, stack=st, prefix=pre, favorited=fav))
    return out
def parse_all(res, tag):
    o = {"inventory": parse_store(res, tag, "inventory", 58)}
    for b in BANKS: o[b] = parse_store(res, tag, b, 40)
    o["IsVoidVaultEnabled"] = dict(res)[tag + ".vv"]["ret"]
    return o

def put_prefixed(s, holder, slot, typ, prefix, fav=False, tag="pfx"):
    put(s, holder, slot, typ, 1, fav)
    player_reg(s); regf(s, holder); regf(s, "item"); regidx(s, slot)
    s.callm2(tag, "reg", "Prefix", [("i32", prefix)], ret="bool")
    if fav:           # Prefix() re-applies defaults; set the flag again afterwards
        player_reg(s); regf(s, holder); regf(s, "item"); regidx(s, slot); regsetf(s, "favorited", "bool", True)

def load_plr_as_local(s, world, plr):
    """vanilla world load, then the test character: Player.GetFileData(path) -> PlayerFileData.SetAsActive()
    (Main.ActivePlayerFileData + Main.player[myPlayer]) -> register as player 1, Spawn"""
    host_base(s, world)
    s.callstatic("Terraria.Map.MapHelper", "Initialize"); bestiary_placeholder(s)
    s.setf("Main", "myPlayer", "i32", WHO)
    s.callm2("gf", "static", "GetFileData", [("str", plr), ("bool", False)], ret="reg", static_type="Terraria.Player")
    s.callm2("sa", "reg", "SetAsActive", [])
    s.callm2("lp", "static", "get_LocalPlayer", [], ret="player", static_type="Terraria.Main")
    s.register(WHO); s.setf("player", "active", "bool", True)
    s.setf("Main", "myPlayer", "i32", 0)          # as setup_native: Spawn while not yet the local player (no camera fade
    s.spawn(1); s.setf("Main", "myPlayer", "i32", WHO)   # / Lighting on the server build), then make it local

def teleport(s, stand, floor):
    px, py = stand * 16.0, floor * 16.0 - 42.0
    s.setf("player", "position", "vec2", (px, py)); s.setf("player", "velocity", "vec2", (0.0, 0.0))
    s.setf("player", "fallStart", "i32", int(py / 16)); s.setf("player", "oldPosition", "vec2", (px, py))

def save_active_player(s, tag="saveplr"):
    sf2reg(s, "Terraria.Main", "ActivePlayerFileData")
    s.callm2(tag, "static", "SavePlayer", [("reg", None), ("bool", True), ("bool", False)], static_type="Terraria.Player")
def save_world(s, tag="savewld"):
    s.callm2(tag, "static", "SaveWorld", [("bool", False), ("bool", False), ("bool", False)], static_type="Terraria.IO.WorldFile")
