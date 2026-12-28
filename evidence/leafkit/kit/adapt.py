"""Infer a verify adapter for a pre-leafkit leaf from RELEASE.json, hash manifests, logs and the directory layout.
Everything inferred is checked by running it (a replay entry is kept only if the executable passes on that corpus and
prints a line the leaf itself claimed). What cannot be inferred is returned as a short list of missing fields."""
import json, os, re, subprocess
from pathlib import Path
from .common import REPO, KIT, sha, rel, run_replay, Dataless, is_dataless

SKIP = ("controls", "negatives", "ctl-", "superseded", "failed", "scratch", "host", "home", "mono-", "src", "lib", "ir",
        "il", "cache", "tools", "root-review", "diag", "dump", "mirror", "rebuild")
HEXV = re.compile(r"\b[0-9a-f]{64}\b")
CORPUS = re.compile(r"^(native\.json|corpus\.(ndjson|txt|json)(\.gz)?|replay-input.*\.json|.*-input\.json)$")


def _walk(root, depth, skip=True):
    root = Path(root)
    for d, dirs, files in os.walk(root):
        rel_parts = Path(d).relative_to(root).parts
        if len(rel_parts) >= depth:
            dirs[:] = []
        if skip:
            dirs[:] = [x for x in dirs if not x.startswith(SKIP) and not x.startswith(".")]
        for f in files:
            yield Path(d) / f


def _macho(p):
    try:
        if is_dataless(p) or not os.access(p, os.X_OK) or p.suffix in (".dylib", ".so", ".py", ".sh"):
            return False
        with open(p, "rb") as f:
            return f.read(4) in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe")
    except OSError:
        return False


def _strings(o, out):
    if isinstance(o, dict):
        for v in o.values():
            _strings(v, out)
    elif isinstance(o, list):
        for v in o:
            _strings(v, out)
    elif isinstance(o, str):
        out.append(o)
    return out


def _safe_sha(p):
    try:
        return sha(p)
    except (Dataless, OSError, RuntimeError):
        return None


