"""leafkit verify <leaf-dir>: automatic Root review. Never writes into the leaf.
1 hashes  : every sha256 in RELEASE.json / *sha256*.json / SHA256SUMS* / referenced receipts is recomputed (iCloud-safe,
            `.lake` alias-safe); receipt units and module pins are compared with the working tree.
2 replay  : bound replay executable(s) re-run on the bound corpora; claimed lines must reappear; refusals surfaced.
3 controls: survivors (equivalent / declared holes / undeclared) always re-run, DETECTED sampled or all; a missing
            mutant executable is taken from the leaf's gc archive (hash-checked) or rebuilt from the stored mutant
            source (or old/new) into a scratch dir.
After `leafkit gc`, a bound file that is gone but listed in a completed gc manifest with the expected sha256 counts
as `archived` (bound), not missing.
4 scan    : hard constructs and reviewer notes (with allowlist).
Legacy leaves: adapter leafkit/legacy/<leaf>.json, else one is inferred (kit/adapt.py) and the missing fields listed."""
import json, re, shutil, subprocess, tempfile, time
from pathlib import Path
from .common import (KIT, REPO, INSTALL, sha, rel, dump, run_replay, resolve, remap, Dataless, is_dataless, ensure_local,
                     lean_prefix, load_leaf)
from .scan import scan_files

HEX = re.compile(r"^[0-9a-f]{64}$")
MODULE = re.compile(r"^[A-Z][A-Za-z0-9_]*(\.[A-Z][A-Za-z0-9_]*)+$")
TIMEOUT_RC = {124, 137, -9, "TIMEOUT"}
MISMATCH_WORDS = re.compile(r"^.*(FIRST|MISMATCH|mismatch|differ|DIFFERENCE|FAIL|failures [1-9]|uncaught exception|Lean .* native).*$", re.M)
FRACTION = re.compile(r"^.*\b(\d+)/(\d+) (frames|presses|cases)\b.*$", re.M)


def mismatch_line(text):
    """First line that is evidence of a difference: a mismatch/failure word, or `x/y frames|presses|cases` with x != y
    (`2/2 presses` is a success line and never counts)."""
    hits = [(m.start(), m.group(0)) for m in MISMATCH_WORDS.finditer(text)]
    hits += [(m.start(), m.group(0)) for m in FRACTION.finditer(text) if m.group(1) != m.group(2)]
    return min(hits)[1] if hits else None
REFUSAL = re.compile(r"^.*\b(refus\w*|skip\w*|out[- ]?of[- ]?scope\w*|unsupported)\b.*?[1-9]\d*.*$", re.I | re.M)


class Ctx:
    def __init__(self, leaf, formal, strict):
        self.leaf, self.strict = leaf, strict
        self.formal = {str(resolve(f, leaf)) for f in formal}
        self.checks, self.unbound, self.seen = [], [], set()
        from .gc import archived
        self.archived = archived(leaf)

    def cat(self, p, module=None):
        if str(p) in self.formal or (module and str(REPO / (module.replace(".", "/") + ".lean")) in self.formal):
            return "formal"
        if str(p).startswith(str(lean_prefix())):
            return "toolchain"
        if module or (str(p).startswith(str(REPO / "Lean4Terria")) and str(p).endswith(".lean")):
            return "dependency"
        return "evidence"

    def check(self, where, path, expected, module=None, guessed=False):
        p = Path(remap(path))
        if (str(p), expected) in self.seen:
            return
        self.seen.add((str(p), expected))
        c = {"where": where, "path": rel(p), "expected": expected, "category": self.cat(p, module), "guessed": guessed}
        if not p.exists():
            a = self.archived.get(str(p))
            c["status"] = "missing" if not a else "archived" if a[0] == expected else "MISMATCH"
            if a and a[0] != expected:
                c["actual"] = a[0]
        elif p.is_dir():
            c["status"] = "is-directory"
        else:
            try:
                got = sha(p)
                c["status"] = "ok" if got == expected else "MISMATCH"
                if got != expected:
                    c["actual"] = got
            except Dataless:
                c["status"] = "dataless"
        self.checks.append(c)


def candidates(leaf, s, base=None):
    s = re.sub(r"\s+\([^)]*\)\s*$", "", remap(s))         # "path (comment)" -> path
    if s.startswith("Terraria.app/"):                       # Steam-relative install path (read only)
        p = INSTALL.parent / s
        return p if p.exists() else None
    for b in ([base] if base else []) + [leaf, REPO]:
        p = Path(s) if s.startswith("/") else Path(b) / s
        if p.exists():
            return p
    return None


