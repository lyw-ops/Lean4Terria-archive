import shutil
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "native"))
from banklib import CStream, host_base, run_named, save_world, sets

for skeletron, golem in ((True, False), (False, True)):
    path = here / f"progress-{int(skeletron)}{int(golem)}.wld"
    shutil.copyfile(here / "wall-input.wld", path)
    s = CStream()
    host_base(s, str(path))
    sets(s, "Terraria.NPC", "downedBoss3", "bool", skeletron)
    sets(s, "Terraria.NPC", "downedGolemBoss", "bool", golem)
    save_world(s)
    run_named(path.stem, s)
    print(f"Native save {path.name}: Skeletron={skeletron}, Golem={golem}")
