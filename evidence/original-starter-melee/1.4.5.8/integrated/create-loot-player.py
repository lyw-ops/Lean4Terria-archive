"""Use vanilla to write a private Classic player with unprefixed starter weapons."""
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "native"))
from voidlib import CStream, run_named, setup_native

stream = CStream()
setup_native(stream, [(0, 3507, 1), (1, 24, 1), (2, 3509, 1), (3, 8, 10)],
             2102, 307, str(root / "loot-arena.wld"))
stream.newinto("Terraria.Player+SavedPlayerDataWithAnnoyingRules", "player",
               "savedPerPlayerFieldsThatArentInThePlayerClass")
stream.callm2("creative", "sfield", "ResetDataForNewPlayer", [("player", None)],
              static_type="Terraria.GameContent.Creative.CreativePowerManager", static_field="Instance")
stream.setf("player", "statLife", "i32", 400)
stream.setf("player", "statLifeMax", "i32", 400)
stream.setf("player", "statLifeMax2", "i32", 400)
stream.setstr("player", "name", "Loot Practice")
stream.callm2("create", "static", "CreateAndSave", [("player", None)], ret="reg",
              static_type="Terraria.IO.PlayerFileData")
stream.callm2("created", "reg", "get_Path", [], ret="str")
result = dict(run_named("forest_practice_player", stream)[0])
shutil.copyfile(result["created"]["ret"], root / "loot-practice.plr")
