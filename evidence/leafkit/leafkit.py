"""leafkit CLI. Run as `.lake/leafkit/leafkit <command> ...` (wrapper uses python3 -I). See .lake/root-brain/LEAFKIT.md."""
import argparse, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import common


def main():
    ap = argparse.ArgumentParser(prog="leafkit")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup", help="clone csc/Cecil toolchain into leafkit/toolchain (once)")
    p = sub.add_parser("clone", help="private physical copy of the vanilla host tree"); p.add_argument("app")
    p = sub.add_parser("il", help="IL of Type::Method from a vanilla clone"); p.add_argument("type"); p.add_argument("method"); p.add_argument("--out", default=".")
    p = sub.add_parser("capture", help="run the probe in the private Mono host"); p.add_argument("leaf"); p.add_argument("name")
    p.add_argument("--arch", choices=["arm64", "x86_64", "both"], default="both"); p.add_argument("--keep-host", action="store_true")
    p = sub.add_parser("build", help="private Lean build of the replay driver"); p.add_argument("leaf"); p.add_argument("name")
    p = sub.add_parser("replay", help="run builds/<name>/replay on every spec replay entry"); p.add_argument("leaf"); p.add_argument("name")
    p = sub.add_parser("negatives", help="build+run declared mutants, prune intermediates"); p.add_argument("leaf"); p.add_argument("run")
    p.add_argument("--only", nargs="*", default=()); p.add_argument("-j", type=int, default=2)
    p.add_argument("--keep-exe", choices=["survived", "all"], default=None, help="mutant executables to keep (default: all if shared-linked, else survivors)")
    p = sub.add_parser("release", help="write RELEASE.json + source-sha256.json"); p.add_argument("leaf"); p.add_argument("--build", required=True); p.add_argument("--negatives", required=True)
    p = sub.add_parser("verify", help="automatic review"); p.add_argument("leaf"); p.add_argument("--all-negatives", action="store_true")
    p.add_argument("--sample", type=int, default=3); p.add_argument("--no-rebuild", action="store_true"); p.add_argument("--out")
    p.add_argument("--read-only", action="store_true", help="write nothing (report to stdout; rebuilds in a temp dir)")
    p.add_argument("--scratch", help="dir for mutant rebuilds (default: report dir, or a temp dir with --read-only)")
    p = sub.add_parser("adapt", help="infer a legacy adapter, save it to leafkit/legacy/<leaf>.json (or --print)")
    p.add_argument("leaf"); p.add_argument("--print", action="store_true"); p.add_argument("--force", action="store_true")
    p = sub.add_parser("scan", help="static scan of Lean files"); p.add_argument("files", nargs="+")
    p = sub.add_parser("linkcheck", help="shared vs static replay output must be byte-identical (before pruning)")
    p.add_argument("leaf"); p.add_argument("name")
    p = sub.add_parser("gc", help="after verify ACCEPT*: pack mutant executables + build intermediates, read back, delete")
    p.add_argument("leaf"); p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("restore", help="extract gc-archived files (hash-checked) to a dir, or --in-place")
    p.add_argument("leaf"); p.add_argument("--only", nargs="*", default=()); p.add_argument("--to"); p.add_argument("--in-place", action="store_true")
    p = sub.add_parser("rebuild-control", help="rebuild one negative control into scratch from its patch/source and re-run it")
    p.add_argument("leaf"); p.add_argument("name"); p.add_argument("--no-run", action="store_true"); p.add_argument("--out")
    p.add_argument("--exact", action="store_true", help="link as recorded (static = 100 MB) and compare the executable hash")
    p = sub.add_parser("setup-audit", help="frozen-build *.setup.json files of a leaf must import only their frozen dir (exit 1 if not)")
    p.add_argument("leaf", nargs="+")
    p = sub.add_parser("disk", help="print the disk status leafkit acts on")
    p = sub.add_parser("new", help="family skeleton leaf: npc-aistyle:<n> | projectile-ai:<n> | worldgen-pass:<name> | system:<name>")
    p.add_argument("leaf"); p.add_argument("--family", required=True); p.add_argument("--module"); p.add_argument("--tier", choices=["float", "int"])
    p.add_argument("--dir", help="default .lake/original-<leaf>"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("tier", help="what the leaf's declared tier still needs (from leaf.json + negatives.json)"); p.add_argument("leaf")
    p = sub.add_parser("export-defaults", help="original SetDefaults of every id -> Lean table + check + receipt")
    p.add_argument("kind", choices=["Item", "NPC", "Projectile"]); p.add_argument("--out"); p.add_argument("--module")
    p.add_argument("--fields", nargs="*"); p.add_argument("--arch", choices=["arm64", "x86_64", "both"], default="arm64")
    p.add_argument("--ids", nargs=2, type=int, metavar=("FROM", "TO")); p.add_argument("--literal", action="store_true")
    p.add_argument("--sample", type=int, default=1, help="check every Nth id (default every id)")
    a = ap.parse_args()
    for w in common.lake_warnings():
        print("leafkit:", w, file=sys.stderr)

    if a.cmd == "setup":
        from kit.host import setup; print(json.dumps({"files": len(setup()["files"])}))
    elif a.cmd == "clone":
        from kit.host import clone_vanilla; m = clone_vanilla(Path(a.app).resolve()); common.dump(Path(a.app) / "clone.json", m); print(len(m), "files cloned")
    elif a.cmd == "il":
        from kit.host import il; print(il(a.type, a.method, a.out))
    elif a.cmd == "capture":
        from kit.host import capture
        leaf, spec = common.load_leaf(a.leaf)
        for arch in (["arm64", "x86_64"] if a.arch == "both" else [a.arch]):
            run, meta = capture(leaf, spec, a.name, arch, a.keep_host)
            print(common.rel(run), meta.get("records"), meta.get("corpusSha256"), f"{meta['seconds']}s")
    elif a.cmd == "build":
        common.disk_gate("build")
        from kit.build import leaf_build
        leaf, spec = common.load_leaf(a.leaf); out, r = leaf_build(leaf, spec, a.name)
        print(common.rel(out / "replay"), r["executableSha256"], len(r["units"]), "units", r.get("link"), r.get("executableBytes"), "bytes")
    elif a.cmd == "replay":
        leaf, spec = common.load_leaf(a.leaf); bad = 0
        for e in spec["replay"]:
            r = common.run_replay(leaf / "builds" / a.name / "replay", common.replay_args(leaf, spec, e))
            print(e["name"], "rc", r["rc"], "|", r["summary"] if r["rc"] == 0 else r["first"]); bad += r["rc"] != 0
        sys.exit(1 if bad else 0)
    elif a.cmd == "negatives":
        common.disk_gate("negatives")
        from kit.negatives import run
        leaf, spec = common.load_leaf(a.leaf); run(leaf, spec, a.run, a.only, a.j, a.keep_exe)
    elif a.cmd == "release":
        from kit.release import make
        leaf, spec = common.load_leaf(a.leaf); r = make(leaf, spec, a.build, a.negatives)
        print("RELEASE.json written:", r["negatives"], [x["expect"] for x in r["replay"]])
    elif a.cmd == "verify":
        from kit.verify import verify
        r = verify(Path(a.leaf), a.all_negatives, a.sample, not a.no_rebuild, a.out, a.read_only, a.scratch)
        print(r["markdown"])
        sys.exit(0 if r["verdict"] != "REJECT" else 2)
    elif a.cmd == "adapt":
        from kit.adapt import adapt
        adapt(Path(common.remap(a.leaf)).resolve(), a.print, a.force)
    elif a.cmd == "linkcheck":
        from kit.build import linkcheck
        leaf, spec = common.load_leaf(a.leaf)
        r = linkcheck(leaf / "builds" / a.name, [common.replay_args(leaf, spec, e) for e in spec["replay"]])
        print(json.dumps({k: r[k] for k in ("identical", "sharedBytes", "staticBytes")}), len(r["runs"]), "runs")
        sys.exit(0 if r["identical"] else 1)
    elif a.cmd == "gc":
        from kit.gc import gc
        print(json.dumps(gc(Path(common.remap(a.leaf)).resolve(), a.dry_run), indent=1, ensure_ascii=False))
    elif a.cmd == "restore":
        from kit.gc import restore
        got = restore(Path(common.remap(a.leaf)), a.only, a.to, a.in_place)
        print(len(got), "file(s) restored, hashes checked;", common.rel(next(iter(got.values())).parent) if got else "")
    elif a.cmd == "rebuild-control":
        common.disk_gate("rebuild-control")
        from kit.gc import rebuild_control
        r = rebuild_control(Path(common.remap(a.leaf)), a.name, not a.no_run, a.out, a.exact)
        print(json.dumps(r, ensure_ascii=False)); sys.exit(0 if r.get("agrees", True) else 1)
    elif a.cmd == "export-defaults":
        from kit.export import export_defaults
        r = export_defaults(a.kind, a.out, a.module, a.fields, a.arch, a.ids, a.literal, a.sample)
        print(json.dumps({k: r[k] for k in ("module", "rows", "ok", "check", "requestedButAbsent", "unsupportedType")}, ensure_ascii=False))
        print("receipt:", r["captures"][0]["dir"].rsplit("/captures/", 1)[0] + "/receipt.json")
    elif a.cmd == "new":
        from kit.new import new_leaf
        r = new_leaf(a.leaf, a.family, a.module, a.tier, a.dir)
        print(json.dumps(r, indent=None if a.json else 1, ensure_ascii=False))
    elif a.cmd == "tier":
        from kit.tier import plan
        leaf, spec = common.load_leaf(a.leaf); r = plan(leaf, spec)
        print(json.dumps(r, indent=1, ensure_ascii=False)); sys.exit(0 if r["ok"] else 1)
    elif a.cmd == "setup-audit":
        bad = 0
        for lf in a.leaf:
            n, b, ex = common.leaf_setup_problems(Path(common.remap(lf)).resolve())
            print(json.dumps({"leaf": lf, "setups": n, "bad": b, "examples": ex}, ensure_ascii=False)); bad += b > 0
        sys.exit(1 if bad else 0)
    elif a.cmd == "disk":
        print(*common.disk_status())
    elif a.cmd == "scan":
        from kit.scan import scan_files; hard, notes, _ = scan_files(a.files); print(json.dumps({"hard": hard, "notes": notes}, indent=1))


if __name__ == "__main__":
    main()
