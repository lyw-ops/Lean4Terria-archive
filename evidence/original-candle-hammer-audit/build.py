"""Private build of the candle placement evidence binaries. Nothing under `Lean4Terria/` or `.lake/build` is written.

For one build directory `build/<name>/`:
  1. `OriginalCandlePlacement.lean` (the production source, or that source with the given text edits for a
     negative control) is elaborated with the root's module setup, compiled and assembled;
  2. `Sweep.lean` is elaborated against that olean and linked → `candle-sweep`;
  3. a PRIVATE copy of `Lean4Terria/OriginalSession.lean` receives `SESSION_EDITS` (only the proposed caller
     branch of INTERFACE.md and its import), is elaborated against the private module olean, compiled, and
     linked with `Replay.lean` → `candle-replay`. The held candle light's random draws come from the production
     session's own `OriginalHeldItemLight` call.
Linking reuses the root application's response file with `Main` (and `OriginalSession`) swapped for the private
objects, as `.lake/client-caller-integration/build-replay.sh` does.

usage: build.py NAME            (production module)
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
MODULE = "OriginalCandlePlacement"
SESSION = "OriginalSession"

# The proposed integration, as text edits on the production session source (see INTERFACE.md).
# Root edit after delivery: the caller branch of INTERFACE.md is now in the production session, so the
# private copy is the production source unchanged (the original text edits are in superseded/).
SESSION_EDITS = []

_env = None


def lake_env():
    global _env
    if _env is None:
        out = subprocess.run(["lake", "env"], cwd=REPO, capture_output=True, text=True, check=True).stdout
        _env = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
        _env["LEAN_CC"] = "/usr/bin/clang"
    return _env


def call(args, log):
    log.write("$ " + " ".join(map(str, args)) + "\n"); log.flush()
    return subprocess.run(list(map(str, args)), cwd=REPO, env=lake_env(), stdout=log, stderr=subprocess.STDOUT).returncode


def apply(text, edits, what):
    for old, new in edits:
        assert text.count(old) == 1, (what, text.count(old), old[:120])
        text = text.replace(old, new)
    return text


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(name, module_edits=(), session=True, session_edits=SESSION_EDITS):
    """Returns (directory, ok, why). ok is False when any step did not compile or link."""
    d = HERE / "build" / name
    d.mkdir(parents=True, exist_ok=True)
    env = lake_env()
    lean, leanc = env["LEAN"], str(Path(env["LEAN"]).with_name("leanc"))
    cc = ["-O3", "-mmacosx-version-min=15.0"]
    sources = {}
    with (d / "build.log").open("w") as log:
        # 1. the module
        production = REPO / f"Lean4Terria/{MODULE}.lean"
        text = apply(production.read_text(), module_edits, name)
        source = d / f"{MODULE}.lean"
        source.write_text(text)
        setup = json.loads((REPO / f".lake/build/ir/Lean4Terria/{MODULE}.setup.json").read_text())
        # The audit can substitute Health as well as the candle module. Supply
        # the whole caller's import map for the unchanged Sweep/Replay drivers.
        setup["importArts"].update(json.loads((REPO / ".lake/build/ir/Lean4Terria/OriginalSession.setup.json").read_text())["importArts"])
        (d / f"{MODULE}.setup.json").write_text(json.dumps(setup))
        olean, c, o = d / f"{MODULE}.olean", d / f"{MODULE}.c", d / f"{MODULE}.o"
        if call([lean, "--setup", d / f"{MODULE}.setup.json", "-c", c, "-o", olean, source], log):
            return d, False, "module elaboration failed"
        if call([leanc, *cc, "-c", c, "-o", o], log):
            return d, False, "module C compilation failed"
        sources[f"Lean4Terria/{MODULE}.lean"] = sha(production)
        module_art = {f"Lean4Terria.{MODULE}": [[str(olean)]]}
        rsp = (REPO / ".lake/build/bin/lean4terria.rsp").read_text()
        main_object = str(REPO / ".lake/build/ir/Main.c.o.export")
        assert rsp.count(main_object) == 1

        def driver(file, binary, arts, swaps):
            stem = Path(file).stem
            driver_setup = d / f"{stem}.setup.json"
            driver_setup.write_text(json.dumps(dict(name=stem, isModule=False, plugins=[], dynlibs=[], options={}, importArts=arts)))
            if call([lean, "--setup", driver_setup, "-c", d / f"{stem}.c", "-o", d / f"{stem}.olean", HERE / file], log):
                return f"{stem} elaboration failed"
            if call([leanc, *cc, "-c", d / f"{stem}.c", "-o", d / f"{stem}.o"], log):
                return f"{stem} C compilation failed"
            # Root edit: the module is now part of the application, so its production object in the
            # response file is swapped for the private one instead of linking both.
            production_object = str(REPO / f".lake/build/ir/Lean4Terria/{MODULE}.c.o.export")
            if production_object in rsp:
                text = rsp.replace(main_object, str(d / (stem + '.o'))).replace(production_object, str(o))
            else:
                text = rsp.replace(main_object, f"{d / (stem + '.o')}\"\n\"{o}")
            for old, new in swaps.items():
                assert text.count(old) == 1, old
                text = text.replace(old, str(new))
            (d / f"{stem}.rsp").write_text(text)
            if call([leanc, "-o", d / binary, "@" + str(d / f"{stem}.rsp"), "-mmacosx-version-min=15.0"], log):
                return f"{stem} link failed"
            return ""

        # 2. the sweep driver
        arts = dict(setup["importArts"]); arts.update(module_art)
        why = driver("Sweep.lean", "candle-sweep", arts, {})
        if why:
            return d, False, why
        if session:
            # 3. the private session with the caller branch, then the replay driver
            production_session = REPO / f"Lean4Terria/{SESSION}.lean"
            session_text = apply(production_session.read_text(), session_edits, "session")
            session_source = d / f"{SESSION}.lean"
            session_source.write_text(session_text)
            session_setup = json.loads((REPO / f".lake/build/ir/Lean4Terria/{SESSION}.setup.json").read_text())
            session_setup["importArts"].update(module_art)
            (d / f"{SESSION}.setup.json").write_text(json.dumps(session_setup))
            s_olean, s_c, s_o = d / f"{SESSION}.olean", d / f"{SESSION}.c", d / f"{SESSION}.o"
            if call([lean, "--setup", d / f"{SESSION}.setup.json", "-c", s_c, "-o", s_olean, session_source], log):
                return d, False, "session elaboration failed"
            if call([leanc, *cc, "-c", s_c, "-o", s_o], log):
                return d, False, "session C compilation failed"
            sources[f"Lean4Terria/{SESSION}.lean"] = sha(production_session)
            arts = dict(session_setup["importArts"])
            arts[f"Lean4Terria.{SESSION}"] = [[str(s_olean)]]
            why = driver("Replay.lean", "candle-replay", arts,
                         {str(REPO / f".lake/build/ir/Lean4Terria/{SESSION}.c.o.export"): s_o})
            if why:
                return d, False, why
    sources.update({f: sha(HERE / f) for f in ("Sweep.lean", "Replay.lean", "build.py")})
    sources["private/" + MODULE + ".lean"] = sha(d / f"{MODULE}.lean")
    (d / "source-sha256.json").write_text(json.dumps(sources, indent=1) + "\n")
    return d, True, ""


# Experiment only (not part of the proposal): the session keeps the emptied cursor stack instead of clearing it.
CURSOR_EXPERIMENT = [
    ("  if state.heldIndex selected == 58 then { state with mouseItem := stack.filter (·.count > 0) }\n",
     "  if state.heldIndex selected == 58 then { state with mouseItem := stack }\n"),
]

if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "production"
    if name == "experiment-cursor-keeps-emptied-stack":
        d, ok, why = build(name, session_edits=SESSION_EDITS + CURSOR_EXPERIMENT)
    else:
        d, ok, why = build(name)
    print(d, "ok" if ok else "FAILED: " + why)
    sys.exit(0 if ok else 1)
