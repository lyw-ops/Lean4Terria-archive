"""Private Lean build without Lake: freeze the import closure (hash-checked copies), compile every unit with the pinned
toolchain into <out>/{src,lib,ir}, link the driver, write receipt.json. Units are cached content-addressed in
leafkit/cache (APFS clones in and out).

Linking (`link`): "shared" (default since 2026-11-20) links against the toolchain's libInit_shared / libleanshared_1 /
libleanshared dylibs (rpath = <toolchain>/lib/lean): ~0.1 MB per executable instead of ~100 MB, because the static
link copies all of libLean in (Lean.Json pulls it). The receipt records each dylib's path and sha256; `linkcheck`
links the same objects statically and requires byte-identical replay output. "static" is the old `leanc` link."""
import hashlib, json, os, shlex, shutil, subprocess
from pathlib import Path
from .common import KIT, REPO, sha, rel, dump, lean_prefix, ensure_local

CACHE = KIT / "cache/units"


def imports(path):
    out = []
    for line in Path(path).read_text().splitlines():
        s = line.split("--")[0].strip()
        if s.startswith("import "):
            out += s.split()[1:]
    return out


RUNTIME = ("libInit_shared.dylib", "libleanshared_1.dylib", "libleanshared.dylib")


def link_cmd(prefix, exe, rsp, link):
    if link == "static":
        # leanc = clang + -L<prefix>/lib + static libLean/gmp/uv. -Wl,-S drops the debug stabs (object paths + mtimes),
        # so the same objects always link to the same bytes: a pruned executable can be rebuilt and checked by sha256.
        return [prefix / "bin/leanc", "-o", exe, "@" + str(rsp), "-mmacosx-version-min=15.0", "-Wl,-S"]
    if link != "shared":
        raise SystemExit(f"unknown link mode {link}")
    # what leanc does for the sysroot, minus its static runtime libraries
    return [prefix / "bin/clang", "--sysroot", prefix, "-fuse-ld=lld", "-L", prefix / "lib", "-L", prefix / "lib/libc",
            "-L", prefix / "lib/lean", "-o", exe, "@" + str(rsp), "-lInit_shared", "-lleanshared_1", "-lleanshared",
            f"-Wl,-rpath,{prefix / 'lib/lean'}", "-mmacosx-version-min=15.0", "-Wl,-S", "-Wl,-dead_strip"]


def runtime_record(prefix):
    return [{"path": str(prefix / "lib/lean" / n), "sha256": sha(prefix / "lib/lean" / n)} for n in RUNTIME]


def build(out, driver, sources=None, subs=None, project_prefixes=("Lean4Terria",), lib_only=False, link="shared"):
    """out: new build dir. driver: Lean file with `def main`. sources: {module: path} for modules outside
    REPO/Lean4Terria (e.g. a leaf-local formal module). subs: {module: path} substitutions (negative controls)."""
    out = Path(out).resolve(); driver = Path(driver).resolve()
    out.mkdir(parents=True, exist_ok=False)
    sources = {k: Path(v).resolve() for k, v in (sources or {}).items()}
    subs = {k: Path(v).resolve() for k, v in (subs or {}).items()}
    prefixes = tuple(project_prefixes) + tuple(m.split(".")[0] for m in sources) + ("LeafkitFixtures",)
    prefix = lean_prefix(); lean, leanc = prefix / "bin/lean", prefix / "bin/leanc"
    SRC, LIB, IR = out / "src", out / "lib", out / "ir"
    units, order, visiting = {}, [], set()

    def origin(m):
        if m.split(".")[0] == "LeafkitFixtures" and m not in sources and m not in subs:
            return KIT / "fixtures" / (m.replace(".", "/") + ".lean")     # shared fixtures, always available
        return subs.get(m) or sources.get(m) or REPO / (m.replace(".", "/") + ".lean")

    def freeze(m, path=None):
        if m in units or (path is None and m.split(".")[0] not in prefixes):
            return
        if m in visiting:
            raise SystemExit("import cycle at " + m)
        visiting.add(m)
        path = path or origin(m)
        ensure_local([path])
        digest = sha(path)
        copy = SRC / (m.replace(".", "/") + ".lean"); copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, copy)
        if sha(copy) != digest:
            raise SystemExit("source drift while copying " + m)
        for d in imports(copy):
            freeze(d)
        visiting.discard(m)
        units[m] = {"module": m, "original": rel(path), "sourceSha256": digest, "substituted": m in subs}
        order.append(m)

    dmod = driver.stem
    freeze(dmod, driver)
    tool = {"lean": str(lean), "leanSha256": sha(lean), "leanc": str(leanc), "leancSha256": sha(leanc)}
    env = {"PATH": f"{prefix / 'bin'}:/usr/bin:/bin", "HOME": os.environ.get("HOME", ""), "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
           "LEAN_PATH": str(LIB), "ZERO_AR_DATE": "1"}
    receipt = {"schema": "leafkit/1", "driver": rel(driver), "toolchain": tool, "units": [], "commands": []}
    log = (out / "build.log").open("w")

    def call(cmd):
        cmd = list(map(str, cmd)); receipt["commands"].append(cmd)
        log.write("$ " + shlex.join(cmd) + "\n"); log.flush()
        r = subprocess.run(cmd, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT)
        if r.returncode:
            log.close(); dump(out / "failed-receipt.json", receipt)
            raise BuildFailed(str(out / "build.log"))

    objects = []
    for m in order:
        u = units[m]; r = m.replace(".", "/")
        art = {"olean": LIB / (r + ".olean"), "ilean": LIB / (r + ".ilean"), "c": IR / (r + ".c"), "o": IR / (r + ".o")}
        for p in art.values():
            p.parent.mkdir(parents=True, exist_ok=True)
        deps = sorted(d for d in imports(SRC / (r + ".lean")) if d in units)
        key = hashlib.sha256(("leafkit1|" + m + "|" + u["sourceSha256"] + "|" + tool["leanSha256"] + "|" +
                              "|".join(d + units[d]["oleanSha256"] for d in deps)).encode()).hexdigest()
        cached = CACHE / key[:2] / key
        if (cached / "done").exists() and not ensure_local([cached / k for k in art]):
            for k, p in art.items():
                subprocess.run(["/bin/cp", "-c", str(cached / k), str(p)], check=True)
            u["cache"] = key
        else:
            call([lean, f"--root={SRC}", "-o", art["olean"], "-i", art["ilean"], "-c", art["c"], SRC / (r + ".lean")])
            call([leanc, "-O3", "-c", art["c"], "-o", art["o"], "-mmacosx-version-min=15.0"])
            tmp = cached.with_name(f"{key}.tmp{os.getpid()}-{id(out)}"); tmp.mkdir(parents=True)
            for k, p in art.items():
                subprocess.run(["/bin/cp", "-c", str(p), str(tmp / k)], check=True)
            (tmp / "done").write_text(m + "\n")
            if (cached / "done").exists():
                shutil.rmtree(cached)               # stale (was dataless); replace
            try:
                os.rename(tmp, cached)
            except OSError:                         # a parallel build stored the same key first
                shutil.rmtree(tmp, ignore_errors=True)
        for k, p in art.items():                     # paths relative to the build dir (receipt's directory)
            name = "object" if k == "o" else k
            u[name] = str(p.relative_to(out)); u[name + "Sha256"] = sha(p)
        receipt["units"].append(u); objects.append(art["o"])
    if not lib_only:
        exe = out / "replay"; rsp = out / "link.rsp"
        rsp.write_text("\n".join(shlex.quote(str(o)) for o in objects) + "\n")
        call(link_cmd(prefix, exe, rsp, link))
        receipt.update(linkRsp="link.rsp", linkRspSha256=sha(rsp), link=link, executable="replay", executableSha256=sha(exe),
                       executableBytes=exe.stat().st_size)
        if link == "shared":
            receipt["runtime"] = runtime_record(prefix)
    log.close()
    for m, u in units.items():                         # nothing moved underneath us
        if sha(SRC / (m.replace(".", "/") + ".lean")) != u["sourceSha256"] or sha(origin(m) if m != dmod else driver) != u["sourceSha256"]:
            raise SystemExit("source drift before binding: " + m)
    dump(out / "receipt.json", receipt)
    return receipt


