"""Write source-sha256.json and RELEASE.json for OriginalPlayerArmorDraw from actual files (refuses on any failure)."""
import hashlib, json, re
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
formal = ["Lean4Terria/OriginalPlayerArmorDraw.lean", "Lean4Terria/OriginalPlayerArmorDraw/Basic.lean",
          "Lean4Terria/OriginalPlayerArmorDraw/Tables.lean"]
pins = {"Lean4Terria/OriginalPlayerEquipment/Model.lean": "f12712ba02baf4a5cdd4072536f5c3f9146892d0e13c2cf763722b734583dac9"}
for p, h in pins.items(): assert sha(REPO / p) == h, p
build = HERE / "build-r6"
receipt = json.loads((build / "receipt.json").read_text())
bound = {u["module"]: u for u in receipt["units"]}
for f in formal: assert bound[f[:-5].replace("/", ".")]["sourceSha256"] == sha(REPO / f), f
corpora = ["mono-arm64-4kx0y80o", "mono-x86_64-xeo7vd3f", "mono-arm64-ein8tnn9", "mono-x86_64-g88jfj2n",
           "mono-arm64-q_pszkae", "mono-x86_64-68omi2qg"]
replays = {}
for c in corpora:
    cap = json.loads((HERE / c / "capture.json").read_text()); integ = json.loads((HERE / c / "input-integrity.json").read_text())
    assert cap["exitCode"] == 0 and integ["before"] == integ["after"], c
    rp = HERE / f"replay-r6-{c}.txt"; text = rp.read_text()
    m = re.search(r"TOTAL (\d+) cases, (\d+) failures", text); assert int(m[2]) == 0, c
    fam = {l.split(":")[0]: l.split(":")[1].strip() for l in text.splitlines() if re.match(r"^[a-z-]+: pass", l)}
    replays[c] = {"arch": cap["arch"], "seed": cap["seed"], "casesPerOrientationLoop": cap["parts"], "corpusSha256": cap["corpusSha256"],
                  "probeSourceSha256": cap["probeSourceSha256"], "probeExeSha256": cap["probeExeSha256"],
                  "terrariaExeSha256": cap["copiedResourcesSha256"]["Terraria.exe"], "launcherSha256": cap["launcherSha256"],
                  "installedAndSavesUnchanged": True, "replaySha256": sha(rp), "cases": int(m[1]), "failures": 0,
                  "inScopePasses": sum(int(x) for x in re.findall(r"pass (\d+)", text)), "perFamily": fam}
negs = [json.loads(l) for l in (HERE / "negatives.ndjson").read_text().splitlines()]
run2 = negs[24:]
status = {}
for n in run2: status.setdefault(n["status"], []).append(n["name"])
survived = {
 "armor-light-sample-double-y": "EQUIVALENT (proved): trunc(trunc(a)/16) == trunc(a/16) for every real a; both truncate toward zero and a/16 is exact in binary. Corpus includes negative coordinates.",
 "immune-alpha-shadow": "EQUIVALENT within scope: every GetImmuneAlpha result (eyes, eye whites, head, body skin, legs, hair) is overwritten with Transparent when shadow > 0 (BoringSetup IL_29c1), the only case the mutation changes.",
 "hatHair-table-entry": "UNREACHABLE within scope: the mutated entry is head 13 (stacked hat), which drawHead returns as OutOfScope.",
 "hair-dye-packed-head0": "UNREACHABLE via items: needs player.head == 0, but no item has headSlot 0 (bare players have head -1). Not proven for direct head writes.",
 "legs-offset-dropped": "UNREACHABLE within scope: legsOffset is non-zero only for legs 226, a glow-mask id returned as OutOfScope.",
}
src = {f: sha(REPO / f) for f in formal}
ev = {p: sha(HERE / p) for p in ["ArmorProbe.cs", "capture_armor.py", "safeio.py", "ReplayArmor.lean", "build.py", "negatives.py",
                                 "gen_tables.py", "DumpBits.cs", "dump.py", "negatives.ndjson", "NOTES.md"]}
(HERE / "source-sha256.json").write_text(json.dumps({"formal": src, "pinnedDependencies": pins, "evidence": ev}, indent=2) + "\n")
rel = {"package": "OriginalPlayerArmorDraw", "status": "RELEASED (independent leaf, not integrated)",
       "nativeExecutable": "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0",
       "runtime": "shipped macOS Mono 6.13.0 (main/bac5187f), arm64 and x86_64 (Rosetta)",
       "formalSources": src, "pinnedDependencies": pins,
       "build": {"dir": str(build), "receiptSha256": sha(build / "receipt.json"), "executableSha256": receipt["executable"]["sha256"],
                 "responseFileSha256": receipt["responseFile"]["sha256"]},
       "nativeReplays": replays,
       "totals": {"cases": sum(r["cases"] for r in replays.values()), "inScopePasses": sum(r["inScopePasses"] for r in replays.values()), "failures": 0},
       "negativeControls": {"run2 (final corpora q_pszkae + 68omi2qg)": {k: sorted(v) for k, v in status.items()},
                            "survivorAnalysis": survived, "run1": "kept in negatives.ndjson[0:24] (17 detected / 7 survived; 2 of those were corpus gaps fixed by run2)"},
       "boundaries": ["OutOfScope branches listed in INTERFACE.md are explicit results, never values",
                      "native probe errors (NullReferenceException in real draw code from stand-in TextureAssets arrays left null) are excluded and counted as nativeError",
                      "texture pixels are not modelled: Tex is the TextureAssets identity; only Players[skin,15] size is used (eyelid frame)"],
       "pending": ["rest of PlayerFrame (frame animation is an input)", "other PlayerDrawLayers", "DrawDataCache rendering/shaders", "Main.rand effect spawns", "Main session wiring"]}
(HERE / "RELEASE.json").write_text(json.dumps(rel, indent=2) + "\n")
print(json.dumps(rel["totals"]), json.dumps(rel["negativeControls"]["run2 (final corpora q_pszkae + 68omi2qg)"]))
