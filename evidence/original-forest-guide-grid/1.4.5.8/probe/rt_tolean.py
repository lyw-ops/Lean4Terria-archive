#!/usr/bin/env python3
"""rt_capture.py's JSON -> the line cases the Lean replay reads (strings hex-encoded UTF-8, "-" for empty / null).

usage: rt_tolean.py work/rt.json <Terraria.exe> ../cases/text.txt

First checks that the en-US localization resources of the host's TerrariaServer.exe (what the capture ran) are
byte-identical, name for name, to those of the desktop Terraria.exe the Lean module reads. The two assemblies list
NPCs.json and Projectiles.json in swapped order; no key occurs in two files (checked here), and every copy command is
expanded to a fixpoint, so the order changes only the dictionary's insertion order, never a value. The key order
written below is the desktop one, computed here from Terraria.exe with Python's own JSON (first-seen order).

  exe-resources N                       en-US files compared (all identical, else this script fails)
  key HEX                               every key, desktop insertion order
  raw KEY VALUE                         LocalizedText.UnformattedValue (base environment)
  env NAME                              then, until "end":
    world PLAYER WORLD day blood eclipse hard rain crimson moonlord golem fishron frost martians pumpking icequeen
          homeless graveyard angler deaths remix
    kb CINV FAVORITE disableQuickTrash disableLeftShiftTrashCan reversedUpDown usingGamepad
    npc TYPE NAME                       the active NPCs in slot order (GivenOrTypeName)
    bind TRIGGER KEY,KEY,...            the keyboard bindings the environment edited (rebound only)
    tag TRIGGER GAMEPLAY VALUE          GenerateInputTag_ForCurrentGamemode
    text KEY VALUE                      Language.GetTextValue
  end
  dialog N VALUE                        Lang.dialog(n) (base)
  chat NPC STATE DAY REMIX LIFE DEF BLOOD SEED VALUE   NPC.GetChat() on Main.rand = new UnifiedRandom(SEED)
  json HEX                              a synthetic file given to vanilla LoadLanguageFromFileTextJson(text, true)
  jtext KEY VALUE                       GetTextValue of its keys afterwards (rebound environment)
"""
import sys, os, json, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from clr_meta import Meta

def h(s):
    return "-" if s is None or s == "" else s.encode("utf-8").hex()

def b(v):
    return "1" if v else "0"