def by_name(leaf, name, expected):
    """A capture-run file keyed by bare name: look 1-2 levels down, prefer the copy with the expected hash."""
    if "/" in name:
        return None
    hits = [p for pat in (f"*/{name}", f"*/*/{name}") for p in sorted(leaf.glob(pat)) if p.is_file()][:12]
    for p in hits:
        try:
            if sha(p) == expected:
                return p
        except Dataless:
            pass
    return hits[0] if hits else None


def walk(ctx, obj, jp="", receipts=None, base=None):
    """Bind every 64-hex value to a file when the JSON says which file it is; otherwise record it as unbound."""
    leaf = ctx.leaf
    cand = lambda s: candidates(leaf, s, base)
    home = Path(base) if base else leaf                  # where a relative path that no longer exists was meant to be
    if isinstance(obj, list):
        for i, x in enumerate(obj):
            walk(ctx, x, f"{jp}[{i}]", receipts, base)
        return
    if not isinstance(obj, dict):
        return
    pathish = next((obj[k] for k in ("original", "path", "source", "file") if isinstance(obj.get(k), str)
                    and not HEX.match(obj[k]) and not MODULE.match(obj[k])), None)
    modname = obj.get("module") if isinstance(obj.get("module"), str) and MODULE.match(obj["module"]) else None
    for k, v in obj.items():
        here = f"{jp}.{k}" if jp else k
        if k in ("toolchainLibSha256", "toolchainLib") and isinstance(v, dict):      # lib names -> <toolchain>/lib/lean
            for name, h in v.items():
                if isinstance(h, str) and HEX.match(h):
                    ctx.check(f"{here}.{name}", lean_prefix() / "lib/lean" / name, h)
            continue
        if isinstance(v, (dict, list)):
            walk(ctx, v, here, receipts, base)
            continue
        if isinstance(v, str) and receipts is not None and k in ("receipt", "dir", "build", "evidenceBuild"):
            for n in ([""] if k == "receipt" else ["receipt.json", "build-receipt.json"]):
                p = cand(str(Path(v) / n) if n else v)
                if p and p.is_file():
                    receipts.add(p)
        if not (isinstance(v, str) and HEX.match(v)):
            continue
        target, module, guessed = None, None, False
        if MODULE.match(k):
            module = k; target = REPO / (k.replace(".", "/") + ".lean")
        elif "/" in k or re.search(r"\.[A-Za-z0-9]{1,6}$", k):
            target = cand(k) or by_name(leaf, k, v); guessed = "/" not in k
            target = target or home / k
        elif k in ("sha256", "sourceSha256", "sha") and pathish:
            target = cand(pathish) or (Path(remap(pathish)) if Path(remap(pathish)).is_absolute() else home / pathish)
            guessed = not target.exists()
            module = modname if k == "sourceSha256" else None
            if k == "sourceSha256" and isinstance(obj.get("source"), str) and obj.get("original"):
                cp = Path(remap(obj["source"]))
                if cp.exists():
                    ctx.check(here + "(copy)", cp, v, None)
        elif k in ("sha256", "sourceSha256") and modname:
            module = modname; target = REPO / (modname.replace(".", "/") + ".lean")
        elif k == "moduleSha256" and isinstance(obj.get("module"), str) and obj["module"].endswith(".lean"):
            target = cand(obj["module"])
        elif k.endswith(("Sha256", "SHA256")):
            stem = k[:-6]
            sib = next((obj[s] for s in obj if s != k and s.startswith(stem) and isinstance(obj[s], str)
                        and not HEX.match(obj[s]) and ("/" in obj[s] or "." in obj[s]) and not re.search(r"\s", obj[s])), None)
            if sib:
                target = cand(sib) or by_name(leaf, sib, v) or home / sib; guessed = True
        if target is None:
            ctx.unbound.append({"json": here, "sha256": v})
        else:
            ctx.check(here, target, v, module, guessed)


def read_sums(ctx, path):
    """`<sha256>  <path>` / `<sha256> *<path>` lines (shasum format), paths relative to the file's directory."""
    for ln, line in enumerate(path.read_text().splitlines(), 1):
        m = re.match(r"^([0-9a-f]{64})\s+\*?(.+?)\s*$", line)
        if m:
            p = candidates(ctx.leaf, m.group(2), path.parent) or resolve(m.group(2), path.parent)
            ctx.check(f"{path.name}:{ln}", p, m.group(1))


def norm_status(e):
    for key in ("status", "outcome", "verdict"):
        if isinstance(e.get(key), str):
            s = e[key].upper().replace("_", "-")
            if "UNTEST" in s or "UNREACH" in s or "HOLE" in s:
                return "HOLE"
            return {"BUILD-FAILURE": "BUILD-FAILED", "REJECTED": "DETECTED", "PASSED": "SURVIVED", "UNDETECTED": "SURVIVED",
                    "EQUIVALENT": "SURVIVED"}.get(s, s)
    if e.get("error"):
        return "NOT-APPLIED"
    if e.get("allBuilt") is False or e.get("built") is False:
        return "BUILD-FAILED"
    if "detected" in e:
        return "DETECTED" if e["detected"] else "SURVIVED"
    return "UNKNOWN"


