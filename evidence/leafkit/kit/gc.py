"""Evidence retention for verified leaves.

`leafkit gc <leaf>` (only after `verify` says ACCEPT / ACCEPT-WITH-NOTES, re-run here first):
  keeps   formal sources (outside the leaf anyway), RELEASE / INTERFACE / REPORT / every top-level file, root-review/,
          native corpora and every replay argument, the released replay executable(s), negatives results files and
          mutant sources / patches, scripts, logs and JSON;
  packs   negatives (mutant) executables, other Lean-built executables (superseded builds) and compile intermediates
          (src/ir/lib of build dirs, .lake/ trees, *.o *.olean *.ilean, generated .c) into
          <leaf>/gc/GC-<stamp>-NNN.tar.gz chunks (<= 512 MiB input each; packed, read back and deleted one at a
          time), with <leaf>/gc/GC-<stamp>.json = per-member sha256/size/mode/category/archive;
  checks  every member is read back from the archive and hashed BEFORE anything is deleted; a file that changed while
          it was being packed is not deleted; afterwards verify runs again (archived files are bound through the
          manifest, archived mutant executables are extracted into scratch, hash-checked and re-run).
`leafkit restore` extracts members (hash-checked) to a dir or back in place; `leafkit rebuild-control` rebuilds a
mutant from its stored source / patch / old-new into scratch and re-runs it."""
import hashlib, json, mmap, os, shutil, stat, sys, tarfile, time
from pathlib import Path
from .common import KIT, sha, rel, dump, resolve, disk_status, is_dataless, ensure_local, private_size

SCRATCH = KIT / "scratch"
NEG_DIRS = ("negatives", "controls", "ctl-", "mutant", "mutation")
BUILD_MARKERS = ("receipt.json", "build-receipt.json", "link.rsp", "build.log")
INTERMEDIATE_SUFFIX = (".o", ".olean", ".ilean", ".olean.server", ".olean.private")
OK = ("ACCEPT", "ACCEPT-WITH-NOTES")
CHUNK = int(os.environ.get("LEAFKIT_GC_CHUNK_MIB", "512")) << 20


def _lean_binary(p):
    try:
        if p.is_symlink() or not p.is_file() or is_dataless(p) or p.stat().st_size < 4096:
            return False
        with open(p, "rb") as f:
            hdr = f.read(16)
            if hdr[:4] == b"\xcf\xfa\xed\xfe":            # thin 64-bit: must be MH_EXECUTE, not an object/dylib
                if int.from_bytes(hdr[12:16], "little") != 2:
                    return False
            elif hdr[:4] != b"\xca\xfe\xba\xbe" or p.suffix in (".o", ".dylib", ".so", ".a", ".class"):
                return False
            with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
                return m.find(b"lean_initialize_runtime_module") >= 0 or m.find(b"lean_io_mk_world") >= 0
    except OSError:
        return False