def main():
    src, exe, out = sys.argv[1:4]
    d = json.load(open(src))
    f = d["flat"]
    server = os.path.join(os.path.dirname(exe), "TerrariaServer.exe")
    ma, mb = Meta(exe), Meta(server)
    pick = lambda m: [(n, bytes(m.resource_bytes(n))) for n, o, i in m.resources()
                      if n.startswith("Terraria.Localization.Content.en-US") and n.endswith(".json")]
    ra, rb = pick(ma), pick(mb)
    assert sorted(ra) == sorted(rb), "server resources differ"
    import re
    keysets, order = [], []
    for n, data in ra:
        t = re.sub(r",(\s*[}\]])", r"\1", data.decode("utf-8-sig"))
        ks = [c + "." + k for c, kv in json.loads(t).items() for k in kv]
        keysets.append(set(ks)); order += [k for k in dict.fromkeys(ks)]
    assert sum(len(x) for x in keysets) == len(set().union(*keysets)), "a key occurs in two files"
    assert len(order) == len(set(order)) and set(order) == set(d["keys"]), "key sets differ"
    L = ["exe-resources %d" % len(ra)]
    for n, data in ra:
        L.append("# %s %d sha256 %s" % (n, len(data), hashlib.sha256(data).hexdigest()))
    L.append("# server order: " + " ".join(n.split("en-US")[1] for n, _ in rb))
    for k in order:
        L.append("key " + h(k))
    for k in d["keys"]:
        L.append("raw %s %s" % (h(k), h(f["raw." + k])))
    for env in ("base", "night", "yoraiz0r", "rebound"):
        p = env + "."
        st = lambda t, n: f["%sst.%s.%s" % (p, t, n)]
        talk = f[p + "talkNPC"]
        homeless = f["%snpc%d.homeless" % (p, talk)] if talk >= 0 else False
        L.append("env " + env)
        L.append("world %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %d %d %s" % (
            h(f[p + "playerName"]), h(f[p + "worldName"]),
            b(st("Terraria.Main", "dayTime")), b(st("Terraria.Main", "bloodMoon")), b(st("Terraria.Main", "eclipse")),
            b(st("Terraria.Main", "hardMode")), b(st("Terraria.Main", "raining")), b(st("Terraria.WorldGen", "crimson")),
            b(st("Terraria.NPC", "downedMoonlord")), b(st("Terraria.NPC", "downedGolemBoss")), b(st("Terraria.NPC", "downedFishron")),
            b(st("Terraria.NPC", "downedFrost")), b(st("Terraria.NPC", "downedMartians")), b(st("Terraria.NPC", "downedHalloweenKing")),
            b(st("Terraria.NPC", "downedChristmasIceQueen")), b(homeless), b(f[p + "graveyard"]), f[p + "angler"], f[p + "deaths"],
            b(st("Terraria.Main", "remixWorld"))))
        L.append("kb %s %s %s %s %s %s" % (h(f[p + "cInv"]), h(f[p + "favoriteKey"]),
                 b(st("Terraria.UI.ItemSlot+Options", "DisableQuickTrash")), b(st("Terraria.UI.ItemSlot+Options", "DisableLeftShiftTrashCan")),
                 b(st("Terraria.Main", "ReversedUpDownArmorSetBonuses")), b(f[p + "usingGamepad"])))
        for i in range(200):
            if f["%snpc%d.active" % (p, i)]:
                L.append("npc %d %s" % (f["%snpc%d.type" % (p, i)], h(f["%snpc%d.name" % (p, i)])))
        if env == "rebound":
            for t, keys in d["rebind"].items():
                L.append("bind %s %s" % (t, ",".join(h(k) for k in keys) or "-"))
        for k, v in f.items():
            if k.startswith(p + "tag."):
                _, _, t, g = k.split(".")
                L.append("tag %s %s %s" % (t, g, h(v)))
        for k, v in f.items():
            if k.startswith(p + "text."):
                L.append("text %s %s" % (h(k[len(p) + 5:]), h(v)))
        L.append("end")
    for k, v in f.items():
        if k.startswith("base.dialog."):
            L.append("dialog %s %s" % (k.split(".")[-1], h(v)))
    states = {("oldman", "day"): (1, 0, 100, 0, 0), ("oldman", "nightweak"): (0, 0, 100, 0, 0), ("oldman", "nightlife"): (0, 0, 400, 5, 0),
              ("oldman", "nightstrong"): (0, 0, 400, 20, 0), ("oldman", "remixday"): (1, 1, 400, 20, 0),
              ("guide", "day"): (1, 0, 100, 0, 0), ("guide", "night"): (0, 0, 100, 0, 0), ("guide", "bloodmoon"): (0, 0, 100, 0, 1)}
    n = 0
    for k, v in f.items():
        if ".chat." in k:
            _, npc, _, state, seed = k.split(".")
            day, remix, life, de, blood = states[(npc, state)]
            L.append("chat %s %s %d %d %d %d %d %s %s" % (npc, state, day, remix, life, de, blood, seed, h(v))); n += 1
    for doc in d["json_docs"]:
        L.append("json " + h(doc))
    for k, v in f.items():
        if k.startswith("json.text."):
            L.append("jtext %s %s" % (h(k[10:]), h(v)))
    open(out, "w").write("\n".join(L) + "\n")
    print("%d keys, %d chat draws -> %s" % (len(d["keys"]), n, out))

main()
