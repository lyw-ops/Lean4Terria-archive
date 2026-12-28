"""Static fidelity scan of formal Lean sources (comments and string literals stripped).
hard  = must be zero for RELEASE: sorry/admit/axiom/opaque/unsafe/implemented_by/extern.
notes = for the reviewer: Float (64-bit), partial, native_decide, suspected defaults and constant/empty providers,
        TODO-like markers in comments."""
import re
from pathlib import Path
from .common import rel

HARD = {"sorry": r"\bsorry\b", "admit": r"\badmit\b", "axiom": r"\baxiom\b", "opaque": r"^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+|noncomputable\s+)*opaque\b",
        "unsafe": r"\bunsafe\b", "implemented_by": r"implemented_by", "extern": r"@\[\s*extern"}
NOTES = {
    "Float64": r"\bFloat\b(?!32)",
    "partial": r"\bpartial\s+def\b",
    "native_decide": r"\bnative_decide\b",
    "default-value": r"(:=|=>|\bpure|\breturn|getD)\s*\(?\s*default\b|\bInhabited\.default\b",
    "constant-provider": r"fun\s+_+\s*=>\s*(0|none|false|true|#\[\]|\[\]|\{\}|default|\(\))\s*($|[)\],])",
    "catch-all-constant": r"^\s*\|\s*_\s*(,\s*_\s*)*=>\s*(0|none|false|true|#\[\]|\[\]|default|\.none)\s*$",
    "empty-def": r"^\s*(?:private\s+)?def\s+\S+[^:=]*(?::[^=]*)?:=\s*(#\[\]|\[\]|none|0|default|\{\})\s*$",
}
MARKERS = (r"\b(TODO|FIXME|XXX|HACK|stub\w*|placeholder|not (yet )?(modelled|modeled|implemented|covered)|unsupported|approximat\w*|"
           r"assum\w*|unchanged|boundary|out of scope|omit\w*|ignor\w*|未建模|假定|假设|边界)\b")
# Lines matching these are expected uses (the original computes in double / Math.*): counted as `allowed`, not noted.
DEFAULT_ALLOW = {"Float64": [r"worldSurface|rockLayer|maxTiles[XY]|Float\.(sqrt|atan2|sin|cos|exp|log|pow)\b|Math\."]}


def strip(text):
    """Remove nested /- -/ comments, -- comments and "..." strings; keep line structure. Returns (code, comments)."""
    out, com, i, depth, n = [], [], 0, 0, len(text)
    while i < n:
        c = text[i]
        if depth:
            if text.startswith("/-", i): depth += 1; i += 2; com.append("  "); out.append("  "); continue
            if text.startswith("-/", i): depth -= 1; i += 2; out.append("  "); com.append("  "); continue
            out.append("\n" if c == "\n" else " "); com.append(c); i += 1; continue
        if text.startswith("/-", i): depth = 1; i += 2; out.append("  "); com.append("  "); continue
        if text.startswith("--", i):
            j = text.find("\n", i); j = n if j < 0 else j
            com.append(text[i:j]); out.append(" " * (j - i)); i = j; continue
        if c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            seg = text[i:j + 1]; out.append(re.sub(r"[^\n]", " ", seg)); com.append(re.sub(r"[^\n]", " ", seg)); i = j + 1; continue
        out.append(c); com.append("\n" if c == "\n" else " "); i += 1
    return "".join(out), "".join(com)


def scan_files(paths, allow=None):
    """-> (hard hits, notes {kind: {count, first}}, allowed count). allow = {kind: [regex]} merged with DEFAULT_ALLOW."""
    allow = {k: DEFAULT_ALLOW.get(k, []) + (allow or {}).get(k, []) for k in set(DEFAULT_ALLOW) | set(allow or {})}
    hard, notes, allowed = [], {}, 0
    for p in paths:
        code, com = strip(Path(p).read_text())
        for ln, (line, cline) in enumerate(zip(code.splitlines(), com.splitlines()), 1):
            for k, rx in HARD.items():
                if re.search(rx, line):
                    hard.append({"kind": k, "file": rel(p), "line": ln, "text": line.strip()[:160]})
            for k, rx in NOTES.items():
                if re.search(rx, line) and any(re.search(a, line) for a in allow.get(k, [])):
                    allowed += 1
                elif re.search(rx, line):
                    notes.setdefault(k, []).append(f"{rel(p)}:{ln}: {line.strip()[:140]}")
            if re.search(MARKERS, cline, re.I):
                notes.setdefault("comment-marker", []).append(f"{rel(p)}:{ln}: {cline.strip()[:140]}")
    return hard, {k: {"count": len(v), "first": v[:8]} for k, v in notes.items()}, allowed
