"""OriginalAccessoryMovement compiled, linked negative controls (adapted from ../original-potion-buffs/negatives.py): each mutant is a physical copy of ONE owned source with one textual
change, built with build.py --override into its own directory, linked with the unchanged replay driver,
and run on the native corpora. Classification: detected (replay reports failures), survived (0 failures),
build-failed. Nothing is deleted; results append to negatives.ndjson.

    python3 -I negatives.py RUN_NAME BASE_BUILD CORPUS [CORPUS ...]   (pinned units reused from BASE_BUILD)
"""
import hashlib, json, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import build, REPO

M = "Lean4Terria.OriginalAccessoryMovement"
MUTANTS = [  # (name, family, module, old, new, occurrence)
 ("jumpBoost-speed-6.5", "jumpheight", M, "Float32.ofBits 0x40D051EC", "Float32.ofBits 0x40D00000", "unique"),
 ("jumpBoost-height-19", "jumpheight", M, "max p.jumpHeight 20", "max p.jumpHeight 19", "unique"),
 ("jumpSpeedBoost-dropped", "jumpheight", M, "return { p with jumpSpeed := p.jumpSpeed + p.jumpSpeedBoost }", "return p", "unique"),
 ("blizzard-height-1.4", "doublejump", M, "| 2 => ({ p.performing with blizzard := true }, height 1.5)", "| 2 => ({ p.performing with blizzard := true }, height 1.4)", "unique"),
 ("cloud-height-0.7", "doublejump", M, "| _ => ({ p.performing with cloud := true }, height 0.75)", "| _ => ({ p.performing with cloud := true }, height 0.7)", "unique"),
 ("sandstorm-height-x2", "doublejump", M, "| 1 => ({ p.performing with sandstorm := true }, p.jumpHeight * 3)", "| 1 => ({ p.performing with sandstorm := true }, p.jumpHeight * 2)", "unique"),
 ("fart-height-x3", "doublejump", M, "| 3 => ({ p.performing with fart := true }, p.jumpHeight * 2)", "| 3 => ({ p.performing with fart := true }, p.jumpHeight * 3)", "unique"),
 ("sail-height-1.2", "doublejump", M, "| 4 => ({ p.performing with sail := true }, height 1.25)", "| 4 => ({ p.performing with sail := true }, height 1.2)", "unique"),
 ("extra-jump-priority", "doublejump", M, "if c.sandstorm then 1 else if c.blizzard then 2", "if c.blizzard then 2 else if c.sandstorm then 1", "unique"),
 ("refresh-autojump-dropped", "doublejump", M, "if vy == 0 || p.sliding || (p.autoJump && p.justJumped) then p := refreshDoubleJumps p", "if vy == 0 || p.sliding then p := refreshDoubleJumps p", "unique"),
 ("air-clear-dropped", "doublejump", M, "    p := { p with canJumpAgain := kept }", "    p := { p with canJumpAgain := c }", "unique"),
 ("cancel-visuals-dropped", "doublejump", M, "if p.body.jump == 0 then p := cancelJumpVisuals p", "if false then p := cancelJumpVisuals p", "unique"),
 ("wall-jump-direction", "jump", M, "Float32.ofInt (3 * -p.slideDir)", "Float32.ofInt (3 * p.slideDir)", "unique"),
 ("hold-jump-speed", "jump", M, "y := -p.jumpSpeed * gravDir },", "y := -p.jumpSpeed * gravDir * 0.9 },", "unique"),
 ("run-boost-sandstorm", "boost", M, "maxRunSpeed := p.maxRunSpeed * 2 }", "maxRunSpeed := p.maxRunSpeed * 1.5 }", "unique"),
 ("run-boost-blizzard", "boost", M, "p := { p with runAcceleration := p.runAcceleration * 3, maxRunSpeed := p.maxRunSpeed * 1.5 }", "p := { p with runAcceleration := p.runAcceleration * 2, maxRunSpeed := p.maxRunSpeed * 1.5 }", "unique"),
 ("sandstorm-flag-dropped", "boost", M, "then { p with sandStorm := true }", "then p", "unique"),
 ("sandstorm-turn-lock", "boost", M, "(canTurn := !p.sandStorm)", "(canTurn := true)", "unique"),
 ("dash-speed-16", "dash", M, "Float32.ofBits 0x41873333", "Float32.ofBits 0x41800000", "unique"),
 ("eoc-dash-speed-14", "dash", M, "Float32.ofBits 0x41680000", "Float32.ofBits 0x41600000", "unique"),
 ("dash-decay-0.99", "dash", M, "Float32.ofBits 0x3F7DF3B6", "Float32.ofBits 0x3F7D70A4", "unique"),
 ("dash-delay-21", "dash", M, "Float32.ofBits 0x3F75C28F, 20)", "Float32.ofBits 0x3F75C28F, 21)", "unique"),
 ("double-tap-window-14", "dash", M, "else p := { p with dashTime := 15 }", "else p := { p with dashTime := 14 }", "unique"),
 ("dash-wall-halving-dropped", "dash", M, "p := setVx p (p.body.velocity.x / 2)", "p := setVx p (p.body.velocity.x)", "unique"),
 ("eoc-timer-14", "dash", M, "if p.dash == 2 then p := { p with eocDash := 15 }", "if p.dash == 2 then p := { p with eocDash := 14 }", "unique"),
 ("wallslide-epsilon", "wall", M, "Float32.ofBits 0x3727C5AC", "Float32.ofBits 0x3727C5AD", "unique"),
 ("claws-slide-speed", "wall", M, "Float32.ofBits 0x3F000000 * gd", "Float32.ofBits 0x3ECCCCCD * gd", "unique"),
 ("wall-upper-tile-dropped", "wall", M, "&& w.solid x.toInt32.toInt (y.toInt32.toInt - 1)", "", "unique"),
 ("ninja-gear-additive", "equip", M, "| 984 => some ({ e with spikedBoots := 2 }", "| 984 => some ({ e with spikedBoots := e.spikedBoots + 2 }", "unique"),
 ("tiger-gear-plus1", "equip", M, "| 976 => some ({ e with spikedBoots := e.spikedBoots + 2 }, x)", "| 976 => some ({ e with spikedBoots := e.spikedBoots + 1 }, x)", "unique"),
 ("flurry-boots-dropped", "equip", M, "| 1579 | 3200 => some", "| 3200 => some", "unique"),
 ("horseshoe-balloon-no-fall", "equip", M, "let horseshoe (e : Effects) : Effects := { e with jumpBoost := true, noFallDmg := true,", "let horseshoe (e : Effects) : Effects := { e with jumpBoost := true, noFallDmg := false,", "unique"),
 ("release-flags-swapped", "frame", M, "releaseRight := !input.right, releaseLeft := !input.left", "releaseRight := !input.left, releaseLeft := !input.right", "unique"),
 ("move-speed-not-on-max", "frame", M, "maxRunSpeed := p.maxRunSpeed * p.moveSpeed }", "maxRunSpeed := p.maxRunSpeed }", "unique"),
 ("gfx-offset-clamp-30", "finish", M, "let g := if g > 32 then 32 else if g < -32 then -32 else g", "let g := if g > 30 then 30 else if g < -30 then -30 else g", "unique"),
 ("ceiling-stop-0.02", "finish", M, "velocity := { body.velocity with y := 0.01 * gravityDir }", "velocity := { body.velocity with y := 0.02 * gravityDir }", "unique"),
 ("fall-ignores-horseshoe", "fall", M, "noFallDmg := p.noFallDmg, gravityFactor := gf }", "noFallDmg := false, gravityFactor := gf }", "unique"),
 ("velocity-clamp-16", "finish", M, "  body := { body with gfxOffY := g }", "  body := { body with gfxOffY := g, velocity := ⟨max (-16) (min 16 body.velocity.x), body.velocity.y⟩ }", "unique"),
 ("conveyor-round-trip-dropped", "finish", M, "    body := { body with position := { body.position with y := (body.position.y + 5) - 5 } }", "    body := body", "unique"),
 ("conveyor-gfx-threshold-3", "finish", M, "if !(body.gfxOffY.abs > 2) then", "if !(body.gfxOffY.abs > 3) then", "unique"),
 ("resize-round-trip-dropped", "frame", M, "position := { p.body.position with y := feet - 42 }", "position := p.body.position", "unique"),
 ("refresh-assigns", "doublejump", M, "{ p with canJumpAgain := { cloud := c.cloud || h.cloud, sandstorm := c.sandstorm || h.sandstorm,", "{ p with canJumpAgain := { cloud := h.cloud, sandstorm := h.sandstorm,", "unique"),
]

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    run_name, base, corpora = sys.argv[1], HERE / sys.argv[2], [Path(c).resolve() for c in sys.argv[3:]]
    root = HERE / run_name
    root.mkdir(exist_ok=False)
    log = (HERE / "negatives.ndjson").open("a")
    only = set(filter(None, (Path(HERE / "negatives-only.txt").read_text().split() if (HERE / "negatives-only.txt").exists() else [])))
    for name, family, module, old, new, occ in MUTANTS:
        if only and name not in only:
            continue
        formal = REPO / (module.replace(".", "/") + ".lean")
        text = formal.read_text()
        n = text.count(old)
        if n == 0 or (occ == "unique" and n != 1):
            rec = {"name": name, "status": "mutation-not-applicable", "occurrences": n}
            log.write(json.dumps(rec) + "\n"); log.flush(); print(rec); continue
        mdir = root / name
        mdir.mkdir()
        mutated = mdir / formal.name
        mutated.write_text(text.replace(old, new, 1))
        rec = {"name": name, "family": family, "base": str(base), "module": module, "formalSha256": sha(formal),
               "mutantSourceSha256": sha(mutated), "old": old, "new": new, "time": time.time()}
        try:
            exe = build(mdir / "build", "ReplayTraj.lean", {module: str(mutated)}, base)
            rec["executableSha256"] = sha(exe)
        except Exception as e:
            rec["status"] = "build-failed"; rec["error"] = str(e)
            log.write(json.dumps(rec) + "\n"); log.flush(); print(name, "build-failed"); continue
        results = []
        for c in corpora:
            out = mdir / ("replay-" + c.parent.name + ".txt")
            p = subprocess.run([str(exe), str(c), "3"], capture_output=True, text=True, timeout=1800)
            out.write_text(p.stdout + p.stderr)
            total = [l for l in p.stdout.splitlines() if l.startswith("TOTAL")]
            results.append({"corpus": str(c), "exit": p.returncode, "total": total[0] if total else None,
                            "outputSha256": sha(out)})
        rec["runs"] = results
        rec["status"] = "detected" if any(r["exit"] != 0 for r in results) else "survived"
        log.write(json.dumps(rec) + "\n"); log.flush()
        print(name, rec["status"], [r["total"] for r in results])


if __name__ == "__main__":
    main()
