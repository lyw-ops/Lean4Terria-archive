"""Compare two native.json corpora (byte hash first; then parsed JSON, node by node, key order included, streaming per case).
Differences are grouped by generalised path (array indices -> []); a value pair that is only the default-NaN sign
(0xFFC00000 / 0x7FC00000 as Float32 bits, 0xFFF8000000000000 / 0x7FF8000000000000 as Float64 bits) is counted separately as 'nan-sign'.
Usage: python3 -I compare_corpora.py OLD NEW [--max N]      exit 0: identical or nan-sign only; 1: other differences."""
import json, sys, hashlib, re, collections
NANS = {frozenset((0xFFC00000, 0x7FC00000)), frozenset((0xFFF8000000000000, 0x7FF8000000000000))}
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()
def diff(a, b, path, out):
    if type(a) != type(b) and not (isinstance(a, int) and isinstance(b, int)):
        out.append((path, "type", repr(a)[:80], repr(b)[:80])); return
    if isinstance(a, dict):
        if list(a) != list(b): out.append((path, "keys", list(a)[:12], list(b)[:12]))
        for k in a:
            if k in b: diff(a[k], b[k], path + "." + k, out)
    elif isinstance(a, list):
        if len(a) != len(b): out.append((path, "len", len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)): diff(x, y, path + f"[{i}]", out)
    elif a != b:
        kind = "nan-sign" if isinstance(a, int) and not isinstance(a, bool) and frozenset((a, b)) in NANS else "value"
        out.append((path, kind, repr(a)[:80], repr(b)[:80]))
def split(text):
    i = text.index('"cases":[')
    return text[:i], i + len('"cases":[')
def cases(text, p):
    dec = json.JSONDecoder()
    while True:
        while text[p] in " \n,": p += 1
        if text[p] == "]": return
        obj, p = dec.raw_decode(text, p)
        yield obj
def main():
    old, new = sys.argv[1], sys.argv[2]; mx = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 8
    so, sn = sha(old), sha(new)
    print("bytes identical:", so == sn, so[:12], sn[:12])
    if so == sn: return 0
    a, b = open(old).read(), open(new).read()
    ha, pa = split(a); hb, pb = split(b)
    out = []
    diff(json.loads(ha + "0}") if False else json.loads(ha.rstrip(",") + "}"), json.loads(hb.rstrip(",") + "}"), "", out)
    n = 0
    for x, y in zip(cases(a, pa), cases(b, pb)):
        diff(x, y, f".cases[{n}]", out); n += 1
    ca = sum(1 for _ in cases(a, pa)); cb = sum(1 for _ in cases(b, pb))
    if ca != cb: out.append(("cases", "len", ca, cb))
    print(f"cases compared: {n}   differences: {len(out)}")
    groups = collections.Counter((re.sub(r"\[\d+\]", "[]", p), k) for p, k, *_ in out)
    for (p, k), c in groups.most_common(30): print(f"  {c:9d} {k:9s} {p}")
    for d in [d for d in out if d[1] != "nan-sign"][:mx]: print("  e.g.", d)
    return 1 if any(k != "nan-sign" for _, k, *_ in out) else 0
if __name__ == "__main__":
    sys.exit(main())