def infer(leaf, release, try_runs=True):
    leaf = Path(leaf)
    missing = []
    texts = [json.dumps(release)] + [p.read_text(errors="replace") for p in list(leaf.glob("*sha256*.json")) + list(leaf.glob("SHA256SUMS*"))]
    known = set(HEXV.findall("\n".join(texts)))
    strings = _strings(release, [])
    # formal sources
    formal = []
    explicit = [release.get(k) for k in ("module", "source")] + [(release.get("formalSource") or {}).get("path")]
    for s in [x for x in explicit if isinstance(x, str)]:            # declared by the leaf: keep even if it drifted
        c = s if s.endswith(".lean") else (s.replace(".", "/") + ".lean" if s.startswith("Lean4Terria.") else f"Lean4Terria/{s}.lean")
        if (REPO / c).is_file() and c not in formal:
            formal.append(c)
    for s in strings:
        cands = [s] if s.endswith(".lean") else ([s.replace(".", "/") + ".lean"] if s.startswith("Lean4Terria.") else
                                                 [f"Lean4Terria/{s}.lean"] if re.fullmatch(r"Original\w+", s) else [])
        for c in cands:
            if c.startswith("Lean4Terria/") and (REPO / c).is_file() and c not in formal and _safe_sha(REPO / c) in known:
                formal.append(c)
    for k in ("sources", "sourceHashes"):
        for c in (release.get(k) or {}):
            if isinstance(c, str) and c.startswith("Lean4Terria/") and c.endswith(".lean") and c not in formal and (REPO / c).is_file():
                formal.append(c)
    if not formal:
        missing.append("formal: the leaf's Lean4Terria/*.lean path(s)")
    module = formal[0][:-5].replace("/", ".") if formal else None
    # replay executable and driver
    exes = sorted((p for p in _walk(leaf, 3) if _macho(p)), key=lambda p: -p.stat().st_mtime)[:10]
    exe = next((p for p in exes if _safe_sha(p) in known), exes[0] if exes else None)
    if exe is None:
        missing.append("replay[].exe: no replay executable found outside controls/negatives dirs")
    drivers = [p for p in _walk(leaf, 2) if p.suffix == ".lean" and not is_dataless(p)
               and "def main" in p.read_text(errors="replace") and (not module or module in p.read_text(errors="replace"))]
    driver = next((p for p in drivers if _safe_sha(p) in known), drivers[0] if drivers else None)
    if driver is None:
        missing.append("driver: the replay driver .lean (needed only to rebuild deleted mutant executables)")
    # corpora: run the executable on each candidate; keep passes that print a claimed line
    claimed = {l.strip() for s in strings for l in s.splitlines() if l.strip()}
    logs = sorted((p for p in _walk(leaf, 2) if re.match(r"^replay.*\.(log|txt)$", p.name) and not is_dataless(p)),
                  key=lambda p: -p.stat().st_mtime)[:8]
    for p in logs:
        claimed |= {l.strip() for l in p.read_text(errors="replace").splitlines() if l.strip()}
    corpora = [p for p in _walk(leaf, 3) if CORPUS.match(p.name)]
    corpora.sort(key=lambda p: (_safe_sha(p) not in known, -p.stat().st_mtime))
    replay = []
    if exe and try_runs:
        for c in corpora[:8]:
            try:
                r = run_replay(exe, [str(c)], timeout=900)
            except Exception:
                continue
            hit = [l.strip() for l in r["stdout"].splitlines() if l.strip() in claimed and len(l.strip()) > 12]
            if r["rc"] == 0 and hit:
                name = c.parent.name if c.parent != leaf else c.stem
                name = name if name not in [x["name"] for x in replay] else f"{name}-{c.stem}"
                replay.append({"name": name, "exe": rel(exe), "args": [rel(c)], "expect": hit[-3:]})
        if not replay:
            missing.append(f"replay[].args/expect: {rel(exe)} passed no single-corpus run with a claimed output line; give the "
                           "argument list and the expected line(s)")
    # negatives
    res = [leaf / s for s in strings if s.endswith(("results.json", ".ndjson")) and (leaf / s).is_file()]
    res += sorted([*leaf.glob("*/results.json"), *leaf.glob("negatives*.ndjson")], key=lambda p: -p.stat().st_mtime)
    neg = None
    if not res:
        missing.append("negatives.results: path of the final controls results file")
    else:
        from .verify import load_results
        rp = res[0]
        items = load_results(rp)
        neg = {"results": rel(rp)}
        for e in items[:8]:
            n = e.get("name")
            if not n:
                continue
            dirs = [d for d in [rp.parent / n, *leaf.glob(f"*/{n}")] if d.is_dir()]
            hits = [p for d in dirs for p in _walk(d, 4, skip=False) if _macho(p)]
            if hits and "exe" not in neg:
                neg["exe"] = rel(hits[0]).replace(f"/{n}/", "/{name}/")
                h = _safe_sha(hits[0])
                neg["exeSha"] = next((k for k, v in e.items() if v == h), "binarySha256" if "binarySha256" in e else "executableSha256")
            lean = [p for d in dirs for p in _walk(d, 5, skip=False) if p.suffix == ".lean" and module and
                    str(p).endswith(module.replace(".", "/") + ".lean") or (p.suffix == ".lean" and p.parent.name == n)]
            if lean and "mutantSource" not in neg:
                neg["mutantSource"] = rel(lean[0]).replace(f"/{n}/", "/{name}/")
        if "exe" not in neg and "mutantSource" not in neg and not any("old" in e for e in items):
            missing.append("negatives.exe or negatives.mutantSource: where a mutant's executable or source lives ({name} template)")
        neg["argsList"] = [e["args"] for e in replay] or None
        if not neg["argsList"]:
            missing.append("negatives.argsList: replay argument lists the mutants are run on")
        if driver:
            neg["driver"] = rel(driver)
        if module:
            neg["module"] = module
    spec = {"formal": formal, "module": module, "driver": rel(driver) if driver else None, "receipts": [],
            "replay": replay, "negatives": neg}
    return spec, missing


def adapt(leaf, print_only=False, force=False):
    release = json.loads((leaf / "RELEASE.json").read_text())
    spec, missing = infer(leaf, release)
    out = KIT / "legacy" / (leaf.name + ".json")
    doc = {"_comment": "inferred by `leafkit adapt`; check every field, then fill the missing ones", **spec, "_missing": missing}
    print(json.dumps(doc, indent=1, ensure_ascii=False))
    if missing:
        print("\nMISSING (fill these in the adapter):\n- " + "\n- ".join(missing))
    if not print_only:
        if out.exists() and not force:
            print(f"\n{rel(out)} exists; not overwritten (use --force)")
        else:
            out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n"); print("\nwrote", rel(out))