def load_results(path):
    """list | {"results": [...]} | {name: {...}} | ndjson (last record per name wins)."""
    if path.suffix == ".ndjson":
        last = {}
        for line in path.read_text().splitlines():
            if line.strip():
                e = json.loads(line); last[e["name"]] = e
        return list(last.values())
    raw = json.loads(path.read_text())
    if isinstance(raw, list):
        return raw
    for k in ("results", "controls", "mutants"):
        if isinstance(raw.get(k), list):
            return raw[k]
    return [{"name": k, **v} for k, v in raw.items() if isinstance(v, dict)]


def timed_out(e):
    rcs = [e.get("exit"), e.get("returncode"), e.get("rc")] + [r.get("exit") for r in e.get("runs", []) if isinstance(r, dict)]
    return any(rc in TIMEOUT_RC for rc in rcs) or "timeout" in str(e.get("first", "")).lower()


def expand(tmpl, e):
    return re.sub(r"\{(\w+)\}", lambda m: str(e.get(m.group(1), m.group(0))), tmpl)


def declared(release, spec, key_words):
    """Collect {name: reason} from adapter/leaf spec and any RELEASE field whose key mentions one of key_words."""
    out = {}
    def take(v):
        if isinstance(v, dict):
            for n, r in v.items():
                out[n] = r if isinstance(r, (str, dict)) else json.dumps(r)
        elif isinstance(v, list):
            for n in v:
                if isinstance(n, str):
                    out.setdefault(n, "declared in RELEASE.json")
    def rec(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if any(w in k.lower() for w in key_words) and isinstance(v, (dict, list)):
                    take(v)
                elif isinstance(v, dict):
                    rec(v)
    rec(release)
    return out


def load_spec(leaf):
    release = json.loads((leaf / "RELEASE.json").read_text())
    adapter = KIT / "legacy" / (leaf.name + ".json")
    if release.get("schema") == "leafkit/1":
        v = release["verify"]
        _, lspec = load_leaf(leaf)
        return release, {"kit": True, "formal": [f["path"] for f in release["formalSources"]],
                         "replay": v["replay"], "driver": lspec["driver"], "sources": lspec.get("sources", {}),
                         "scanAllow": lspec.get("scanAllow", {}),
                         "negatives": {**v["negatives"], "equivalent": release["negatives"].get("equivalent", {}),
                                       "holes": lspec.get("holes", {}),
                                       "claims": {k: release["negatives"].get(k) for k in ("total", "DETECTED", "SURVIVED", "HOLE")},
                                       # releases before 2026-11-20 (no HOLE key) counted declared holes inside SURVIVED
                                       "survivedIncludesHoles": "HOLE" not in release["negatives"]}}
    if adapter.exists():
        return release, {"kit": False, "adapter": rel(adapter), **json.loads(adapter.read_text())}
    from .adapt import infer
    spec, missing = infer(leaf, release)
    return release, {"kit": False, "adapter": None, "inferred": True, "missing": missing, **spec}


def verify(leaf, all_negatives=False, sample=3, rebuild=True, out=None, read_only=False, scratch=None):
    leaf = Path(remap(leaf)).resolve()
    t0 = time.time()
    release, spec = load_spec(leaf)
    out = None if read_only else Path(out or KIT / "reports" / leaf.name)
    if out:
        out.mkdir(parents=True, exist_ok=True)
    report = {"leaf": rel(leaf), "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "format": "leafkit/1" if spec["kit"] else ("legacy+adapter" if spec.get("adapter") else "legacy+inferred"),
              "defects": [], "notes": [], "reject": [], "holes": {}, "timeoutDetections": []}
    if spec.get("inferred"):
        report["inferredAdapter"] = {k: v for k, v in spec.items() if k not in ("missing",)}
        if spec["missing"]:
            report["notes"].append("adapter inferred; still missing: " + "; ".join(spec["missing"]))
    # 1 hashes ---------------------------------------------------------------------------------------------------
    ctx = Ctx(leaf, spec["formal"], spec["kit"])
    receipts = {p for p in (candidates(leaf, r) for r in spec.get("receipts", [])) if p}
    manifests = spec.get("manifests") or sorted({"RELEASE.json", *[p.name for p in leaf.glob("*sha256*.json")]})
    for m in manifests:
        p = leaf / m
        if p.exists():
            walk(ctx, json.loads(p.read_text()), m, receipts, p.parent)
    sums = spec.get("sums")
    if sums is None:
        found = sorted(leaf.glob("SHA256SUMS*"), key=lambda p: p.stat().st_mtime)
        sums = [found[-1].name] if found else []
    for s in sums:
        read_sums(ctx, leaf / s)
    for e in spec["replay"]:                           # receipts sitting next to the replay executable
        d = resolve(e["exe"], leaf).parent
        for n in ("receipt.json", "build-receipt.json"):
            if (d / n).is_file():
                receipts.add(d / n)
    for r in sorted(receipts):
        try:
            walk(ctx, json.loads(r.read_text()), rel(r), None, r.parent)
        except Exception as x:
            report["notes"].append(f"receipt unreadable {rel(r)}: {x}")
    for k, b in spec.get("bind", {}).items():
        try:
            ctx.check(f"adapter.bind.{k}", resolve(b["path"], leaf), b.get("sha256") or _json_get(release, b["from"]))
        except (KeyError, IndexError, TypeError):
            report["defects"].append(f"adapter bind {k}: `{b.get('from')}` is not in RELEASE.json (update the adapter)")
    for f in spec["formal"]:
        if not any(c["category"] == "formal" and c["status"] == "ok" and c["path"] == rel(resolve(f, leaf)) for c in ctx.checks):
            report["reject"].append(f"formal source {f} not bound to a matching hash in the manifests")
    by = {}
    for c in ctx.checks:
        by.setdefault((c["category"], c["status"]), []).append(c)
    report["hashes"] = {"checked": len(ctx.checks), "unbound": len(ctx.unbound), "manifests": manifests + sums + [rel(r) for r in sorted(receipts)],
                        "summary": {f"{a}/{b}": len(v) for (a, b), v in sorted(by.items())},
                        "problems": [c for c in ctx.checks if c["status"] not in ("ok", "archived")], "unboundFirst": ctx.unbound[:20]}
    guessed_missing = []
    for c in ctx.checks:
        if c["status"] == "MISMATCH" and c["category"] == "formal":
            report["reject"].append(f"formal source changed: {c['path']}")
        elif c["status"] == "MISMATCH" and c["category"] == "evidence":
            report["defects"].append(f"evidence hash mismatch: {c['path']} ({c['where']})")
        elif c["status"] == "missing" and c["category"] in ("evidence", "formal"):
            if c["guessed"] and not spec["kit"]:
                guessed_missing.append(c["where"])
            else:
                report["defects"].append(f"bound file missing: {c['path']} ({c['where']})")
    if guessed_missing:
        report["notes"].append(f"{len(guessed_missing)} legacy hash key(s) not mappable to a file (add 'bind' to the adapter): "
                               + ", ".join(guessed_missing[:4]))
    for cat in ("dependency", "toolchain"):
        drift = sorted({c["path"] for c in ctx.checks if c["category"] == cat and c["status"] in ("MISMATCH", "missing")})
        if drift:
            report["notes"].append(f"{len(drift)} {cat} file(s) changed since release (re-verify on integration): " + ", ".join(drift[:5]))
    dl = sorted({c["path"] for c in ctx.checks if c["status"] == "dataless"})
    if dl:
        report["notes"].append(f"{len(dl)} file(s) iCloud dataless and not materialised: " + ", ".join(dl[:5]))
    ok_paths = {c["path"] for c in ctx.checks if c["status"] == "ok"}
    from .gc import manifests
    report["gc"] = [{"manifest": rel(mp), "archive": m.get("archive") or f"{len(m['archives'])} chunk(s)",
                     "members": sum(1 for e in m["members"].values() if m.get("schema") == "leafkit-gc/1" or e.get("deleted")),
                     "archived": sum(c["status"] == "archived" for c in ctx.checks)} for mp, m in manifests(leaf)]
    # 2 replay ---------------------------------------------------------------------------------------------------
    report["replay"] = []
    for e in spec["replay"]:
        exe = resolve(e["exe"], leaf)
        args = [str(resolve(a, leaf)) if resolve(a, leaf).exists() else a for a in e["args"]]
        expect = e.get("expect", [])
        expect = [expect] if isinstance(expect, str) else list(expect)
        if e.get("expectRelease"):
            try:
                v = _json_get(release, e["expectRelease"]); expect += [v] if isinstance(v, str) else list(v)
            except (KeyError, IndexError, TypeError):
                report["defects"].append(f"adapter replay {e['name']}: expectRelease `{e['expectRelease']}` is not in RELEASE.json "
                                         "(re-released in a new layout? update leafkit/legacy/<leaf>.json or rerun `leafkit adapt --force`)")
        if e.get("expectFrom"):
            src = resolve(e["expectFrom"], leaf)
            expect += [l.strip() for l in src.read_text().splitlines() if l.strip() and not l.startswith(("$", "exit "))]
        rec = {"name": e["name"], "exe": rel(exe), "bound": rel(exe) in ok_paths}
        if not rec["bound"]:
            report["notes"].append(f"replay executable {rel(exe)} is not bound by any manifest hash")
        try:
            r = run_replay(exe, args, cwd=resolve(e["cwd"], leaf) if e.get("cwd") else REPO, timeout=e.get("timeout", 3600))
        except (Dataless, FileNotFoundError, PermissionError, subprocess.TimeoutExpired) as x:
            rec.update(status="UNRUNNABLE", error=str(x)[:300]); report["reject"].append(f"replay {e['name']} unrunnable: {str(x)[:200]}")
            report["replay"].append(rec); continue
        if out:
            (out / f"replay-{e['name']}.log").write_text(r["stdout"] + r["stderr"])
        lines = {l.strip() for l in r["stdout"].splitlines()}
        miss = [x for x in expect if x.strip() not in lines]
        refused = [m.group(0).strip()[:140] for m in REFUSAL.finditer(r["stdout"])][:4]
        rec.update(rc=r["rc"], summary=r["summary"], expected=len(expect), missingExpected=miss[:5], refusals=refused,
                   status="PASS" if r["rc"] == 0 and not miss else "FAIL")
        if not expect:
            report["notes"].append(f"replay {e['name']}: no claimed output to compare with (rc only)")
        if refused:
            report["notes"].append(f"replay {e['name']} reports refusals/skips: {', '.join(refused)}")
        if rec["status"] != "PASS":
            report["reject"].append(f"replay {e['name']} rc={r['rc']} missing={miss[:2]} first={r['first'][:200]}")
        report["replay"].append(rec)
    # 3 negatives ------------------------------------------------------------------------------------------------
    neg = spec.get("negatives")
    if neg:
        tmp_scratch = Path(scratch) if scratch else (out / "rebuild" if out else Path(tempfile.mkdtemp(prefix="leafkit-rebuild-")))
        try:
            report["negatives"] = verify_negatives(leaf, release, spec, neg, out, all_negatives, sample, rebuild, report, tmp_scratch)
        finally:
            if not scratch:
                shutil.rmtree(tmp_scratch, ignore_errors=True)
    # 4 scan -----------------------------------------------------------------------------------------------------
    paths = [resolve(f, leaf) for f in spec["formal"]]
    readable = [p for p in paths if p.exists() and not ensure_local([p])]
    hard, notes, allowed = scan_files(readable, spec.get("scanAllow", {}))
    report["scan"] = {"files": [rel(p) for p in readable], "hard": hard, "notes": notes, "allowed": allowed}
    for h in hard:
        report["reject"].append(f"scan {h['kind']} at {h['file']}:{h['line']}")
    for k, v in notes.items():
        report["notes"].append(f"scan {k}: {v['count']} (e.g. {v['first'][0][:120]})")
    if any((leaf / n).exists() and "is_symlink" in (leaf / n).read_text() for n in ("safeio.py",)) and \
            ((REPO / ".lake").is_symlink() or not (REPO / ".lake").exists()):
        report["notes"].append("leaf safeio.py refuses aliased paths and `.lake` is now a symlink/missing: rerun its scripts via "
                               + str(leaf))
    # frozen-build setup JSONs must import only frozen artifacts (an old repo alias resolves to the LIVE oleans) --------
    from .common import leaf_setup_problems
    n_setup, n_bad, ex_bad = leaf_setup_problems(leaf)
    report["setups"] = {"scanned": n_setup, "bad": n_bad, "examples": ex_bad}
    if n_bad:
        report["reject"].append(f"{n_bad}/{n_setup} setup JSON(s) import artifacts outside their frozen directory (old repo alias or live .lake/build: "
                                f"anything compiled with them used the live oleans), e.g. {ex_bad[:2]}")
    # tier -------------------------------------------------------------------------------------------------------
    tier = (load_leaf(leaf)[1].get("tier") if spec["kit"] else spec.get("tier"))
    if tier:
        from .tier import assess
        if spec["kit"]:
            arches = {c.get("arch") for c in release.get("captures", {}).values()}
        else:
            arches = set(spec["arches"]) if spec.get("arches") else None
        report["tier"] = assess(tier, arches, (report.get("negatives") or {}).get("mutantKinds", []),
                                [p.read_text() for p in readable])
    elif spec["kit"]:
        report["notes"].append("no `tier` declared in leaf.json (float|int)")
    # verdict ----------------------------------------------------------------------------------------------------
    ran = bool(report["replay"]) and bool(report.get("negatives")) and (not report.get("tier") or report["tier"]["ok"])
    report["verdict"] = ("REJECT" if report["reject"] else "INCOMPLETE" if not ran else
                         "ACCEPT-WITH-NOTES" if report["defects"] or report["notes"] or report["holes"] or report["timeoutDetections"]
                         else "ACCEPT")
    report["seconds"] = round(time.time() - t0)
    md = markdown(report)
    if out:
        dump(out / "verify.json", report)
        (out / "VERIFY.md").write_text(md)
    report["markdown"] = md
    return report


def _json_get(obj, dotted):
    for part in dotted.split("."):
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


def mutant_source(leaf, spec, neg, e, formal_module, work):
    """Stored mutant source (template / kit layout), else old->new applied to the current formal source."""
    want = e.get("mutantSha256") or e.get("mutantSourceSha256") or e.get("sourceSha256")
    tm = neg.get("mutantSource") or []
    found = [p for p in (resolve(expand(t, e), leaf) for t in ([tm] if isinstance(tm, str) else tm)) if p.is_file()]
    for p in found:
        if not want or sha(p) == want:
            return p
    if found:
        return found[0]
    old, new = e.get("old", e.get("from")), e.get("new", e.get("to"))
    if old is None or new is None:
        return None
    tail = formal_module.replace(".", "/") + ".lean"
    base = next((resolve(f, leaf) for f in spec["formal"] if str(resolve(f, leaf)).endswith(tail)), resolve(spec["formal"][0], leaf))
    text = base.read_text()
    if text.count(old) != 1:
        return None
    p = work / "mutant.lean"; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text.replace(old, new))
    return p


