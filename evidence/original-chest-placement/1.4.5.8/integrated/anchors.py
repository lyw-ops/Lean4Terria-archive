"""Probe native Player.Update for 467 and dresser support and body overlap."""
from pathlib import Path
import json
import chest_capture as cc
from chest_capture import scenario, ph, PICK, A

here = Path(__file__).parent
results = []
fixtures = [(3884, 467, 0), (334, 88, 0)]
for item, typ, style in fixtures:
    for support, fixture in cc.SUPPORTS.items():
        name = f"integrated_{typ}_{support}"
        phases = [ph("select", 1, {"Hotbar1"}), ph("idle", 3),
                  ph("place", 12, {"MouseLeft"}), ph("idle", 3)]
        scenario(name, [(0, item, 1)], None, phases, fixture)
        data = json.loads((Path("work") / f"chest_{name}.json").read_text())
        frames = [desc for tick in data["ticks"] for _, desc in tick["tiles_changed"].values()
                  if desc.startswith(f"{typ}@")]
        results.append(dict(item=item, tile=typ, style=style, support=support, placed=bool(frames)))
for item, typ, style in [(48, 21, 0), (3884, 467, 0), (6121, 88, 64)]:
    name = f"integrated_{typ}_overlap"
    phases = [ph("select", 1, {"Hotbar1"}), ph("idle", 3), ph("place", 12, {"MouseLeft"})]
    scenario(name, [(0, item, 1)], lambda s: cc.teleport(s, A[0], 296), phases)
    data = json.loads((Path("work") / f"chest_{name}.json").read_text())
    frames = [desc for tick in data["ticks"] for _, desc in tick["tiles_changed"].values()
              if desc.startswith(f"{typ}@")]
    results.append(dict(item=item, tile=typ, style=style, support="overlap", placed=bool(frames)))
(here / "anchors.json").write_text(json.dumps(results, indent=2) + "\n")
for item in results:
    print(item)
