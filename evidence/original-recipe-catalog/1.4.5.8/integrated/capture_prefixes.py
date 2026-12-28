"""Read the exact natural prefix pools and rejected rolls from the vanilla 1.4.5.8 Item implementation."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "probe"))
from rlib import RStream
from blib import HOST, OSX
from hostio import run_host


def startup():
    s = RStream()
    s.info()
    s.setf("Main", "dedServ", "bool", True)
    s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")
    s.new_player()
    s.register(1)
    return s


def run(tag, s):
    data, log, ok = run_host(HOST, OSX, str(HERE), tag, s.end(), check=False)
    if not ok:
        raise RuntimeError(log[-6500:])
    return dict(s.decode(data))


def item(s, type_id):
    s.setinv(0, type_id, 1)
    s.sf2reg("Terraria.Main", "player")
    s.regidx(1)
    s.regf("inventory")
    s.regidx(0)


def collect_pools(outputs):
    s = startup()
    s.sf2reg("Terraria.ID.PrefixID+Sets", "ReducedNaturalChance")
    s.dumpreg("reduced")
    for type_id in outputs:
        item(s, type_id)
        s.callm2("pool", "reg", "GetRollablePrefixes", [], ret="reg")
        s.dumpreg(str(type_id))
    data = run("root_crafting_prefix_pools", s)
    reduced = [idx for idx, reduced in enumerate(data["reduced"]) if reduced]
    return reduced, {type_id: data[str(type_id)] for type_id in outputs if data[str(type_id)] is not None}


def collect_rejections(pools):
    excluded = {}
    entries = list(pools.items())
    for batch in range(0, len(entries), 160):
        s = startup()
        s.seedrand(4242)
        for type_id, pool in entries[batch:batch+160]:
            for prefix in set(pool):
                item(s, type_id)
                s.callm2("p", "reg", "Prefix", [("i32", prefix)], ret="bool")
                s.dumpreg(f"{type_id}.{prefix}")
        data = run(f"root_crafting_prefix_eligibility_{batch}", s)
        for type_id, pool in entries[batch:batch+160]:
            rejected = sorted(p for p in set(pool) if data[f"{type_id}.{p}"]["$item"][2] != p)
            if rejected:
                excluded[type_id] = rejected
    return excluded


def main():
    catalog = json.loads((HERE.parent / "out/catalog.json").read_text())
    outputs = sorted({r["create"][0] for r in catalog["recipes"] if r["create"]} | {5358})
    if "--smoke" in sys.argv:
        outputs = [9, 24, 3509, 5358, 5437]
    reduced, pools = collect_pools(outputs)
    exclusions = collect_rejections(pools)
    print("outputs", len(outputs), "prefixable", len(pools), "exclusions", len(exclusions), "reduced", reduced)
    if "--smoke" in sys.argv:
        print(pools, exclusions)
        return
    (HERE / "prefixes.json").write_text(json.dumps(dict(reduced=reduced,pools=pools,excluded=exclusions), indent=1) + "\n")


if __name__ == "__main__":
    main()
