"""Compile and link the replay against a private build of Lean4Terria/OriginalHeldItemLight.lean.

The module source (the production file, or a mutated private copy) is elaborated with the root's own module
setup, compiled to an object, and linked with a Replay.lean elaborated against that private olean. Nothing
under Lean4Terria/ or .lake/build is written.  usage: build.py [out-dir] [module-source]
"""
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
MODULE = "OriginalPickupSound"
ENV = None


def lake_env():
    global ENV
    if ENV is None:
        out = subprocess.run(["lake", "env"], cwd=REPO, capture_output=True, text=True, check=True).stdout
        ENV = dict(os.environ)
        ENV.update(line.split("=", 1) for line in out.splitlines() if "=" in line)
        ENV["LEAN_CC"] = "/usr/bin/clang"
    return ENV


def call(args, log):
    log.write("$ " + " ".join(map(str, args)) + "\n")
    log.flush()
    return subprocess.run(list(map(str, args)), cwd=REPO, env=lake_env(), stdout=log, stderr=subprocess.STDOUT).returncode


def setup(module):
    if module == MODULE:
        config=setup("OriginalTileHitEffects")
        config["name"]="Lean4Terria."+MODULE
        config["importArts"]["Lean4Terria.OriginalTileHitEffects"]=[[str(REPO/".lake/build/lib/lean/Lean4Terria/OriginalTileHitEffects.olean")]]
        return config
    return json.loads((REPO / f".lake/build/ir/Lean4Terria/{module}.setup.json").read_text())


def build(out, source=None, replay="Replay"):
    """Returns (ok, stage). A failure before the link is a compile failure, never a detection."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    source = Path(source) if source else REPO / f"Lean4Terria/{MODULE}.lean"
    env = lake_env()
    lean, leanc = env["LEAN"], str(Path(env["LEAN"]).with_name("leanc"))
    olean, c, o = out / f"{MODULE}.olean", out / f"{MODULE}.c", out / f"{MODULE}.o"
    with (out / "build.log").open("w") as log:
        module_setup = out / f"{MODULE}.setup.json"
        module_setup.write_text(json.dumps(setup(MODULE)))
        if call([lean, "--setup", module_setup, "-c", c, "-o", olean, source], log):
            return False, "module elaboration failed"
        if call([leanc, "-O3", "-c", c, "-o", o, "-mmacosx-version-min=15.0"], log):
            return False, "module C compilation failed"
        arts = dict(setup(MODULE)["importArts"])
        other = setup("OriginalDarkCasterEffects")
        arts.update(other["importArts"])
        arts["Lean4Terria.OriginalDarkCasterEffects"] = [[str(REPO / ".lake/build/lib/lean/Lean4Terria/OriginalDarkCasterEffects.olean")]]
        arts[f"Lean4Terria.{MODULE}"] = [[str(olean)]]
        replay_setup = out / f"{replay}.setup.json"
        replay_setup.write_text(json.dumps(dict(name="HeldItemLight" + replay, isModule=False, plugins=[], dynlibs=[],
                                                options={}, importArts=arts)))
        if call([lean, "--setup", replay_setup, "-c", out / f"{replay}.c", "-o", out / f"{replay}.olean", HERE / f"{replay}.lean"], log):
            return False, "replay elaboration failed"
        if call([leanc, "-O3", "-c", out / f"{replay}.c", "-o", out / f"{replay}.o", "-mmacosx-version-min=15.0"], log):
            return False, "replay C compilation failed"
        rsp = (HERE / "link-base.rsp").read_text() if (HERE / "link-base.rsp").exists() else (REPO / ".lake/build/bin/lean4terria.rsp").read_text()
        main = str(REPO / ".lake/build/ir/Main.c.o.export")
        assert rsp.count(main) == 1
        production_object = str(REPO / f".lake/build/ir/Lean4Terria/{MODULE}.c.o.export")
        assert rsp.count(production_object) <= 1
        rsp = rsp.replace(main,str(out/(replay+".o")))
        if production_object in rsp:rsp=rsp.replace(production_object,str(o))
        else:rsp+="\n"+str(o)+"\n"
        (out / "link.rsp").write_text(rsp)
        binary = out / replay.lower()
        if call([leanc, "-o", binary, "@" + str(out / "link.rsp"), "-mmacosx-version-min=15.0"], log):
            return False, "link failed"
    hashes = subprocess.run(["shasum", "-a", "256", str(source), str(HERE / f"{replay}.lean"), str(olean), str(binary)],
                            capture_output=True, text=True, check=True).stdout
    (out / "source-sha256.txt").write_text(hashes)
    return True, str(binary)


if __name__ == "__main__":
    ok, what = build(sys.argv[1] if len(sys.argv) > 1 else HERE / "build", sys.argv[2] if len(sys.argv) > 2 else None, replay="Replay")
    print("built" if ok else "FAILED", what)
    sys.exit(0 if ok else 1)