def rebuild_mutant(leaf, spec, neg, e, scratch):
    """Build a mutant replay with the kit's private builder into scratch (never the leaf)."""
    from .build import build, BuildFailed
    module = e.get("module") if isinstance(e.get("module"), str) and MODULE.match(e["module"]) else neg.get("module") or spec.get("module")
    driver = neg.get("driver") or spec.get("driver")
    if not module or not driver:
        return None, "adapter needs negatives.driver and module to rebuild"
    work = scratch / re.sub(r"[^A-Za-z0-9_.-]", "_", e["name"]); shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True)
    src = mutant_source(leaf, spec, neg, e, module, work)
    if src is None:
        return None, "no stored mutant source and no unique old/new"
    if e.get("mutantSha256") or e.get("mutantSourceSha256") or e.get("sourceSha256"):
        want = e.get("mutantSha256") or e.get("mutantSourceSha256") or e.get("sourceSha256")
        if sha(src) != want:
            return None, f"mutant source {sha(src)[:12]} != recorded {want[:12]} (formal source moved since the run?)"
    srcs = {m: resolve(p, leaf) for m, p in spec.get("sources", {}).items()}
    try:
        build(work / "build", resolve(driver, leaf), srcs, {module: src})
    except BuildFailed as x:
        return None, f"rebuild failed: {x}"
    return work / "build/replay", None


