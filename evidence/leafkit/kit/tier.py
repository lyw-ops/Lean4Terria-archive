"""Tiers (`tier: float|int` in leaf.json or a legacy adapter): how much evidence a leaf needs. Thresholds live in
templates/tiers.json. Mutant `kind` strings are normalised to CATEGORIES so controls are picked as representatives of
different mistake classes rather than many variants of one."""
import json, re
from pathlib import Path
from .common import KIT

CATEGORIES = {
    "branch": "branch condition guard else case missing skip early return",
    "compare": "compare comparison unordered cmp sign less greater equal",
    "boundary": "boundary bound off by one edge range limit inclusive exclusive",
    "constant": "constant literal magic value table number",
    "order": "order sequence swap priority first precedence",
    "state": "state mutation side effect reset memo counter persist timer",
    "flag": "flag bool mode toggle option",
    "arith": "arith arithmetic overflow wrap integer division modulo truncation shift",
    "float": "float nan rounding precision bits double single denormal epsilon ieee fma",
    "callee": "callee call dependency rng random helper",
}
ALIAS = {w: c for c, ws in CATEGORIES.items() for w in ws.split()}


def tiers():
    return {k: v for k, v in json.loads((KIT / "templates/tiers.json").read_text()).items() if not k.startswith("_")}


def categories(kind):
    """'NaN order' -> {'float', 'order'}; unknown words are ignored."""
    return {ALIAS[w] for w in re.findall(r"[a-z]+", str(kind or "").lower()) if w in ALIAS}


FLOAT_RE = re.compile(r"\b(Float32|Float64|Float)\b")


def assess(tier, arches, mutants, formal_texts):
    """tier: 'float'|'int'; arches: set of capture architectures replayed (None = unknown); mutants: [(name, kind,
    status)] with status DETECTED/SURVIVED/HOLE/...; formal_texts: source strings. -> dict(ok, missing, have...)."""
    t = tiers().get(tier)
    if t is None:
        return {"tier": tier, "ok": False, "missing": [f"unknown tier {tier!r} (known: {sorted(tiers())})"]}
    applied = [(n, k, s) for n, k, s in mutants if s not in ("NOT-APPLIED", "BUILD-FAILED", "UNKNOWN")]
    cats = {}
    for n, k, s in applied:
        for c in categories(k):
            cats.setdefault(c, []).append(n)
    missing = []
    if arches is None:
        missing.append("capture architectures unknown (give `arches` in the adapter)")
    else:
        for a in t["arches"]:
            if a not in arches:
                missing.append(f"no replay of a {a} capture")
    if len(applied) < t["minMutants"]:
        missing.append(f"{len(applied)} applied negative controls < {t['minMutants']}")
    if len(cats) < t["minCategories"]:
        missing.append(f"{len(cats)} mutant categories {sorted(cats)} < {t['minCategories']}")
    for c, n in t.get("requiredCategories", {}).items():
        if len(cats.get(c, [])) < n:
            missing.append(f"{len(cats.get(c, []))} '{c}' controls < {n}")
    uncategorised = [n for n, k, s in applied if not categories(k)]
    if t.get("forbidFloat") and any(FLOAT_RE.search(x) for x in formal_texts):
        missing.append("formal source uses Float32/Float64: declare tier float")
    return {"tier": tier, "ok": not missing, "missing": missing, "mutants": len(applied),
            "categories": {c: len(v) for c, v in sorted(cats.items())}, "uncategorised": uncategorised[:10],
            "arches": sorted(arches) if arches is not None else None, "required": {k: v for k, v in t.items() if k != "why"}}


def plan(leaf, spec):
    """Pre-run check from leaf.json + negatives.json (before captures/negatives run): what the tier still needs."""
    from .common import replay_args
    leaf = Path(leaf)
    muts = json.loads((leaf / spec.get("negatives", "negatives.json")).read_text())["mutants"]
    arches = set()
    for e in spec.get("replay", []):
        for a in e.get("args", []):
            m = re.search(r"\{corpus:.*-(arm64|x86_64)\}", a)
            if m:
                arches.add(m.group(1))
    texts = []
    for m in spec.get("formal", []):
        p = leaf / spec.get("sources", {}).get(m, "") if spec.get("sources", {}).get(m) else KIT.parent.parent / (m.replace(".", "/") + ".lean")
        if p.is_file():
            texts.append(p.read_text())
    return assess(spec.get("tier", "float"), arches, [(m["name"], m.get("kind"), "DETECTED") for m in muts], texts)
