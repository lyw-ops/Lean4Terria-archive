"""Native LightMap capture: unmodified physical copies of the installed Terraria.exe and FNA.dll,
probe compiled and run inside the write jail (sandbox-exec), installed binaries and real saves
hashed before/after.   python3 -I capture.py SEED [PARTS]"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import RESOURCES, csc, exclusive, jailed, physical_copy, private_run, sha

seed = sys.argv[1] if len(sys.argv) > 1 else "20261119"
parts = sys.argv[2] if len(sys.argv) > 2 else "rng,maps,engine"
with private_run("capture") as run:
    exe = physical_copy(RESOURCES / "Terraria.exe", run / "Terraria.exe")
    fna = physical_copy(RESOURCES / "FNA.dll", run / "FNA.dll")
    csc(run, "LightProbe", [fna])
    out = run / "corpus.bin"
    with (run / "probe.log").open("wb") as log:
        jailed(run, run / "LightProbe.dll", out, seed, parts, stdout=log)
    exclusive(run / "capture.json", json.dumps({
        "seed": seed, "parts": parts,
        "terrariaExeSha256": sha(exe), "fnaSha256": sha(fna),
        "installedTerrariaExeSha256": sha(RESOURCES / "Terraria.exe"),
        "probeSourceSha256": sha(run / "LightProbe.cs"), "probeDllSha256": sha(run / "LightProbe.dll"),
        "corpusSha256": sha(out), "corpusBytes": out.stat().st_size}, indent=2) + "\n")
    print(run, (run / "probe.log").read_text())
