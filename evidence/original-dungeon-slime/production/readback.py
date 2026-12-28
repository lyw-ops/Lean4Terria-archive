"""Read a production-saved world and character back in the original 1.4.5.8 loaders.

usage: readback.py SESSION_DIR   (expects Slime-After.wld and Slime-After.plain from combat_session.sh)

The plaintext character is encrypted with the original fixed AES-128-CBC key/IV ("h3y_gUyZ" as
UTF-16LE, PKCS7) by /usr/bin/openssl and checked by decrypting it again. Both files are copied into
a private run; the private dedicated-server host loads the world (`serverLoadWorldCallBack`) and the
character (`Player.GetFileData`), and reports banner 107 and the character's inventory.
"""
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from base_probe import load_world, make_host
from capture_opening import WHO
from forestlib import regidx, regstr, regval, sf2reg
from safeio import exclusive, native_process, regular
from session_capture import private_run

KEY = "h3y_gUyZ".encode("utf-16-le").hex()
BANNER = 107


def openssl(*args, data):
    return subprocess.run(["/usr/bin/openssl", "enc", "-aes-128-cbc", "-K", KEY, "-iv", KEY, *args],
                          input=data, capture_output=True, check=True).stdout


def main():
    session = Path(sys.argv[1]).resolve(strict=True)
    with private_run("readback") as run:
        world = run / "Slime-After.wld"
        exclusive(world, regular(session / "Slime-After.wld").read_bytes())
        plain = regular(session / "Slime-After.plain").read_bytes()
        encrypted = openssl(data=plain)
        assert openssl("-d", data=encrypted) == plain
        player = run / "Slime-After.plr"
        exclusive(player, encrypted)
        host = make_host(run)
        s = load_world(world)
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
        for name in ("loadStatus", "statLife", "statLifeMax"):
            s.getf(name, "player", name, "i32")
        s.dumpinv("inventory")
        binary, _ = native_process(host, run, s.end())
        values = {k: v["ret"] if isinstance(v, dict) and "ret" in v else v for k, v in s.decode(binary)}
        values = {k: v for k, v in values.items() if k in
                  ("worldLoadFailed", "downedSkeletron", "killCount", "claimableBanners", "loadStatus",
                   "statLife", "statLifeMax", "inventory")}
        values["claimableBanners"] = int(values["claimableBanners"])
        values["inventory"] = [item for item in values["inventory"] if item[0] > 0]
        assert not values["worldLoadFailed"] and values["downedSkeletron"] and values["loadStatus"] == 0, values
        assert values["killCount"] == 50 and values["claimableBanners"] == 1, values
        assert any(item[0] == 327 and item[1] == 1 for item in values["inventory"]), values
        out = json.dumps(values, indent=2) + "\n"
        exclusive(run / "readback.json", out.encode())
        print(out)


if __name__ == "__main__":
    main()