def claim_count(key, total, counts, survived_includes_holes=False):
    """Count verify compares with a RELEASE `negatives` claim. Same convention as release.release_counts: SURVIVED
    excludes declared holes (HOLE is its own key); for an old RELEASE without HOLE, SURVIVED = SURVIVED + HOLE."""
    if key == "total":
        return total
    if key == "SURVIVED" and survived_includes_holes:
        return counts.get("SURVIVED", 0) + counts.get("HOLE", 0)
    return counts.get(key, 0)


def verify_negatives(leaf, release, spec, neg, out, all_negatives, sample, rebuild, report, scratch):
    res_path = resolve(neg["results"], leaf)
    items = load_results(res_path)
    equivalent = {**declared(release, {}, ("equivalent",)), **neg.get("equivalent", {})}
    holes = {**declared(release, {}, ("untest", "hole", "unreach")), **neg.get("holes", {})}
    norm = []
    for e in items:
        st = norm_status(e)
        if st == "SURVIVED" and e.get("name") in holes:
            st = "HOLE"
        if st == "HOLE" and e.get("name") in equivalent and e.get("name") not in holes:
            st = "SURVIVED"
        norm.append({"name": e.get("name"), "status": st, "raw": e})
    counts = {}
    for n in norm:
        counts[n["status"]] = counts.get(n["status"], 0) + 1
    rep = {"results": rel(res_path), "total": len(norm), "counts": counts, "reruns": []}
    for k, v in (neg.get("claims") or {}).items():
        if v is not None:
            got = claim_count(k, len(norm), counts, neg.get("survivedIncludesHoles", False))
            if got != v:
                report["defects"].append(f"negatives claim {k}={v} but results have {got}")
    for n in norm:
        if n["status"] == "SURVIVED" and n["name"] not in equivalent:
            report["reject"].append(f"undeclared surviving mutant {n['name']}")
        if n["status"] == "HOLE":
            report["holes"][n["name"]] = str(holes.get(n["name"], "labelled untested/untestable in results"))[:300]
        if n["status"] in ("NOT-APPLIED", "UNKNOWN"):
            report["defects"].append(f"mutant {n['name']} status {n['status']}")
        if n["status"] == "DETECTED" and timed_out(n["raw"]):
            report["timeoutDetections"].append(n["name"])
    det = [n for n in norm if n["status"] == "DETECTED"]
    pick = det if all_negatives else ([det[i] for i in sorted({0, len(det) // 2, len(det) - 1})][:sample] if det else [])
    targets = [n for n in norm if n["status"] in ("SURVIVED", "HOLE")] + pick
    tm = neg.get("exe", "{run}/{name}/build/replay")
    want = [resolve(expand(t, {**n["raw"], "run": rel(res_path.parent)}), leaf) for n in targets
            for t in ([tm] if isinstance(tm, str) else tm)]
    from .gc import archived, extract
    arch = archived(leaf)
    from_archive = extract(leaf, [w for w in want if not w.exists() and str(w) in arch], scratch / "gc-extract") if arch else {}
    if spec.get("kit"):
        res = json.loads(res_path.read_text())
        runs = [c["args"] for c in res["corpora"].values()]
    else:
        runs = neg.get("argsList") or ([neg["args"]] if neg.get("args") else [e["args"] for e in spec["replay"]])
    runs = [[str(resolve(a, leaf)) if resolve(a, leaf).exists() else a for a in args] for args in runs]
    for n in targets:
        e = n["raw"]
        tm = neg.get("exe", "{run}/{name}/build/replay")
        recorded = e.get(neg.get("exeSha", "executableSha256"))
        exes = [resolve(expand(t, {**e, "run": rel(res_path.parent)}), leaf) for t in ([tm] if isinstance(tm, str) else tm)]
        live = [x for x in exes if x.is_file() and not is_dataless(x)] + [from_archive[str(x)] for x in exes if str(x) in from_archive]
        exe = next((x for x in live if recorded and sha(x) == recorded), live[0] if live else exes[0])
        r = {"name": n["name"], "recorded": n["status"], "exe": rel(exe)}
        if str(exe) in {str(v) for v in from_archive.values()}:
            r["fromArchive"] = True
        if not exe.is_file() or (is_dataless(exe) and ensure_local([exe])):
            if not rebuild:
                r["status"] = "MISSING"; rep["reruns"].append(r)
                report["notes"].append(f"mutant executable missing, rebuild disabled: {n['name']}"); continue
            if spec.get("kit"):
                from .negatives import rebuild as rb
                _, lspec = load_leaf(leaf)
                exe, same = rb(leaf, lspec, res_path.parent.name, n["name"], scratch / n["name"])
                r.update(rebuilt=True, rebuiltSameHash=same)
                if not same:
                    report["defects"].append(f"mutant {n['name']} rebuilt to a different executable hash")
            else:
                exe, why = rebuild_mutant(leaf, spec, neg, e, scratch)
                if exe is None:
                    r["status"] = "UNREBUILDABLE"; r["why"] = why; rep["reruns"].append(r)
                    (report["defects"] if n["status"] != "DETECTED" else report["notes"]).append(f"mutant {n['name']} not re-run: {why}")
                    continue
                r["rebuilt"] = "kit-scratch"   # legacy recipe differs, so hash is not comparable; behaviour is
        else:
            try:
                got = sha(exe)
                if recorded and got != recorded:
                    report["defects"].append(f"mutant {n['name']} executable hash differs from results")
            except Dataless:
                r["status"] = "DATALESS"; rep["reruns"].append(r); continue
        # A run counts only if it is conclusive: rc 0 (passed), a mismatch/failure report, or a timeout. Anything
        # else (usage error, crash before comparing) is inconclusive and the next argument set is tried: older
        # mutant executables may take an older driver's argument list (give both in argsList).
        now, firsts, conclusive = "SURVIVED", [], 0
        for args in runs:
            try:
                x = run_replay(exe, args, timeout=neg.get("timeout", 1800))
                rc, text = x["rc"], x["stdout"] + x["stderr"]
            except subprocess.TimeoutExpired:
                rc, text = "TIMEOUT", "timeout"
            if rc == 0:
                conclusive += 1; continue
            if rc in TIMEOUT_RC or mismatch_line(text):
                conclusive += 1; now = "DETECTED"; r["byTimeout"] = rc in TIMEOUT_RC
                firsts.append((mismatch_line(text) or "timeout")[:160])
                break
            firsts.append(f"inconclusive rc={rc}: {text.strip().splitlines()[0][:120] if text.strip() else ''}")
        if not conclusive:
            r.update(status="INCONCLUSIVE", first=firsts[0] if firsts else ""); rep["reruns"].append(r)
            report["defects"].append(f"mutant {n['name']}: no argument set gave a conclusive run ({r['first'][:100]})")
            continue
        expect_now = "DETECTED" if n["status"] == "DETECTED" else "SURVIVED"
        r.update(now=now, first=next((f for f in firsts if f), ""), status="SAME" if now == expect_now else "CHANGED")
        if now != expect_now:
            report["reject"].append(f"mutant {n['name']} recorded {n['status']} but now {now}")
        if r.get("byTimeout") and n["name"] not in report["timeoutDetections"]:
            report["timeoutDetections"].append(n["name"])
        rep["reruns"].append(r)
    for name, eq in equivalent.items():                 # optional mechanical proof of an equivalence claim
        if isinstance(eq, dict) and eq.get("check"):
            p = subprocess.run(eq["check"], cwd=leaf, shell=isinstance(eq["check"], str), capture_output=True, text=True, timeout=1800)
            rep.setdefault("equivalenceChecks", {})[name] = {"rc": p.returncode, "tail": (p.stdout + p.stderr)[-200:]}
            if p.returncode:
                report["reject"].append(f"equivalence check for {name} failed (rc {p.returncode})")
    rep["equivalent"] = {k: str(v.get("why") or v.get("reason") or v if isinstance(v, dict) else v)[:200] for k, v in equivalent.items()
                         if any(n["name"] == k for n in norm)}
    rep["rerunCount"] = len(rep["reruns"])
    rep["mutantKinds"] = [(n["name"], n["raw"].get("kind") or (neg.get("kinds") or {}).get(n["name"]), n["status"]) for n in norm]
    return rep


def markdown(r):
    h = r["hashes"]
    L = [f"# leafkit verify: {r['leaf']} — **{r['verdict']}**", "",
         f"format {r['format']}, {r['time']}, {r['seconds']} s", "",
         f"1. Hashes: {h['checked']} checked ({', '.join(f'{k} {v}' for k, v in h['summary'].items())}); {h['unbound']} unbound values; "
         f"manifests {', '.join(h['manifests'][:6])}."]
    for c in h["problems"][:8]:
        L.append(f"   - {c['status']} [{c['category']}] {c['path']} ({c['where']})")
    for g in r.get("gc", []):
        L.append(f"   - gc: {g['members']} file(s) packed in {g['archive']} ({g['manifest']}); {g['archived']} bound hash(es) "
                 "matched through that manifest")
    L.append("2. Replay: " + ("; ".join(f"{x['name']} {x['status']} ({x.get('summary', x.get('error', ''))[:110]}"
                                        f"{', ' + str(x.get('expected')) + ' claimed lines' if x.get('expected') else ''})" for x in r["replay"]) or "not run"))
    n = r.get("negatives")
    if n:
        L.append(f"3. Controls: {n['total']} mutants {n['counts']}; re-ran {n['rerunCount']}: "
                 + ", ".join(f"{x['name']} {x.get('recorded')}->{x.get('now', x.get('status'))}{' (rebuilt)' if x.get('rebuilt') else ''}"
                             f"{' (from gc archive)' if x.get('fromArchive') else ''}"
                             for x in n["reruns"][:12]))
        for k, v in n.get("equivalent", {}).items():
            chk = n.get("equivalenceChecks", {}).get(k)
            L.append(f"   - equivalent `{k}`: {v[:160]}" + (f" — CHECK rc {chk['rc']}: {chk['tail'].strip()[-90:]}" if chk else ""))
    else:
        L.append("3. Controls: not re-run")
    t = r.get("tier")
    if t:
        L.append(f"   - tier `{t['tier']}`: " + ("met" if t["ok"] else "NOT met: " + "; ".join(t["missing"]))
                 + (f" ({t.get('mutants')} controls, categories {t.get('categories')}, arches {t.get('arches')})" if "mutants" in t else ""))
    s = r["scan"]
    L.append(f"4. Scan: {len(s['hard'])} hard hits; notes " + (", ".join(f"{k} {v['count']}" for k, v in s["notes"].items()) or "none")
             + (f"; allowlisted {s['allowed']}" if s.get("allowed") else ""))
    if r["holes"]:
        L += ["", "## Declared coverage holes (survive; not equivalent)"] + [f"- `{k}`: {v[:200]}" for k, v in r["holes"].items()]
    if r["timeoutDetections"]:
        L += ["", "## Detected only by timeout (weak evidence)"] + [f"- `{k}`" for k in r["timeoutDetections"]]
    for title, key in (("Reject", "reject"), ("Defects", "defects"), ("Notes", "notes")):
        if r[key]:
            L += ["", f"## {title}"] + [f"- {x}" for x in r[key][:15]]
    if r.get("inferredAdapter"):
        a = {k: v for k, v in r["inferredAdapter"].items() if k in ("formal", "replay", "negatives", "receipts", "driver", "module")}
        L += ["", "## Inferred adapter (save as leafkit/legacy/<leaf>.json after checking)", "```json", json.dumps(a, indent=1)[:2500], "```"]
    return "\n".join(L) + "\n"
