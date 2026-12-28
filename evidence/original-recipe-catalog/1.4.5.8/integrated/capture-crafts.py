"""Exercise the original recipe button after both versions build their available list."""
from pathlib import Path
import json
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "probe"))
from findrecipes import build, HERE, TILE, station_cells
from capture_prefixes import run


catalog = json.loads((here.parent / "out/catalog.json").read_text())

def ingredients(index, count=1, start=0):
    return [(i+start, item, n*count) for i,(item,n) in enumerate(catalog["recipes"][index]["ingredients"])]

def scenario(name, index, inv=None, stations=None, count=1, **kwargs):
    r = catalog["recipes"][index]
    if stations is None:
        stations = [] if r["requiredTile"] < 0 else [r["requiredTile"]]
    return dict(name=name,index=index,inv=ingredients(index,count) if inv is None else inv,stations=stations,**kwargs)

case_list = [
    scenario("torch_group", 0, inv=[(0,2503,2),(7,23,8),(19,619,10)], batches=[3,2]),
    scenario("torch_cursor_full", 0, inv=[(0,2504,10),(4,23,10)], cursor=(8,9996), batches=[5,1]),
    scenario("torch_wrong_cursor", 0, count=4, cursor=(2,1), batches=[2]),
    scenario("torch_missing_gel", 0, inv=[(0,9,15)], batches=[1]),
    scenario("liquid_water",171,count=4,fixture="dungeon",liquids=[(-3,1,255,0)],batches=[2,3]),
    scenario("liquid_threshold",171,count=4,fixture="dungeon",liquids=[(-3,1,200,0)],batches=[2]),
    scenario("inherited_workstation",170,count=4,stations=[77],batches=[2,3]),
    scenario("alchemy_table",191,count=15,stations=[355],batches=[10,10]),
    scenario("ordinary_bottle",191,count=15,stations=[13],batches=[10,10]),
    scenario("prefix_orichalcum",2964,count=2,batches=[5],seed=345),
    scenario("prefix_sword",2959,count=2,batches=[1],seed=781),
    scenario("shellphone_creation",3367,count=2,batches=[3]),
    scenario("music_box_twelve",3561,count=1,batches=[2,1]),
    scenario("nearby_disabled",1011, fixture="dungeon", inv=[(0,22,2)], chests={21:[(0,9,10)]},
             nearby=False,batches=[1]),
    scenario("chest_group_order",1011, fixture="dungeon", inv=[(0,704,1),(1,9,3),(2,4131,1)],
             chest=24,tiles=[(2,0,29)],chests={21:[(0,9,4),(1,22,4)],24:[(0,9,2)]},
             banks={"bank4":[(0,9,1)],"bank":[(0,9,2),(1,704,4)]},batches=[1,1]),
]

def read_state(s, tag, sc):
    s.player_reg(); s.regf("inventory"); s.dumpreg(tag+" inventory")
    s.sf2reg("Terraria.Main","mouseItem"); s.dumpreg(tag+" mouse")
    for idx in sc.get("chests",{}):
        s.sf2reg("Terraria.Main","chest"); s.regidx(idx); s.regf("item"); s.dumpreg(f"{tag} chest {idx}")
    for bank in sc.get("banks",{}):
        s.player_reg(); s.regf(bank); s.regf("item"); s.dumpreg(f"{tag} {bank}")


def filter_stacks(items):
    return [[i,*it["$item"]] for i,it in enumerate(items) if it["$item"][0] and it["$item"][1] > 0]


def unpack_state(tag, data, sc):
    return dict(inventory=filter_stacks(data[tag+" inventory"][:58]), mouse=data[tag+" mouse"]["$item"],
        chests={str(i):filter_stacks(data[f"{tag} chest {i}"]) for i in sc.get("chests",{})},
        banks={bank:filter_stacks(data[f"{tag} {bank}"]) for bank in sc.get("banks",{})})


def capture(sc):
    name = sc["name"]
    target = sc["index"]
    seed = sc.get("seed",4242)
    original = build(sc)
    if sc.get("cursor"): original.setmouse(*sc["cursor"])
    first = run("root_recipe_" + name + "_start", original)
    reachable = first["available"][:first["num"]]
    pos = reachable.index(target) if target in reachable else None

    places = [pos]
    l,t,w,h = (first["region"][k] for k in ("X","Y","Width","Height"))
    for stage in range(len(sc["batches"])):
        s = build(sc)
        if sc.get("cursor"): s.setmouse(*sc["cursor"])
        s.seedrand(seed)
        s.dumptiles("regionCells", l,t,l+w,t+h)
        read_state(s, "start", sc)
        for i,(batch, offset) in enumerate(zip(sc["batches"], places)):
            if offset is not None:
                s.setf("Main", "focusRecipe", "i32", offset)
                s.setf("Main", "_currentRecipeBeingCrafted", "i32", -1)
                s.setf("Main", "stackSplit", "i32", 0)
                s.setf("Main", "superFastStack", "i32", batch-1)
                s.setf("Main", "_preventCraftingBecauseClickWasUsedToChangeFocusedRecipe", "bool", False)
                s.setf("Main", "mouseLeft", "bool", True)
                s.setf("Main", "mouseLeftRelease", "bool", True)
                s.callm2s("craft", "Terraria.Main", "HoverOverCraftingItemButton", [("i32",offset)])
            read_state(s, f"craft{i}", sc)
            s.callm2s("update", "Terraria.Recipe", "UpdateRecipeList", [])
        s.gets("afterNum", "Terraria.Main", "numAvailableRecipes", "i32")
        s.sf2reg("Terraria.Main", "availableRecipe"); s.dumpreg("afterAvailable")
        s.sf2reg("Terraria.Main","rand")
        s.callm2("nextRand", "reg", "Next", [], ret="i32")
        res = run(f"root_recipe_{name}_step{stage+1}", s)
        after = res["afterAvailable"][:res["afterNum"]]
        places.append(after.index(target) if target in after else None)
    from struct import iter_unpack
    cells = []
    coords = ((x,y) for x in range(l,l+w+1) for y in range(t,t+h+1))
    for (x,y),(tile,flag,shape,amt,kind,fx,fy,wall) in zip(coords,iter_unpack("<HBBBBhhH",res["regionCells"]),strict=True):
        cells.append([x,y,tile if flag&1 else -1,bool(flag&4),amt,kind,fx,fy])
    states = [unpack_state(f"craft{i}",res,sc) for i in range(len(sc["batches"]))]
    out = dict(case=sc, seed=seed, position=first["position"], recipeChests=[(c["index"],c["bankChest"]) for c in first["recipeChests"]],
               tiles=cells, available=reachable,start=unpack_state("start",res,sc),states=states,nextRand=res["nextRand"])
    (here / f"{name}.json").write_text(json.dumps(out,indent=1)+"\n")
    print(name,target,"available",pos is not None,"granted",states[-1]["mouse"],"rng",res["nextRand"],flush=True)


if __name__=="__main__":
    for sc in case_list:
        if len(sys.argv)==1 or sc["name"] in sys.argv[1:]:
            capture(sc)
