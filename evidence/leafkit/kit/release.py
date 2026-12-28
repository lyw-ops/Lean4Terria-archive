"""RELEASE.json + source-sha256.json (schema leafkit/1) from evidence only. Refuses unless: bound sources still hash
as in the receipt, every replay passes again with the bound executable, captures exited 0 with unchanged installed
binaries / saves, negatives have no NOT-APPLIED and every SURVIVED is declared equivalent, scan has no hard hits."""
import gzip, hashlib, json, time
from pathlib import Path
from .common import REPO, sha, rel, dump, run_replay, replay_args
from .negatives import formal_modules
from .scan import scan_files


def release_counts(raw, results, equivalent, holes):
    """Negatives counts as RELEASE.json states and `verify` recounts them: declared holes (leaf.json `holes`) are
    counted as HOLE, not SURVIVED (SURVIVED = survivors that are not holes, i.e. declared equivalent). total =
    DETECTED + SURVIVED + HOLE + BUILD-FAILED + NOT-APPLIED. Releases written before 2026-11-20 had no HOLE key and
    counted holes inside SURVIVED; verify still accepts that form."""
    surv = [r["name"] for r in results if r["status"] == "SURVIVED"]
    nh = sum(1 for n in surv if n in holes)
    out = dict(raw)
    out["SURVIVED"] = len(surv) - nh
    out["HOLE"] = nh
    return out