def _hash(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def manifests(leaf):
    d = Path(leaf) / "gc"
    out = []
    for p in sorted(d.glob("GC-*.json")) if d.is_dir() else []:
        try:
            m = json.loads(p.read_text())
            if m.get("deleted"):
                out.append((p, m))
        except (OSError, ValueError):
            pass
    return out


def archived(leaf):
    """{absolute path: (sha256, archive path, member)} for files a completed gc removed from the leaf."""
    leaf = Path(leaf); out = {}
    for mp, m in manifests(leaf):
        for name, e in m["members"].items():
            if m.get("schema") == "leafkit-gc/1":       # one archive; skipped members were already removed
                out[str(leaf / name)] = (e["sha256"], mp.parent / m["archive"], name)
            elif e.get("deleted"):
                out[str(leaf / name)] = (e["sha256"], mp.parent / e["archive"], name)
    return out


def extract(leaf, paths, dest):
    """Extract archived files (absolute leaf paths) into dest/<leaf-relative path>, one pass per archive, every
    member hash-checked. Returns {absolute original path: extracted path}."""
    leaf = Path(leaf); dest = Path(dest); arch = archived(leaf); want = {}
    for p in map(str, paths):
        if p in arch:
            want.setdefault(arch[p][1], {})[arch[p][2]] = (p, arch[p][0])
    got = {}
    for arc, members in want.items():
        with tarfile.open(arc, "r:gz") as t:
            for m in t:
                if m.name in members and m.isfile():
                    orig, digest = members[m.name]
                    out = dest / m.name; out.parent.mkdir(parents=True, exist_ok=True)
                    with t.extractfile(m) as src, open(out, "wb") as dst:
                        shutil.copyfileobj(src, dst, 1 << 22)
                    os.chmod(out, m.mode & 0o777)
                    if _hash(out) != digest:
                        out.unlink(); raise RuntimeError(f"archive member {m.name} does not match its manifest hash")
                    got[orig] = out
                    if all(v[0] in got for v in members.values()):
                        break
    return got


def plan(leaf, spec, release):
    """[(path, category)] to pack and {path: reason} kept (for the dry run)."""
    leaf = Path(leaf)
    keep = {}
    for e in spec.get("replay", []):
        keep[str(resolve(e["exe"], leaf))] = "released replay executable"
        for a in e.get("args", []):
            p = resolve(a, leaf)
            if p.exists():
                keep[str(p)] = "replay argument (corpus)"
    neg = spec.get("negatives") or {}
    if isinstance(neg, dict) and neg.get("results"):
        keep[str(resolve(neg["results"], leaf))] = "negatives results"
    rtext = json.dumps(release)
    pack = []
    builds = set()
    for d, dirs, files in os.walk(leaf):
        dp = Path(d)
        dirs[:] = [x for x in dirs if not (dp == leaf and x in ("gc", "root-review"))]
        if any(m in files for m in BUILD_MARKERS) or {"ir", "lib"} <= set(dirs):
            builds.add(dp)
        if "lakefile.lean" in files or "lakefile.toml" in files:
            builds.add(("lake", dp))
    for d, dirs, files in os.walk(leaf):
        dp = Path(d)
        dirs[:] = [x for x in dirs if not (dp == leaf and x in ("gc", "root-review"))]
        if dp == leaf:
            continue                                   # top-level files always stay
        parts = dp.relative_to(leaf).parts
        in_build = any(parts[i] in ("src", "ir", "lib") and leaf.joinpath(*parts[:i]) in builds for i in range(len(parts)))
        in_lake = ".lake" in parts and any(("lake", leaf.joinpath(*parts[:i])) in builds for i in range(len(parts)) if parts[i] == ".lake")
        in_neg = any(x.startswith(NEG_DIRS) for x in parts)
        for f in files:
            p = dp / f
            if p.is_symlink() or not p.is_file() or str(p) in keep:
                continue
            r = str(p.relative_to(leaf))
            if _lean_binary(p):
                if in_neg:
                    pack.append((p, "mutant-executable"))
                elif ('"' + r + '"') in rtext or rel(p) in rtext:
                    keep[str(p)] = "executable named in RELEASE"
                else:
                    pack.append((p, "other-lean-executable"))
            elif in_build or in_lake:
                pack.append((p, "build-intermediate"))
            elif p.suffix in INTERMEDIATE_SUFFIX or (p.suffix == ".c" and p.with_suffix(".o").exists()):
                pack.append((p, "build-intermediate"))
    return pack, keep


def gc(leaf, dry_run=False, skip_verify=False):
    from .verify import load_spec, verify
    leaf = Path(leaf).resolve()
    release, spec = load_spec(leaf)
    pre = None
    if not skip_verify:
        pre = verify(leaf, sample=1, rebuild=False, out=KIT / "reports" / leaf.name / "gc-pre")
        if pre["verdict"] not in OK:
            raise SystemExit(f"gc refused: verify says {pre['verdict']} ({'; '.join(pre['reject'][:3])})")
    pack, keep = plan(leaf, spec, release)
    total = sum(p.stat().st_size for p, _ in pack)
    by = {}
    for p, c in pack:
        by.setdefault(c, [0, 0]); by[c][0] += 1; by[c][1] += p.stat().st_size
    summary = {"leaf": rel(leaf), "pack": {c: {"files": n, "bytes": b} for c, (n, b) in sorted(by.items())}, "bytes": total,
               "keptExecutables": sorted(rel(Path(k)) for k, v in keep.items() if "executable" in v)}
    if dry_run or not pack:
        summary["dryRun"] = True
        return summary
    stamp = time.strftime("%Y%m%d-%H%M%S")
    gdir = leaf / "gc"; gdir.mkdir(exist_ok=True)
    mpath = gdir / f"GC-{stamp}.json"
    members, stats = {}, {}
    for p, c in pack:                                  # hash first: the manifest is what the archive must reproduce
        st = p.stat(); r = str(p.relative_to(leaf))
        members[r] = {"sha256": _hash(p), "bytes": st.st_size, "mode": oct(stat.S_IMODE(st.st_mode)), "category": c,
                      "links": st.st_nlink, "privateBytes": private_size(p)}
        stats[r] = (st.st_size, st.st_mtime_ns, st.st_ino)
    chunks, cur, size = [], [], 0                      # pack -> read back -> delete one chunk at a time: the extra
    for r in members:                                  # space needed is one compressed chunk, not the whole archive
        if cur and size + members[r]["bytes"] > CHUNK:
            chunks.append(cur); cur, size = [], 0
        cur.append(r); size += members[r]["bytes"]
    if cur:
        chunks.append(cur)
    man = {"schema": "leafkit-gc/2", "leaf": rel(leaf), "time": stamp, "packedBytes": total, "chunkBytes": CHUNK,
           "verifyBefore": pre and {"verdict": pre["verdict"], "report": rel(KIT / "reports" / leaf.name / "gc-pre/VERIFY.md")},
           "kept": {rel(Path(k)): v for k, v in sorted(keep.items())}, "archives": [], "members": members,
           "deleted": False, "skippedChanged": [], "stoppedEarly": None}
    t0 = time.time(); vfs0 = os.statvfs(leaf); free0 = vfs0.f_bavail * vfs0.f_frsize
    for k, names in enumerate(chunks):
        need = 0.6 * sum(members[r]["bytes"] for r in names) + 1.5 * 2**30
        level, free, why = disk_status()
        if free * 2**30 < need:
            man["stoppedEarly"] = f"chunk {k}: {why}; need {need / 2**30:.1f} GiB free"; break
        arc = gdir / f"GC-{stamp}-{k:03d}.tar.gz"
        try:
            with tarfile.open(arc, "w:gz", compresslevel=6) as t:
                for r in names:
                    ti = t.gettarinfo(str(leaf / r), arcname=r)
                    if not ti.isreg():                 # hard links (legacy controls share .olean/.o): store the bytes,
                        ti.type, ti.linkname = tarfile.REGTYPE, ""   # so every member extracts on its own
                        ti.size = (leaf / r).stat().st_size
                    with open(leaf / r, "rb") as f:
                        t.addfile(ti, f)
            with open(arc, "rb") as f:
                os.fsync(f.fileno())
        except BaseException:                          # ENOSPC, interrupt...: never leave a partial archive behind
            arc.unlink(missing_ok=True)
            dump(mpath, man)
            raise
        seen, bad = set(), []
        with tarfile.open(arc, "r:gz") as t:          # read back every member before deleting anything
            for m in t:
                if not m.isfile():
                    bad.append(m.name); continue
                h = hashlib.sha256()
                with t.extractfile(m) as f:
                    for b in iter(lambda: f.read(1 << 22), b""):
                        h.update(b)
                if members.get(m.name, {}).get("sha256") != h.hexdigest():
                    bad.append(m.name)
                seen.add(m.name)
        if bad or seen != set(names):
            arc.unlink(); dump(mpath, man)
            raise SystemExit(f"gc stopped at chunk {k}: archive readback failed ({len(bad)} differ, {len(set(names) - seen)} "
                             "missing); this chunk deleted nothing")
        man["archives"].append({"name": arc.name, "sha256": sha(arc), "bytes": arc.stat().st_size, "members": len(names),
                                "verifiedReadback": True})
        for r in names:
            members[r]["archive"] = arc.name
        dump(mpath, man)                               # manifest names the archive before any original goes
        for r in names:
            size_, mtime, ino = stats[r]; p = leaf / r; st = p.stat()
            if (st.st_size, st.st_mtime_ns, st.st_ino) != (size_, mtime, ino):
                man["skippedChanged"].append(r); continue   # changed after hashing: the archive copy is stale, keep it
            p.unlink(); members[r]["deleted"] = True
        man["deleted"] = True
        dump(mpath, man)
    for r in sorted({str(Path(r).parent) for r in stats}, key=lambda s: -s.count("/")):
        d = leaf / r
        while d != leaf and d.is_dir() and not any(d.iterdir()):
            d.rmdir(); d = d.parent
    vfs1 = os.statvfs(leaf); free1 = vfs1.f_bavail * vfs1.f_frsize
    arc_bytes = sum(a["bytes"] for a in man["archives"])
    # Space really returned (lower bound): private (unshared) bytes of deleted files; a hard-link group counts once and
    # only if all its links were deleted. APFS clones of files elsewhere free nothing; statvfs is noisy if others write.
    groups = {}
    for r, m in members.items():
        if m.get("deleted"):
            groups.setdefault(stats[r][2], []).append(m)
    really = sum((g[0].get("privateBytes") or 0) for g in groups.values() if len(g) >= g[0].get("links", 1))
    man.update(privateBytesFreed=really, sharedOrLinkedBytesNotFreed=sum(m["bytes"] for g in groups.values() for m in g) - really)
    man.update(seconds=round(time.time() - t0), deletedFiles=sum(bool(m.get("deleted")) for m in members.values()),
               deletedBytes=sum(m["bytes"] for m in members.values() if m.get("deleted")), archiveBytes=arc_bytes,
               freedBytesStatvfs=free1 - free0)
    dump(mpath, man)
    post = None
    if not skip_verify and man["deleted"]:
        post = verify(leaf, sample=3, rebuild=True, out=KIT / "reports" / leaf.name / "gc-post")
        man["verifyAfter"] = {"verdict": post["verdict"], "report": rel(KIT / "reports" / leaf.name / "gc-post/VERIFY.md")}
        dump(mpath, man)
    summary.update(manifest=rel(mpath), archives=len(man["archives"]), archiveBytes=arc_bytes, deletedBytes=man["deletedBytes"],
                   freedBytesStatvfs=man["freedBytesStatvfs"], privateBytesFreed=man["privateBytesFreed"],
                   sharedOrLinkedBytesNotFreed=man["sharedOrLinkedBytesNotFreed"], skippedChanged=man["skippedChanged"], stoppedEarly=man["stoppedEarly"],
                   verifyBefore=pre and pre["verdict"], verifyAfter=post and post["verdict"])
    return summary


def restore(leaf, only=(), to=None, in_place=False):
    """Extract archived members (all, or those whose leaf-relative path starts with one of `only`)."""
    leaf = Path(leaf).resolve(); arch = archived(leaf)
    paths = [p for p, (_, _, name) in arch.items() if not only or any(name.startswith(o) for o in only)]
    if in_place:
        clash = [p for p in paths if Path(p).exists()]
        if clash:
            raise SystemExit(f"restore --in-place refuses to overwrite {len(clash)} existing file(s), e.g. {clash[0]}")
        return extract(leaf, paths, leaf)
    dest = Path(to) if to else SCRATCH / "restore" / leaf.name / time.strftime("%Y%m%d-%H%M%S")
    return extract(leaf, paths, dest)


def rebuild_control(leaf, name, run=True, out=None, exact=False):
    """Rebuild one negative control into scratch from what gc keeps (mutant source / patch / old-new + current closure)
    and, with run, re-run it on the leaf's replay arguments; compare with the recorded status."""
    from .verify import load_spec, load_results, norm_status, rebuild_mutant, mismatch_line, TIMEOUT_RC
    from .common import run_replay, load_leaf
    import subprocess
    leaf = Path(leaf).resolve()
    from .common import require_frozen_setups
    require_frozen_setups(leaf, "rebuild-control")
    release, spec = load_spec(leaf)
    out = Path(out) if out else SCRATCH / "rebuild-control" / leaf.name / name
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    neg = spec["negatives"]
    res_path = resolve(neg["results"], leaf)
    e = next((x for x in load_results(res_path) if x.get("name") == name), None)
    if e is None:
        raise SystemExit(f"no mutant {name} in {rel(res_path)}")
    rec = {"leaf": rel(leaf), "name": name, "recorded": norm_status(e)}
    if spec.get("kit"):
        from .negatives import rebuild
        _, lspec = load_leaf(leaf)
        exe, same = rebuild(leaf, lspec, res_path.parent.name, name, out, link=None if exact else "shared")
        rec.update(exe=rel(exe), sameHashAsRecorded=same if exact else None)
        runs = [c["args"] for c in json.loads(res_path.read_text())["corpora"].values()]
    else:
        exe, why = rebuild_mutant(leaf, spec, neg, e, out.parent)   # builds into out.parent/<name> == out
        if exe is None:
            raise SystemExit(f"rebuild-control {name}: {why}")
        rec["exe"] = rel(exe)
        runs = neg.get("argsList") or ([neg["args"]] if neg.get("args") else [x["args"] for x in spec["replay"]])
    from .build import prune
    prune(Path(exe).parent, keep_exe=True)
    rec["exeBytes"] = Path(exe).stat().st_size
    if run:
        runs = [[str(resolve(a, leaf)) if resolve(a, leaf).exists() else a for a in args] for args in runs]
        now = "SURVIVED"; conclusive = 0
        for args in runs:
            try:
                x = run_replay(exe, args, timeout=neg.get("timeout", 1800) if isinstance(neg, dict) else 1800)
                rc, text = x["rc"], x["stdout"] + x["stderr"]
            except subprocess.TimeoutExpired:
                rc, text = "TIMEOUT", "timeout"
            if rc == 0:
                conclusive += 1; continue
            if rc in TIMEOUT_RC or mismatch_line(text):
                conclusive += 1; now = "DETECTED"
                rec["first"] = (mismatch_line(text) or "timeout")[:160]
                break
        rec["now"] = now if conclusive else "INCONCLUSIVE"
        expect = "DETECTED" if rec["recorded"] == "DETECTED" else "SURVIVED"
        rec["agrees"] = rec["now"] == expect
    dump(out / "rebuild-control.json", rec)
    return rec
