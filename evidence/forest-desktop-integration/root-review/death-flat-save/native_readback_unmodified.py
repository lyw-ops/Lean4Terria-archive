"""Read a production-saved world and character back in the original 1.4.5.8 loaders.

usage: readback.py SESSION_DIR   (expects Slime-After.wld and Slime-After.plain from combat_session.sh)

The plaintext character is encrypted with the original fixed AES-128-CBC key/IV ("h3y_gUyZ" as
UTF-16LE, PKCS7) by /usr/bin/openssl and checked by decrypting it again. Both files are copied into
a private run; the private dedicated-server host loads the world (`serverLoadWorldCallBack`) and the
character (`Player.GetFileData`), and reports banner 107 and the character's inventory.
"""
import json
import struct
from pathlib import Path
import subprocess
import sys
import hashlib

sys.dont_write_bytecode = True
HERE = Path.cwd() / ".lake/original-dungeon-slime/production"
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from base_probe import load_world
from capture_opening import WHO
from forestlib import cells2, regidx, regstr, regval, sf2reg, regf
from capture_opening import player_reg
from safeio import TEMPLATE, RESOURCES, copy_tree, exclusive, native_process, regular, sha
from session_capture import private_run

KEY = "h3y_gUyZ".encode("utf-16-le").hex()
BANNER = 107


def openssl(*args, data):
    return subprocess.run(["/usr/bin/openssl", "enc", "-aes-128-cbc", "-K", KEY, "-iv", KEY, *args],
                          input=data, capture_output=True, check=True).stdout


def real_save_hashes():
    result = {}
    for base in [Path.home() / "Library/Application Support/Terraria", Path.home() / "Documents/My Games/Terraria"]:
        digest = hashlib.sha256()
        if not base.exists(): result[str(base)] = "absent"; continue
        for file in sorted(base.rglob("*")):
            if file.is_file() and not file.is_symlink() and "tModLoader" not in file.relative_to(base).parts[:1]:
                digest.update(str(file.relative_to(base)).encode() + b"\0" + sha(file).encode())
        result[str(base)] = digest.hexdigest()
    return result


def make_unmodified_host(run):
    private = run / "host"
    copy_tree(TEMPLATE / "host", private, template=True)
    server = private / "Probe.app/Contents/Resources/TerrariaServer.exe"
    expected = "513d8295dcfd79b509ce4775ca2c725ab676ce2ccb135154a08070539a1d1eaa"
    assert sha(server) == expected and sha(RESOURCES / "TerrariaServer.exe") == expected
    exclusive(run / "unmodified-server.json", (json.dumps({"path":str(server),"sha256":expected,"privateMethodsPatched":False}) + "\n").encode())
    return private


def main():
    session = Path(sys.argv[1]).resolve(strict=True)
    before_saves = real_save_hashes()
    with private_run("readback-unmodified") as run:
        world = run / "Slime-After.wld"
        exclusive(world, regular(session / (sys.argv[2] + ".wld")).read_bytes())
        original_player = regular(session / (sys.argv[2] + ".plr")).read_bytes()
        plain = openssl("-d", data=original_player)
        encrypted = openssl(data=plain)
        assert openssl("-d", data=encrypted) == plain
        assert encrypted == original_player
        player = run / "Slime-After.plr"
        exclusive(player, encrypted)
        host = make_unmodified_host(run)
        s = load_world(world)
        observation = json.loads((session / "observation.json").read_text())
        sign = observation["signs"][0]
        x, y = sign["x"], sign["y"]
        s.dump2("graveTiles", x, y, x + 1, y + 1)
        s.callm2("signIndex", "static", "ReadSign", [("i32", x + 1), ("i32", y + 1), ("bool", False)], ret="i32", static_type="Terraria.Sign")
        sf2reg(s, "Terraria.Main", "sign"); regidx(s, 0); regf(s, "text"); regstr(s, "inscription")
        s.gets("time", "Terraria.Main", "time", "f64")
        s.gets("worldLoadFailed", "Terraria.WorldGen", "loadFailed", "bool")
        s.gets("downedSkeletron", "Terraria.NPC", "downedBoss3", "bool")
        sf2reg(s, "Terraria.GameContent.BannerSystem", "killCount")
        regidx(s, BANNER)
        regval(s, "killCount", "i32")
        sf2reg(s, "Terraria.GameContent.BannerSystem", "claimableBanners")
        regidx(s, BANNER)
        regstr(s, "claimableBanners")
        s.callm2("load", "static", "GetFileData", [("str", str(player)), ("bool", False)],
                 ret="reg", static_type="Terraria.Player")
        s.callm2("player", "reg", "get_Player", [], ret="player")
        s.register(WHO)
        for name in ("loadStatus", "statLife", "statLifeMax", "numberOfDeathsPVE"):
            s.getf(name, "player", name, "i32")
        s.dumpinv("inventory")
        for slot in range(44):
            player_reg(s); regf(s,"buffType"); regidx(s,slot); regval(s,f"buffType{slot}","i32")
            player_reg(s); regf(s,"buffTime"); regidx(s,slot); regval(s,f"buffTime{slot}","i32")
        binary, _ = native_process(host, run, s.end())
        after_saves = real_save_hashes()
        exclusive(run / "real-save-integrity.json", (json.dumps({"before":before_saves,"after":after_saves},indent=2)+"\n").encode())
        assert before_saves == after_saves

        values = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
        buffs = [(values[f"buffType{i}"],values[f"buffTime{i}"]) for i in range(44)]
        values = {k: v for k, v in values.items() if k in
                  ("time", "worldLoadFailed", "downedSkeletron", "killCount", "claimableBanners", "loadStatus",
                   "statLife", "statLifeMax", "inventory", "numberOfDeathsPVE", "graveTiles", "signIndex", "inscription")}
        values["claimableBanners"] = int(values["claimableBanners"])
        values["inventory"] = [item for item in values["inventory"] if item[0] > 0]
        assert not values["worldLoadFailed"] and values["loadStatus"] == 0, values
        values["graveTiles"] = [dict(x=tx, y=ty, **tile) for (tx,ty), tile in cells2(values["graveTiles"],x,y,x+1,y+1).items()]
        assert len(values["graveTiles"]) == 4 and all(tile["active"] and tile["type"] == 85 for tile in values["graveTiles"]), values
        assert values["signIndex"] == 0 and values["inscription"] == sign["text"], values
        assert values["numberOfDeathsPVE"] == 1 and values["statLife"] == 100, values
        # This observes headless frozen production exports, not GUI reopen.


        if isinstance(values["time"], int):
            values["time"] = struct.unpack("<d", struct.pack("<Q", values["time"]))[0]
        values["buffs"] = buffs
        out = json.dumps(values, indent=2) + "\n"
        exclusive(run / "readback.json", out.encode())
        (session / (sys.argv[2] + "-unmodified-server-read.json")).write_text(out)
        print(out)


if __name__ == "__main__":
    main()