def make(leaf, spec, build_name, neg_run):
    bdir = leaf / "builds" / build_name
    receipt = json.loads((bdir / "receipt.json").read_text())
    files = {}                                             # repo-relative path -> sha256 (source-sha256.json)

    def bind(p):
        p = Path(p); files[rel(p)] = sha(p); return files[rel(p)]

    for u in receipt["units"]:
        cur = sha(REPO / u["original"]) if not Path(u["original"]).is_absolute() else sha(u["original"])
        if cur != u["sourceSha256"]:
            raise SystemExit(f"{u['module']} changed since build {build_name}; rebuild")
        bind(REPO / u["original"])
    exe = bdir / "replay"
    assert sha(exe) == receipt["executableSha256"], "executable drift"
    for p in (bdir / "receipt.json", bdir / "link.rsp", exe):
        bind(p)
    for d in receipt.get("runtime", []):                 # shared link: the dylibs the executable loads
        if sha(d["path"]) != d["sha256"]:
            raise SystemExit(f"runtime {d['path']} changed since build {build_name}; rebuild")
    formal = formal_modules(leaf, spec)
    units = {u["module"]: u for u in receipt["units"]}
    formal_out = [{"module": m, "path": rel(p), "sha256": sha(p), **{k: units[m][k] for k in ("oleanSha256", "cSha256", "objectSha256")}}
                  for m, p in formal.items()]
    hard, notes, _ = scan_files([p for p in formal.values()], spec.get("scanAllow", {}))
    if hard:
        raise SystemExit("scan: forbidden constructs in formal source: " + json.dumps(hard[:5]))

    replays, captures = [], {}
    for e in spec["replay"]:
        args = replay_args(leaf, spec, e)
        r = run_replay(exe, args, timeout=spec.get("replayTimeout", 3600))
        (leaf / "runs").mkdir(exist_ok=True)
        (leaf / "runs" / f"release-{e['name']}.log").write_text(r["stdout"] + r["stderr"])
        if r["rc"]:
            raise SystemExit(f"replay {e['name']} FAILED: {r['first']}")
        for a in args:
            a = Path(a)
            if a.is_file():
                bind(a)
                cj = a.parent / "capture.json"
                if cj.exists() and rel(a.parent) not in captures:
                    meta = json.loads(cj.read_text())
                    integ = json.loads((a.parent / "input-integrity.json").read_text())
                    assert meta["exitCode"] == 0 and integ["before"] == integ["after"], f"capture {a.parent} not clean"
                    if a.name == "corpus.ndjson":
                        assert meta["corpusSha256"] == sha(a), f"corpus drift {a}"
                    if a.name == "corpus.ndjson.gz":
                        assert meta.get("corpusGzSha256") == sha(a), f"corpus drift {a}"
                        h = hashlib.sha256()
                        with gzip.open(a, "rb") as g:
                            for b in iter(lambda: g.read(1 << 20), b""):
                                h.update(b)
                        assert meta["corpusSha256"] == h.hexdigest(), f"corpus content drift {a}"
                    for n in ("capture.json", "input-integrity.json", "Probe.cs", "ProbeHost.cs", "Patch.cs", "cases.ndjson", "native.log"):
                        if (a.parent / n).exists():
                            bind(a.parent / n)
                    captures[rel(a.parent)] = {"capture": meta["capture"], "arch": meta["arch"], "corpusSha256": meta.get("corpusSha256"),
                                               "records": meta.get("records"), "probeSourceSha256": meta["probeSourceSha256"],
                                               "vanillaTerrariaExeSha256": meta["vanillaTerrariaExeSha256"],
                                               "patchedTerrariaExeSha256": meta.get("patchedTerrariaExeSha256"),
                                               "integrityUnchanged": True}
        replays.append({"name": e["name"], "exe": rel(exe), "args": [rel(a) if Path(a).exists() else a for a in args],
                        "expect": r["summary"], "stdoutLines": [l for l in r["stdout"].splitlines() if l.strip()][-20:]})
    if receipt.get("link") == "shared":                  # shared vs static link must replay byte-identically
        lc = bdir / "linkcheck.json"
        if not lc.exists():
            from .build import linkcheck
            linkcheck(bdir, [replay_args(leaf, spec, e) for e in spec["replay"]])
        lcj = json.loads(lc.read_text())
        if not lcj.get("identical") or lcj.get("shared") != receipt["executableSha256"]:
            raise SystemExit(f"linkcheck failed or stale for {rel(bdir)}: shared and static replays differ")
        bind(lc)
    by_name = {}
    for c in captures.values():
        by_name.setdefault(c["capture"], {})[c["arch"]] = c["corpusSha256"]
    arch_identical = {n: len(set(v.values())) == 1 for n, v in by_name.items() if len(v) > 1}

    ndir = leaf / "negatives" / neg_run
    neg = json.loads((ndir / "results.json").read_text())
    if neg["formal"] != {m: sha(p) for m, p in formal.items()}:
        raise SystemExit("negatives were run against a different formal source; rerun them")
    equivalent = spec.get("equivalent", {})
    holes = spec.get("holes", {})                       # declared coverage holes: survive, NOT equivalent
    bad = [r["name"] for r in neg["results"] if r["status"] == "NOT-APPLIED"
           or (r["status"] == "SURVIVED" and r["name"] not in equivalent and r["name"] not in holes)]
    if bad:
        raise SystemExit(f"negatives not acceptable (NOT-APPLIED or undeclared SURVIVED): {bad}")
    bind(ndir / "results.json")
    counts = release_counts(neg["counts"], neg["results"], equivalent, holes)
    for r in neg["results"]:
        d = ndir / r["name"]
        for p in sorted(d.rglob("*")):
            if p.is_file() and (p.suffix in (".lean", ".log") or p.name in ("receipt.json", "link.rsp")):
                bind(p)
    for n in ("leaf.json", spec.get("negatives", "negatives.json"), spec.get("probe", "Probe.cs"), spec.get("patch") or "",
              spec["driver"], "INTERFACE.md", "REPORT.md", "cases.ndjson", *spec.get("evidence", [])):
        if n and (leaf / n).is_file():
            bind(leaf / n)

    release = {
        "schema": "leafkit/1", "leaf": rel(leaf), "module": spec["formal"][0], "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "version": "Terraria desktop 1.4.5.8 Classic", "originalMethods": spec.get("originalMethods", []),
        "formalSources": formal_out,
        "build": {"dir": rel(bdir), "receiptSha256": files[rel(bdir / "receipt.json")], "executableSha256": receipt["executableSha256"],
                  "linkRspSha256": receipt["linkRspSha256"], "units": len(receipt["units"]), "toolchain": receipt["toolchain"],
                  "link": receipt.get("link", "static"), "runtime": receipt.get("runtime", []),
                  "executableBytes": exe.stat().st_size,
                  **({"linkcheck": {"path": rel(bdir / "linkcheck.json"), "sha256": files[rel(bdir / "linkcheck.json")]}}
                     if receipt.get("link") == "shared" else {})},
        "captures": captures, "corporaArchIdentical": arch_identical,
        "replay": replays,
        "negatives": {"run": rel(ndir), "resultsSha256": files[rel(ndir / "results.json")], **counts,
                      "equivalent": {k: v for k, v in equivalent.items() if any(r["name"] == k and r["status"] == "SURVIVED" for r in neg["results"])},
                      "holes": {k: v for k, v in holes.items() if any(r["name"] == k and r["status"] == "SURVIVED" for r in neg["results"])}},
        "scanNotes": notes, "scope": spec.get("scope", ""), "limits": spec.get("limits", []),
        "verify": {"replay": [{k: r[k] for k in ("name", "exe", "args", "expect")} for r in replays],
                   "negatives": {"results": rel(ndir / "results.json")}},
    }
    dump(leaf / "RELEASE.json", release)
    dump(leaf / "source-sha256.json", {"schema": "leafkit/1", "files": dict(sorted(files.items()))})
    return release
