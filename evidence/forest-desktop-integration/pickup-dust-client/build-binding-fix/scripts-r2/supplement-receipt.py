"""Add receipt-supplement.json to a frozen build whose receipt predates `rewrittenFrozenSha256`.
The old receipt.json is not touched. For every setup JSON the supplement records the original artifact
hash (from the receipt), the hash of the rewritten frozen file that is really used, and shows that the
rewritten file is the original with only the live build prefix replaced (un-rewriting it reproduces the
original hash). Every other frozen copy is re-hashed against the receipt. The live originals of an old
build may have been rebuilt since; how many still match is reported, not required.
usage (repository root): python3 .lake/forest-desktop-integration/pickup-dust-client/supplement-receipt.py BOUND_DIR"""
from pathlib import Path
import hashlib, json, sys

root = Path.cwd()
bound = Path(sys.argv[1]).resolve()
frozen = bound / 'frozen'
out = bound / 'receipt-supplement.json'
assert not out.exists(), 'a supplement exists already; it is not overwritten'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt = json.loads((bound / 'receipt.json').read_text())
assert 'rewrittenFrozenSha256' not in receipt, 'this receipt already has the rewritten hashes'
live_prefix = str(root / '.lake/build') + '/'
frozen_prefix = str(frozen / 'build') + '/'
rewritten, underived, copies_bad, live_same = {}, [], [], 0
for rel, original in receipt['frozenFiles'].items():
    if rel.endswith('.setup.json'):
        text = (frozen / rel).read_text()
        rewritten[rel] = sha(frozen / rel)
        if hashlib.sha256(text.replace(frozen_prefix, live_prefix).encode()).hexdigest() != original:
            underived.append(rel)
    elif sha(frozen / rel) != original:
        copies_bad.append(rel)
    live = root / '.lake' / rel
    if live.is_file() and sha(live) == original:
        live_same += 1
rewritten['app.rsp'] = sha(frozen / 'app.rsp')
out.write_text(json.dumps({
    'receiptSha256': sha(bound / 'receipt.json'),
    'originalArtifactSha256': 'receipt.json frozenFiles (unchanged)',
    'rewrittenFrozenSha256': rewritten,
    'setupFiles': len(rewritten) - 1,
    'setupNotDerivableFromOriginal': underived,
    'frozenCopiesNotMatchingReceipt': copies_bad,
    'liveOriginalsStillIdenticalNow': live_same,
    'liveOriginalsTotal': len(receipt['frozenFiles']),
    'note': 'written after the build; the batch-end re-hash of the originals that bound-build.py now does could not be done for this build',
}, indent=2) + '\n')
print(json.dumps({'setupFiles': len(rewritten) - 1, 'underived': len(underived), 'copiesBad': len(copies_bad), 'liveOriginalsStillIdentical': live_same, 'of': len(receipt['frozenFiles'])}))
sys.exit(1 if underived or copies_bad else 0)
