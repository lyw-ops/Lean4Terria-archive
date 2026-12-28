"""Recompute source-sha256.json and RELEASE.json from the files on disk (explicit capture directories) and controls/results.json."""
import hashlib, json, glob
from pathlib import Path
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
CAPS = dict(survey="survey-txhbmeh2", stock="stock-ylw8k74y", add="add-xvst_cuy", price="price-_mpbjfmp", buy="buy-2_rmwvdj",
            sell="sell-k4krohy9", mood="mood-elfj2odm", npcinfo="npcinfo-jfir2eed", coins="coins-x41il10w", sort=None)
CAPS["sort"] = next(d for d in sorted(__import__("os").listdir(".")) if d.startswith("sort-") and Path(d, "native.json").exists())
cap = {}
for d in CAPS.values():
    for f in Path(d).glob("*"):
        if f.is_file() and (f.suffix == ".json" or f.name in ("ShopProbe.cs", "ShopProbe.dll")):
            cap[f"{d}/{f.name}"] = sha(f)
# the 6000-case buy capture, the 5600-case mood capture and the 3-case debug captures must not be confused
assert json.load(open("buy-2_rmwvdj/buy-scenarios.json"))["cases"].__len__() == 6000
B = "../../"
src = {p: sha(B + p) for p in ["Lean4Terria/OriginalMerchantShop.lean", "Lean4Terria/OriginalMerchantShop/Tables.lean"]}
tools = {f: sha(f) for f in ["ShopProbe.cs", "ShopReplay.lean", "FindHeap.lean", "gen_tables.py", "scenarios.py", "controls.py", "capture.py", "build_replay.py", "run_replay.py", "make_release.py", "heap-found.json"]}
tools.update({f: sha(f) for f in glob.glob("il-*.txt")})
json.dump(dict(sources=src, captureDirectories=CAPS, captures=cap, tools=tools, replayBinary={"build-replay/shopreplay": sha("build-replay/shopreplay")},
               desktopTerrariaExeSha256="d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0",
               note="debug captures (buy-wwsb7swx, buy-ar784saz, moodsurvey-*, air-*) are intentionally not bound"), open("source-sha256.json", "w"), indent=1)
res = json.load(open("controls/results.json"))
rel = json.load(open("RELEASE.json"))
rel.update(date="2026-11-20", sourceHashes=src, replay="replay-14.log",
  comparisons=dict(items=6187, stock=4005, addItemToShop=1783, price=30504, buy=6000, sell=6000, mood=5600, coins=3000, sort=2541),
  negativeControls=dict(total=len(res), detected=sum(x["detected"] for x in res), buildFailures=sum(not x["allBuilt"] for x in res), equivalent=[],
    note="all mutants rebuilt from the source after the heap-sort fix; the earlier set (43/43) is kept in controls-previous-source/. mood-far-home-100 and mood-categories-ignored once survived and were closed by extra mood cases."))
rel["limits"] = [l for l in rel["limits"] if not l.startswith("List.Sort heap-sort")] + [
  "List.Sort: introsort with insertion sort <= 16, median-of-three partition and the heap-sort fallback are emulated and checked natively on 2541 lists, 40 of which reach the fallback (heap-found.json)"]
json.dump(rel, open("RELEASE.json", "w"), indent=1)
print(rel["negativeControls"])