class BuildFailed(Exception):
    pass


def prune(out, keep_exe=True, keep=("receipt.json", "link.rsp", "build.log", "failed-receipt.json", "linkcheck.json")):
    """Drop src/ir/lib (rebuildable from receipt + sources); keep receipt, link.rsp, logs and (optionally) the
    executable (~0.1 MB shared-linked, ~100 MB static; the link is reproducible, see above)."""
    out = Path(out)
    for p in out.iterdir():
        if p.name not in keep and not (keep_exe and p.name == "replay"):
            shutil.rmtree(p) if p.is_dir() else p.unlink()


def leaf_build(leaf, spec, name, subs=None, out=None):
    out = out or (leaf / "builds" / name)
    srcs = {m: leaf / p for m, p in spec.get("sources", {}).items()}
    return out, build(out, leaf / spec["driver"], srcs, subs, tuple(spec.get("projectPrefixes", ["Lean4Terria"])),
                      link=spec.get("link", "shared"))


def linkcheck(build_dir, runs, cwd=None):
    """Link the build's objects statically into a temp dir, run the shared and the static executable on every
    argument list, require identical rc/stdout/stderr bytes. Writes <build>/linkcheck.json; the static copy is
    deleted. Needs the build's ir/*.o (run before pruning)."""
    import tempfile
    from .common import run_replay
    build_dir = Path(build_dir); r = json.loads((build_dir / "receipt.json").read_text())
    if r.get("link") != "shared":
        raise SystemExit("linkcheck: build is not shared-linked")
    prefix = lean_prefix(); res = {"schema": "leafkit/1", "shared": r["executableSha256"], "runs": []}
    with tempfile.TemporaryDirectory(prefix="leafkit-static-") as t:
        exe = Path(t) / "replay"
        p = subprocess.run([str(x) for x in link_cmd(prefix, exe, build_dir / "link.rsp", "static")], cwd=build_dir,
                           env={"PATH": f"{prefix / 'bin'}:/usr/bin:/bin", "HOME": os.environ.get("HOME", ""), "ZERO_AR_DATE": "1",
                                "TMPDIR": os.environ.get("TMPDIR", "/tmp")}, capture_output=True, text=True)
        if p.returncode:
            raise SystemExit("linkcheck: static link failed: " + p.stderr[-400:])
        res.update(static=sha(exe), staticBytes=exe.stat().st_size, sharedBytes=(build_dir / "replay").stat().st_size)
        for args in runs:
            a = run_replay(build_dir / "replay", args, cwd=cwd); b = run_replay(exe, args, cwd=cwd)
            same = (a["rc"], a["stdout"], a["stderr"]) == (b["rc"], b["stdout"], b["stderr"])
            res["runs"].append({"args": [rel(x) if Path(x).exists() else x for x in args], "rc": a["rc"], "identical": same,
                                "stdoutSha256": hashlib.sha256(a["stdout"].encode()).hexdigest(),
                                "stderrSha256": hashlib.sha256(a["stderr"].encode()).hexdigest()})
    res["identical"] = all(x["identical"] for x in res["runs"]) and bool(res["runs"])
    dump(build_dir / "linkcheck.json", res)
    return res
